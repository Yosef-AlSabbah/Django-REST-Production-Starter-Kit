"""
Typed configuration read from environment variables.

Values come from the process environment first and then from a ``.env`` file in
the project root. No secret has a usable default: development and test settings
supply their own throwaway values, and production settings call
:meth:`Settings.assert_production_ready`, which refuses to start when a value is
missing or is a known placeholder.
"""

import json
import os
from importlib.util import find_spec
from pathlib import Path
from typing import Annotated, Any, Literal

from django.core.exceptions import ImproperlyConfigured
from pydantic import BeforeValidator, Field
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# The development stack sets this to nothing, so that production values in .env
# do not affect it.
ENV_FILE = os.environ.get("ENV_FILE", str(BASE_DIR / ".env")) or None

MIN_SECRET_KEY_LENGTH = 50
MIN_PASSWORD_LENGTH = 12
PLACEHOLDER_MARKERS = ("change-me", "changeme", "insecure", "placeholder", "your-")
# Extra in pyproject.toml: the setting that turns it on, and a module it installs
OPTIONAL_FEATURES = {
    "metrics": ("METRICS_ENABLED", "prometheus_client"),
    "s3": ("S3_BUCKET_NAME", "storages"),
    "sentry": ("SENTRY_DSN", "sentry_sdk"),
}
KNOWN_DEFAULTS = {"password", "postgres", "redis", "secret", "admin"}


def parse_list(value: Any) -> Any:
    """Accept ``a,b`` as well as ``["a", "b"]`` for list settings."""
    if not isinstance(value, str):
        return value
    value = value.strip()
    if value.startswith("["):
        return json.loads(value)
    return [item.strip() for item in value.split(",") if item.strip()]


Rate = Annotated[str, Field(pattern=r"^(\d+/(sec|min|hour|day))?$")]
StringList = Annotated[list[str], NoDecode, BeforeValidator(parse_list)]


def is_placeholder(value: str) -> bool:
    """Return whether a secret is empty or an obvious example value."""
    lowered = value.strip().lower()
    return (
        not lowered
        or lowered in KNOWN_DEFAULTS
        or any(marker in lowered for marker in PLACEHOLDER_MARKERS)
    )


class Settings(BaseSettings):
    """Environment variables understood by the project."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Project identity
    PROJECT_NAME: str = "Django REST Starter"
    PROJECT_SLUG: str = "django-rest-starter"

    # Django
    SECRET_KEY: str = ""
    ALLOWED_HOSTS: StringList = []
    CSRF_TRUSTED_ORIGINS: StringList = []
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: Literal["json", "console"] = "json"
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024

    # HTTPS
    SECURE_SSL_REDIRECT: bool = True
    SECURE_HSTS_SECONDS: int = 60 * 60
    SECURE_HSTS_INCLUDE_SUBDOMAINS: bool = False
    SECURE_HSTS_PRELOAD: bool = False

    # CORS
    CORS_ALLOWED_ORIGINS: StringList = []
    CORS_ALLOW_CREDENTIALS: bool = False

    # Requests allowed per client, such as "60/min". Empty means unlimited.
    THROTTLE_ANON: Rate = "60/min"
    THROTTLE_USER: Rate = "600/min"
    THROTTLE_AUTH: Rate = "10/min"
    # Proxies in front of the application that append to X-Forwarded-For. The
    # client address is read from that position; earlier entries can be forged.
    TRUSTED_PROXY_COUNT: int = 1

    # Accounts
    FRONTEND_URL: str = ""
    REQUIRE_EMAIL_ACTIVATION: bool = False

    # PostgreSQL
    POSTGRES_DB: str = "app"
    POSTGRES_USER: str = "app"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_SSLMODE: Literal[
        "disable", "allow", "prefer", "require", "verify-ca", "verify-full"
    ] = "prefer"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_SSL: bool = False
    CACHE_DB_INDEX: int = 0
    CELERY_BROKER_DB_INDEX: int = 1
    CELERY_RESULT_BACKEND_DB_INDEX: int = 2

    # S3-compatible storage for uploads. Needs the "s3" extra.
    S3_BUCKET_NAME: str = ""
    S3_ENDPOINT_URL: str = ""
    S3_REGION_NAME: str = ""
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: str = ""

    # Error tracking. Needs the "sentry" extra.
    SENTRY_DSN: str = ""
    SENTRY_ENVIRONMENT: str = "production"
    SENTRY_TRACES_SAMPLE_RATE: float = Field(default=0.0, ge=0, le=1)

    # Prometheus metrics. Needs the "metrics" extra.
    METRICS_ENABLED: bool = False

    # Email
    EMAIL_BACKEND: str = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST: str = "localhost"
    EMAIL_PORT: int = 587
    EMAIL_USE_TLS: bool = True
    EMAIL_HOST_USER: str = ""
    EMAIL_HOST_PASSWORD: str = ""
    DEFAULT_FROM_EMAIL: str = "noreply@example.com"

    def production_problems(self) -> list[str]:
        """Describe every value that is unsafe to run with in production."""
        problems = []
        if is_placeholder(self.SECRET_KEY):
            problems.append("SECRET_KEY is missing or still a placeholder.")
        elif len(self.SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
            problems.append(
                f"SECRET_KEY must have at least {MIN_SECRET_KEY_LENGTH} characters."
            )
        for name in ("POSTGRES_PASSWORD", "REDIS_PASSWORD"):
            value = getattr(self, name)
            if is_placeholder(value):
                problems.append(f"{name} is missing or still a placeholder.")
            elif len(value) < MIN_PASSWORD_LENGTH:
                problems.append(
                    f"{name} must have at least {MIN_PASSWORD_LENGTH} characters."
                )
        if self.FRONTEND_URL and not self.FRONTEND_URL.startswith("https://"):
            problems.append("FRONTEND_URL must start with https://.")
        if not self.ALLOWED_HOSTS:
            problems.append("ALLOWED_HOSTS must list the hosts the API serves.")
        elif "*" in self.ALLOWED_HOSTS:
            problems.append("ALLOWED_HOSTS must not contain '*'.")
        for extra, (setting, module) in OPTIONAL_FEATURES.items():
            if getattr(self, setting) and not find_spec(module):
                problems.append(
                    f'{setting} needs the "{extra}" extra: add it to EXTRAS and '
                    "rebuild the image."
                )
        return problems

    def assert_production_ready(self) -> None:
        """Raise ``ImproperlyConfigured`` listing all unsafe values at once."""
        problems = self.production_problems()
        if problems:
            details = "\n".join(f"  - {problem}" for problem in problems)
            raise ImproperlyConfigured(
                "Refusing to start with production settings:\n"
                f"{details}\n"
                "Set these values in the environment or in .env."
            )


settings = Settings()
