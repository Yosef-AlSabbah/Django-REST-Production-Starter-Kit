import re

import pytest
from django.contrib.auth import get_user_model
from rest_framework.throttling import SimpleRateThrottle

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db

NEW_PASSWORD = "another-long-passphrase"


def login(api, email="user@example.com", password=PASSWORD):
    return api.post("/api/v1/auth/token/", {"email": email, "password": password})


@pytest.fixture
def tokens(api, user):
    response = login(api)
    assert response.status_code == 200
    return response.json()["data"]


def test_registration_and_login(api):
    response = api.post(
        "/api/v1/auth/users/", {"email": "New@Example.com", "password": PASSWORD}
    )

    assert response.status_code == 201
    assert response.json()["data"]["email"] == "new@example.com"
    assert "password" not in response.json()["data"]
    assert login(api, "NEW@example.com").status_code == 200


def test_addresses_are_unique_regardless_of_case(api, user):
    response = api.post(
        "/api/v1/auth/users/", {"email": user.email.upper(), "password": PASSWORD}
    )

    assert response.status_code == 400
    assert "email" in response.json()["errors"]


def test_weak_passwords_are_refused(api):
    response = api.post(
        "/api/v1/auth/users/", {"email": "new@example.com", "password": "password"}
    )

    assert response.status_code == 400
    assert not get_user_model().objects.exists()


def test_access_token_authenticates(api, user, tokens):
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    response = api.get("/api/v1/auth/users/me/")

    assert response.status_code == 200
    assert response.json()["data"]["email"] == user.email


def test_users_cannot_see_each_other(user_api):
    other = get_user_model().objects.create_user("other@example.com", PASSWORD)

    listed = user_api.get("/api/v1/auth/users/").json()["data"]

    assert [item["email"] for item in listed] == ["user@example.com"]
    assert user_api.get(f"/api/v1/auth/users/{other.pk}/").status_code == 404


def test_staff_manage_other_accounts_only_in_the_admin(user_api, user):
    user.is_staff = True
    user.save()
    other = get_user_model().objects.create_superuser("root@example.com", PASSWORD)

    listed = user_api.get("/api/v1/auth/users/").json()["data"]
    deleted = user_api.delete(
        f"/api/v1/auth/users/{other.pk}/", {"current_password": PASSWORD}
    )

    assert [item["email"] for item in listed] == [user.email]
    assert deleted.status_code == 404
    assert get_user_model().objects.filter(pk=other.pk).exists()


def test_users_can_delete_their_account(user_api, user):
    url = "/api/v1/auth/users/me/"

    assert user_api.delete(url, {"current_password": "wrong"}).status_code == 400
    assert user_api.delete(url, {"current_password": PASSWORD}).status_code == 204
    assert not get_user_model().objects.filter(pk=user.pk).exists()


def test_users_cannot_make_themselves_staff(user_api, user):
    user_api.patch("/api/v1/auth/users/me/", {"is_staff": True, "is_superuser": True})

    user.refresh_from_db()
    assert not user.is_staff
    assert not user.is_superuser


def test_refresh_rotates_and_revokes_the_old_token(api, tokens):
    first = api.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]})
    second = api.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]})

    assert first.status_code == 200
    assert first.json()["data"]["refresh"] != tokens["refresh"]
    assert second.status_code == 401


def test_logout_revokes_the_refresh_token(api, tokens):
    logout = api.post("/api/v1/auth/token/blacklist/", {"refresh": tokens["refresh"]})
    refresh = api.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]})

    assert logout.status_code == 200
    assert refresh.status_code == 401


def test_password_reset_by_email(api, user, mailoutbox):
    response = api.post("/api/v1/auth/users/reset_password/", {"email": user.email})
    assert response.status_code == 204
    uid, token = re.search(
        r"/password-reset/([^/\s]+)/([^/\s]+)", mailoutbox[0].body
    ).groups()

    response = api.post(
        "/api/v1/auth/users/reset_password_confirm/",
        {"uid": uid, "token": token, "new_password": NEW_PASSWORD},
    )

    assert response.status_code == 204
    assert login(api, password=NEW_PASSWORD).status_code == 200


def test_password_reset_does_not_reveal_unknown_addresses(api, mailoutbox):
    response = api.post(
        "/api/v1/auth/users/reset_password/", {"email": "nobody@example.com"}
    )

    assert response.status_code == 204
    assert not mailoutbox


def test_email_links_use_the_front_end(api, user, mailoutbox, settings):
    settings.DJOSER = {
        **settings.DJOSER,
        "EMAIL_FRONTEND_PROTOCOL": "https",
        "EMAIL_FRONTEND_DOMAIN": "app.example.com",
    }

    api.post("/api/v1/auth/users/reset_password/", {"email": user.email})

    assert "https://app.example.com/password-reset/" in mailoutbox[0].body


@pytest.fixture
def activation_required(settings):
    settings.DJOSER = {**settings.DJOSER, "SEND_ACTIVATION_EMAIL": True}


@pytest.mark.usefixtures("activation_required")
def test_activation_by_email(api, mailoutbox):
    api.post("/api/v1/auth/users/", {"email": "user@example.com", "password": PASSWORD})
    assert login(api).status_code == 401
    uid, token = re.search(
        r"/activate/([^/\s]+)/([^/\s]+)", mailoutbox[0].body
    ).groups()

    response = api.post("/api/v1/auth/users/activation/", {"uid": uid, "token": token})

    assert response.status_code == 204
    assert login(api).status_code == 200


def test_activation_is_unavailable_when_it_is_not_required(api):
    for name in ("activation", "resend_activation"):
        assert api.post(f"/api/v1/auth/users/{name}/").status_code == 404


@pytest.mark.usefixtures("activation_required")
def test_a_deactivated_user_cannot_activate_the_account(api, user, mailoutbox):
    api.post("/api/v1/auth/users/reset_password/", {"email": user.email})
    uid, token = re.search(
        r"/password-reset/([^/\s]+)/([^/\s]+)", mailoutbox.pop().body
    ).groups()
    user.is_active = False
    user.save()

    activation = api.post(
        "/api/v1/auth/users/activation/", {"uid": uid, "token": token}
    )
    resend = api.post("/api/v1/auth/users/resend_activation/", {"email": user.email})

    assert activation.status_code == 400
    assert resend.status_code == 204
    assert not mailoutbox
    user.refresh_from_db()
    assert not user.is_active


@pytest.mark.usefixtures("activation_required")
def test_the_activation_email_can_be_sent_again(api, mailoutbox):
    data = {"email": "user@example.com", "password": PASSWORD}
    api.post("/api/v1/auth/users/", data)

    api.post("/api/v1/auth/users/resend_activation/", {"email": data["email"]})

    assert len(mailoutbox) == 2


@pytest.mark.usefixtures("activation_required")
def test_a_new_address_has_to_be_confirmed(user_api, user, mailoutbox):
    response = user_api.post(
        "/api/v1/auth/users/set_email/",
        {"current_password": PASSWORD, "new_email": "new@example.com"},
    )

    assert response.status_code == 204
    user.refresh_from_db()
    assert not user.is_active
    assert mailoutbox[0].to == ["new@example.com"]
    uid, token = re.search(
        r"/activate/([^/\s]+)/([^/\s]+)", mailoutbox[0].body
    ).groups()
    user_api.force_authenticate(None)
    user_api.post("/api/v1/auth/users/activation/", {"uid": uid, "token": token})
    assert login(user_api, "new@example.com").status_code == 200


def test_changing_the_password_ends_token_sessions(api, tokens, mailoutbox):
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    response = api.post(
        "/api/v1/auth/users/set_password/",
        {"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert response.status_code == 204
    assert api.get("/api/v1/auth/users/me/").status_code == 401

    api.credentials()
    refreshed = api.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]})
    if refreshed.status_code == 200:
        access = refreshed.json()["data"]["access"]
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    assert api.get("/api/v1/auth/users/me/").status_code == 401
    assert len(mailoutbox) == 1


def test_login_attempts_are_limited_per_address(api, user, monkeypatch):
    monkeypatch.setitem(SimpleRateThrottle.THROTTLE_RATES, "auth", "2/min")

    # Each request claims another origin; only the address added by the proxy counts.
    statuses = [
        api.post(
            "/api/v1/auth/token/",
            {"email": user.email, "password": "wrong"},
            HTTP_X_FORWARDED_FOR=f"10.0.0.{attempt}, 203.0.113.9",
        ).status_code
        for attempt in range(3)
    ]

    assert statuses == [401, 401, 429]


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "set_password/"),
        ("post", "set_email/"),
        ("delete", "me/"),
        ("delete", "{pk}/"),
    ],
)
def test_guesses_of_the_current_password_are_limited(
    user_api, user, monkeypatch, method, path
):
    monkeypatch.setitem(SimpleRateThrottle.THROTTLE_RATES, "auth", "2/min")
    url = "/api/v1/auth/users/" + path.format(pk=user.pk)
    data = {"current_password": "wrong", "new_password": "x", "new_email": "a@b.co"}

    # The limit follows the account, so changing the address does not help.
    statuses = [
        getattr(user_api, method)(
            url, data, HTTP_X_FORWARDED_FOR=f"203.0.113.{attempt}"
        ).status_code
        for attempt in range(3)
    ]

    assert statuses == [400, 400, 429]


def test_admin_login_attempts_are_limited(client, monkeypatch):
    monkeypatch.setitem(SimpleRateThrottle.THROTTLE_RATES, "auth", "2/min")
    data = {"username": "user@example.com", "password": "wrong"}

    responses = [client.post("/admin/login/", data) for _ in range(3)]

    assert [response.status_code for response in responses] == [200, 200, 429]
    assert int(responses[-1].headers["Retry-After"]) > 0
    assert client.get("/admin/login/").status_code == 200


def test_admin_login_still_works(client):
    get_user_model().objects.create_superuser("admin@example.com", PASSWORD)

    response = client.post(
        "/admin/login/?next=/admin/",
        {"username": "admin@example.com", "password": PASSWORD, "next": "/admin/"},
    )

    assert response.status_code == 302
    assert client.get("/admin/").status_code == 200
