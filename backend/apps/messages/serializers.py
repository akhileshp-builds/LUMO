"""Serializers for Message endpoints."""

from rest_framework import serializers

from apps.common.validators import strip_nul_bytes
from apps.messages.models import Message


class MessageSerializer(serializers.ModelSerializer):
    """Public representation of a conversation Message."""

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation_id",
            "sequence_number",
            "role",
            "content",
            "model",
            "status",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class SendMessageSerializer(serializers.Serializer):
    """Validate user prompt submission."""

    content = serializers.CharField(allow_blank=False, trim_whitespace=True, max_length=32000)

    def validate_content(self, value: str) -> str:
        cleaned = strip_nul_bytes(value).strip()
        if not cleaned:
            raise serializers.ValidationError("Message content cannot be empty.")
        return cleaned


class EditMessageSerializer(serializers.Serializer):
    """Validate user message edit & resend payload."""

    content = serializers.CharField(allow_blank=False, trim_whitespace=True, max_length=32000)

    def validate_content(self, value: str) -> str:
        cleaned = strip_nul_bytes(value).strip()
        if not cleaned:
            raise serializers.ValidationError("Message content cannot be empty.")
        return cleaned


class RegenerateMessageSerializer(serializers.Serializer):
    """Validate optional assistant_message_id for regeneration."""

    assistant_message_id = serializers.UUIDField(required=False, allow_null=True)
