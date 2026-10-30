"""Seed Identity / Organization / Permission baseline data."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from infrastructure.db.models.identity import PermissionModel, RoleModel, UserModel
from infrastructure.db.models.organization import DepartmentModel, OrganizationModel
from infrastructure.db.repositories.identity_repository import IdentityRepository
from infrastructure.db.session import SessionLocal
from infrastructure.security.password import hash_password

DEFAULT_PASSWORD = "WorkOS@2026"

ORG_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
DEPT_SALES_ID = uuid.UUID("22222222-2222-2222-2222-222222222201")
DEPT_OPS_ID = uuid.UUID("22222222-2222-2222-2222-222222222202")

ROLE_IDS = {
    "admin": uuid.UUID("33333333-3333-3333-3333-333333333301"),
    "manager": uuid.UUID("33333333-3333-3333-3333-333333333302"),
    "employee": uuid.UUID("33333333-3333-3333-3333-333333333303"),
    "auditor": uuid.UUID("33333333-3333-3333-3333-333333333304"),
    "ai_operator": uuid.UUID("33333333-3333-3333-3333-333333333305"),
}

USERS = [
    {
        "id": uuid.UUID("44444444-4444-4444-4444-444444444401"),
        "username": "allen",
        "display_name": "Allen",
        "email": "allen@workos.local",
        "role": "admin",
        "department_id": DEPT_OPS_ID,
    },
    {
        "id": uuid.UUID("44444444-4444-4444-4444-444444444402"),
        "username": "zhangmin",
        "display_name": "张敏",
        "email": "zhangmin@workos.local",
        "role": "manager",
        "department_id": DEPT_SALES_ID,
    },
    {
        "id": uuid.UUID("44444444-4444-4444-4444-444444444403"),
        "username": "wangwei",
        "display_name": "王伟",
        "email": "wangwei@workos.local",
        "role": "ai_operator",
        "department_id": DEPT_SALES_ID,
    },
    {
        "id": uuid.UUID("44444444-4444-4444-4444-444444444404"),
        "username": "lina",
        "display_name": "李娜",
        "email": "lina@workos.local",
        "role": "employee",
        "department_id": DEPT_OPS_ID,
    },
    {
        "id": uuid.UUID("44444444-4444-4444-4444-444444444405"),
        "username": "chenyu",
        "display_name": "陈宇",
        "email": "chenyu@workos.local",
        "role": "auditor",
        "department_id": DEPT_OPS_ID,
    },
]

PERMISSIONS = [
    ("user", "read"),
    ("user", "write"),
    ("role", "read"),
    ("role", "write"),
    ("permission", "read"),
    ("organization", "read"),
    ("organization", "write"),
    ("agent", "read"),
    ("agent", "write"),
    ("task", "read"),
    ("task", "write"),
    ("approval", "read"),
    ("approval", "decide"),
    ("knowledge", "read"),
    ("knowledge", "write"),
    ("knowledge", "admin"),
    ("business_object", "read"),
    ("business_object", "write"),
    ("integration", "read"),
    ("integration", "write"),
    ("workflow", "read"),
    ("workflow", "write"),
    ("event", "read"),
    ("event", "write"),
    ("observability", "read"),
    ("audit", "read"),
]


ROLE_PERMISSION_MAP = {
    "admin": [f"{resource}:{action}" for resource, action in PERMISSIONS],
    "manager": [
        "user:read",
        "role:read",
        "permission:read",
        "organization:read",
        "agent:read",
        "task:read",
        "task:write",
        "approval:read",
        "approval:decide",
        "knowledge:read",
        "knowledge:write",
        "business_object:read",
        "business_object:write",
        "integration:read",
        "integration:write",
        "workflow:read",
        "workflow:write",
        "event:read",
        "event:write",
        "observability:read",
        "audit:read",
    ],
    "employee": [
        "organization:read",
        "agent:read",
        "task:read",
        "task:write",
        "approval:read",
        "knowledge:read",
        "business_object:read",
        "workflow:read",
        "event:read",
        "observability:read",
    ],
    "auditor": [
        "user:read",
        "role:read",
        "permission:read",
        "organization:read",
        "agent:read",
        "task:read",
        "approval:read",
        "knowledge:read",
        "business_object:read",
        "integration:read",
        "workflow:read",
        "event:read",
        "observability:read",
        "audit:read",
    ],
    "ai_operator": [
        "organization:read",
        "agent:read",
        "agent:write",
        "task:read",
        "task:write",
        "approval:read",
        "knowledge:read",
        "knowledge:write",
        "business_object:read",
        "business_object:write",
        "integration:read",
        "integration:write",
        "workflow:read",
        "workflow:write",
        "event:read",
        "event:write",
        "observability:read",
    ],
}


def seed() -> None:
    session = SessionLocal()
    try:
        if session.get(OrganizationModel, ORG_ID) is None:
            session.add(
                OrganizationModel(
                    id=ORG_ID,
                    name="Enterprise AI WorkOS Demo",
                    code="workos-demo",
                    status="active",
                )
            )

        for dept_id, name, code in [
            (DEPT_SALES_ID, "销售部", "sales"),
            (DEPT_OPS_ID, "运营部", "operations"),
        ]:
            if session.get(DepartmentModel, dept_id) is None:
                session.add(
                    DepartmentModel(
                        id=dept_id,
                        organization_id=ORG_ID,
                        name=name,
                        code=code,
                        status="active",
                    )
                )

        for code, role_id in ROLE_IDS.items():
            if session.get(RoleModel, role_id) is None:
                session.add(
                    RoleModel(
                        id=role_id,
                        name=code.replace("_", " ").title(),
                        code=code,
                        description=f"{code} role",
                    )
                )

        permission_ids: dict[str, uuid.UUID] = {}
        for resource, action in PERMISSIONS:
            key = f"{resource}:{action}"
            existing = session.scalar(
                select(PermissionModel).where(
                    PermissionModel.resource == resource,
                    PermissionModel.action == action,
                )
            )
            if existing is None:
                permission = PermissionModel(
                    id=uuid.uuid4(),
                    resource=resource,
                    action=action,
                    scope=None,
                )
                session.add(permission)
                session.flush()
                permission_ids[key] = permission.id
            else:
                permission_ids[key] = existing.id

        session.flush()
        repo = IdentityRepository(session)
        for role_code, keys in ROLE_PERMISSION_MAP.items():
            role_id = ROLE_IDS[role_code]
            for key in keys:
                repo.bind_role_permission(role_id, permission_ids[key])

        password_hash = hash_password(DEFAULT_PASSWORD)
        for user_data in USERS:
            if session.get(UserModel, user_data["id"]) is None:
                session.add(
                    UserModel(
                        id=user_data["id"],
                        username=user_data["username"],
                        display_name=user_data["display_name"],
                        email=user_data["email"],
                        password_hash=password_hash,
                        status="active",
                        organization_id=ORG_ID,
                        department_id=user_data["department_id"],
                    )
                )
                session.flush()
            repo.assign_role(user_data["id"], ROLE_IDS[user_data["role"]])

        session.commit()
        print("Seed completed.")
        print(f"Default password for all users: {DEFAULT_PASSWORD}")
        print("Users:", ", ".join(user["username"] for user in USERS))
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
