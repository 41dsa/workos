from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.policy.entities import PolicyDecision, RiskDecision, RiskLevel
from infrastructure.db.models.policy import PolicyModel

DEFAULT_APPROVAL_LEVELS = {RiskLevel.R4, RiskLevel.R5}
AUTO_LEVELS = {RiskLevel.R0, RiskLevel.R1, RiskLevel.R2}


class PolicyService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_enabled(self, policy_type: str | None = None) -> list[PolicyModel]:
        statement = select(PolicyModel).where(PolicyModel.enabled.is_(True))
        if policy_type:
            statement = statement.where(PolicyModel.type == policy_type)
        return list(self._session.scalars(statement).all())

    def evaluate_risk(self, *, action_type: str, risk_level: str | RiskLevel) -> RiskDecision:
        level = RiskLevel(str(risk_level))
        policies = self.list_enabled("risk") + self.list_enabled("approval")
        matched_ids: list[UUID] = []
        force_approval = False
        reason_parts = [f"动作 {action_type} 风险等级 {level.value}"]

        for policy in policies:
            rules = policy.rules or {}
            levels = {str(item) for item in rules.get("require_approval_levels", [])}
            actions = {str(item) for item in rules.get("require_approval_actions", [])}
            if level.value in levels or action_type in actions:
                force_approval = True
                matched_ids.append(policy.id)
                reason_parts.append(f"命中策略 {policy.name}")

        if not matched_ids:
            # Built-in baseline when no DB policy matched.
            force_approval = level in DEFAULT_APPROVAL_LEVELS
            if level in AUTO_LEVELS:
                reason_parts.append("默认自动执行")
            elif level == RiskLevel.R3:
                reason_parts.append("默认权限检查后可执行（Stage5 审批策略未强制）")
            else:
                reason_parts.append("默认需要人工审批")

        return RiskDecision(
            risk_level=level,
            requires_approval=force_approval,
            reason="；".join(reason_parts),
            policy_ids=matched_ids,
        )

    def require_approval(self, risk_decision: RiskDecision) -> bool:
        return risk_decision.requires_approval

    def check_permission(
        self,
        *,
        has_user_permission: bool,
        resource: str,
        action: str,
    ) -> PolicyDecision:
        if has_user_permission:
            return PolicyDecision(allowed=True, reason=f"允许 {resource}:{action}")
        return PolicyDecision(allowed=False, reason=f"拒绝 {resource}:{action}")
