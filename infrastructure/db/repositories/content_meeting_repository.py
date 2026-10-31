from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.db.models.content_meeting import ContentDraftModel, MeetingRecordModel


class ContentMeetingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create_draft(
        self,
        *,
        draft_no: str,
        title: str,
        channel: str,
        brief: str,
        body: str,
        data: dict | None = None,
    ) -> ContentDraftModel:
        model = ContentDraftModel(
            id=uuid4(),
            draft_no=draft_no,
            title=title,
            channel=channel,
            brief=brief,
            body=body,
            status="draft",
            data=data or {},
        )
        self._session.add(model)
        self._session.flush()
        return model

    def get_draft_by_no(self, draft_no: str) -> ContentDraftModel | None:
        return self._session.scalar(
            select(ContentDraftModel).where(ContentDraftModel.draft_no == draft_no)
        )

    def publish_draft(self, draft_no: str) -> ContentDraftModel:
        model = self.get_draft_by_no(draft_no)
        if model is None:
            raise KeyError(draft_no)
        model.status = "published"
        self._session.flush()
        return model

    def list_drafts(self, *, limit: int = 20) -> list[ContentDraftModel]:
        return list(
            self._session.scalars(
                select(ContentDraftModel)
                .order_by(ContentDraftModel.created_at.desc())
                .limit(limit)
            ).all()
        )

    def create_meeting(
        self,
        *,
        meeting_no: str,
        title: str,
        transcript: str,
        summary: str,
        action_items: list | None = None,
        data: dict | None = None,
    ) -> MeetingRecordModel:
        model = MeetingRecordModel(
            id=uuid4(),
            meeting_no=meeting_no,
            title=title,
            transcript=transcript,
            summary=summary,
            action_items=action_items or [],
            status="processed",
            data=data or {},
        )
        self._session.add(model)
        self._session.flush()
        return model

    def get_meeting_by_no(self, meeting_no: str) -> MeetingRecordModel | None:
        return self._session.scalar(
            select(MeetingRecordModel).where(MeetingRecordModel.meeting_no == meeting_no)
        )

    def update_meeting_actions(
        self, meeting_no: str, *, action_items: list, summary: str | None = None
    ) -> MeetingRecordModel:
        model = self.get_meeting_by_no(meeting_no)
        if model is None:
            raise KeyError(meeting_no)
        model.action_items = action_items
        if summary is not None:
            model.summary = summary
        self._session.flush()
        return model

    def list_meetings(self, *, limit: int = 20) -> list[MeetingRecordModel]:
        return list(
            self._session.scalars(
                select(MeetingRecordModel)
                .order_by(MeetingRecordModel.created_at.desc())
                .limit(limit)
            ).all()
        )
