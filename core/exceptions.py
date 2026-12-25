from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from drf_standardized_responses.exceptions import standardized_exception_handler
from rest_framework.exceptions import APIException
from rest_framework.response import Response


def exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """
    Wrap expected errors in the standard envelope and keep their HTTP headers.

    The package handler builds a new response, which drops the
    ``WWW-Authenticate`` and ``Retry-After`` headers set by the framework.
    """
    if not isinstance(exc, APIException | Http404 | PermissionDenied):
        # Django handles unexpected errors: it rolls back the transaction, tells
        # error tracking, and answers through ``core.views.server_error``.
        return None

    response = standardized_exception_handler(exc, context)
    if auth_header := getattr(exc, "auth_header", None):
        response["WWW-Authenticate"] = auth_header
    if wait := getattr(exc, "wait", None):
        response["Retry-After"] = str(int(wait))
    return response
