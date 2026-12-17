"""Conversation model for user-owned chat threads."""

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.common.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Conversation(UUIDPrimaryKeyMixin, TimestampMixin):
    """Represents a user-owned AI chat conversation thread."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    title = models.CharField(max_length=255, default="New Chat")
    model = models.CharField(max_length=100, default="claude-sonnet-4-20250514")
    system_prompt_override = models.TextField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)
    is_pinned = models.BooleanField(default=False)
    last_message_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "conversations"
        ordering = ["-is_pinned", "-last_message_at", "-created_at"]
        indexes = [
            models.Index(
                fields=["user", "is_archived", "-is_pinned", "-last_message_at"],
                name="conv_user_sidebar_idx",
            ),
            models.Index(
                fields=["user", "deleted_at"],
                name="conv_user_deleted_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(title=""),
                name="conv_non_empty_title_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.user_id})"
