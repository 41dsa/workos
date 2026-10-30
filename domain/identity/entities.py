from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Permission:
    id: UUID
    resource: str
    action: str
    scope: dict | None = None


@dataclass(slots=True)
class Role:
    id: UUID
    name: str
    code: str
    description: str | None = None
    permissions: list[Permission] = field(default_factory=list)


@dataclass(slots=True)
class User:
    id: UUID
    username: str
    display_name: str
    status: str
    email: str | None = None
    avatar_url: str | None = None
    organization_id: UUID | None = None
    department_id: UUID | None = None
    roles: list[Role] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def permission_keys(self) -> set[str]:
        keys: set[str] = set()
        for role in self.roles:
            for permission in role.permissions:
                keys.add(f"{permission.resource}:{permission.action}")
        return keys

    def has_permission(self, resource: str, action: str) -> bool:
        key = f"{resource}:{action}"
        keys = self.permission_keys()
        return key in keys or f"{resource}:*" in keys or "*:*" in keys
