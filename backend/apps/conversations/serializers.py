"""Serializers for Conversation endpoints."""

from rest_framework import serializers

from apps.ai_providers.registry import get_provider_registry
from apps.common.validators import strip_nul_bytes
from apps.conversations.models import Conversation


class ConversationSerializer(serializers.ModelSerializer):
    """Representation of a Conversation resource."""

    class Meta:
        model = Conversation
        fields = [
            "id",
            "title",
            "model",
            "system_prompt_override",
            "is_archived",
            "is_pinned",
            "last_message_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class CreateConversationSerializer(serializers.Serializer):
    """Validate optional parameters when creating a Conversation."""

    title = serializers.CharField(max_length=255, required=False, default="New Chat")
    model = serializers.CharField(max_length=100, required=False, allow_blank=False)
    system_prompt_override = serializers.CharField(
        required=False, allow_null=True, allow_blank=True
    )

    def validate_title(self, value: str) -> str:
        cleaned = strip_nul_bytes(value).strip()
        return cleaned or "New Chat"

    def validate_system_prompt_override(self, value: str | None) -> str | None:
        if value is None:
            return None
        return strip_nul_bytes(value)

    def validate_model(self, value: str) -> str:
        registry = get_provider_registry()
        if not registry.is_supported_model(value):
            raise serializers.ValidationError(f"Unsupported model '{value}'.")
        return value


class UpdateConversationSerializer(serializers.Serializer):
    """Validate partial updates to a Conversation."""

    title = serializers.CharField(max_length=255, required=False)
    model = serializers.CharField(max_length=100, required=False)
    system_prompt_override = serializers.CharField(
        required=False, allow_null=True, allow_blank=True
    )
    is_archived = serializers.BooleanField(required=False)
    is_pinned = serializers.BooleanField(required=False)

    def validate_title(self, value: str) -> str:
        cleaned = strip_nul_bytes(value).strip()
        if not cleaned:
            raise serializers.ValidationError("Title cannot be blank.")
        return cleaned

    def validate_system_prompt_override(self, value: str | None) -> str | None:
        if value is None:
            return None
        return strip_nul_bytes(value)

    def validate_model(self, value: str) -> str:
        registry = get_provider_registry()
        if not registry.is_supported_model(value):
            raise serializers.ValidationError(f"Unsupported model '{value}'.")
        return value
