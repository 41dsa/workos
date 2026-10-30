from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class BusinessObject:
    id: UUID
    object_type: str
    name: str | None
    data: dict = field(default_factory=dict)
    source_system: str | None = None
    source_id: str | None = None
    owner_id: UUID | None = None
    organization_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class BusinessObjectRelation:
    relation_type: str
    target: BusinessObject
