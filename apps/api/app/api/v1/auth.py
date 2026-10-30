from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.identity import (
    LoginRequest,
    LoginResponse,
    PermissionCheckRequest,
    PermissionCheckResponse,
    UserOut,
)
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, IdentitySvc

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(payload: LoginRequest, request: Request, identity_service: IdentitySvc) -> dict:
    user, token = identity_service.authenticate(payload.username, payload.password)
    data = LoginResponse(
        access_token=token,
        user=UserOut.model_validate(user, from_attributes=True),
    )
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/me")
def me(request: Request, current_user: CurrentUser) -> dict:
    data = UserOut.model_validate(current_user, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.post("/check-permission")
def check_permission(
    payload: PermissionCheckRequest,
    request: Request,
    current_user: CurrentUser,
) -> dict:
    allowed = current_user.has_permission(payload.resource, payload.action)
    data = PermissionCheckResponse(
        allowed=allowed,
        resource=payload.resource,
        action=payload.action,
    )
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )
