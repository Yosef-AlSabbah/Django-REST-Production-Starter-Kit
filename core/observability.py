"""
Request ids and structured logs.

Every request gets an id that appears in the response, in each log line written
while handling it, and in the logs of the tasks it starts.
"""

import json
import logging
import re
import time
import uuid
from collections.abc import Callable
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from celery.signals import before_task_publish, task_postrun, task_prerun
from django.http import HttpRequest, HttpResponse

HEADER = "X-Request-ID"
VALID_ID = re.compile(r"[A-Za-z0-9._-]{8,128}")

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
logger = logging.getLogger("core.requests")

# Attributes of every log record; anything else was passed through ``extra``.
STANDARD_ATTRIBUTES = set(vars(logging.makeLogRecord({}))) | {
    "asctime",
    "message",
    "request_id",
}


class RequestIdFilter(logging.Filter):
    """Add the current request id to each record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id.get() or "-"
        return True


class JsonFormatter(logging.Formatter):
    """Write each record as one JSON object, including ``extra`` fields."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if current := request_id.get():
            entry["request_id"] = current
        for name, value in vars(record).items():
            if name not in STANDARD_ATTRIBUTES and not name.startswith("_"):
                entry[name] = value
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        # Values that JSON does not know, such as a request, become text.
        return json.dumps(entry, default=str, ensure_ascii=False)


class RequestLogMiddleware:
    """Assign the request id and log the outcome of each request."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        received = request.headers.get(HEADER, "")
        # Clients can send anything, so only harmless ids reach the logs.
        current = received if VALID_ID.fullmatch(received) else uuid.uuid4().hex
        token = request_id.set(current)
        started = time.perf_counter()
        try:
            response = self.get_response(request)
            response[HEADER] = current
            logger.info(
                "%s %s %s",
                request.method,
                # The query string is left out because it can hold personal data.
                request.path,
                response.status_code,
                extra={
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
            return response
        finally:
            request_id.reset(token)


@before_task_publish.connect
def send_request_id(headers: dict[str, Any], **kwargs: Any) -> None:
    if current := request_id.get():
        headers["request_id"] = current


@task_prerun.connect
def receive_request_id(task: Any, **kwargs: Any) -> None:
    # Tasks run eagerly share the context of the request that started them.
    if not task.request.is_eager:
        request_id.set(getattr(task.request, "request_id", None))


@task_postrun.connect
def forget_request_id(task: Any, **kwargs: Any) -> None:
    if not task.request.is_eager:
        request_id.set(None)
