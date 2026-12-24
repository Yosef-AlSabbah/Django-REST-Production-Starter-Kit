from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.throttling import UserRateThrottle

from .models import Note
from .serializers import NoteSerializer
from .tasks import email_summary


class EmailThrottle(UserRateThrottle):
    scope = "notes-email"
    rate = "5/hour"


class NoteViewSet(viewsets.ModelViewSet):
    """Notes of the current user."""

    queryset = Note.objects.all()
    serializer_class = NoteSerializer
    filterset_fields = ("is_archived",)
    search_fields = ("title", "body")
    ordering_fields = ("created_at", "updated_at", "title")

    def get_queryset(self) -> QuerySet[Note]:
        # Limiting the queryset makes the notes of others look nonexistent (404)
        # instead of confirming that they exist (403).
        queryset = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return queryset.none()
        return queryset.filter(owner=self.request.user)

    def perform_create(self, serializer: BaseSerializer) -> None:
        serializer.save(owner=self.request.user)

    @extend_schema(request=None, responses={202: None})
    @action(detail=False, methods=["post"], throttle_classes=[EmailThrottle])
    def email_summary(self, request: Request) -> Response:
        """Email the current user the number of their notes, in the background."""
        email_summary.delay(request.user.pk)
        return Response(status=status.HTTP_202_ACCEPTED)
