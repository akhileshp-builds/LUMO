"""Message model for ordered conversation turns."""

from django.db import models
from django.db.models import Q

from apps.common.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Message(UUIDPrimaryKeyMixin, TimestampMixin):
    """Ordered message turn within a Conversation."""

    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"
        SYSTEM = "system", "System"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        STREAMING = "streaming", "Streaming"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    conversation = models.ForeignKey(
        "conversations.Conversation",
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sequence_number = models.PositiveIntegerField()
    role = models.CharField(max_length=20, choices=Role.choices)
    content = models.TextField(blank=True, default="")
    model = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.COMPLETED,
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "messages"
        ordering = ["sequence_number"]
        indexes = [
            models.Index(fields=["conversation", "created_at"], name="msg_conv_created_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["conversation", "sequence_number"],
                name="msg_conv_sequence_unique",
            ),
            models.CheckConstraint(
                condition=Q(sequence_number__gte=1),
                name="msg_sequence_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(role__in=["user", "assistant", "system"]),
                name="msg_valid_role_check",
            ),
            models.CheckConstraint(
                condition=Q(
                    status__in=["pending", "streaming", "completed", "failed", "cancelled"]
                ),
                name="msg_valid_status_check",
            ),
        ]

    def __str__(self) -> str:
        return f"Message({self.conversation_id}, seq={self.sequence_number}, role={self.role})"
