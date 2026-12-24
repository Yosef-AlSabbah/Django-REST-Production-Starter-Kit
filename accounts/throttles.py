from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView


class CredentialThrottle(SimpleRateThrottle):
    """Limit attempts per client address on endpoints that accept credentials."""

    scope = "auth"

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class PasswordConfirmationThrottle(CredentialThrottle):
    """
    Limit attempts per account on endpoints that ask for the current password.

    Without it, someone holding a stolen access token could guess the password.
    """

    def get_cache_key(self, request: Request, view: APIView) -> str:
        return self.cache_format % {
            "scope": self.scope,
            "ident": f"user-{request.user.pk}",
        }
