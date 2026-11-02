"""Strip characters that PostgreSQL JSONB / text cannot store (e.g. NUL)."""

from __future__ import annotations

from typing import Any


def sanitize_for_postgres_json(value: Any) -> Any:
    """Remove NUL (\\u0000) and other C0 controls except tab/newline/cr from strings."""
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return "".join(ch for ch in value if ch in {"\t", "\n", "\r"} or ord(ch) >= 32)
    if isinstance(value, list):
        return [sanitize_for_postgres_json(item) for item in value]
    if isinstance(value, tuple):
        return [sanitize_for_postgres_json(item) for item in value]
    if isinstance(value, dict):
        return {
            str(sanitize_for_postgres_json(key)): sanitize_for_postgres_json(item)
            for key, item in value.items()
        }
    return value
