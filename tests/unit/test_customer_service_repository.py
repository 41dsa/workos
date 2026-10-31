import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from domain.customer_service.entities import Customer, Logistics, Order
from infrastructure.db.repositories.customer_service_repository import CustomerServiceRepository
from infrastructure.db.session import SessionLocal

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://workos:workos@localhost:5433/workos",
)


def _db_available() -> bool:
    try:
        engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect() as connection:
            connection.execute(text("select 1 from customers limit 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL/customers unavailable")


def test_repository_reads_seeded_order_and_logistics() -> None:
    session = SessionLocal()
    try:
        repo = CustomerServiceRepository(session)
        order = repo.get_order_by_no("SO20261030001")
        logistics = repo.get_logistics_by_tracking_no("SF123456789")
        assert order is not None
        assert order.order_no == "SO20261030001"
        assert order.customer_no == "CUS10001"
        assert order.tracking_no == "SF123456789"
        assert logistics is not None
        assert logistics.status == "stalled"
        assert logistics.current_location == "杭州转运中心"
        assert logistics.stalled_days == 3
    finally:
        session.close()


def test_repository_upsert_and_ticket_flow() -> None:
    session = SessionLocal()
    try:
        repo = CustomerServiceRepository(session)
        suffix = uuid4().hex[:8]
        customer_no = f"CUS_TEST_{suffix}"
        order_no = f"SO_TEST_{suffix}"
        tracking_no = f"SF_TEST_{suffix}"
        ticket_no = f"TK_TEST_{suffix}"

        repo.upsert_customer(
            Customer(
                id=uuid4(),
                customer_no=customer_no,
                name="测试客户",
                tier="standard",
            )
        )
        repo.upsert_order(
            Order(
                id=uuid4(),
                order_no=order_no,
                customer_no=customer_no,
                product_name="测试商品",
                tracking_no=tracking_no,
            )
        )
        repo.upsert_logistics(
            Logistics(
                id=uuid4(),
                tracking_no=tracking_no,
                carrier="测试快递",
                status="in_transit",
                current_location="上海",
                stalled_days=0,
            )
        )
        ticket = repo.create_ticket(
            ticket_no=ticket_no,
            customer_no=customer_no,
            subject="测试工单",
            description="描述",
            order_no=order_no,
            initial_message="客户留言",
            sender_name=customer_no,
        )
        message = repo.add_ticket_reply(
            ticket_no=ticket_no,
            content="客服回复",
            sender_type="agent",
            sender_name="agent",
        )
        session.commit()

        assert ticket.ticket_no == ticket_no
        assert len(ticket.messages) == 1
        assert message.content == "客服回复"
        reloaded = repo.get_ticket_by_no(ticket_no)
        assert reloaded is not None
        assert len(reloaded.messages) == 2
        assert reloaded.status == "pending_customer"
    finally:
        session.close()
