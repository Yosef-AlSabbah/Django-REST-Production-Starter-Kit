"""Local development. Works without a ``.env`` file; never use it in public."""

from .base import *

DEBUG = True
SECRET_KEY = SECRET_KEY or "insecure-key-for-local-development-only-do-not-deploy"
LOGGING["handlers"]["console"]["formatter"] = "console"
ALLOWED_HOSTS = ["*"]
CORS_ALLOW_ALL_ORIGINS = True

# Messages are printed to the log of the process that sends them.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE.insert(
    MIDDLEWARE.index("corsheaders.middleware.CorsMiddleware"),
    "debug_toolbar.middleware.DebugToolbarMiddleware",
)
# In a container the browser reaches Django from the bridge address, so
# INTERNAL_IPS cannot identify it.
DEBUG_TOOLBAR_CONFIG = {"SHOW_TOOLBAR_CALLBACK": lambda request: DEBUG}
