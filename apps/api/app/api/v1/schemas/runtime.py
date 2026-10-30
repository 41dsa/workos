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
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RuntimeExecuteRequest(BaseModel):
    input: dict[str, Any] = Field(default_factory=dict)
    context: dict[str, Any] = Field(default_factory=dict)


class RuntimeExecuteResponse(BaseModel):
    status: str
    provider: str | None = None
    output: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] | None = None
    duration_ms: int | None = None
