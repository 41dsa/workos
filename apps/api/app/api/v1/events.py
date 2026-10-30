from uuid import UUID

from fastapi import APIRouter, Query, Request

from apps.api.app.api.v1.schemas.workflow_event import (
    EventCreateRequest,
    EventOut,
    EventSubscriptionCreateRequest,
    EventSubscriptionOut,
    EventSubscriptionUpdateRequest,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.event_engine.service import EventEngine

router = APIRouter(tags=["events"])


@router.get("/events")
def list_events(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    event_type: str | None = Query(default=None),
) -> dict:
    identity_service.require_permission(current_user, "event", "read")
    service = EventEngine(session)
    items = [
        EventOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in service.list_events(event_type=event_type)
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.post("/events")
def create_event(
    payload: EventCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "event", "write")
    service = EventEngine(session)
    result = service.publish(
        type=payload.type,
        source=payload.source,
        subject_type=payload.subject_type,
        subject_id=payload.subject_id,
        payload=payload.payload,
        user_id=current_user.id,
        dispatch=payload.dispatch,
    )
    return success_response(result, request_id=getattr(request.state, "request_id", ""))


@router.get("/events/{event_id}")
def get_event(
    event_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "event", "read")
    service = EventEngine(session)
    item = service.get_event(event_id)
    data = EventOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/event-subscriptions")
def list_event_subscriptions(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "event", "read")
    service = EventEngine(session)
    items = [
        EventSubscriptionOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in service.list_subscriptions()
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.post("/event-subscriptions")
def create_event_subscription(
    payload: EventSubscriptionCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "event", "write")
    service = EventEngine(session)
    item = service.create_subscription(
        name=payload.name,
        event_type=payload.event_type,
        source_filter=payload.source_filter,
        workflow_id=payload.workflow_id,
        agent_id=payload.agent_id,
        enabled=payload.enabled,
        config=payload.config,
    )
    data = EventSubscriptionOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.put("/event-subscriptions/{subscription_id}")
def update_event_subscription(
    subscription_id: UUID,
    payload: EventSubscriptionUpdateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "event", "write")
    service = EventEngine(session)
    item = service.update_subscription(
        subscription_id,
        name=payload.name,
        source_filter=payload.source_filter,
        workflow_id=payload.workflow_id,
        agent_id=payload.agent_id,
        enabled=payload.enabled,
        config=payload.config,
    )
    data = EventSubscriptionOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
