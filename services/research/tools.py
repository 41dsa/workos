"""WorkOS Tools for research — Adapter HTTP search, no hardcoded result JSON."""

from __future__ import annotations

from typing import Any

from apps.api.app.common.exceptions import ValidationFailedError, WorkOSError
from services.research.service import ResearchService

TOOL_CODES = {
    "web_search",
}


def execute_research_tool(
    tool_code: str,
    input_data: dict[str, Any] | None,
) -> dict[str, Any]:
    if tool_code not in TOOL_CODES:
        raise ValidationFailedError(f"未知研究 Tool: {tool_code}")

    payload = dict(input_data or {})
    if isinstance(payload.get("input"), dict):
        nested = payload.pop("input")
        payload = {**nested, **payload}

    query = str(
        payload.get("query")
        or payload.get("q")
        or payload.get("question")
        or payload.get("text")
        or ""
    ).strip()
    if not query:
        raise ValidationFailedError("query 必填")

    limit = int(payload.get("limit") or 8)
    service = ResearchService()
    try:
        if tool_code == "web_search":
            data = service.search(query, limit=max(1, min(limit, 10)))
            return {"ok": True, "tool": tool_code, **data}
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailedError(f"web_search 失败: {exc}") from exc

    raise ValidationFailedError(f"未实现 Tool: {tool_code}")
