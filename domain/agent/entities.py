from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class AgentVersion:
    id: UUID
    agent_id: UUID
    version: int
    status: str
    model_id: UUID | None = None
    system_prompt: str | None = None
    config: dict = field(default_factory=dict)
    created_by: UUID | None = None
    created_at: datetime | None = None


@dataclass(slots=True)
class Agent:
    id: UUID
    name: str
    code: str
    goal: str
    status: str
    current_version: int
    risk_level: str
    created_by: UUID
    description: str | None = None
    role: str | None = None
    department_id: UUID | None = None
    runtime_id: UUID | None = None
    skill_ids: list[UUID] = field(default_factory=list)
    tool_ids: list[UUID] = field(default_factory=list)
    knowledge_space_ids: list[UUID] = field(default_factory=list)
    versions: list[AgentVersion] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
