from uuid import UUID

from fastapi import APIRouter, Request

from apps.api.app.api.v1.schemas.identity import PermissionOut, RoleOut, UserOut
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, IdentitySvc

router = APIRouter(tags=["identity"])


@router.get("/users")
def list_users(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
) -> dict:
    identity_service.require_permission(current_user, "user", "read")
    users = [
        UserOut.model_validate(user, from_attributes=True).model_dump(mode="json")
        for user in identity_service.list_users()
    ]
    return success_response(users, request_id=getattr(request.state, "request_id", ""))


@router.get("/users/{user_id}")
def get_user(
    user_id: UUID,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
) -> dict:
    identity_service.require_permission(current_user, "user", "read")
    user = identity_service.get_user(user_id)
    data = UserOut.model_validate(user, from_attributes=True)
    return success_response(
        data.model_dump(mode="json"),
        request_id=getattr(request.state, "request_id", ""),
    )


@router.get("/roles")
def list_roles(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
) -> dict:
    identity_service.require_permission(current_user, "role", "read")
    roles = [
        RoleOut.model_validate(role, from_attributes=True).model_dump(mode="json")
        for role in identity_service.list_roles()
    ]
    return success_response(roles, request_id=getattr(request.state, "request_id", ""))


@router.get("/permissions")
def list_permissions(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
) -> dict:
    identity_service.require_permission(current_user, "permission", "read")
    permissions = [
        PermissionOut.model_validate(permission, from_attributes=True).model_dump(mode="json")
        for permission in identity_service.list_permissions()
    ]
    return success_response(
        permissions,
        request_id=getattr(request.state, "request_id", ""),
    )
