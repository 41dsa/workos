from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class RuntimeOut(BaseModel):
    id: UUID
    name: str
    code: str
    provider: str
    endpoint: str | None = None
    capabilities: list = []
    status: str
    config: dict[str, Any] = Field(default_factory=dict)
    has_api_key: bool = False
    resource_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RuntimeUpdateRequest(BaseModel):
    endpoint: str | None = None
    api_key: str | None = Field(default=None, description="写入 auth_config.api_key；空字符串表示清除")
    status: str | None = Field(default=None, pattern="^(active|disconnected|paused)$")
    name: str | None = Field(default=None, min_length=1, max_length=200)
    config: dict[str, Any] | None = None


class RuntimeResourceOut(BaseModel):
    id: UUID
    runtime_id: UUID
    resource_type: str
    resource_id: str
    name: str
    version: str | None = None
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    status: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    has_api_key: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RuntimeResourceCreateRequest(BaseModel):
    resource_type: str = Field(min_length=1, max_length=50)
    resource_id: str = Field(min_length=1, max_length=200)
    name: str = Field(min_length=1, max_length=200)
    version: str | None = None
    input_schema: dict[str, Any] = Field(default_factory=dict)
    output_schema: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    api_key: str | None = Field(
        default=None,
        description="可选：该 Resource 独立凭证（如 Dify 每个 Workflow App 一把 Key）",
    )
    status: str = "active"


class RuntimeResourceUpdateRequest(BaseModel):
    resource_type: str | None = None
    resource_id: str | None = None
    name: str | None = None
    version: str | None = None
    input_schema: dict[str, Any] | None = None
    output_schema: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None
    api_key: str | None = None
    status: str | None = None


class RuntimeExecuteRequest(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)
    resource_id: UUID | None = None


class RuntimeExecuteResponse(BaseModel):
    execution_id: str | None = None
    status: str
    provider: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] | None = None
    provider_ref: dict[str, Any] = Field(default_factory=dict)
    duration_ms: int | None = None


class RuntimeExecutionOut(BaseModel):
    id: UUID
    runtime_id: UUID
    resource_id: UUID | None = None
    status: str
    provider: str | None = None
    input: dict[str, Any] | None = None
    output: dict[str, Any] | None = None
    error: dict[str, Any] | None = None
    provider_ref: dict[str, Any] = Field(default_factory=dict)
    duration_ms: int | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
