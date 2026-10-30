from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Integration:
    id: UUID
    name: str
    type: str
    provider: str
    status: str
    config: dict = field(default_factory=dict)
    credential_id: UUID | None = None
    last_sync_at: datetime | None = None
    created_at: datetime | None = None
