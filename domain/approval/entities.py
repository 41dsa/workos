from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Approval:
    id: UUID
    task_id: UUID
    action_type: str
    risk_level: str
    reason: str
    proposed_action: dict
    status: str = "pending"
    execution_id: UUID | None = None
    impact: dict | None = None
    approver_id: UUID | None = None
    comment: str | None = None
    created_at: datetime | None = None
    decided_at: datetime | None = None
    task_title: str | None = None
    evidence: dict = field(default_factory=dict)
