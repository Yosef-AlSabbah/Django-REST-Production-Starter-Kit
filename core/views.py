from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views import defaults
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.reverse import reverse


@extend_schema(exclude=True)
@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request: Request) -> Response:
    """Point to the documentation and the current version."""
    return Response(
        {
            "name": settings.PROJECT_NAME,
            "version": "v1",
            "documentation": reverse("swagger-ui", request=request),
            "schema": reverse("schema", request=request),
        }
    )


def _error(message: str, status: int) -> JsonResponse:
    return JsonResponse(
        {"success": False, "message": message, "data": {}}, status=status
    )


def not_found(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Answer unknown API addresses in JSON rather than HTML."""
    if request.path.startswith("/api/"):
        return _error("Not found", 404)
    return defaults.page_not_found(request, exception)


def server_error(request: HttpRequest) -> HttpResponse:
    if request.path.startswith("/api/"):
        return _error("Internal server error", 500)
    return defaults.server_error(request)
