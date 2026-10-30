from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError
from domain.event.entities import EnterpriseEvent, EventSubscription
from infrastructure.db.models.workflow import (
    EnterpriseEventModel,
    EventSubscriptionModel,
)
from services.workflow_engine.service import WorkflowEngine


class EventEngine:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._workflows = WorkflowEngine(session)

    def list_events(self, *, event_type: str | None = None) -> list[EnterpriseEvent]:
        statement = select(EnterpriseEventModel).order_by(EnterpriseEventModel.created_at.desc())
        if event_type:
            statement = statement.where(EnterpriseEventModel.type == event_type)
        return [self._to_event(row) for row in self._session.scalars(statement).all()]

    def get_event(self, event_id: UUID) -> EnterpriseEvent:
        model = self._session.get(EnterpriseEventModel, event_id)
        if model is None:
            raise NotFoundError("Event 不存在")
        return self._to_event(model)

    def publish(
        self,
        *,
        type: str,
        source: str,
        payload: dict[str, Any] | None = None,
        subject_type: str | None = None,
        subject_id: str | None = None,
        user_id: UUID | None = None,
        dispatch: bool = True,
    ) -> dict[str, Any]:
        model = EnterpriseEventModel(
            id=uuid4(),
            type=type,
            source=source,
            subject_type=subject_type,
            subject_id=subject_id,
            payload=payload or {},
            status="received",
        )
        self._session.add(model)
        self._session.flush()

        dispatches: list[dict[str, Any]] = []
        if dispatch:
            model.status = "processing"
            self._session.flush()
            for subscription in self.match_subscriptions(type=type, source=source):
                result = self._dispatch_subscription(
                    subscription=subscription,
                    event=model,
                    user_id=user_id,
                )
                dispatches.append(result)
            model.status = "processed"
        self._session.commit()
        self._session.refresh(model)
        event = self._to_event(model)
        return {
            "event": {
                "id": str(event.id),
                "type": event.type,
                "source": event.source,
                "subject_type": event.subject_type,
                "subject_id": event.subject_id,
                "payload": event.payload,
                "status": event.status,
                "created_at": event.created_at.isoformat() if event.created_at else None,
            },
            "dispatches": dispatches,
        }

    def match_subscriptions(self, *, type: str, source: str) -> list[EventSubscriptionModel]:
        rows = list(
            self._session.scalars(
                select(EventSubscriptionModel).where(
                    EventSubscriptionModel.enabled.is_(True),
                    EventSubscriptionModel.event_type == type,
                )
            ).all()
        )
        matched: list[EventSubscriptionModel] = []
        for row in rows:
            if row.source_filter and row.source_filter != source and row.source_filter != "*":
                continue
            matched.append(row)
        return matched

    def list_subscriptions(self) -> list[EventSubscription]:
        rows = list(
            self._session.scalars(
                select(EventSubscriptionModel).order_by(EventSubscriptionModel.name.asc())
            ).all()
        )
        return [self._to_subscription(row) for row in rows]

    def create_subscription(
        self,
        *,
        name: str,
        event_type: str,
        source_filter: str | None = None,
        workflow_id: UUID | None = None,
        agent_id: UUID | None = None,
        enabled: bool = True,
        config: dict | None = None,
    ) -> EventSubscription:
        model = EventSubscriptionModel(
            id=uuid4(),
            name=name,
            event_type=event_type,
            source_filter=source_filter,
            workflow_id=workflow_id,
            agent_id=agent_id,
            enabled=enabled,
            config=config or {},
        )
        self._session.add(model)
        self._session.commit()
        self._session.refresh(model)
        return self._to_subscription(model)

    def update_subscription(
        self,
        subscription_id: UUID,
        *,
        name: str | None = None,
        source_filter: str | None = None,
        workflow_id: UUID | None = None,
        agent_id: UUID | None = None,
        enabled: bool | None = None,
        config: dict | None = None,
    ) -> EventSubscription:
        model = self._session.get(EventSubscriptionModel, subscription_id)
        if model is None:
            raise NotFoundError("Event subscription 不存在")
        if name is not None:
            model.name = name
        if source_filter is not None:
            model.source_filter = source_filter
        if workflow_id is not None:
            model.workflow_id = workflow_id
        if agent_id is not None:
            model.agent_id = agent_id
        if enabled is not None:
            model.enabled = enabled
        if config is not None:
            model.config = config
        self._session.commit()
        self._session.refresh(model)
        return self._to_subscription(model)

    def _dispatch_subscription(
        self,
        *,
        subscription: EventSubscriptionModel,
        event: EnterpriseEventModel,
        user_id: UUID | None,
    ) -> dict[str, Any]:
        if subscription.workflow_id is not None:
            run = self._workflows.start_run(
                subscription.workflow_id,
                context={
                    "event_id": str(event.id),
                    "event_type": event.type,
                    "event_source": event.source,
                    "event_payload": event.payload or {},
                    "subscription_id": str(subscription.id),
                },
                trigger_event_id=event.id,
                user_id=user_id,
            )
            return {
                "subscription_id": str(subscription.id),
                "action": "workflow_run",
                "workflow_run_id": str(run.id),
                "status": run.status,
            }

        if subscription.agent_id is not None and user_id is not None:
            from services.task_engine.engine import TaskEngine

            task = TaskEngine(self._session).create_task(
                title=f"事件触发：{event.type}",
                user_id=user_id,
                agent_id=subscription.agent_id,
                description=f"来源 {event.source}",
                input_data={
                    "event_id": str(event.id),
                    "event_type": event.type,
                    **(event.payload or {}),
                },
                auto_start=True,
            )
            return {
                "subscription_id": str(subscription.id),
                "action": "agent_task",
                "task_id": str(task.id),
                "status": task.status,
            }

        return {
            "subscription_id": str(subscription.id),
            "action": "noop",
            "reason": "subscription 未绑定 workflow/agent",
        }

    def _to_event(self, model: EnterpriseEventModel) -> EnterpriseEvent:
        return EnterpriseEvent(
            id=model.id,
            type=model.type,
            source=model.source,
            subject_type=model.subject_type,
            subject_id=model.subject_id,
            payload=model.payload or {},
            status=model.status,
            created_at=model.created_at,
        )

    def _to_subscription(self, model: EventSubscriptionModel) -> EventSubscription:
        return EventSubscription(
            id=model.id,
            name=model.name,
            event_type=model.event_type,
            source_filter=model.source_filter,
            workflow_id=model.workflow_id,
            agent_id=model.agent_id,
            enabled=model.enabled,
            config=model.config or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
