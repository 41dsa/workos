from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Skill:
    id: UUID
    name: str
    code: str
    input_schema: dict
    output_schema: dict
    risk_level: str
    status: str
    current_version: int
    description: str | None = None
    tool_ids: list[UUID] = field(default_factory=list)
    created_at: datetime | None = None
