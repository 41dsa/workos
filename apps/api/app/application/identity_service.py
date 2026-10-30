from uuid import UUID

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, PermissionDeniedError, WorkOSError
from domain.identity.entities import Permission, Role, User
from infrastructure.db.mappers.identity import to_user
from infrastructure.db.repositories.identity_repository import IdentityRepository
from infrastructure.security.jwt import create_access_token, decode_access_token
from infrastructure.security.password import verify_password


class IdentityService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = IdentityRepository(session)

    def authenticate(self, username: str, password: str) -> tuple[User, str]:
        user_model = self._repo.get_user_by_username(username)
        if user_model is None or not verify_password(password, user_model.password_hash):
            raise WorkOSError("INVALID_CREDENTIALS", "用户名或密码错误", status_code=401)
        if user_model.status != "active":
            raise WorkOSError("USER_INACTIVE", "用户已停用", status_code=403)

        user = to_user(user_model)
        token = create_access_token(
            user_id=user.id,
            username=user.username,
            extra_claims={
                "organization_id": str(user.organization_id) if user.organization_id else None,
                "roles": [role.code for role in user.roles],
            },
        )
        from services.audit_service.service import AuditService

        AuditService(self._session).write(
            actor_type="user",
            actor_id=user.id,
            action="auth.login",
            resource_type="user",
            resource_id=user.id,
            metadata={"username": user.username},
            commit=True,
        )
        return user, token

    def get_user(self, user_id: UUID) -> User:
        user_model = self._repo.get_user_by_id(user_id)
        if user_model is None:
            raise NotFoundError("用户不存在")
        return to_user(user_model)

    def get_current_user_from_token(self, token: str) -> User:
        try:
            payload = decode_access_token(token)
        except ValueError as exc:
            raise WorkOSError("UNAUTHORIZED", str(exc), status_code=401) from exc

        user_id = payload.get("sub")
        if not user_id:
            raise WorkOSError("UNAUTHORIZED", "Invalid token subject", status_code=401)
        return self.get_user(UUID(user_id))

    def list_users(self) -> list[User]:
        return self._repo.list_users()

    def list_roles(self) -> list[Role]:
        return self._repo.list_roles()

    def list_permissions(self) -> list[Permission]:
        return self._repo.list_permissions()

    def require_permission(self, user: User, resource: str, action: str) -> None:
        if not user.has_permission(resource, action):
            raise PermissionDeniedError(f"缺少权限 {resource}:{action}")
