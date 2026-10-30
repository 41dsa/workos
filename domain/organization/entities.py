from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Organization:
    id: UUID
    name: str
    status: str
    code: str | None = None
    parent_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class Department:
    id: UUID
    organization_id: UUID
    name: str
    code: str
    status: str
    parent_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
