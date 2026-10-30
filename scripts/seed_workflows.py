"""Seed supplier-delay workflow, subscription, and demo event."""

from __future__ import annotations

import uuid

from infrastructure.db.models.workflow import (
    EventSubscriptionModel,
    WorkflowModel,
)
from infrastructure.db.session import SessionLocal
from scripts import seed_agent_platform as agent_seed
from scripts import seed_identity as identity_seed
from services.event_engine.service import EventEngine

WORKFLOW_SUPPLIER_RISK_ID = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbb01")
SUBSCRIPTION_SUPPLIER_DELAY_ID = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbb02")
SCM_AGENT_ID = agent_seed.AGENT_DEFS[2]["id"]


def seed() -> None:
    session = SessionLocal()
    try:
        existing_workflow = session.get(WorkflowModel, WORKFLOW_SUPPLIER_RISK_ID)
        if existing_workflow is None:
            session.add(
                WorkflowModel(
                    id=WORKFLOW_SUPPLIER_RISK_ID,
                    name="供应链延期风险处置",
                    code="supplier-delay-risk",
                    description="ERP 供应商延期事件 → 供应链 Agent 研判 → 通知采购",
                    trigger_type="event",
                    trigger_config={"event_type": "erp.supplier.delayed"},
                    definition={
                        "steps": [
                            {
                                "id": "step_1",
                                "title": "供应链风险研判",
                                "type": "agent_task",
                                "agent_code": "scm-agent",
                                "task_title": "处理供应商延期风险",
                                "risk_level": "R3",
                            },
                            {
                                "id": "step_2",
                                "title": "通知采购",
                                "type": "notify",
                                "channel": "inbox",
                                "message": "已通知采购关注供应商延期风险",
                            },
                        ]
                    },
                    status="active",
                    created_by=identity_seed.USERS[0]["id"],
                )
            )
            session.flush()
        else:
            existing_workflow.description = "ERP 供应商延期事件 → 供应链 Agent 研判 → 通知采购"
            existing_workflow.name = "供应链延期风险处置"

        if session.get(EventSubscriptionModel, SUBSCRIPTION_SUPPLIER_DELAY_ID) is None:
            session.add(
                EventSubscriptionModel(
                    id=SUBSCRIPTION_SUPPLIER_DELAY_ID,
                    name="ERP 供应商延期 → 供应链风险工作流",
                    event_type="erp.supplier.delayed",
                    source_filter="mock-erp",
                    workflow_id=WORKFLOW_SUPPLIER_RISK_ID,
                    agent_id=SCM_AGENT_ID,
                    enabled=True,
                    config={"demo": True},
                )
            )
        session.commit()

        engine = EventEngine(session)
        existing = engine.list_events(event_type="erp.supplier.delayed")
        if not existing:
            engine.publish(
                type="erp.supplier.delayed",
                source="mock-erp",
                subject_type="supplier",
                subject_id="SUP-A",
                payload={
                    "supplier": "Supplier A",
                    "supplier_source_id": "SUP-A",
                    "delay_days": 7,
                    "impacted_orders": ["SO-10291"],
                    "reason": "原料到货延期",
                },
                user_id=identity_seed.USERS[0]["id"],
                dispatch=True,
            )

        print("Workflow/Event seed completed.")
        print(f"workflows={len(engine._workflows.list_workflows())}")
        print(f"subscriptions={len(engine.list_subscriptions())}")
        print(f"events={len(engine.list_events())}")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
