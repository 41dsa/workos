from fastapi import APIRouter, Query, Request

from apps.api.app.api.v1.schemas.demo import DemoRunRequest
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from services.demo_service.service import DemoService

router = APIRouter(prefix="/demos", tags=["demos"])


@router.get("")
def list_demos(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
    include_hidden: bool = Query(default=False),
) -> dict:
    identity_service.require_permission(current_user, "task", "read")
    return success_response(
        DemoService(session).list_demos(include_hidden=include_hidden),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/{code}")
def get_demo(
    code: str,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "read")
    item = DemoService(session).get_demo(code)
    return success_response(item, request_id=getattr(request.state, "request_id", ""))


@router.post("/{code}/run")
def run_demo(
    code: str,
    payload: DemoRunRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    identity_service.require_permission(current_user, "task", "write")
    result = DemoService(session).run_demo(
        code,
        user=current_user,
        auto_approve=payload.auto_approve,
    )
    return success_response(result, request_id=getattr(request.state, "request_id", ""))
