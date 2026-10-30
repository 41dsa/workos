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
    has_api_key: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RuntimeUpdateRequest(BaseModel):
    endpoint: str | None = None
    api_key: str | None = Field(default=None, description="写入 auth_config.api_key；空字符串表示清除")
    status: str | None = Field(default=None, pattern="^(active|disconnected|paused)$")
    name: str | None = Field(default=None, min_length=1, max_length=200)


class RuntimeExecuteRequest(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class RuntimeExecuteResponse(BaseModel):
    status: str
    provider: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] | None = None
    duration_ms: int | None = None
