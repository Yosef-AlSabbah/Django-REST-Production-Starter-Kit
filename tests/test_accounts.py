import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.urls import reverse

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db
User = get_user_model()


def test_database_refuses_the_same_address_in_another_case(user):
    with pytest.raises(IntegrityError):
        User.objects.bulk_create([User(email=user.email.upper())])


def test_lookups_ignore_case(user):
    assert User.objects.get(email="USER@Example.com") == user


def test_email_is_required():
    with pytest.raises(ValueError, match="required"):
        User.objects.create_user("")


def test_admin_can_add_and_edit_users(client):
    client.force_login(User.objects.create_superuser("admin@example.com", PASSWORD))

    response = client.post(
        reverse("admin:accounts_user_add"),
        {
            "email": "new@example.com",
            "usable_password": "true",
            "password1": PASSWORD,
            "password2": PASSWORD,
        },
    )

    created = User.objects.get(email="new@example.com")
    change = reverse("admin:accounts_user_change", args=[created.pk])
    assert response["Location"] == change
    assert client.get(change).status_code == 200
    assert client.get(reverse("admin:accounts_user_changelist")).status_code == 200


def test_activating_in_the_admin_ends_the_wait_for_a_confirmation(client):
    client.force_login(User.objects.create_superuser("admin@example.com", PASSWORD))
    user = User.objects.create_user(
        "new@example.com", PASSWORD, is_active=False, awaiting_activation=True
    )

    client.post(
        reverse("admin:accounts_user_change", args=[user.pk]),
        {
            "email": user.email,
            "is_active": "on",
            "awaiting_activation": "on",
            "date_joined_0": "2026-01-01",
            "date_joined_1": "00:00:00",
        },
    )

    # Otherwise the owner could undo a later deactivation by email.
    user.refresh_from_db()
    assert user.is_active
    assert not user.awaiting_activation
