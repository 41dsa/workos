from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class KnowledgeSpaceCreateRequest(BaseModel):
    name: str
    description: str | None = None
    visibility: str = "internal"


class KnowledgeSpaceOut(BaseModel):
    id: UUID
    name: str
    description: str | None = None
    visibility: str
    document_count: int = 0
    created_at: datetime | None = None


class DocumentCreateRequest(BaseModel):
    name: str
    content: str
    source_type: str | None = "manual"
    source_uri: str | None = None
    mime_type: str | None = "text/plain"
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentOut(BaseModel):
    id: UUID
    knowledge_space_id: UUID
    name: str
    status: str
    source_type: str | None = None
    source_uri: str | None = None
    mime_type: str | None = None
    size_bytes: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class KnowledgeSearchRequest(BaseModel):
    query: str
    limit: int = 5
    mode: str = "hybrid"


class SearchHitOut(BaseModel):
    document_id: UUID
    knowledge_space_id: UUID
    chunk_id: UUID
    content: str
    score: float
    method: str
    document_name: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ContextBuildRequest(BaseModel):
    query: str | None = None
    agent_id: UUID | None = None
    task_id: UUID | None = None
    conversation: dict[str, Any] | None = None
