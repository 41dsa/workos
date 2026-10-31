from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import ValidationFailedError, WorkOSError
from services.content.service import ContentService

TOOL_CODES = {"draft_content", "publish_content"}


def execute_content_tool(
    tool_code: str,
    input_data: dict[str, Any] | None,
    *,
    session: Session,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if tool_code not in TOOL_CODES:
        raise ValidationFailedError(f"未知内容 Tool: {tool_code}")

    payload = dict(input_data or {})
    if isinstance(payload.get("input"), dict):
        nested = payload.pop("input")
        payload = {**nested, **payload}

    service = ContentService(session)
    try:
        if tool_code == "draft_content":
            brief = str(
                payload.get("brief")
                or payload.get("query")
                or payload.get("text")
                or payload.get("topic")
                or ""
            ).strip()
            data = service.draft_content(
                brief=brief,
                title=payload.get("title"),
                channel=str(payload.get("channel") or "wechat"),
                product=payload.get("product"),
            )
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "publish_content":
            draft_no = str(payload.get("draft_no") or "").strip()
            if not draft_no and context:
                for value in context.values():
                    if isinstance(value, dict) and value.get("draft_no"):
                        draft_no = str(value["draft_no"])
                        break
            data = service.publish_content(draft_no)
            return {"ok": True, "tool": tool_code, **data}
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailedError(str(exc)) from exc

    raise ValidationFailedError(f"未实现 Tool: {tool_code}")
