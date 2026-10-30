from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID


class RiskLevel(StrEnum):
    R0 = "R0"
    R1 = "R1"
    R2 = "R2"
    R3 = "R3"
    R4 = "R4"
    R5 = "R5"


@dataclass(slots=True)
class RiskDecision:
    risk_level: RiskLevel
    requires_approval: bool
    reason: str
    policy_ids: list[UUID] = field(default_factory=list)


@dataclass(slots=True)
class PolicyDecision:
    allowed: bool
    reason: str
    policy_ids: list[UUID] = field(default_factory=list)
