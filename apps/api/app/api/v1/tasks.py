import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from apps.api.app.api.v1.schemas.task import TaskCreateRequest, TaskExecutionOut, TaskOut
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, CurrentUserSSE, DbSession, IdentitySvc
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


@router.get("/{task_id}/events")
async def stream_task_events(
    task_id: UUID,
    request: Request,
    current_user: CurrentUserSSE,
    identity_service: IdentitySvc,
    session: DbSession,
) -> StreamingResponse:
    """SSE stream for task timeline updates (poll-backed for modular monolith)."""
    identity_service.require_permission(current_user, "task", "read")
    engine = TaskEngine(session)
    engine.get_task(task_id)
    request_id = getattr(request.state, "request_id", "")

    async def event_generator():
        last_fingerprint = ""
        for _ in range(40):
            if await request.is_disconnected():
                break
            task = engine.get_task(task_id)
            timeline = engine.timeline(task_id)
            fingerprint = json.dumps(
                {"status": task.status, "step": task.current_step, "n": len(timeline)},
                ensure_ascii=False,
                sort_keys=True,
            )
            if fingerprint != last_fingerprint:
                last_fingerprint = fingerprint
                payload = {
                    "event": "task.updated",
                    "task_id": str(task_id),
                    "request_id": request_id,
                    "payload": {
                        "status": task.status,
                        "current_step": task.current_step,
                        "timeline": timeline,
                    },
                }
                yield f"event: task.updated\ndata: {json.dumps(payload, ensure_ascii=False, default=str)}\n\n"
                if task.status in {"COMPLETED", "FAILED", "CANCELLED"}:
                    done = {
                        "event": "task.completed" if task.status == "COMPLETED" else "task.failed",
                        "task_id": str(task_id),
                        "payload": {"status": task.status},
                    }
                    yield f"event: {done['event']}\ndata: {json.dumps(done, ensure_ascii=False)}\n\n"
                    break
            await asyncio.sleep(1.0)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
