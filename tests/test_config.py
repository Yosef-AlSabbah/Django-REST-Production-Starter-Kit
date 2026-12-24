import os
import string
import subprocess
import sys

import pytest
from django.core.exceptions import ImproperlyConfigured

from core.settings.config import BASE_DIR, Settings

SAFE = {
    "SECRET_KEY": "k" * 64,
    "POSTGRES_PASSWORD": "p" * 24,
    "REDIS_PASSWORD": "r" * 24,
    "ALLOWED_HOSTS": "api.example.com",
}


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in Settings.model_fields:
        monkeypatch.delenv(name, raising=False)


def load(monkeypatch, **values):
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return Settings(_env_file=None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("a.example.com, b.example.com", ["a.example.com", "b.example.com"]),
        ('["a.example.com", "b.example.com"]', ["a.example.com", "b.example.com"]),
        ("", []),
    ],
)
def test_lists_accept_commas_and_json(monkeypatch, raw, expected):
    assert expected == load(monkeypatch, ALLOWED_HOSTS=raw).ALLOWED_HOSTS


def test_example_file_loads_and_is_refused_in_production():
    config = Settings(_env_file=BASE_DIR / ".env.example")

    problems = " ".join(config.production_problems())

    for name in ("SECRET_KEY", "POSTGRES_PASSWORD", "REDIS_PASSWORD"):
        assert name in problems


def test_safe_values_are_accepted(monkeypatch):
    load(monkeypatch, **SAFE).assert_production_ready()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("SECRET_KEY", ""),
        ("SECRET_KEY", "short"),
        ("SECRET_KEY", "your-super-secret-key-change-in-production-long-and-random"),
        ("POSTGRES_PASSWORD", ""),
        ("POSTGRES_PASSWORD", "postgres"),
        ("REDIS_PASSWORD", "change-me"),
        ("FRONTEND_URL", "http://example.com"),
        ("ALLOWED_HOSTS", ""),
        ("ALLOWED_HOSTS", "*"),
    ],
)
def test_unsafe_values_are_refused(monkeypatch, name, value):
    config = load(monkeypatch, **{**SAFE, name: value})

    with pytest.raises(ImproperlyConfigured, match=name):
        config.assert_production_ready()


def run_production(*args, **env):
    return subprocess.run(
        [sys.executable, *args],
        cwd=BASE_DIR,
        env={
            "PATH": os.environ["PATH"],
            "DJANGO_SETTINGS_MODULE": "core.settings.production",
            **env,
        },
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_refuses_to_start_without_secrets():
    # Empty values take precedence over a developer's own .env file.
    result = run_production("manage.py", "check", **dict.fromkeys(SAFE, ""))

    assert result.returncode != 0
    assert "Refusing to start with production settings" in result.stderr


def test_production_passes_the_deployment_check():
    alphabet = string.ascii_letters + string.digits

    result = run_production(
        "manage.py",
        "check",
        "--deploy",
        "--fail-level=WARNING",
        **{**SAFE, "SECRET_KEY": alphabet},
    )

    assert result.returncode == 0, result.stderr
