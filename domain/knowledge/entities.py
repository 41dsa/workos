from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class KnowledgeSpace:
    id: UUID
    name: str
    visibility: str
    description: str | None = None
    permission_policy_id: UUID | None = None
    document_count: int = 0
    created_at: datetime | None = None


@dataclass(slots=True)
class Document:
    id: UUID
    knowledge_space_id: UUID
    name: str
    status: str
    source_type: str | None = None
    source_uri: str | None = None
    mime_type: str | None = None
    size_bytes: int | None = None
    metadata: dict = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class SearchHit:
    document_id: UUID
    knowledge_space_id: UUID
    chunk_id: UUID
    content: str
    score: float
    method: str
    document_name: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass(slots=True)
class Memory:
    id: UUID
    scope: str
    content: str
    user_id: UUID | None = None
    agent_id: UUID | None = None
    metadata: dict = field(default_factory=dict)
    importance: float | None = None
    expires_at: datetime | None = None
    created_at: datetime | None = None
