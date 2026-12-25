"""Routes. API endpoints belong to a version; add yours to ``v1``."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from accounts.views import admin_login

from .views import api_root

v1 = [
    path("auth/", include("accounts.urls")),
    path("notes/", include("notes.urls")),
]

urlpatterns = [
    path("admin/login/", admin_login),  # Before the admin, to limit attempts
    path("admin/", admin.site.urls),
    path("api/", api_root, name="api-root"),
    path("api/v1/", include((v1, "api"), namespace="v1")),
    path("api/schema/", SpectacularAPIView.as_view(api_version="v1"), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += [path("__debug__/", include("debug_toolbar.urls"))]

handler404 = "core.views.not_found"
handler500 = "core.views.server_error"

admin.site.site_header = f"{settings.PROJECT_NAME} administration"
admin.site.site_title = f"{settings.PROJECT_NAME} admin"
admin.site.index_title = "Site administration"
