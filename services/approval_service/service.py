from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.approval.entities import Approval
from infrastructure.db.models.approval import ApprovalModel
from infrastructure.db.models.task import TaskModel


def _to_approval(model: ApprovalModel, *, task_title: str | None = None) -> Approval:
    return Approval(
        id=model.id,
        task_id=model.task_id,
        execution_id=model.execution_id,
        action_type=model.action_type,
        risk_level=model.risk_level,
        reason=model.reason,
        proposed_action=model.proposed_action or {},
        impact=model.impact,
        status=model.status,
        approver_id=model.approver_id,
        comment=model.comment,
        created_at=model.created_at,
        decided_at=model.decided_at,
        task_title=task_title,
    )


class ApprovalService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def _task_title_map(self, task_ids: list[UUID]) -> dict[UUID, str]:
        if not task_ids:
            return {}
        rows = self._session.execute(
            select(TaskModel.id, TaskModel.title).where(TaskModel.id.in_(task_ids))
        ).all()
        return {task_id: title for task_id, title in rows if title}

    def _hydrate(self, model: ApprovalModel, titles: dict[UUID, str] | None = None) -> Approval:
        title_map = titles if titles is not None else self._task_title_map([model.task_id])
        return _to_approval(model, task_title=title_map.get(model.task_id))

    def create_approval(
        self,
        *,
        task_id: UUID,
        execution_id: UUID | None,
        action_type: str,
        risk_level: str,
        reason: str,
        proposed_action: dict,
        impact: dict | None = None,
    ) -> Approval:
        pending = self._session.scalar(
            select(ApprovalModel).where(
                ApprovalModel.task_id == task_id,
                ApprovalModel.status == "pending",
                ApprovalModel.action_type == action_type,
            )
        )
        if pending is not None:
            return self._hydrate(pending)

        model = ApprovalModel(
            id=uuid4(),
            task_id=task_id,
            execution_id=execution_id,
            action_type=action_type,
            risk_level=risk_level,
            reason=reason,
            proposed_action=proposed_action,
            impact=impact,
            status="pending",
        )
        self._session.add(model)
        self._session.flush()
        from services.audit_service.service import AuditService

        AuditService(self._session).write(
            actor_type="system",
            action="approval.created",
            resource_type="approval",
            resource_id=model.id,
            after_data={
                "task_id": str(task_id),
                "action_type": action_type,
                "risk_level": risk_level,
            },
        )
        return self._hydrate(model)

    def list_approvals(self, *, status: str | None = None) -> list[Approval]:
        statement = select(ApprovalModel).order_by(ApprovalModel.created_at.desc())
        if status:
            statement = statement.where(ApprovalModel.status == status)
        models = list(self._session.scalars(statement).all())
        titles = self._task_title_map([model.task_id for model in models])
        return [self._hydrate(model, titles) for model in models]

    def get_approval(self, approval_id: UUID) -> Approval:
        model = self._session.get(ApprovalModel, approval_id)
        if model is None:
            raise NotFoundError("审批单不存在")
        return self._hydrate(model)

    def approve(
        self,
        approval_id: UUID,
        *,
        approver_id: UUID,
        comment: str | None = None,
        resume_task: bool = True,
    ) -> Approval:
        model = self._require_pending(approval_id)
        model.status = "approved"
        model.approver_id = approver_id
        model.comment = comment
        model.decided_at = datetime.now(UTC)
        self._session.flush()
        from services.audit_service.service import AuditService

        AuditService(self._session).write(
            actor_type="user",
            actor_id=approver_id,
            action="approval.approved",
            resource_type="approval",
            resource_id=model.id,
            after_data={"task_id": str(model.task_id), "comment": comment},
        )
        if resume_task:
            from services.task_engine.engine import TaskEngine

            TaskEngine(self._session).continue_after_approval(model.task_id)
        else:
            self._session.commit()
        return self.get_approval(approval_id)

    def reject(
        self,
        approval_id: UUID,
        *,
        approver_id: UUID,
        comment: str | None = None,
    ) -> Approval:
        model = self._require_pending(approval_id)
        model.status = "rejected"
        model.approver_id = approver_id
        model.comment = comment
        model.decided_at = datetime.now(UTC)
        self._session.flush()
        from services.audit_service.service import AuditService

        AuditService(self._session).write(
            actor_type="user",
            actor_id=approver_id,
            action="approval.rejected",
            resource_type="approval",
            resource_id=model.id,
            after_data={"task_id": str(model.task_id), "comment": comment},
        )
        from services.task_engine.engine import TaskEngine

        TaskEngine(self._session).mark_rejected(model.task_id, comment=comment)
        return self.get_approval(approval_id)

    def modify(
        self,
        approval_id: UUID,
        *,
        approver_id: UUID,
        proposed_action: dict,
        comment: str | None = None,
        resume_task: bool = True,
    ) -> Approval:
        model = self._require_pending(approval_id)
        model.status = "modified"
        model.approver_id = approver_id
        model.proposed_action = proposed_action
        model.comment = comment
        model.decided_at = datetime.now(UTC)
        self._session.flush()
        if resume_task:
            from services.task_engine.engine import TaskEngine

            TaskEngine(self._session).continue_after_approval(
                model.task_id,
                modified_action=proposed_action,
            )
        else:
            self._session.commit()
        return self.get_approval(approval_id)

    def delegate(
        self,
        approval_id: UUID,
        *,
        to_user_id: UUID,
        comment: str | None = None,
    ) -> Approval:
        model = self._require_pending(approval_id)
        model.approver_id = to_user_id
        model.comment = comment or model.comment
        model.status = "pending"
        self._session.commit()
        return self.get_approval(approval_id)

    def _require_pending(self, approval_id: UUID) -> ApprovalModel:
        model = self._session.get(ApprovalModel, approval_id)
        if model is None:
            raise NotFoundError("审批单不存在")
        if model.status != "pending":
            raise ValidationFailedError(f"审批单状态 {model.status} 不可决策")
        return model
