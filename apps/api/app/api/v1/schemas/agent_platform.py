from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ToolOut(BaseModel):
    id: UUID
    name: str
    code: str
    type: str
    description: str | None = None
    input_schema: dict
    output_schema: dict
    endpoint: str | None = None
    risk_level: str
    timeout_ms: int
    retry_policy: dict
    enabled: bool
    version: int
    created_at: datetime | None = None


class ToolCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=100)
    type: str = "api"
    description: str | None = None
    input_schema: dict = Field(default_factory=dict)
    output_schema: dict = Field(default_factory=dict)
    endpoint: str | None = None
    risk_level: str = "R1"
    timeout_ms: int = 30000


class SkillOut(BaseModel):
    id: UUID
    name: str
    code: str
    description: str | None = None
    input_schema: dict
    output_schema: dict
    risk_level: str
    status: str
    current_version: int
    tool_ids: list[UUID] = []
    created_at: datetime | None = None


class SkillCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=100)
    description: str | None = None
    input_schema: dict = Field(default_factory=dict)
    output_schema: dict = Field(default_factory=dict)
    risk_level: str = "R1"
    tool_ids: list[UUID] = []


class AgentVersionOut(BaseModel):
    id: UUID
    agent_id: UUID
    version: int
    model_id: UUID | None = None
    system_prompt: str | None = None
    config: dict = {}
    status: str
    created_by: UUID | None = None
    created_at: datetime | None = None


class AgentOut(BaseModel):
    id: UUID
    name: str
    code: str
    description: str | None = None
    goal: str
    role: str | None = None
    department_id: UUID | None = None
    runtime_id: UUID | None = None
    status: str
    current_version: int
    risk_level: str
    created_by: UUID
    skill_ids: list[UUID] = []
    tool_ids: list[UUID] = []
    knowledge_space_ids: list[UUID] = []
    versions: list[AgentVersionOut] = []
    created_at: datetime | None = None
    updated_at: datetime | None = None


class AgentCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=100)
    goal: str = Field(min_length=1)
    description: str | None = None
    role: str | None = None
    department_id: UUID | None = None
    runtime_id: UUID | None = None
    risk_level: str = "R2"
    system_prompt: str | None = None
    model_id: UUID | None = None
    skill_ids: list[UUID] = []
    tool_ids: list[UUID] = []
    knowledge_space_ids: list[UUID] = []


class AgentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    goal: str | None = Field(default=None, min_length=1)
    description: str | None = None
    role: str | None = None
    department_id: UUID | None = None
    runtime_id: UUID | None = None
    risk_level: str | None = None
    system_prompt: str | None = None
    model_id: UUID | None = None
    skill_ids: list[UUID] | None = None
    tool_ids: list[UUID] | None = None
    knowledge_space_ids: list[UUID] | None = None
    # Merged into current AgentVersion.config (e.g. draft_resource_id for CS→Dify).
    version_config: dict | None = None


class AgentPlanPreviewRequest(BaseModel):
    tool_ids: list[UUID] | None = None
    version_config: dict | None = None
