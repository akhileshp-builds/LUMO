"""User profile and settings domain services."""

from django.db import transaction

from apps.ai_providers.registry import get_default_generation_settings
from apps.users.models import CustomUser, UserSettings


@transaction.atomic
def update_user_profile(*, user: CustomUser, full_name: str) -> CustomUser:
    """Update permitted profile attributes for an authenticated user."""
    user.full_name = full_name.strip()
    user.save(update_fields=["full_name", "updated_at"])
    return user


def get_or_create_user_settings(user) -> UserSettings:
    """Return existing UserSettings or initialize defaults from server configuration."""
    user_settings, _ = UserSettings.objects.get_or_create(
        user=user,
        defaults=get_default_generation_settings(),
    )
    return user_settings


def update_user_settings(user, **validated_data) -> UserSettings:
    """Apply validated partial updates to a user's UserSettings."""
    user_settings = get_or_create_user_settings(user)
    update_fields = []
    for field, value in validated_data.items():
        setattr(user_settings, field, value)
        update_fields.append(field)

    if update_fields:
        update_fields.append("updated_at")
        user_settings.save(update_fields=update_fields)

    return user_settings
