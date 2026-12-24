"""Test suite. Uses PostgreSQL, and replaces Redis and Celery with local fakes."""

from .base import *

SECRET_KEY = "test-only-key-with-enough-characters-for-hs256-signing"
LOGGING["handlers"]["console"]["formatter"] = "console"
ALLOWED_HOSTS = ["testserver"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
