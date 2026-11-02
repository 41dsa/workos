"""Normalize LLM provider usage and estimate USD cost from published rates."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


# DeepSeek official list (USD / 1M tokens). Peak: 01:00–04:00 & 06:00–10:00 UTC, Mon–Fri.
# Source: https://api-docs.deepseek.com/quick_start/pricing
_DEEPSEEK_RATES: dict[str, dict[str, float]] = {
    "deepseek-flash": {
        "input_cache_hit_offpeak": 0.003,
        "input_cache_hit_peak": 0.006,
        "input_cache_miss_offpeak": 0.15,
        "input_cache_miss_peak": 0.3,
        "output_offpeak": 0.6,
        "output_peak": 1.2,
    },
    "deepseek-v4-pro": {
        "input_cache_hit_offpeak": 0.022,
        "input_cache_hit_peak": 0.044,
        "input_cache_miss_offpeak": 0.66,
        "input_cache_miss_peak": 1.32,
        "output_offpeak": 1.98,
        "output_peak": 3.96,
    },
}

_MODEL_ALIASES = {
    "deepseek-v4-flash": "deepseek-flash",
    "deepseek-v4-flash-vision-exp": "deepseek-flash",
    "deepseek-chat": "deepseek-flash",
    "deepseek-reasoner": "deepseek-v4-pro",
}


def resolve_deepseek_rate_key(model: str | None) -> str:
    name = (model or "deepseek-flash").strip().lower()
    return _MODEL_ALIASES.get(name, name if name in _DEEPSEEK_RATES else "deepseek-flash")


def is_deepseek_peak_hour(moment: datetime | None = None) -> bool:
    """Peak windows only (Chinese holidays not modeled → weekday peak windows apply)."""
    now = moment.astimezone(UTC) if moment else datetime.now(UTC)
    if now.weekday() >= 5:
        return False
    hour = now.hour
    return (1 <= hour < 4) or (6 <= hour < 10)


def normalize_usage(raw: dict[str, Any] | None) -> dict[str, int]:
    data = raw if isinstance(raw, dict) else {}
    input_tokens = int(
        data.get("input_tokens")
        or data.get("prompt_tokens")
        or 0
    )
    output_tokens = int(
        data.get("output_tokens")
        or data.get("completion_tokens")
        or 0
    )
    cached = int(data.get("prompt_cache_hit_tokens") or 0)
    details = data.get("input_tokens_details") or data.get("prompt_tokens_details") or {}
    if isinstance(details, dict) and not cached:
        cached = int(
            details.get("cached_tokens")
            or details.get("cache_read_tokens")
            or details.get("cached_tokens_details")
            or 0
        )
        if isinstance(details.get("cached_tokens"), dict):
            nested = details["cached_tokens"]
            cached = int(nested.get("count") or nested.get("tokens") or 0)
    cached = max(0, min(cached, input_tokens)) if input_tokens else max(0, cached)
    total = int(data.get("total_tokens") or (input_tokens + output_tokens))
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached,
        "uncached_input_tokens": max(0, input_tokens - cached),
        "total_tokens": total,
    }


def estimate_deepseek_cost_usd(
    *,
    model: str | None,
    usage: dict[str, int],
    moment: datetime | None = None,
    flat_input_per_1m: float | None = None,
    flat_output_per_1m: float | None = None,
) -> float:
    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    cached = int(usage.get("cached_input_tokens") or 0)
    uncached = int(usage.get("uncached_input_tokens") or max(0, input_tokens - cached))

    if flat_input_per_1m is not None and flat_output_per_1m is not None:
        cost = (input_tokens / 1_000_000) * flat_input_per_1m + (
            output_tokens / 1_000_000
        ) * flat_output_per_1m
        return round(cost, 8)

    rates = _DEEPSEEK_RATES[resolve_deepseek_rate_key(model)]
    peak = is_deepseek_peak_hour(moment)
    hit = rates["input_cache_hit_peak" if peak else "input_cache_hit_offpeak"]
    miss = rates["input_cache_miss_peak" if peak else "input_cache_miss_offpeak"]
    out = rates["output_peak" if peak else "output_offpeak"]
    cost = (
        (cached / 1_000_000) * hit
        + (uncached / 1_000_000) * miss
        + (output_tokens / 1_000_000) * out
    )
    return round(cost, 8)


def attach_billing(
    *,
    provider: str | None,
    model: str | None,
    usage_raw: dict[str, Any] | None,
    moment: datetime | None = None,
    flat_input_per_1m: float | None = None,
    flat_output_per_1m: float | None = None,
) -> dict[str, Any]:
    """Return normalized usage + cost fields to merge into runtime output."""
    usage = normalize_usage(usage_raw)
    provider_key = (provider or "").strip().lower()
    if provider_key == "deepseek" or (model or "").lower().startswith("deepseek"):
        cost = estimate_deepseek_cost_usd(
            model=model,
            usage=usage,
            moment=moment,
            flat_input_per_1m=flat_input_per_1m,
            flat_output_per_1m=flat_output_per_1m,
        )
        pricing = {
            "provider": "deepseek",
            "model": model or resolve_deepseek_rate_key(model),
            "rate_key": resolve_deepseek_rate_key(model),
            "peak": is_deepseek_peak_hour(moment),
            "source": "usage+official_rate",
        }
    else:
        cost = 0.0
        pricing = {
            "provider": provider_key or "unknown",
            "model": model,
            "source": "usage_only_no_rate",
        }
    return {
        "usage": {**(usage_raw if isinstance(usage_raw, dict) else {}), **usage},
        "tokens": usage["total_tokens"],
        "cost_usd": cost,
        "pricing": pricing,
    }


def extract_billing_from_payload(payload: Any) -> tuple[int | None, float | None]:
    """Pull tokens/cost from step output (top-level or nested runtime/llm)."""
    if not isinstance(payload, dict):
        return None, None

    def _read(node: dict) -> tuple[int | None, float | None]:
        tokens = node.get("tokens")
        cost = node.get("cost_usd")
        if cost is None:
            cost = node.get("cost")
        usage = node.get("usage") if isinstance(node.get("usage"), dict) else None
        if tokens is None and usage is not None:
            tokens = usage.get("total_tokens") or (
                int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
            )
        if tokens is None and cost is None:
            return None, None
        return (
            int(tokens) if tokens is not None else None,
            float(cost) if cost is not None else None,
        )

    for candidate in (
        payload,
        payload.get("runtime") if isinstance(payload.get("runtime"), dict) else None,
        payload.get("llm") if isinstance(payload.get("llm"), dict) else None,
        payload.get("output") if isinstance(payload.get("output"), dict) else None,
    ):
        if not isinstance(candidate, dict):
            continue
        tokens, cost = _read(candidate)
        if tokens is not None or cost is not None:
            return tokens, cost
    return None, None
