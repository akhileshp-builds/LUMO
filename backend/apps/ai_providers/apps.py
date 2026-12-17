"""AI provider abstraction app configuration (implemented in Phase 3+)."""

from django.apps import AppConfig


class AIProvidersConfig(AppConfig):
    """AppConfig for vendor-neutral AI provider integrations."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ai_providers"
