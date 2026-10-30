from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AuditLogOut(BaseModel):
    id: UUID
    actor_type: str
    actor_id: UUID | None = None
    action: str
    resource_type: str | None = None
    resource_id: UUID | None = None
    before_data: dict[str, Any] | None = None
    after_data: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None


class TraceSpanOut(BaseModel):
    id: UUID
    trace_id: UUID
    parent_span_id: UUID | None = None
    name: str
    span_type: str
    status: str
    duration_ms: int | None = None
    input: dict[str, Any] | None = None
    output: dict[str, Any] | None = None
    tokens: int = 0
    cost: float = 0
    error: dict[str, Any] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    children: list["TraceSpanOut"] = Field(default_factory=list)


class TraceOut(BaseModel):
    id: UUID
    root_type: str
    root_id: UUID
    name: str
    status: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = None
    total_tokens: int = 0
    total_cost: float = 0
    metadata: dict[str, Any] = Field(default_factory=dict)
    spans: list[TraceSpanOut] = Field(default_factory=list)
    created_at: datetime | None = None


class ObservabilityMetricsOut(BaseModel):
    task_count: int
    task_success_rate: float
    approval_pending: int
    average_latency_ms: float
    total_tokens: int
    total_cost: float
    tool_call_count: int
    agent_success_rate: float
