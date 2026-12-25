from typing import Any

from djoser.conf import settings as djoser_settings
from djoser.views import UserViewSet as BaseUserViewSet
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle
from rest_framework_simplejwt import views as jwt

from .models import User
from .throttles import CredentialThrottle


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

    queryset = User.objects.order_by("pk")

    # The login name is the email address, so there is no separate name to recover.
    reset_username = None
    reset_username_confirm = None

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
            user.save(update_fields=["is_active"])
            djoser_settings.EMAIL.activation(request, {"user": user}).send([user.email])
        return response

    def get_throttles(self) -> list[BaseThrottle]:
        throttles = super().get_throttles()
        if self.action in self.throttled_actions:
            throttles.append(CredentialThrottle())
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
