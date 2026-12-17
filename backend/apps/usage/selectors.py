"""Read-only selectors for user usage summaries."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from apps.usage.models import UsageRecord


def get_user_usage_summary(*, user, period: str = "30d") -> dict:
    """Aggregate token and cost usage for a single user over the requested period."""
    queryset = UsageRecord.objects.filter(user=user)

    if period == "7d":
        queryset = queryset.filter(created_at__gte=timezone.now() - timedelta(days=7))
    elif period == "30d":
        queryset = queryset.filter(created_at__gte=timezone.now() - timedelta(days=30))
    else:
        period = "all"

    totals = queryset.aggregate(
        total_requests=Count("id"),
        total_input_tokens=Sum("input_tokens"),
        total_output_tokens=Sum("output_tokens"),
        total_tokens=Sum("total_tokens"),
        estimated_cost_usd=Sum("estimated_cost_usd"),
    )

    by_model_rows = (
        queryset.values("provider", "model")
        .annotate(requests=Count("id"), total_tokens=Sum("total_tokens"))
        .order_by("-total_tokens")
    )

    return {
        "period": period,
        "total_requests": totals["total_requests"] or 0,
        "total_input_tokens": totals["total_input_tokens"] or 0,
        "total_output_tokens": totals["total_output_tokens"] or 0,
        "total_tokens": totals["total_tokens"] or 0,
        "estimated_cost_usd": str(totals["estimated_cost_usd"] or Decimal("0.000000")),
        "by_model": [
            {
                "provider": row["provider"],
                "model": row["model"],
                "requests": row["requests"],
                "total_tokens": row["total_tokens"] or 0,
            }
            for row in by_model_rows
        ],
    }
