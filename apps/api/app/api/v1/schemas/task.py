from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class TaskCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    agent_id: UUID | None = None
    risk_level: str | None = None
    input: dict = Field(default_factory=dict)
    auto_start: bool = True


class TaskOut(BaseModel):
    id: UUID
    title: str
    description: str | None = None
    agent_id: UUID | None = None
    user_id: UUID
    status: str
    risk_level: str | None = None
    input: dict | None = None
    output: dict | None = None
    current_step: str | None = None
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime | None = None


class TaskExecutionOut(BaseModel):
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
