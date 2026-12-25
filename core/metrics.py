"""
Optional Prometheus metrics, enabled with ``METRICS_ENABLED``.

Served at ``/metrics`` on the application port. nginx does not forward that path,
so only services on the same network can read it.
"""

import os
import time
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from prometheus_client.multiprocess import MultiProcessCollector

PATH = "/metrics"
METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}

REQUESTS = Counter(
    "http_requests_total", "Requests handled", ["method", "route", "status"]
)
DURATION = Histogram(
    "http_request_duration_seconds", "Time to handle a request", ["method", "route"]
)


def exposition() -> HttpResponse:
    registry: CollectorRegistry = REGISTRY
    if "PROMETHEUS_MULTIPROC_DIR" in os.environ:
        # Combines the numbers of all gunicorn processes.
        registry = CollectorRegistry()
        MultiProcessCollector(registry)
    return HttpResponse(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)


class MetricsMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.path == PATH:
            return exposition()

        started = time.perf_counter()
        response = self.get_response(request)
        # Labels come from the route, not the address: every distinct value costs
        # memory, and clients choose addresses and methods.
        route = request.resolver_match.route if request.resolver_match else "unmatched"
        method = request.method if request.method in METHODS else "other"
        REQUESTS.labels(method, route, response.status_code).inc()
        DURATION.labels(method, route).observe(time.perf_counter() - started)
        return response
