from uuid import UUID

from fastapi import APIRouter, Query, Request

from apps.api.app.api.v1.schemas.observability import (
    AuditLogOut,
    ObservabilityMetricsOut,
    TraceOut,
    TraceSpanOut,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.audit_service.service import AuditService
from services.observability_service.service import ObservabilityService

router = APIRouter(tags=["observability"])


def _span_out(span) -> dict:
    payload = TraceSpanOut(
        id=span.id,
        trace_id=span.trace_id,
        parent_span_id=span.parent_span_id,
        name=span.name,
        span_type=span.span_type,
        status=span.status,
        duration_ms=span.duration_ms,
        input=span.input,
        output=span.output,
        tokens=span.tokens,
        cost=span.cost,
        error=span.error,
        started_at=span.started_at,
        completed_at=span.completed_at,
        children=[],
    ).model_dump(mode="json")
    payload["children"] = [_span_out(child) for child in span.children]
    return payload


def _trace_out(trace) -> dict:
    payload = TraceOut(
        id=trace.id,
        root_type=trace.root_type,
        root_id=trace.root_id,
        name=trace.name,
        status=trace.status,
        started_at=trace.started_at,
        completed_at=trace.completed_at,
        duration_ms=trace.duration_ms,
        total_tokens=trace.total_tokens,
        total_cost=trace.total_cost,
        metadata=trace.metadata,
        spans=[],
        created_at=trace.created_at,
    ).model_dump(mode="json")
    payload["spans"] = [_span_out(span) for span in trace.spans]
    return payload


@router.get("/observability/metrics")
def get_metrics(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "observability", "read")
    metrics = ObservabilityService(session).metrics()
    data = ObservabilityMetricsOut.model_validate(metrics, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/observability/traces")
def list_traces(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    root_type: str | None = Query(default=None),
    limit: int = Query(default=50),
) -> dict:
    identity_service.require_permission(current_user, "observability", "read")
    traces = ObservabilityService(session).list_traces(root_type=root_type, limit=limit)
    return success_response(
        [_trace_out(item) for item in traces],
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/observability/traces/{trace_id}")
def get_trace(
    trace_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "observability", "read")
    trace = ObservabilityService(session).get_trace(trace_id)
    return success_response(_trace_out(trace), request_id=getattr(request.state, "request_id", ""))


@router.post("/observability/traces/rebuild/{task_id}")
def rebuild_task_trace(
    task_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "observability", "read")
    service = ObservabilityService(session)
    trace = service.rebuild_from_task(task_id)
    session.commit()
    return success_response(_trace_out(trace), request_id=getattr(request.state, "request_id", ""))


@router.get("/audit-logs")
def list_audit_logs(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    limit: int = Query(default=100),
) -> dict:
    identity_service.require_permission(current_user, "audit", "read")
    logs = AuditService(session).list_logs(
        action=action,
        resource_type=resource_type,
        limit=limit,
    )
    data = [
        AuditLogOut.model_validate(item, from_attributes=True).model_dump(mode="json")
        for item in logs
    ]
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
