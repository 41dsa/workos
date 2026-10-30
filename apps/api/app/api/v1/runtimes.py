from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.runtime import (
    RuntimeExecuteRequest,
    RuntimeExecuteResponse,
    RuntimeOut,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.runtime_gateway.gateway import RuntimeGateway

router = APIRouter(prefix="/runtimes", tags=["runtimes"])


@router.get("")
def list_runtimes(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    gateway = RuntimeGateway(session)
    items = [
        RuntimeOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in gateway.list_runtimes()
    ]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.get("/{runtime_id}")
def get_runtime(
    runtime_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    gateway = RuntimeGateway(session)
    item = gateway.get_runtime(runtime_id)
    data = RuntimeOut.model_validate(item, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{runtime_id}/health")
async def runtime_health(
    runtime_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    gateway = RuntimeGateway(session)
    result = await gateway.health_check(runtime_id)
    return success_response(result, request_id=getattr(request.state, "request_id", ""))


@router.post("/{runtime_id}/execute")
async def runtime_execute(
    runtime_id: UUID,
    payload: RuntimeExecuteRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    gateway = RuntimeGateway(session)
    result = await gateway.execute(
        runtime_id,
        input_data=payload.input,
        context=payload.context,
    )
    data = RuntimeExecuteResponse(
        status=result.status,
        provider=result.provider,
        output=result.output,
        error=result.error,
        duration_ms=result.duration_ms,
    )
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
