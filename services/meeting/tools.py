from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import ValidationFailedError, WorkOSError
from services.meeting.service import MeetingService

TOOL_CODES = {"summarize_meeting", "extract_action_items"}


def execute_meeting_tool(
    tool_code: str,
    input_data: dict[str, Any] | None,
    *,
    session: Session,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if tool_code not in TOOL_CODES:
        raise ValidationFailedError(f"未知会议 Tool: {tool_code}")

    payload = dict(input_data or {})
    if isinstance(payload.get("input"), dict):
        nested = payload.pop("input")
        payload = {**nested, **payload}

    service = MeetingService(session)
    try:
        if tool_code == "summarize_meeting":
            transcript = str(
                payload.get("transcript")
                or payload.get("notes")
                or payload.get("text")
                or payload.get("query")
                or ""
            ).strip()
            data = service.summarize_meeting(
                transcript=transcript,
                title=payload.get("title") or payload.get("meeting_title"),
            )
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "extract_action_items":
            meeting_no = str(payload.get("meeting_no") or "").strip()
            if not meeting_no and context:
                for value in context.values():
                    if isinstance(value, dict) and value.get("meeting_no"):
                        meeting_no = str(value["meeting_no"])
                        break
            data = service.extract_action_items(
                meeting_no=meeting_no or None,
                transcript=payload.get("transcript") or payload.get("notes"),
            )
            return {"ok": True, "tool": tool_code, **data}
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailedError(str(exc)) from exc

    raise ValidationFailedError(f"未实现 Tool: {tool_code}")
