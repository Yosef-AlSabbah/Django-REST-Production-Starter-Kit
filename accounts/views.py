from typing import Any

from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse
from djoser import signals
from djoser.conf import settings as djoser_settings
from djoser.views import UserViewSet as BaseUserViewSet
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.throttling import BaseThrottle
from rest_framework_simplejwt import views as jwt

from .models import User
from .throttles import CredentialThrottle, PasswordConfirmationThrottle


@extend_schema_view(
    activation=extend_schema(responses={204: None}),
    resend_activation=extend_schema(responses={204: None}),
    set_password=extend_schema(responses={204: None}),
    reset_password=extend_schema(responses={204: None}),
    reset_password_confirm=extend_schema(responses={204: None}),
)
class UserViewSet(BaseUserViewSet):
    """Registration, the current user's profile, and password management."""

    throttled_actions = frozenset(
        {
            "create",
            "activation",
            "resend_activation",
            "reset_password",
            "reset_password_confirm",
        }
    )

    password_confirming_actions = frozenset({"set_password", "set_username", "destroy"})

    queryset = User.objects.order_by("pk")

    # The login name is the email address, so there is no separate name to recover.
    reset_username = None
    reset_username_confirm = None

    def get_queryset(self) -> QuerySet[User]:
        """
        Limit everyone to their own account, staff included.

        Other accounts are managed in the admin, which checks permissions.
        """
        return super().get_queryset().filter(pk=self.request.user.pk)

    def perform_create(self, serializer: BaseSerializer) -> None:
        super().perform_create(
            serializer, awaiting_activation=djoser_settings.SEND_ACTIVATION_EMAIL
        )

    @action(["post"], detail=False)
    def activation(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Confirm the email address with the values from the activation email."""
        self.require_activation_enabled()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.user
        # An account that staff deactivated is inactive too, but not awaiting this.
        if not user.awaiting_activation:
            serializer.fail("invalid_token")
        user.is_active = True
        user.awaiting_activation = False
        user.save(update_fields=["is_active", "awaiting_activation"])
        signals.user_activated.send(sender=self.__class__, user=user, request=request)
        return Response(status=204)

    @action(["post"], detail=False)
    def resend_activation(
        self, request: Request, *args: Any, **kwargs: Any
    ) -> Response:
        """Send the activation email again."""
        self.require_activation_enabled()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.get_user(is_active=False)
        if user and user.awaiting_activation:
            djoser_settings.EMAIL.activation(request, {"user": user}).send([user.email])
        return Response(status=204)

    def require_activation_enabled(self) -> None:
        if not djoser_settings.SEND_ACTIVATION_EMAIL:
            raise NotFound

    @extend_schema(responses={204: None})
    @action(["post"], detail=False, url_path="set_email")
    def set_username(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """
        Change the email address.

        When addresses must be confirmed, the account is inactive until the new one
        is, as it is after registration.
        """
        response = super().set_username(request, *args, **kwargs)
        if djoser_settings.SEND_ACTIVATION_EMAIL:
            user = request.user
            user.is_active = False
            user.awaiting_activation = True
            user.save(update_fields=["is_active", "awaiting_activation"])
            djoser_settings.EMAIL.activation(request, {"user": user}).send([user.email])
        return response

    def get_throttles(self) -> list[BaseThrottle]:
        throttles = super().get_throttles()
        if self.action in self.throttled_actions:
            throttles.append(CredentialThrottle())
        if self.request.user.is_authenticated and (
            self.action in self.password_confirming_actions
            or (self.action == "me" and self.request.method == "DELETE")
        ):
            throttles.append(PasswordConfirmationThrottle())
        return throttles


class TokenObtainView(jwt.TokenObtainPairView):
    """Exchange an email address and password for an access and a refresh token."""

    throttle_classes = (CredentialThrottle,)


class TokenRefreshView(jwt.TokenRefreshView):
    """Exchange a refresh token for new tokens. The old one stops working."""


class TokenVerifyView(jwt.TokenVerifyView):
    """Check whether a token is valid."""


class TokenBlacklistView(jwt.TokenBlacklistView):
    """Log out by revoking a refresh token."""


def admin_login(request: HttpRequest) -> HttpResponse:
    """Log in to the admin, with the same limit as the login of the API."""
    throttle = CredentialThrottle()
    if request.method == "POST" and not throttle.allow_request(request, None):
        return HttpResponse(
            "Too many attempts. Try again later.",
            status=429,
            content_type="text/plain",
            headers={"Retry-After": str(int(throttle.wait() or 60) + 1)},
        )
    return admin.site.login(request)
