"""Seed customer-service relational data + WorkOS Tool registry entries."""

from __future__ import annotations

import uuid

from infrastructure.db.models.tool import ToolModel, ToolVersionModel
from infrastructure.db.session import SessionLocal
from domain.customer_service.entities import Customer, Logistics, Order
from infrastructure.db.repositories.customer_service_repository import CustomerServiceRepository

CUSTOMER_ID = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0001")
ORDER_ID = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0002")
LOGISTICS_ID = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0003")

CS_TOOLS = [
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1001"),
        "Query Customer",
        "query_customer",
        "R1",
        {"customer_no": {"type": "string"}},
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1002"),
        "Query Order",
        "query_order",
        "R1",
        {"order_no": {"type": "string"}},
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1003"),
        "Query Logistics",
        "query_logistics",
        "R1",
        {"tracking_no": {"type": "string"}},
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1004"),
        "Create Ticket",
        "create_ticket",
        "R3",
        {
            "customer_no": {"type": "string"},
            "subject": {"type": "string"},
            "order_no": {"type": "string"},
            "description": {"type": "string"},
        },
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1005"),
        "Reply Customer",
        "reply_customer",
        "R4",
        {
            "ticket_no": {"type": "string"},
            "content": {"type": "string"},
        },
    ),
]


def _ensure_tool(
    session,
    *,
    tool_id: uuid.UUID,
    name: str,
    code: str,
    risk_level: str,
    properties: dict,
) -> None:
    if session.get(ToolModel, tool_id) is not None:
        return
    input_schema = {"type": "object", "properties": properties}
    session.add(
        ToolModel(
            id=tool_id,
            name=name,
            code=code,
            type="api",
            description=f"Customer service tool {code} (via Business Service)",
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=f"workos://customer-service/{code}",
            risk_level=risk_level,
            timeout_ms=30000,
            retry_policy={"max_attempts": 3, "backoff": "exponential"},
            enabled=True,
            version=1,
        )
    )
    session.flush()
    session.add(
        ToolVersionModel(
            id=uuid.uuid4(),
            tool_id=tool_id,
            version=1,
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=f"workos://customer-service/{code}",
            config={"layer": "customer_service"},
            status="published",
        )
    )


def seed() -> None:
    session = SessionLocal()
    try:
        repo = CustomerServiceRepository(session)
        repo.upsert_customer(
            Customer(
                id=CUSTOMER_ID,
                customer_no="CUS10001",
                name="张三",
                tier="VIP",
                phone="13800001111",
                email="zhangsan@example.com",
                status="active",
                data={"source": "cs-seed"},
            )
        )
        repo.upsert_order(
            Order(
                id=ORDER_ID,
                order_no="SO20261030001",
                customer_no="CUS10001",
                product_name="智能电热水壶 X100",
                tracking_no="SF123456789",
                status="shipping",
                data={"qty": 1},
            )
        )
        repo.upsert_logistics(
            Logistics(
                id=LOGISTICS_ID,
                tracking_no="SF123456789",
                carrier="顺丰速运",
                status="stalled",
                current_location="杭州转运中心",
                stalled_days=3,
                data={"last_event": "滞留"},
            )
        )

        for tool_id, name, code, risk, properties in CS_TOOLS:
            _ensure_tool(
                session,
                tool_id=tool_id,
                name=name,
                code=code,
                risk_level=risk,
                properties=properties,
            )

        session.commit()
        print("Customer service seed completed: CUS10001 / SO20261030001 / SF123456789 + 5 tools")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
