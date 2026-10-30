from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Tool:
    id: UUID
    name: str
    code: str
    type: str
    input_schema: dict
    output_schema: dict
    risk_level: str
    timeout_ms: int
    retry_policy: dict
    enabled: bool
    version: int
    description: str | None = None
    endpoint: str | None = None
    credential_id: UUID | None = None
    created_at: datetime | None = None
