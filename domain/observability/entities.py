from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class AuditLog:
    id: UUID
    actor_type: str
    action: str
    actor_id: UUID | None = None
    resource_type: str | None = None
    resource_id: UUID | None = None
    before_data: dict | None = None
    after_data: dict | None = None
    metadata: dict = field(default_factory=dict)
    created_at: datetime | None = None


@dataclass(slots=True)
class TraceSpan:
    id: UUID
    trace_id: UUID
    name: str
    span_type: str
    status: str
    parent_span_id: UUID | None = None
    duration_ms: int | None = None
    input: dict | None = None
    output: dict | None = None
    tokens: int = 0
    cost: float = 0.0
    error: dict | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    children: list[TraceSpan] = field(default_factory=list)


@dataclass(slots=True)
class Trace:
    id: UUID
    root_type: str
    root_id: UUID
    name: str
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = None
    total_tokens: int = 0
    total_cost: float = 0.0
    metadata: dict = field(default_factory=dict)
    spans: list[TraceSpan] = field(default_factory=list)
    created_at: datetime | None = None


@dataclass(slots=True)
class ObservabilityMetrics:
    task_count: int
    task_success_rate: float
    approval_pending: int
    average_latency_ms: float
    total_tokens: int
    total_cost: float
    tool_call_count: int
    agent_success_rate: float
