from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from domain.identity.entities import Permission, Role, User
from infrastructure.db.mappers.identity import to_permission, to_role, to_user
from infrastructure.db.models.identity import (
    PermissionModel,
    RoleModel,
    RolePermissionModel,
    UserModel,
    UserRoleModel,
)


class IdentityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_user_by_username(self, username: str) -> UserModel | None:
        statement = (
            select(UserModel)
            .where(UserModel.username == username)
            .options(
                selectinload(UserModel.roles).selectinload(RoleModel.permissions),
            )
        )
        return self._session.scalar(statement)

    def get_user_by_id(self, user_id: UUID) -> UserModel | None:
        statement = (
            select(UserModel)
            .where(UserModel.id == user_id)
            .options(
                selectinload(UserModel.roles).selectinload(RoleModel.permissions),
            )
        )
        return self._session.scalar(statement)

    def list_users(self) -> list[User]:
        statement = (
            select(UserModel)
            .options(selectinload(UserModel.roles).selectinload(RoleModel.permissions))
            .order_by(UserModel.created_at.asc())
        )
        return [to_user(model) for model in self._session.scalars(statement).all()]

    def list_roles(self) -> list[Role]:
        statement = (
            select(RoleModel)
            .options(selectinload(RoleModel.permissions))
            .order_by(RoleModel.code.asc())
        )
        return [to_role(model) for model in self._session.scalars(statement).all()]

    def list_permissions(self) -> list[Permission]:
        statement = select(PermissionModel).order_by(
            PermissionModel.resource.asc(),
            PermissionModel.action.asc(),
        )
        return [to_permission(model) for model in self._session.scalars(statement).all()]

    def get_role_by_code(self, code: str) -> RoleModel | None:
        return self._session.scalar(select(RoleModel).where(RoleModel.code == code))

    def assign_role(self, user_id: UUID, role_id: UUID) -> None:
        exists = self._session.scalar(
            select(UserRoleModel).where(
                UserRoleModel.user_id == user_id,
                UserRoleModel.role_id == role_id,
            )
        )
        if exists:
            return
        self._session.add(UserRoleModel(user_id=user_id, role_id=role_id))

    def bind_role_permission(self, role_id: UUID, permission_id: UUID) -> None:
        exists = self._session.scalar(
            select(RolePermissionModel).where(
                RolePermissionModel.role_id == role_id,
                RolePermissionModel.permission_id == permission_id,
            )
        )
        if exists:
            return
        self._session.add(RolePermissionModel(role_id=role_id, permission_id=permission_id))
