from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.runtime import (
    RuntimeExecuteRequest,
    RuntimeExecuteResponse,
    RuntimeExecutionOut,
    RuntimeOut,
    RuntimeResourceCreateRequest,
    RuntimeResourceOut,
    RuntimeResourceUpdateRequest,
    RuntimeUpdateRequest,
)
from apps.api.app.common.exceptions import ValidationFailedError
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.runtime_gateway.gateway import RuntimeGateway

router = APIRouter(prefix="/runtimes", tags=["runtimes"])


def _runtime_out(item, *, resource_count: int = 0) -> dict:
    auth = item.auth_config or {}
    data = RuntimeOut(
        id=item.id,
        name=item.name,
        code=item.code,
        provider=item.provider,
        endpoint=item.endpoint,
        capabilities=list(item.capabilities or []),
        status=item.status,
        config=dict(getattr(item, "config", None) or {}),
        has_api_key=bool(auth.get("api_key") or auth.get("token")),
        resource_count=resource_count,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )
    return data.model_dump(mode="json")


def _safe_resource_metadata(metadata: dict | None) -> dict:
    meta = dict(metadata or {})
    meta.pop("api_key", None)
    meta.pop("token", None)
    return meta


def _resource_out(item) -> dict:
    meta = dict(item.metadata or {})
    has_key = bool(meta.get("api_key") or meta.get("token"))
    return RuntimeResourceOut(
        id=item.id,
        runtime_id=item.runtime_id,
        resource_type=item.resource_type,
        resource_id=item.resource_id,
        name=item.name,
        version=item.version,
        input_schema=item.input_schema or {},
        output_schema=item.output_schema or {},
        status=item.status,
        metadata=_safe_resource_metadata(meta),
        has_api_key=has_key,
        created_at=item.created_at,
        updated_at=item.updated_at,
    ).model_dump(mode="json")


@router.get("")
def list_runtimes(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    gateway = RuntimeGateway(session)
    items = []
    for item in gateway.list_runtimes():
        count = len(gateway.list_resources(item.id))
        items.append(_runtime_out(item, resource_count=count))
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
    count = len(gateway.list_resources(runtime_id))
    return success_response(
        _runtime_out(item, resource_count=count),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.put("/{runtime_id}")
def update_runtime(
    runtime_id: UUID,
    payload: RuntimeUpdateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValidationFailedError("未提供可更新字段")
    gateway = RuntimeGateway(session)
    item = gateway.update_runtime(
        runtime_id,
        endpoint=updates.get("endpoint"),
        api_key=updates.get("api_key"),
        status=updates.get("status"),
        name=updates.get("name"),
        config=updates.get("config"),
        fields_set=set(updates.keys()),
    )
    count = len(gateway.list_resources(runtime_id))
    return success_response(
        _runtime_out(item, resource_count=count),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{runtime_id}/resources")
def list_resources(
    runtime_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    gateway = RuntimeGateway(session)
    items = [_resource_out(item) for item in gateway.list_resources(runtime_id)]
    return success_response(items, request_id=getattr(request.state, "request_id", ""))


@router.post("/{runtime_id}/resources")
def create_resource(
    runtime_id: UUID,
    payload: RuntimeResourceCreateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    gateway = RuntimeGateway(session)
    metadata = dict(payload.metadata or {})
    if payload.api_key and payload.api_key.strip():
        metadata["api_key"] = payload.api_key.strip()
    item = gateway.create_resource(
        runtime_id,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
        name=payload.name,
        version=payload.version,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        metadata=metadata,
        status=payload.status,
    )
    return success_response(
        _resource_out(item),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.put("/{runtime_id}/resources/{resource_id}")
def update_resource(
    runtime_id: UUID,
    resource_id: UUID,
    payload: RuntimeResourceUpdateRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "write")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValidationFailedError("未提供可更新字段")
    gateway = RuntimeGateway(session)
    api_key = updates.pop("api_key", None)
    if "metadata" in updates or api_key is not None:
        current = gateway.get_resource(runtime_id, resource_id)
        meta = dict(updates.get("metadata") if "metadata" in updates else current.metadata or {})
        if api_key is not None:
            key = (api_key or "").strip()
            if key:
                meta["api_key"] = key
            else:
                meta.pop("api_key", None)
                meta.pop("token", None)
        updates["metadata"] = meta
    item = gateway.update_resource(runtime_id, resource_id, updates)
    return success_response(
        _resource_out(item),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/{runtime_id}/resources/{resource_id}/test")
async def test_resource(
    runtime_id: UUID,
    resource_id: UUID,
    payload: RuntimeExecuteRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    """Runtime Test — execute a specific RuntimeResource (not a workflow editor)."""
    identity_service.require_permission(current_user, "agent", "write")
    gateway = RuntimeGateway(session)
    result = await gateway.execute(
        runtime_id,
        input_data=payload.input,
        context=payload.context,
        resource_id=resource_id,
    )
    data = RuntimeExecuteResponse(
        execution_id=result.execution_id,
        status=result.status,
        provider=result.provider,
        output=result.output,
        error=result.error,
        provider_ref=result.provider_ref or {},
        duration_ms=result.duration_ms,
    )
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{runtime_id}/executions")
def list_executions(
    runtime_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "agent", "read")
    gateway = RuntimeGateway(session)
    executions = [
        RuntimeExecutionOut(
            id=item.id,
            runtime_id=item.runtime_id,
            resource_id=item.resource_id,
            status=item.status,
            provider=item.provider,
            input=item.input,
            output=item.output,
            error=item.error,
            provider_ref=item.provider_ref or {},
            duration_ms=item.duration_ms,
            created_at=item.created_at,
            completed_at=item.completed_at,
        ).model_dump(mode="json")
        for item in gateway.list_executions(runtime_id)
    ]
    stats = gateway.execution_stats(runtime_id)
    return success_response(
        {"items": executions, "stats": stats},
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
    """Compatible Runtime Test entry — optional resource_id, else default resource."""
    identity_service.require_permission(current_user, "agent", "write")
    gateway = RuntimeGateway(session)
    result = await gateway.execute(
        runtime_id,
        input_data=payload.input,
        context=payload.context,
        resource_id=payload.resource_id,
    )
    data = RuntimeExecuteResponse(
        execution_id=result.execution_id,
        status=result.status,
        provider=result.provider,
        output=result.output,
        error=result.error,
        provider_ref=result.provider_ref or {},
        duration_ms=result.duration_ms,
    )
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
