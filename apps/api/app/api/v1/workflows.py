from uuid import UUID

from fastapi import APIRouter, Query, Request

from apps.api.app.api.v1.schemas.workflow_event import (
    WorkflowCreateRequest,
    WorkflowOut,
    WorkflowRunOut,
    WorkflowRunRequest,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.workflow_engine.service import WorkflowEngine

router = APIRouter(tags=["workflows"])


@router.get("/workflows")
def list_workflows(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "workflow", "read")
    service = WorkflowEngine(session)
    items = [
        WorkflowOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in service.list_workflows()
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.post("/workflows")
def create_workflow(
    payload: WorkflowCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "workflow", "write")
    service = WorkflowEngine(session)
    item = service.create_workflow(
        name=payload.name,
        code=payload.code,
        description=payload.description,
        trigger_type=payload.trigger_type,
        trigger_config=payload.trigger_config,
        definition=payload.definition,
        created_by=current_user.id,
        status=payload.status,
    )
    data = WorkflowOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/workflows/{workflow_id}")
def get_workflow(
    workflow_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "workflow", "read")
    service = WorkflowEngine(session)
    item = service.get_workflow(workflow_id)
    data = WorkflowOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/workflows/{workflow_id}/run")
def run_workflow(
    workflow_id: UUID,
    payload: WorkflowRunRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "workflow", "write")
    service = WorkflowEngine(session)
    run = service.start_run(
        workflow_id,
        context=payload.context,
        user_id=current_user.id,
    )
    data = WorkflowRunOut.model_validate(run, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/workflow-runs")
def list_workflow_runs(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    workflow_id: UUID | None = Query(default=None),
) -> dict:
    identity_service.require_permission(current_user, "workflow", "read")
    service = WorkflowEngine(session)
    items = [
        WorkflowRunOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in service.list_runs(workflow_id=workflow_id)
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.get("/workflow-runs/{run_id}")
def get_workflow_run(
    run_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "workflow", "read")
    service = WorkflowEngine(session)
    run = service.get_run(run_id)
    data = WorkflowRunOut.model_validate(run, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
