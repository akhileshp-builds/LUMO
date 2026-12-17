"""Serializers for user profile and settings representation."""

from decimal import Decimal

from rest_framework import serializers

from apps.ai_providers.registry import get_provider_registry
from apps.common.validators import strip_nul_bytes
from apps.users.models import CustomUser, UserSettings


class UserSerializer(serializers.ModelSerializer):
    """Public-safe representation of an authenticated CustomUser."""

    class Meta:
        model = CustomUser
        fields = [
            "id",
            "email",
            "full_name",
            "role",
            "account_status",
            "email_verified_at",
            "created_at",
        ]
        read_only_fields = fields


class UpdateUserProfileSerializer(serializers.Serializer):
    """Validate permitted self-service profile updates (full_name only)."""

    full_name = serializers.CharField(max_length=150, allow_blank=False, trim_whitespace=True)

    def validate_full_name(self, value: str) -> str:
        """Ensure full name is non-empty after stripping whitespace and NUL bytes."""
        cleaned = strip_nul_bytes(value).strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Full name must be at least 2 characters.")
        return cleaned


class UserSettingsSerializer(serializers.ModelSerializer):
    """Serializer for retrieving and updating personal AI and UI preferences."""

    temperature = serializers.DecimalField(
        max_digits=3,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("1.00"),
    )
    max_tokens = serializers.IntegerField(min_value=1, max_value=32768)

    class Meta:
        model = UserSettings
        fields = [
            "preferred_model",
            "temperature",
            "max_tokens",
            "system_prompt",
            "theme",
            "stream_responses",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def validate_preferred_model(self, value: str) -> str:
        """Verify selected model exists in the configured ProviderRegistry."""
        registry = get_provider_registry()
        if not registry.is_supported_model(value):
            raise serializers.ValidationError(f"Unsupported model '{value}'.")
        return value

    def validate_system_prompt(self, value: str) -> str:
        """Strip NUL bytes and bound system prompt size."""
        cleaned = strip_nul_bytes(value)
        if len(cleaned) > 8000:
            raise serializers.ValidationError("System prompt cannot exceed 8000 characters.")
        return cleaned
