from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from infrastructure.db.repositories.content_meeting_repository import ContentMeetingRepository


class MeetingService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = ContentMeetingRepository(session)

    def summarize_meeting(
        self,
        *,
        transcript: str,
        title: str | None = None,
    ) -> dict:
        text = (transcript or "").strip()
        if not text:
            raise ValidationFailedError("transcript 必填")
        meeting_title = (title or "").strip() or "会议纪要"
        summary = self._build_summary(text)
        meeting_no = self._next_no("MT")
        model = self._repo.create_meeting(
            meeting_no=meeting_no,
            title=meeting_title,
            transcript=text,
            summary=summary,
            action_items=[],
            data={"source": "meeting-agent"},
        )
        self._session.commit()
        return self._meeting_payload(model)

    def extract_action_items(self, *, meeting_no: str | None = None, transcript: str | None = None) -> dict:
        repo = self._repo
        if meeting_no:
            model = repo.get_meeting_by_no(meeting_no.strip())
            if model is None:
                raise NotFoundError(f"会议不存在: {meeting_no}")
            text = model.transcript
            items = self._extract_actions(text)
            model = repo.update_meeting_actions(meeting_no.strip(), action_items=items)
            self._session.commit()
            return self._meeting_payload(model)

        text = (transcript or "").strip()
        if not text:
            raise ValidationFailedError("meeting_no 或 transcript 必填")
        items = self._extract_actions(text)
        meeting_no_new = self._next_no("MT")
        model = repo.create_meeting(
            meeting_no=meeting_no_new,
            title="会议行动项",
            transcript=text,
            summary=self._build_summary(text),
            action_items=items,
        )
        self._session.commit()
        return self._meeting_payload(model)

    def list_meetings(self, *, limit: int = 20) -> list[dict]:
        return [self._meeting_payload(item) for item in self._repo.list_meetings(limit=limit)]

    @staticmethod
    def _build_summary(transcript: str) -> str:
        lines = [line.strip() for line in transcript.splitlines() if line.strip()]
        head = "；".join(lines[:3]) if lines else transcript[:180]
        return f"会议要点：{head}"[:500]

    @staticmethod
    def _extract_actions(transcript: str) -> list[dict]:
        items: list[dict] = []
        in_action_section = False
        for raw in transcript.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line.lstrip("#").strip().startswith("行动项") or line.startswith("## 行动"):
                in_action_section = True
                continue
            if line.startswith("#") and in_action_section:
                in_action_section = False

            cleaned = line.lstrip("-•* ").strip()
            cleaned = cleaned.lstrip("[]【】xX✓✔ ").strip()
            if cleaned.startswith("]"):
                cleaned = cleaned[1:].strip()
            if not cleaned:
                continue
            lowered = cleaned.lower()
            looks_like_action = (
                in_action_section
                or any(token in cleaned for token in ("待办", "行动", "跟进", "负责", "DDL", "截止"))
                or "todo" in lowered
                or line.lstrip().startswith(("- [ ]", "* [ ]", "- [x]", "* [x]"))
            )
            if not looks_like_action:
                continue
            owner = "未指定"
            if "：" in cleaned[:20] or ":" in cleaned[:20]:
                sep = "：" if "：" in cleaned[:20] else ":"
                head, rest = cleaned.split(sep, 1)
                if 1 <= len(head) <= 12 and rest.strip():
                    owner = head.strip()[:40]
                    cleaned = rest.strip()
            elif "负责" in cleaned:
                parts = cleaned.split("负责", 1)
                if len(parts) > 1 and parts[1].strip():
                    owner = parts[1].strip().split()[0][:40]
            items.append({"text": cleaned[:200], "owner": owner, "status": "open"})
        if not items:
            items.append(
                {
                    "text": "整理会议纪要并同步相关干系人",
                    "owner": "会议发起人",
                    "status": "open",
                }
            )
        return items[:10]

    @staticmethod
    def _next_no(prefix: str) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        return f"{prefix}{stamp}{str(uuid4().int)[-4:]}"

    @staticmethod
    def _meeting_payload(model) -> dict:
        return {
            "meeting_no": model.meeting_no,
            "title": model.title,
            "transcript": model.transcript,
            "summary": model.summary,
            "action_items": model.action_items or [],
            "status": model.status,
            "data": model.data or {},
            "created_at": model.created_at.isoformat() if model.created_at else None,
        }
