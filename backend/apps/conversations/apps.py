"""Conversations domain app configuration (implemented in Phase 3+)."""

from django.apps import AppConfig


class ConversationsConfig(AppConfig):
    """AppConfig for conversation lifecycle domain."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.conversations"
