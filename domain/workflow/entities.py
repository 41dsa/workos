from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Workflow:
    id: UUID
    name: str
    code: str
    trigger_type: str
    status: str
    description: str | None = None
    trigger_config: dict = field(default_factory=dict)
    definition: dict = field(default_factory=dict)
    created_by: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class WorkflowRun:
    id: UUID
    workflow_id: UUID
    status: str
    trigger_event_id: UUID | None = None
    context: dict = field(default_factory=dict)
    result: dict | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None
