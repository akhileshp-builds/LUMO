"""Authentication domain app configuration (implemented in Phase 3+)."""

from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    """AppConfig for JWT authentication workflows."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.authentication"
