"""
Settings shared by every environment.

Use one of the environment modules as ``DJANGO_SETTINGS_MODULE``:
``core.settings.development``, ``core.settings.test`` or
``core.settings.production``.
"""

from datetime import timedelta
from urllib.parse import quote, urlsplit

from celery.schedules import crontab

from .config import BASE_DIR, settings

PROJECT_NAME = settings.PROJECT_NAME
PROJECT_SLUG = settings.PROJECT_SLUG

SECRET_KEY = settings.SECRET_KEY
DEBUG = False
ALLOWED_HOSTS = settings.ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS = settings.CSRF_TRUSTED_ORIGINS

# Applications

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",  # Must precede staticfiles
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "corsheaders",
    "django_filters",
    "djoser",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    "drf_standardized_responses",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
]

LOCAL_APPS = [
    "accounts",
    "core",
    "notes",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "core.health.HealthCheckMiddleware",
    "core.observability.RequestLogMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if settings.METRICS_ENABLED:
    MIDDLEWARE.insert(1, "core.metrics.MetricsMiddleware")

ROOT_URLCONF = "core.urls"
WSGI_APPLICATION = "core.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Database

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": settings.POSTGRES_DB,
        "USER": settings.POSTGRES_USER,
        "PASSWORD": settings.POSTGRES_PASSWORD,
        "HOST": settings.POSTGRES_HOST,
        "PORT": settings.POSTGRES_PORT,
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            "connect_timeout": 10,
            "sslmode": settings.POSTGRES_SSLMODE,
        },
    }
}

# Redis, cache and sessions


def redis_url(db_index: int) -> str:
    """Build a Redis URL for one logical database."""
    scheme = "rediss" if settings.REDIS_SSL else "redis"
    password = quote(settings.REDIS_PASSWORD, safe="")
    auth = f":{password}@" if password else ""
    return f"{scheme}://{auth}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{db_index}"


CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": redis_url(settings.CACHE_DB_INDEX),
        "KEY_PREFIX": PROJECT_SLUG,
        "TIMEOUT": 300,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "SOCKET_CONNECT_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
        },
    }
}

# Sessions are only used by the admin. Reads hit the cache; the database keeps
# them when the cache is cleared.
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
SESSION_COOKIE_AGE = 60 * 60 * 24
SESSION_COOKIE_SAMESITE = "Lax"

# Celery

CELERY_BROKER_URL = redis_url(settings.CELERY_BROKER_DB_INDEX)
CELERY_RESULT_BACKEND = redis_url(settings.CELERY_RESULT_BACKEND_DB_INDEX)
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_TIMEZONE = "UTC"
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_BEAT_SCHEDULE = {
    "clear-expired-sessions": {
        "task": "core.tasks.clear_expired_sessions",
        "schedule": crontab(hour="3", minute="0"),
    },
    "flush-expired-tokens": {
        "task": "core.tasks.flush_expired_tokens",
        "schedule": crontab(hour="3", minute="15"),
    },
}

# Authentication

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

# Tokens are signed with SECRET_KEY, the default of simplejwt.
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    # Changing the password ends every session that uses tokens.
    "CHECK_REVOKE_TOKEN": True,
}

FRONTEND = urlsplit(settings.FRONTEND_URL)
DJOSER = {
    "SEND_ACTIVATION_EMAIL": settings.REQUIRE_EMAIL_ACTIVATION,
    "PASSWORD_CHANGED_EMAIL_CONFIRMATION": True,
    "TOKEN_MODEL": None,  # Logins use JSON Web Tokens
    # Pages of the front end that the emails link to
    "ACTIVATION_URL": "activate/{uid}/{token}",
    "PASSWORD_RESET_CONFIRM_URL": "password-reset/{uid}/{token}",
    # Without FRONTEND_URL, links point to the host of the request.
    "EMAIL_FRONTEND_PROTOCOL": FRONTEND.scheme,
    "EMAIL_FRONTEND_DOMAIN": FRONTEND.netloc,
    "EMAIL_FRONTEND_SITE_NAME": PROJECT_NAME,
    "EMAIL": {
        "activation": "accounts.emails.ActivationEmail",
        "password_reset": "accounts.emails.PasswordResetEmail",
        "password_changed_confirmation": "accounts.emails.PasswordChangedEmail",
    },
}

# API

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": settings.THROTTLE_ANON or None,
        "user": settings.THROTTLE_USER or None,
        "auth": settings.THROTTLE_AUTH or None,
    },
    "NUM_PROXIES": settings.TRUSTED_PROXY_COUNT,
    "DEFAULT_VERSIONING_CLASS": "rest_framework.versioning.NamespaceVersioning",
    "ALLOWED_VERSIONS": ["v1"],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.Pagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": ["core.renderers.EnvelopeRenderer"],
    "EXCEPTION_HANDLER": "core.exceptions.exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": f"{PROJECT_NAME} API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/v[0-9]+",
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
        "core.schema.add_envelope",
    ],
    "COMPONENT_SPLIT_REQUEST": True,
    # Serve the documentation pages without scripts from other hosts.
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
}

CORS_ALLOWED_ORIGINS = settings.CORS_ALLOWED_ORIGINS
CORS_ALLOW_CREDENTIALS = settings.CORS_ALLOW_CREDENTIALS
CORS_URLS_REGEX = r"^/api/.*$"

# Internationalization

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static and media files

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
if settings.S3_BUCKET_NAME:
    # Files are private: their addresses are signed and expire.
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": settings.S3_BUCKET_NAME,
            "endpoint_url": settings.S3_ENDPOINT_URL or None,
            "region_name": settings.S3_REGION_NAME or None,
            "access_key": settings.S3_ACCESS_KEY_ID or None,
            "secret_key": settings.S3_SECRET_ACCESS_KEY or None,
            "file_overwrite": False,
            "querystring_auth": True,
            "signature_version": "s3v4",
        },
    }
DATA_UPLOAD_MAX_MEMORY_SIZE = settings.MAX_UPLOAD_SIZE

# Email

EMAIL_BACKEND = settings.EMAIL_BACKEND
EMAIL_HOST = settings.EMAIL_HOST
EMAIL_PORT = settings.EMAIL_PORT
EMAIL_USE_TLS = settings.EMAIL_USE_TLS
EMAIL_HOST_USER = settings.EMAIL_HOST_USER
EMAIL_HOST_PASSWORD = settings.EMAIL_HOST_PASSWORD
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = settings.DEFAULT_FROM_EMAIL
SERVER_EMAIL = settings.DEFAULT_FROM_EMAIL

# Security

X_FRAME_OPTIONS = "DENY"

# Logging: everything goes to standard output for the platform to collect.

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "core.observability.RequestIdFilter"}},
    "formatters": {
        "console": {
            "format": "{asctime} {levelname} {name} [{request_id}] {message}",
            "style": "{",
        },
        "json": {"()": "core.observability.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["request_id"],
            "formatter": settings.LOG_FORMAT,
        },
    },
    "root": {"handlers": ["console"], "level": settings.LOG_LEVEL},
    "loggers": {
        "django": {"level": settings.LOG_LEVEL, "handlers": [], "propagate": True},
        # Requests are logged by RequestLogMiddleware.
        "django.server": {"level": "WARNING", "handlers": [], "propagate": True},
    },
}
