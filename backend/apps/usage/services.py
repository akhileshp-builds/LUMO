"""Usage tracking domain services and daily abuse guardrails."""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Count, Sum
from django.utils import timezone

from apps.ai_providers.pricing import estimate_cost_usd
from apps.common.exceptions import RateLimitExceededError
from apps.usage.models import UsageRecord


def enforce_daily_usage_quota(user) -> None:
    """Prevent runaway API abuse by enforcing 24-hour request and token caps."""
    max_requests = int(getattr(settings, "CHAT_DAILY_MAX_REQUESTS", 500))
    max_tokens = int(getattr(settings, "CHAT_DAILY_MAX_TOKENS", 1_000_000))
    since = timezone.now() - timedelta(hours=24)

    stats = UsageRecord.objects.filter(user=user, created_at__gte=since).aggregate(
        request_count=Count("id"),
        token_sum=Sum("total_tokens"),
    )

    if max_requests > 0 and (stats["request_count"] or 0) >= max_requests:
        raise RateLimitExceededError(
            message="Daily AI request limit reached. Please try again later."
        )
    if max_tokens > 0 and (stats["token_sum"] or 0) >= max_tokens:
        raise RateLimitExceededError(
            message="Daily AI token limit reached. Please try again later."
        )


def record_usage(
    *,
    user,
    conversation=None,
    message=None,
    provider: str,
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    latency_ms: int = 0,
    status: str = UsageRecord.Status.SUCCESS,
) -> UsageRecord:
    """Persist an immutable UsageRecord with point-in-time cost estimation."""
    safe_input = max(0, int(input_tokens or 0))
    safe_output = max(0, int(output_tokens or 0))
    total_tokens = safe_input + safe_output
    estimated_cost = estimate_cost_usd(
        provider=provider,
        model=model,
        input_tokens=safe_input,
        output_tokens=safe_output,
    )

    return UsageRecord.objects.create(
        user=user,
        conversation=conversation,
        message=message,
        provider=provider,
        model=model,
        input_tokens=safe_input,
        output_tokens=safe_output,
        total_tokens=total_tokens,
        estimated_cost_usd=estimated_cost if estimated_cost >= Decimal("0") else Decimal("0"),
        latency_ms=max(0, int(latency_ms or 0)),
        status=status,
    )
