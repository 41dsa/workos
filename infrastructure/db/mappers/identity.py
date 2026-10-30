from domain.identity.entities import Permission, Role, User
from infrastructure.db.models.identity import PermissionModel, RoleModel, UserModel


def to_permission(model: PermissionModel) -> Permission:
    return Permission(
        id=model.id,
        resource=model.resource,
        action=model.action,
        scope=model.scope,
    )


def to_role(model: RoleModel, *, include_permissions: bool = True) -> Role:
    permissions = (
        [to_permission(permission) for permission in model.permissions]
        if include_permissions
        else []
    )
    return Role(
        id=model.id,
        name=model.name,
        code=model.code,
        description=model.description,
        permissions=permissions,
    )


def to_user(model: UserModel, *, include_roles: bool = True) -> User:
    roles = (
        [to_role(role, include_permissions=True) for role in model.roles]
        if include_roles
        else []
    )
    return User(
        id=model.id,
        username=model.username,
        display_name=model.display_name,
        email=model.email,
        avatar_url=model.avatar_url,
        status=model.status,
        organization_id=model.organization_id,
        department_id=model.department_id,
        roles=roles,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
