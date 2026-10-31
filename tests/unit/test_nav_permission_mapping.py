"""Document nav permission gates used by the web sidebar (mirrors FE rules)."""

from domain.identity.entities import Permission, Role, User
from uuid import uuid4


def _user(*permission_pairs: tuple[str, str], role_code: str = "employee") -> User:
    permissions = [
        Permission(id=uuid4(), resource=resource, action=action)
        for resource, action in permission_pairs
    ]
    return User(
        id=uuid4(),
        username="u",
        display_name="U",
        status="active",
        roles=[Role(id=uuid4(), name=role_code, code=role_code, permissions=permissions)],
    )


def _can(user: User, resource: str, action: str) -> bool:
    return user.has_permission(resource, action)


def test_employee_sees_workspace_ai_not_platform() -> None:
    user = _user(
        ("organization", "read"),
        ("agent", "read"),
        ("task", "read"),
        ("task", "write"),
        ("approval", "read"),
        ("knowledge", "read"),
        ("business_object", "read"),
    )
    assert _can(user, "task", "read")
    assert _can(user, "approval", "read")
    assert _can(user, "agent", "read")
    assert _can(user, "knowledge", "read")
    assert _can(user, "business_object", "read")
    assert not _can(user, "user", "read")
    assert not _can(user, "agent", "write")


def test_admin_sees_platform_settings_and_runtime() -> None:
    user = _user(
        ("user", "read"),
        ("role", "read"),
        ("agent", "write"),
        role_code="admin",
    )
    assert _can(user, "user", "read")
    assert _can(user, "agent", "write")
