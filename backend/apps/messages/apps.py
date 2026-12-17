"""Chat messages domain app configuration (implemented in Phase 3+)."""

from django.apps import AppConfig


class ChatMessagesConfig(AppConfig):
    """AppConfig for chat messages using a unique label to avoid django.contrib.messages clash."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.messages"
    label = "chat_messages"
