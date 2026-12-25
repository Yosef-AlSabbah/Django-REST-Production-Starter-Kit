import re

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command

from core.settings.config import BASE_DIR, Settings
from scripts.create_env import render

ADMIN = {
    "DJANGO_SUPERUSER_USERNAME": "root",
    "DJANGO_SUPERUSER_EMAIL": "root@example.com",
    "DJANGO_SUPERUSER_PASSWORD": "a-long-administrator-passphrase",
}


def test_created_env_is_ready_for_production(tmp_path, monkeypatch):
    for name in Settings.model_fields:
        monkeypatch.delenv(name, raising=False)
    env = tmp_path / ".env"
    env.write_text(render((BASE_DIR / ".env.example").read_text()))

    Settings(_env_file=env).assert_production_ready()

    secrets = re.findall(r"^(?:SECRET_KEY|\w+_PASSWORD)=(.+)$", env.read_text(), re.M)
    assert len(set(secrets)) == 3


@pytest.mark.django_db
def test_no_administrator_is_created_by_default(monkeypatch):
    for name in ADMIN:
        monkeypatch.delenv(name, raising=False)

    call_command("ensure_superuser")

    assert not get_user_model().objects.exists()


@pytest.mark.django_db
def test_administrator_is_created_once(monkeypatch):
    for name, value in ADMIN.items():
        monkeypatch.setenv(name, value)

    call_command("ensure_superuser")
    call_command("ensure_superuser")

    assert get_user_model().objects.get().is_superuser


@pytest.mark.django_db
@pytest.mark.parametrize("password", ["", "admin123"])
def test_missing_or_weak_administrator_password_is_refused(monkeypatch, password):
    for name, value in {**ADMIN, "DJANGO_SUPERUSER_PASSWORD": password}.items():
        monkeypatch.setenv(name, value)

    with pytest.raises(CommandError):
        call_command("ensure_superuser")
