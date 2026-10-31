import os

import pytest
from sqlalchemy import create_engine, text

from adapters.enterprise.mock_tools import execute_mock_tool
from infrastructure.db.session import SessionLocal
from services.customer_service.tools import execute_customer_service_tool

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://workos:workos@localhost:5433/workos",
)


def _db_available() -> bool:
    try:
        engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect() as connection:
            connection.execute(text("select 1 from orders where order_no = 'SO20261030001'"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL/CS seed unavailable")


def test_query_order_tool_returns_pg_data() -> None:
    session = SessionLocal()
    try:
        result = execute_customer_service_tool(
            "query_order",
            {"order_no": "SO20261030001"},
            session=session,
        )
        assert result["order_id"] == "SO20261030001"
        assert result["customer_id"] == "CUS10001"
        assert result["tracking_no"] == "SF123456789"
        assert result["ok"] is True
    finally:
        session.close()


def test_query_logistics_tool_returns_pg_data() -> None:
    session = SessionLocal()
    try:
        result = execute_customer_service_tool(
            "query_logistics",
            {"tracking_no": "SF123456789"},
            session=session,
        )
        assert result["tracking_no"] == "SF123456789"
        assert result["status"] == "stalled"
        assert result["current_location"] == "杭州转运中心"
        assert result["stalled_days"] == 3
    finally:
        session.close()


def test_mock_tools_facade_routes_cs_tools() -> None:
    session = SessionLocal()
    try:
        order = execute_mock_tool("query_order", {"order_no": "SO20261030001"}, session=session)
        logistics = execute_mock_tool(
            "query_logistics",
            {"tracking_no": "SF123456789"},
            session=session,
        )
        assert order["order_id"] == "SO20261030001"
        assert logistics["stalled_days"] == 3
    finally:
        session.close()


def test_create_ticket_and_reply_customer_tools() -> None:
    session = SessionLocal()
    try:
        created = execute_customer_service_tool(
            "create_ticket",
            {
                "customer_no": "CUS10001",
                "subject": "物流滞留投诉",
                "order_no": "SO20261030001",
                "description": "包裹在杭州转运中心滞留3天",
                "initial_message": "请尽快处理",
            },
            session=session,
        )
        assert created["ok"] is True
        ticket_no = created["ticket_no"]
        assert ticket_no.startswith("TK")

        replied = execute_customer_service_tool(
            "reply_customer",
            {
                "ticket_no": ticket_no,
                "content": "已联系顺丰加急，预计明日送达。",
                "sender_name": "CS Bot",
            },
            session=session,
        )
        assert replied["ok"] is True
        assert replied["message"]["content"].startswith("已联系顺丰")
        assert replied["ticket"]["status"] == "pending_customer"
    finally:
        session.close()
