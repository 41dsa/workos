from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.task import TaskCreateRequest, TaskExecutionOut, TaskOut
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.task_engine.engine import TaskEngine

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("")
def list_tasks(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "read")
    engine = TaskEngine(session)
    tasks = [
        TaskOut.model_validate(task, from_attributes=True).model_dump(mode="json")
        for task in engine.list_tasks()
    ]
    return success_response(tasks, request_id=getattr(request.state, "request_id", ""))


@router.post("")
def create_task(
    payload: TaskCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "write")
    engine = TaskEngine(session)
    task = engine.create_task(
        title=payload.title,
        user_id=current_user.id,
        agent_id=payload.agent_id,
        description=payload.description,
        risk_level=payload.risk_level,
        input_data=payload.input,
        auto_start=payload.auto_start,
    )
    data = TaskOut.model_validate(task, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{task_id}")
def get_task(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "read")
    engine = TaskEngine(session)
    task = engine.get_task(task_id)
    data = TaskOut.model_validate(task, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{task_id}/pause")
def pause_task(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "write")
    engine = TaskEngine(session)
    task = engine.pause_task(task_id)
    data = TaskOut.model_validate(task, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{task_id}/resume")
def resume_task(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "write")
    engine = TaskEngine(session)
    task = engine.resume_task(task_id)
    data = TaskOut.model_validate(task, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{task_id}/cancel")
def cancel_task(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "write")
    engine = TaskEngine(session)
    task = engine.cancel_task(task_id)
    data = TaskOut.model_validate(task, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{task_id}/retry")
def retry_task(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "write")
    engine = TaskEngine(session)
    task = engine.retry_task(task_id)
    data = TaskOut.model_validate(task, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{task_id}/executions")
def list_executions(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "read")
    engine = TaskEngine(session)
    executions = [
        TaskExecutionOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in engine.list_executions(task_id)
    ]
    return success_response(executions, request_id=getattr(request.state, "request_id", ""))


@router.get("/{task_id}/timeline")
def get_timeline(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "read")
    engine = TaskEngine(session)
    return success_response(
        engine.timeline(task_id),
        request_id=getattr(request.state, "request_id", ""),
    )
