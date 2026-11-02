"""Seed customer-service relational data + CS / analytics Tool registry entries."""

from __future__ import annotations

import uuid

from sqlalchemy import select

from domain.customer_service.entities import Customer, Logistics, Order
from infrastructure.db.models.agent import AgentModel, AgentToolModel
from infrastructure.db.models.tool import ToolModel, ToolVersionModel
from infrastructure.db.repositories.customer_service_repository import CustomerServiceRepository
from infrastructure.db.session import SessionLocal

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
        "customer_service",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1002"),
        "Query Order",
        "query_order",
        "R1",
        {"order_no": {"type": "string"}},
        "customer_service",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc1003"),
        "Query Logistics",
        "query_logistics",
        "R1",
        {"tracking_no": {"type": "string"}},
        "customer_service",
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
        "customer_service",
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
        "customer_service",
    ),
]

ANALYTICS_TOOLS = [
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc2001"),
        "Query Order Statistics",
        "query_order_statistics",
        "R1",
        {},
        "analytics",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc2002"),
        "Query Sales Summary",
        "query_sales_summary",
        "R1",
        {},
        "analytics",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc2003"),
        "Query Ticket Statistics",
        "query_ticket_statistics",
        "R1",
        {},
        "analytics",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc2004"),
        "Query Logistics Statistics",
        "query_logistics_statistics",
        "R1",
        {},
        "analytics",
    ),
    (
        uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc2005"),
        "Query Customer Statistics",
        "query_customer_statistics",
        "R1",
        {},
        "analytics",
    ),
]

DATA_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888810")
CS_AGENT_ID = uuid.UUID("88888888-8888-8888-8888-888888888802")


def _ensure_tool(
    session,
    *,
    tool_id: uuid.UUID,
    name: str,
    code: str,
    risk_level: str,
    properties: dict,
    layer: str,
) -> None:
    existing = session.get(ToolModel, tool_id)
    input_schema = {"type": "object", "properties": properties}
    endpoint = f"workos://{layer}/{code}"
    if existing is not None:
        existing.name = name
        existing.code = code
        existing.endpoint = endpoint
        existing.risk_level = risk_level
        existing.input_schema = input_schema
        existing.enabled = True
        return
    session.add(
        ToolModel(
            id=tool_id,
            name=name,
            code=code,
            type="api",
            description=f"{layer} tool {code} (via Business Service)",
            input_schema=input_schema,
            output_schema={"type": "object"},
            endpoint=endpoint,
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
            endpoint=endpoint,
            config={"layer": layer},
            status="published",
        )
    )


def _ensure_agent_tool(session, *, agent_id: uuid.UUID, tool_id: uuid.UUID) -> None:
    existing = session.scalar(
        select(AgentToolModel).where(
            AgentToolModel.agent_id == agent_id,
            AgentToolModel.tool_id == tool_id,
        )
    )
    if existing is not None:
        return
    session.add(
        AgentToolModel(
            id=uuid.uuid4(),
            agent_id=agent_id,
            tool_id=tool_id,
        )
    )


def _seed_sample_rows(repo: CustomerServiceRepository) -> None:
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
    repo.upsert_customer(
        Customer(
            id=uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0011"),
            customer_no="CUS10002",
            name="李四",
            tier="standard",
            phone="13800002222",
            email="lisi@example.com",
            status="active",
            data={"source": "cs-seed"},
        )
    )
    repo.upsert_customer(
        Customer(
            id=uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0012"),
            customer_no="CUS10003",
            name="王五",
            tier="standard",
            phone="13800003333",
            email="wangwu@example.com",
            status="active",
            data={"source": "cs-seed"},
        )
    )

    # Extra demo customers for richer CS / analytics panels
    repo.upsert_customer(
        Customer(
            id=uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0013"),
            customer_no="CUS10004",
            name="赵六",
            tier="VIP",
            phone="13800004444",
            email="zhaoliu@example.com",
            status="active",
            data={"source": "cs-seed", "city": "深圳"},
        )
    )
    repo.upsert_customer(
        Customer(
            id=uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0014"),
            customer_no="CUS10005",
            name="钱七",
            tier="standard",
            phone="13800005555",
            email="qianqi@example.com",
            status="active",
            data={"source": "cs-seed", "city": "成都"},
        )
    )

    samples = [
        (
            ORDER_ID,
            "SO20261030001",
            "CUS10001",
            "智能电热水壶 X100",
            "SF123456789",
            "shipping",
            {"qty": 1, "unit_price": 299, "amount": 299},
            LOGISTICS_ID,
            "顺丰速运",
            "stalled",
            "杭州转运中心",
            3,
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0004"),
            "SO20261030002",
            "CUS10002",
            "智能电热水壶 X100",
            "SF123456790",
            "delivered",
            {"qty": 2, "unit_price": 299, "amount": 598},
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0005"),
            "顺丰速运",
            "delivered",
            "上海浦东",
            0,
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0006"),
            "SO20261030003",
            "CUS10003",
            "Enterprise Suite",
            "YT987654321",
            "shipping",
            {"qty": 1, "unit_price": 12800, "amount": 12800},
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0007"),
            "圆通速递",
            "in_transit",
            "南京分拨",
            0,
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0008"),
            "SO20261030004",
            "CUS10001",
            "ProMax 8",
            "YT987654322",
            "created",
            {"qty": 3, "unit_price": 4599, "amount": 13797},
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0009"),
            "圆通速递",
            "stalled",
            "广州转运中心",
            5,
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0015"),
            "SO20261030005",
            "CUS10004",
            "冰丝短袖 T恤",
            "SF123456791",
            "shipping",
            {"qty": 10, "unit_price": 89, "amount": 890},
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0016"),
            "顺丰速运",
            "in_transit",
            "深圳宝安",
            0,
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0017"),
            "SO20261030006",
            "CUS10005",
            "冰丝短袖 T恤",
            "YT987654323",
            "shipping",
            {"qty": 5, "unit_price": 89, "amount": 445},
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0018"),
            "圆通速递",
            "stalled",
            "成都双流",
            4,
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0019"),
            "SO20261030007",
            "CUS10002",
            "X200 智能音箱",
            "JD555666777",
            "delivered",
            {"qty": 1, "unit_price": 699, "amount": 699},
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0020"),
            "京东物流",
            "delivered",
            "北京朝阳",
            0,
        ),
    ]
    for (
        order_id,
        order_no,
        customer_no,
        product_name,
        tracking_no,
        order_status,
        data,
        logistics_id,
        carrier,
        logistics_status,
        location,
        stalled_days,
    ) in samples:
        repo.upsert_order(
            Order(
                id=order_id,
                order_no=order_no,
                customer_no=customer_no,
                product_name=product_name,
                tracking_no=tracking_no,
                status=order_status,
                data=data,
            )
        )
        repo.upsert_logistics(
            Logistics(
                id=logistics_id,
                tracking_no=tracking_no,
                carrier=carrier,
                status=logistics_status,
                current_location=location,
                stalled_days=stalled_days,
                data={"last_event": logistics_status},
            )
        )

    from infrastructure.db.models.customer_service import TicketModel

    session = repo._session  # noqa: SLF001 — seed only
    ticket_seeds = [
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0101"),
            "TK202610310001",
            "CUS10001",
            "SO20261030001",
            "物流滞留投诉",
            "包裹在杭州转运中心滞留 3 天，运单 SF123456789",
            "open",
            "logistics",
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0102"),
            "TK202610310002",
            "CUS10005",
            "SO20261030006",
            "冰丝短袖物流延误",
            "成都双流滞留 4 天，运单 YT987654323",
            "open",
            "logistics",
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0103"),
            "TK202610310003",
            "CUS10004",
            "SO20261030005",
            "尺码咨询",
            "冰丝短袖是否偏小，能否换货",
            "open",
            "product",
        ),
        (
            uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccc0104"),
            "TK202610310004",
            "CUS10002",
            "SO20261030002",
            "已签收确认",
            "热水壶已收到，服务满意",
            "closed",
            "general",
        ),
    ]
    for ticket_id, ticket_no, customer_no, order_no, subject, description, status, category in ticket_seeds:
        if repo.get_ticket_by_no(ticket_no) is not None:
            continue
        session.add(
            TicketModel(
                id=ticket_id,
                ticket_no=ticket_no,
                customer_no=customer_no,
                order_no=order_no,
                subject=subject,
                description=description,
                status=status,
                category=category,
                data={"source": "cs-seed"},
            )
        )
    session.flush()


def seed() -> None:
    session = SessionLocal()
    try:
        repo = CustomerServiceRepository(session)
        _seed_sample_rows(repo)

        for tool_id, name, code, risk, properties, layer in [*CS_TOOLS, *ANALYTICS_TOOLS]:
            _ensure_tool(
                session,
                tool_id=tool_id,
                name=name,
                code=code,
                risk_level=risk,
                properties=properties,
                layer=layer,
            )

        data_agent = session.get(AgentModel, DATA_AGENT_ID) or session.scalar(
            select(AgentModel).where(AgentModel.code == "data-agent")
        )
        if data_agent is not None:
            for tool_id, *_rest in ANALYTICS_TOOLS:
                _ensure_agent_tool(session, agent_id=data_agent.id, tool_id=tool_id)

        cs_agent = session.get(AgentModel, CS_AGENT_ID) or session.scalar(
            select(AgentModel).where(AgentModel.code == "customer-service-agent")
        )
        if cs_agent is not None:
            for tool_id, *_rest in CS_TOOLS:
                _ensure_agent_tool(session, agent_id=cs_agent.id, tool_id=tool_id)

        session.commit()
        print(
            "Customer service seed completed: CUS10001-005 / 7 orders / tickets + analytics+CS tools"
        )
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
