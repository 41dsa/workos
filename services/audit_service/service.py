from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import ValidationFailedError
from domain.observability.entities import AuditLog
from infrastructure.db.models.observability import AuditLogModel


class AuditService:
    """Append-only audit log. Deletion is intentionally unsupported."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def write(
        self,
        *,
        actor_type: str,
        action: str,
        actor_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: UUID | None = None,
        before_data: dict[str, Any] | None = None,
        after_data: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        commit: bool = False,
    ) -> AuditLog:
        model = AuditLogModel(
            id=uuid4(),
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            before_data=before_data,
            after_data=after_data,
            metadata_=metadata or {},
        )
        self._session.add(model)
        self._session.flush()
        if commit:
            self._session.commit()
            self._session.refresh(model)
        return self._to_entity(model)

    def list_logs(
        self,
        *,
        action: str | None = None,
        resource_type: str | None = None,
        limit: int = 100,
    ) -> list[AuditLog]:
        statement = select(AuditLogModel).order_by(AuditLogModel.created_at.desc())
        if action:
            statement = statement.where(AuditLogModel.action == action)
        if resource_type:
            statement = statement.where(AuditLogModel.resource_type == resource_type)
        statement = statement.limit(max(1, min(limit, 500)))
        return [self._to_entity(row) for row in self._session.scalars(statement).all()]

    def delete_forbidden(self) -> None:
        raise ValidationFailedError("Audit Log 不可删除")

    def _to_entity(self, model: AuditLogModel) -> AuditLog:
        return AuditLog(
            id=model.id,
            actor_type=model.actor_type,
            actor_id=model.actor_id,
            action=model.action,
            resource_type=model.resource_type,
            resource_id=model.resource_id,
            before_data=model.before_data,
            after_data=model.after_data,
            metadata=model.metadata_ or {},
            created_at=model.created_at,
        )
