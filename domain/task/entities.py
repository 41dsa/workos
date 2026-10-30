from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class TaskStatus(StrEnum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    PAUSED = "PAUSED"
    RETRYING = "RETRYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


TERMINAL_STATUSES = {
    TaskStatus.COMPLETED,
    TaskStatus.FAILED,
    TaskStatus.CANCELLED,
}


@dataclass(slots=True)
class PlanStep:
    id: str
    title: str
    type: str
    dependencies: list[str] = field(default_factory=list)
    status: str = "pending"
    input: dict | None = None
    output: dict | None = None
    risk_level: str | None = None
    tool_code: str | None = None


@dataclass(slots=True)
class ExecutionPlan:
    id: str
    task_id: str
    steps: list[PlanStep] = field(default_factory=list)
    status: str = "draft"


@dataclass(slots=True)
class ToolCallRecord:
    id: UUID
    task_id: UUID
    execution_id: UUID
    step_id: str | None
    tool_code: str
    status: str
    input: dict = field(default_factory=dict)
    output: dict | None = None
    error: dict | None = None
    duration_ms: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


@dataclass(slots=True)
class TaskExecution:
    id: UUID
    task_id: UUID
    attempt: int
    status: str
    plan: dict | None = None
    context: dict | None = None
    result: dict | None = None
    error: dict | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None


@dataclass(slots=True)
class Task:
    id: UUID
    title: str
    user_id: UUID
    status: str
    description: str | None = None
    agent_id: UUID | None = None
    risk_level: str | None = None
    input: dict | None = None
    output: dict | None = None
    current_step: str | None = None
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime | None = None
