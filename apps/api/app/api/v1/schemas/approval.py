from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class ApprovalOut(BaseModel):
    id: UUID
    task_id: UUID
    execution_id: UUID | None = None
    action_type: str
    risk_level: str
    reason: str
    proposed_action: dict
    impact: dict | None = None
    status: str
    approver_id: UUID | None = None
    comment: str | None = None
    created_at: datetime | None = None
    decided_at: datetime | None = None
    task_title: str | None = None


class ApprovalDecisionRequest(BaseModel):
    comment: str | None = None


class ApprovalModifyRequest(BaseModel):
    proposed_action: dict
    comment: str | None = None


class ApprovalDelegateRequest(BaseModel):
    to_user_id: UUID
    comment: str | None = None


class PolicyOut(BaseModel):
    id: UUID
    name: str
    type: str
    rules: dict
    enabled: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None
