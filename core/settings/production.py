"""Production. Refuses to start with missing or placeholder secrets."""

from .base import *
from .config import settings

settings.assert_production_ready()

# HTTPS. The reverse proxy must overwrite X-Forwarded-Proto on every request.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = settings.SECURE_SSL_REDIRECT
SECURE_HSTS_SECONDS = settings.SECURE_HSTS_SECONDS
SECURE_HSTS_INCLUDE_SUBDOMAINS = settings.SECURE_HSTS_INCLUDE_SUBDOMAINS
SECURE_HSTS_PRELOAD = settings.SECURE_HSTS_PRELOAD

# These two affect every subdomain and are slow to undo, so they are opt-in
# (security.W005 and security.W021).
SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

DATABASES["default"]["CONN_MAX_AGE"] = 60

STORAGES["staticfiles"] = {
    "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
}

# A task is acknowledged after it finishes, so a lost worker does not lose it.
# Tasks must therefore be safe to run twice.
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True

if settings.SENTRY_DSN:
    import sentry_sdk
    from sentry_sdk.integrations.redis import RedisIntegration

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.SENTRY_ENVIRONMENT,
        traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
        # Its breadcrumbs contain cache keys, which include client addresses.
        disabled_integrations=[RedisIntegration],
        # By default the SDK sends who made a request, its headers and body, the
        # arguments of tasks, and the values of local variables.
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_bodies": [],
            "http_headers": {"request": {"mode": "off"}},
            "queues": False,
            "database_query_data": False,
            "url_query_params": {"mode": "off"},
            "stack_frame_variables": False,
        },
    )
