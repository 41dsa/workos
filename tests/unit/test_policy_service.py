from domain.policy.entities import RiskLevel
from services.policy_service.service import PolicyService


class _EmptyResult:
    def all(self):
        return []


class _EmptySession:
    def scalars(self, _statement):  # noqa: ANN001
        return _EmptyResult()


def test_evaluate_risk_defaults() -> None:
    service = PolicyService(_EmptySession())  # type: ignore[arg-type]
    r1 = service.evaluate_risk(action_type="ERP.getInventory", risk_level=RiskLevel.R1)
    assert r1.requires_approval is False
    r4 = service.evaluate_risk(action_type="CRM.sendMessage", risk_level="R4")
    assert r4.requires_approval is True
    r5 = service.evaluate_risk(action_type="payment", risk_level=RiskLevel.R5)
    assert r5.requires_approval is True
