from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class BusinessObjectOut(BaseModel):
    id: UUID
    object_type: str
    name: str | None = None
    source_system: str | None = None
    source_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    owner_id: UUID | None = None
    organization_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class BusinessObjectRelationOut(BaseModel):
    relation_type: str
    target: BusinessObjectOut


class IntegrationCreateRequest(BaseModel):
    name: str
    type: str
    provider: str
    config: dict[str, Any] = Field(default_factory=dict)
    credential_id: UUID | None = None
    status: str = "disconnected"


class IntegrationUpdateRequest(BaseModel):
    name: str | None = None
    config: dict[str, Any] | None = None
    status: str | None = None
    credential_id: UUID | None = None


class IntegrationOut(BaseModel):
    id: UUID
    name: str
    type: str
    provider: str
    status: str
    config: dict[str, Any] = Field(default_factory=dict)
    credential_id: UUID | None = None
    last_sync_at: datetime | None = None
    created_at: datetime | None = None
