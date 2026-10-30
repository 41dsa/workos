from uuid import uuid4

from domain.identity.entities import Permission, Role, User


def test_user_has_permission_exact_and_wildcard() -> None:
    user = User(
        id=uuid4(),
        username="allen",
        display_name="Allen",
        status="active",
        roles=[
            Role(
                id=uuid4(),
                name="Admin",
                code="admin",
                permissions=[
                    Permission(id=uuid4(), resource="user", action="read"),
                    Permission(id=uuid4(), resource="task", action="*"),
                ],
            )
        ],
    )
    assert user.has_permission("user", "read") is True
    assert user.has_permission("user", "write") is False
    assert user.has_permission("task", "write") is True


def test_user_global_wildcard() -> None:
    user = User(
        id=uuid4(),
        username="root",
        display_name="Root",
        status="active",
        roles=[
            Role(
                id=uuid4(),
                name="Root",
                code="root",
                permissions=[Permission(id=uuid4(), resource="*", action="*")],
            )
        ],
    )
    assert user.has_permission("organization", "write") is True
