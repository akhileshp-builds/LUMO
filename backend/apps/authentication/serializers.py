"""Serializers for authentication endpoints."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers


class RegisterSerializer(serializers.Serializer):
    """Validate user registration input."""

    full_name = serializers.CharField(max_length=150, allow_blank=False, trim_whitespace=True)
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value: str) -> str:
        """Normalize email to trimmed lowercase."""
        return value.strip().lower()

    def validate_full_name(self, value: str) -> str:
        """Ensure full name is non-empty after stripping whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Full name cannot be blank.")
        return cleaned

    def validate(self, attrs):
        """Verify password confirmation and Django password strength rules."""
        password = attrs.get("password", "")
        confirm_password = attrs.get("confirm_password", "")

        if password != confirm_password:
            raise serializers.ValidationError({"confirm_password": ["Passwords do not match."]})

        try:
            validate_password(password)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc

        return attrs


class LoginSerializer(serializers.Serializer):
    """Validate email/password login input."""

    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value: str) -> str:
        """Normalize email to trimmed lowercase."""
        return value.strip().lower()


class PasswordResetRequestSerializer(serializers.Serializer):
    """Validate password reset email request."""

    email = serializers.EmailField(max_length=255)

    def validate_email(self, value: str) -> str:
        """Normalize email to trimmed lowercase."""
        return value.strip().lower()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Validate password reset confirmation payload."""

    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        """Verify password confirmation and Django password strength rules."""
        new_password = attrs.get("new_password", "")
        confirm_password = attrs.get("confirm_password", "")

        if new_password != confirm_password:
            raise serializers.ValidationError({"confirm_password": ["Passwords do not match."]})

        try:
            validate_password(new_password)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)}) from exc

        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    """Validate authenticated user password change input."""

    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        """Verify password confirmation and Django password strength rules."""
        new_password = attrs.get("new_password", "")
        confirm_password = attrs.get("confirm_password", "")
        current_password = attrs.get("current_password", "")

        if new_password != confirm_password:
            raise serializers.ValidationError({"confirm_password": ["Passwords do not match."]})

        if current_password and current_password == new_password:
            raise serializers.ValidationError(
                {"new_password": ["New password must differ from current password."]}
            )

        user = self.context.get("user")
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)}) from exc

        return attrs
