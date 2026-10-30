from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass(slots=True)
class UserContext:
    id: UUID
    username: str
    display_name: str
    organization_id: UUID | None = None
    roles: list[str] = field(default_factory=list)


@dataclass(slots=True)
class OrganizationContext:
    id: UUID | None = None
    name: str | None = None
    code: str | None = None


@dataclass(slots=True)
class PermissionContext:
    permissions: list[str] = field(default_factory=list)


@dataclass(slots=True)
class KnowledgeContextItem:
    space_id: UUID
    space_name: str
    hits: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class MemoryContextItem:
    id: UUID
    scope: str
    content: str
    importance: float | None = None


@dataclass(slots=True)
class TaskContext:
    task_id: UUID | None = None
    title: str | None = None
    status: str | None = None
    input: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ExecutionContext:
    user: UserContext
    organization: OrganizationContext
    permissions: PermissionContext
    knowledge: list[KnowledgeContextItem] = field(default_factory=list)
    memories: list[MemoryContextItem] = field(default_factory=list)
    business_objects: list[dict[str, Any]] = field(default_factory=list)
    realtime_events: list[dict[str, Any]] = field(default_factory=list)
    task: TaskContext = field(default_factory=TaskContext)
    conversation: dict[str, Any] | None = None
    filtered_out: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "user": {
                "id": str(self.user.id),
                "username": self.user.username,
                "display_name": self.user.display_name,
                "organization_id": str(self.user.organization_id)
                if self.user.organization_id
                else None,
                "roles": self.user.roles,
            },
            "organization": {
                "id": str(self.organization.id) if self.organization.id else None,
                "name": self.organization.name,
                "code": self.organization.code,
            },
            "permissions": {"permissions": self.permissions.permissions},
            "knowledge": [
                {
                    "space_id": str(item.space_id),
                    "space_name": item.space_name,
                    "hits": item.hits,
                }
                for item in self.knowledge
            ],
            "memories": [
                {
                    "id": str(item.id),
                    "scope": item.scope,
                    "content": item.content,
                    "importance": item.importance,
                }
                for item in self.memories
            ],
            "business_objects": self.business_objects,
            "realtime_events": self.realtime_events,
            "task": {
                "task_id": str(self.task.task_id) if self.task.task_id else None,
                "title": self.task.title,
                "status": self.task.status,
                "input": self.task.input,
            },
            "conversation": self.conversation,
            "filtered_out": self.filtered_out,
        }
