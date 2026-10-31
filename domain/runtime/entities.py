from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class RuntimeResource:
    id: UUID
    runtime_id: UUID
    resource_type: str
    resource_id: str
    name: str
    status: str = "active"
    version: str | None = None
    input_schema: dict = field(default_factory=dict)
    output_schema: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class RuntimeExecution:
    id: UUID
    runtime_id: UUID
    status: str
    resource_id: UUID | None = None
    provider: str | None = None
    input: dict | None = None
    output: dict | None = None
    error: dict | None = None
    provider_ref: dict = field(default_factory=dict)
    duration_ms: int | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
