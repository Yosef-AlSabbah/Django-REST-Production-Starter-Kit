"""Liveness and readiness checks."""

import logging
import uuid

from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse

logger = logging.getLogger(__name__)


def check_database() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")


def check_cache() -> None:
    key, value = f"health:{uuid.uuid4()}", "ok"
    cache.set(key, value, timeout=10)
    if cache.get(key) != value:
        raise RuntimeError("The cache did not return the stored value.")
    cache.delete(key)


CHECKS = {"database": check_database, "cache": check_cache}


def liveness() -> JsonResponse:
    """The process answers requests. Failing means it should be restarted."""
    return JsonResponse({"status": "ok"})


def readiness() -> JsonResponse:
    """The services needed to handle requests are reachable."""
    results = {}
    for name, check in CHECKS.items():
        try:
            check()
            results[name] = "ok"
        except Exception:
            # Details go to the log only: this endpoint is public.
            logger.exception("Readiness check failed: %s", name)
            results[name] = "unavailable"
    ready = all(result == "ok" for result in results.values())
    return JsonResponse(
        {"status": "ok" if ready else "unavailable", "checks": results},
        status=200 if ready else 503,
    )


class HealthCheckMiddleware:
    """
    Answer health checks before any other middleware.

    Orchestrators probe containers by address over plain HTTP, which the host
    validation and the HTTPS redirect would otherwise reject.
    """

    routes = {"/health/live/": liveness, "/health/ready/": readiness}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        handler = self.routes.get(request.path)
        if handler and request.method in ("GET", "HEAD"):
            response = handler()
            response["Cache-Control"] = "no-store"
            return response
        return self.get_response(request)
