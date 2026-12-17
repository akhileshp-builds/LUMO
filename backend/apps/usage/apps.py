"""Usage tracking domain app configuration (implemented in Phase 3+)."""

from django.apps import AppConfig


class UsageConfig(AppConfig):
    """AppConfig for token and cost usage tracking."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.usage"
