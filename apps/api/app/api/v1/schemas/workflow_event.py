from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class WorkflowCreateRequest(BaseModel):
    name: str
    code: str
    description: str | None = None
    trigger_type: str = "manual"
    trigger_config: dict[str, Any] = Field(default_factory=dict)
    definition: dict[str, Any] = Field(default_factory=dict)
    status: str = "active"


class WorkflowOut(BaseModel):
    id: UUID
    name: str
    code: str
    description: str | None = None
    trigger_type: str
    trigger_config: dict[str, Any] = Field(default_factory=dict)
    definition: dict[str, Any] = Field(default_factory=dict)
    status: str
    created_by: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class WorkflowRunRequest(BaseModel):
    context: dict[str, Any] = Field(default_factory=dict)


class WorkflowRunOut(BaseModel):
    id: UUID
    workflow_id: UUID
    status: str
    trigger_event_id: UUID | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None


class EventCreateRequest(BaseModel):
    type: str
    source: str
    subject_type: str | None = None
    subject_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    dispatch: bool = True


class EventOut(BaseModel):
    id: UUID
    type: str
    source: str
    subject_type: str | None = None
    subject_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    status: str
    created_at: datetime | None = None


class EventSubscriptionCreateRequest(BaseModel):
    name: str
    event_type: str
    source_filter: str | None = None
    workflow_id: UUID | None = None
    agent_id: UUID | None = None
    enabled: bool = True
    config: dict[str, Any] = Field(default_factory=dict)


class EventSubscriptionUpdateRequest(BaseModel):
    name: str | None = None
    source_filter: str | None = None
    workflow_id: UUID | None = None
    agent_id: UUID | None = None
    enabled: bool | None = None
    config: dict[str, Any] | None = None


class EventSubscriptionOut(BaseModel):
    id: UUID
    name: str
    event_type: str
    source_filter: str | None = None
    workflow_id: UUID | None = None
    agent_id: UUID | None = None
    enabled: bool
    config: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None
