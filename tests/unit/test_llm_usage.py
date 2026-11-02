from datetime import UTC, datetime

from services.observability_service.llm_usage import (
    attach_billing,
    estimate_deepseek_cost_usd,
    extract_billing_from_payload,
    normalize_usage,
)


def test_normalize_usage_responses_shape() -> None:
    usage = normalize_usage(
        {
            "input_tokens": 100,
            "output_tokens": 40,
            "total_tokens": 140,
            "input_tokens_details": {"cached_tokens": 20},
        }
    )
    assert usage["input_tokens"] == 100
    assert usage["output_tokens"] == 40
    assert usage["cached_input_tokens"] == 20
    assert usage["uncached_input_tokens"] == 80
    assert usage["total_tokens"] == 140


def test_estimate_deepseek_flash_offpeak() -> None:
    # Off-peak Mon 12:00 UTC
    moment = datetime(2026, 11, 2, 12, 0, tzinfo=UTC)
    cost = estimate_deepseek_cost_usd(
        model="deepseek-flash",
        usage={
            "input_tokens": 1_000_000,
            "output_tokens": 1_000_000,
            "cached_input_tokens": 0,
            "uncached_input_tokens": 1_000_000,
        },
        moment=moment,
    )
    assert cost == 0.15 + 0.6


def test_attach_billing_and_extract() -> None:
    billing = attach_billing(
        provider="deepseek",
        model="deepseek-flash",
        usage_raw={"input_tokens": 200, "output_tokens": 50, "total_tokens": 250},
        moment=datetime(2026, 11, 2, 12, 0, tzinfo=UTC),
    )
    assert billing["tokens"] == 250
    assert billing["cost_usd"] > 0
    nested = {"runtime": billing}
    tokens, cost = extract_billing_from_payload(nested)
    assert tokens == 250
    assert cost == billing["cost_usd"]
