"""Token pricing lookup for point-in-time estimated_cost_usd snapshots."""

from decimal import Decimal

# USD per 1M tokens (input, output)
MODEL_PRICING_PER_MILLION: dict[tuple[str, str], tuple[Decimal, Decimal]] = {
    ("anthropic", "claude-sonnet-4-20250514"): (Decimal("3.00"), Decimal("15.00")),
    ("anthropic", "claude-3-7-sonnet-20250219"): (Decimal("3.00"), Decimal("15.00")),
    ("anthropic", "claude-3-5-haiku-20241022"): (Decimal("0.80"), Decimal("4.00")),
    ("anthropic", "claude-opus-4-20250514"): (Decimal("15.00"), Decimal("75.00")),
    ("gemini", "gemini-3.5-flash-lite"): (Decimal("0.10"), Decimal("0.40")),
    ("gemini", "gemini-3.5-flash"): (Decimal("0.30"), Decimal("2.50")),
    ("gemini", "gemini-flash-latest"): (Decimal("0.15"), Decimal("0.60")),
    ("gemini", "gemini-2.5-pro"): (Decimal("1.25"), Decimal("10.00")),
}

DEFAULT_PRICING = (Decimal("3.00"), Decimal("15.00"))
ONE_MILLION = Decimal("1000000")


def estimate_cost_usd(
    *,
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> Decimal:
    """Calculate estimated USD cost rounded to 6 decimal places."""
    input_rate, output_rate = MODEL_PRICING_PER_MILLION.get(
        (provider, model),
        DEFAULT_PRICING,
    )
    input_cost = (Decimal(max(0, input_tokens)) / ONE_MILLION) * input_rate
    output_cost = (Decimal(max(0, output_tokens)) / ONE_MILLION) * output_rate
    return (input_cost + output_cost).quantize(Decimal("0.000001"))
