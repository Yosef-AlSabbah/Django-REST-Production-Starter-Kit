from typing import Any

from drf_standardized_responses.exceptions import standardized_exception_handler
from rest_framework.response import Response


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    """
    Wrap errors in the standard envelope and keep the HTTP headers.

    The package handler builds a new response, which drops the
    ``WWW-Authenticate`` and ``Retry-After`` headers set by the framework.
    """
    response = standardized_exception_handler(exc, context)
    if auth_header := getattr(exc, "auth_header", None):
        response["WWW-Authenticate"] = auth_header
    if wait := getattr(exc, "wait", None):
        response["Retry-After"] = str(int(wait))
    return response
