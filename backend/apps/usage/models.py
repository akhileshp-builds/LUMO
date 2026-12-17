"""UsageRecord model for append-only AI token and cost tracking."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.common.mixins import UUIDPrimaryKeyMixin


class UsageRecord(UUIDPrimaryKeyMixin):
    """Immutable AI invocation telemetry record for user summaries and Admin analytics."""

    class Provider(models.TextChoices):
        ANTHROPIC = "anthropic", "Anthropic"
        OPENAI = "openai", "OpenAI"
        GEMINI = "gemini", "Gemini"

    class Status(models.TextChoices):
        SUCCESS = "success", "Success"
        ERROR = "error", "Error"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="usage_records",
    )
    conversation = models.ForeignKey(
        "conversations.Conversation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_records",
    )
    message = models.ForeignKey(
        "chat_messages.Message",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_records",
    )
    provider = models.CharField(max_length=30, choices=Provider.choices)
    model = models.CharField(max_length=100)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    total_tokens = models.PositiveIntegerField(default=0)
    estimated_cost_usd = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=Decimal("0.000000"),
    )
    latency_ms = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUCCESS)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "usage_records"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"], name="usage_user_created_idx"),
            models.Index(
                fields=["provider", "model", "-created_at"],
                name="usage_provider_model_idx",
            ),
            models.Index(fields=["-created_at"], name="usage_created_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(provider__in=["anthropic", "openai", "gemini"]),
                name="usage_valid_provider_check",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["success", "error", "cancelled"]),
                name="usage_valid_status_check",
            ),
            models.CheckConstraint(
                condition=Q(total_tokens=F("input_tokens") + F("output_tokens")),
                name="usage_total_tokens_sum_check",
            ),
            models.CheckConstraint(
                condition=Q(estimated_cost_usd__gte=Decimal("0.000000")),
                name="usage_non_negative_cost_check",
            ),
        ]

    def __str__(self) -> str:
        return f"UsageRecord({self.provider}:{self.model}, tokens={self.total_tokens})"
