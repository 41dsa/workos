from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class EnterpriseEvent:
    id: UUID
    type: str
    source: str
    status: str
    payload: dict = field(default_factory=dict)
    subject_type: str | None = None
    subject_id: str | None = None
    created_at: datetime | None = None


@dataclass(slots=True)
class EventSubscription:
    id: UUID
    name: str
    event_type: str
    enabled: bool
    source_filter: str | None = None
    workflow_id: UUID | None = None
    agent_id: UUID | None = None
    config: dict = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None
