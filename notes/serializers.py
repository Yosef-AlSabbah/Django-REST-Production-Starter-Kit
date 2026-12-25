from rest_framework import serializers

from .models import Note


class NoteSerializer(serializers.ModelSerializer):
    # The owner is not listed: it comes from the request, never from the body.
    class Meta:
        model = Note
        fields = ("id", "title", "body", "is_archived", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")
        extra_kwargs = {"body": {"max_length": 10_000}}
