import re

import pytest

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


@pytest.fixture
def tokens(api, user):
    response = api.post(
        "/api/auth/token/", {"username": user.username, "password": PASSWORD}
    )
    assert response.status_code == 200
    return response.json()["data"]


def test_access_token_authenticates(api, user, tokens):
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    response = api.get("/api/auth/users/me/")

    assert response.status_code == 200
    assert response.json()["data"]["email"] == user.email


def test_refresh_rotates_and_revokes_the_old_token(api, tokens):
    first = api.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]})
    second = api.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]})

    assert first.status_code == 200
    assert first.json()["data"]["refresh"] != tokens["refresh"]
    assert second.status_code == 401


def test_blacklisted_token_cannot_be_refreshed(api, tokens):
    logout = api.post("/api/auth/token/blacklist/", {"refresh": tokens["refresh"]})
    refresh = api.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]})

    assert logout.status_code == 200
    assert refresh.status_code == 401


def test_password_reset_by_email(api, user, mailoutbox):
    response = api.post("/api/auth/users/reset_password/", {"email": user.email})
    assert response.status_code == 204
    uid, token = re.search(
        r"/password-reset/([^/\s]+)/([^/\s]+)", mailoutbox[0].body
    ).groups()

    response = api.post(
        "/api/auth/users/reset_password_confirm/",
        {"uid": uid, "token": token, "new_password": "another-long-passphrase"},
    )

    assert response.status_code == 204
    user.refresh_from_db()
    assert user.check_password("another-long-passphrase")
