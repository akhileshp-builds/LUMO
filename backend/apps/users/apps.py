"""Users domain app configuration."""

from django.apps import AppConfig


class UsersConfig(AppConfig):
    """AppConfig for custom user management."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.users"
