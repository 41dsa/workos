from __future__ import annotations

from collections import defaultdict
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from domain.customer_service.entities import (
    Customer,
    Logistics,
    Order,
    Ticket,
    TicketMessage,
)
from infrastructure.db.models.customer_service import (
    CustomerModel,
    LogisticsModel,
    OrderModel,
    TicketMessageModel,
    TicketModel,
)


def _customer(model: CustomerModel) -> Customer:
    return Customer(
        id=model.id,
        customer_no=model.customer_no,
        name=model.name,
        tier=model.tier,
        phone=model.phone,
        email=model.email,
        status=model.status,
        data=model.data or {},
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _order(model: OrderModel) -> Order:
    return Order(
        id=model.id,
        order_no=model.order_no,
        customer_no=model.customer_no,
        product_name=model.product_name,
        tracking_no=model.tracking_no,
        status=model.status,
        data=model.data or {},
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _logistics(model: LogisticsModel) -> Logistics:
    return Logistics(
        id=model.id,
        tracking_no=model.tracking_no,
        carrier=model.carrier,
        status=model.status,
        current_location=model.current_location,
        stalled_days=model.stalled_days,
        data=model.data or {},
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _message(model: TicketMessageModel) -> TicketMessage:
    return TicketMessage(
        id=model.id,
        ticket_no=model.ticket_no,
        sender_type=model.sender_type,
        sender_name=model.sender_name,
        content=model.content,
        data=model.data or {},
        created_at=model.created_at,
    )


def _ticket(model: TicketModel, messages: list[TicketMessageModel] | None = None) -> Ticket:
    return Ticket(
        id=model.id,
        ticket_no=model.ticket_no,
        customer_no=model.customer_no,
        order_no=model.order_no,
        subject=model.subject,
        description=model.description,
        status=model.status,
        category=model.category,
        data=model.data or {},
        messages=[_message(item) for item in (messages or [])],
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


class CustomerServiceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_customer_by_no(self, customer_no: str) -> Customer | None:
        model = self._session.scalar(
            select(CustomerModel).where(CustomerModel.customer_no == customer_no)
        )
        return _customer(model) if model else None

    def get_order_by_no(self, order_no: str) -> Order | None:
        model = self._session.scalar(select(OrderModel).where(OrderModel.order_no == order_no))
        return _order(model) if model else None

    def get_logistics_by_tracking_no(self, tracking_no: str) -> Logistics | None:
        model = self._session.scalar(
            select(LogisticsModel).where(LogisticsModel.tracking_no == tracking_no)
        )
        return _logistics(model) if model else None

    def get_ticket_by_no(self, ticket_no: str, *, with_messages: bool = True) -> Ticket | None:
        model = self._session.scalar(select(TicketModel).where(TicketModel.ticket_no == ticket_no))
        if model is None:
            return None
        messages: list[TicketMessageModel] = []
        if with_messages:
            messages = list(
                self._session.scalars(
                    select(TicketMessageModel)
                    .where(TicketMessageModel.ticket_no == ticket_no)
                    .order_by(TicketMessageModel.created_at.asc())
                ).all()
            )
        return _ticket(model, messages)

    def create_ticket(
        self,
        *,
        ticket_no: str,
        customer_no: str,
        subject: str,
        description: str | None = None,
        order_no: str | None = None,
        category: str | None = None,
        data: dict | None = None,
        initial_message: str | None = None,
        sender_name: str | None = None,
    ) -> Ticket:
        model = TicketModel(
            id=uuid4(),
            ticket_no=ticket_no,
            customer_no=customer_no,
            order_no=order_no,
            subject=subject,
            description=description,
            status="open",
            category=category,
            data=data or {},
        )
        self._session.add(model)
        self._session.flush()
        if initial_message:
            self._session.add(
                TicketMessageModel(
                    id=uuid4(),
                    ticket_no=ticket_no,
                    sender_type="customer",
                    sender_name=sender_name,
                    content=initial_message,
                    data={},
                )
            )
            self._session.flush()
        created = self.get_ticket_by_no(ticket_no)
        assert created is not None
        return created

    def add_ticket_reply(
        self,
        *,
        ticket_no: str,
        content: str,
        sender_type: str = "agent",
        sender_name: str | None = None,
        data: dict | None = None,
    ) -> TicketMessage:
        ticket = self._session.scalar(select(TicketModel).where(TicketModel.ticket_no == ticket_no))
        if ticket is None:
            raise KeyError(ticket_no)
        model = TicketMessageModel(
            id=uuid4(),
            ticket_no=ticket_no,
            sender_type=sender_type,
            sender_name=sender_name,
            content=content,
            data=data or {},
        )
        self._session.add(model)
        ticket.status = "pending_customer" if sender_type == "agent" else ticket.status
        self._session.flush()
        return _message(model)

    def upsert_customer(self, customer: Customer) -> Customer:
        model = self._session.scalar(
            select(CustomerModel).where(CustomerModel.customer_no == customer.customer_no)
        )
        if model is None:
            model = CustomerModel(id=customer.id or uuid4())
            self._session.add(model)
        model.customer_no = customer.customer_no
        model.name = customer.name
        model.tier = customer.tier
        model.phone = customer.phone
        model.email = customer.email
        model.status = customer.status
        model.data = customer.data or {}
        self._session.flush()
        return _customer(model)

    def upsert_order(self, order: Order) -> Order:
        model = self._session.scalar(select(OrderModel).where(OrderModel.order_no == order.order_no))
        if model is None:
            model = OrderModel(id=order.id or uuid4())
            self._session.add(model)
        model.order_no = order.order_no
        model.customer_no = order.customer_no
        model.product_name = order.product_name
        model.tracking_no = order.tracking_no
        model.status = order.status
        model.data = order.data or {}
        self._session.flush()
        return _order(model)

    def upsert_logistics(self, logistics: Logistics) -> Logistics:
        model = self._session.scalar(
            select(LogisticsModel).where(LogisticsModel.tracking_no == logistics.tracking_no)
        )
        if model is None:
            model = LogisticsModel(id=logistics.id or uuid4())
            self._session.add(model)
        model.tracking_no = logistics.tracking_no
        model.carrier = logistics.carrier
        model.status = logistics.status
        model.current_location = logistics.current_location
        model.stalled_days = logistics.stalled_days
        model.data = logistics.data or {}
        self._session.flush()
        return _logistics(model)

    def order_statistics(self) -> dict:
        total = int(self._session.scalar(select(func.count()).select_from(OrderModel)) or 0)
        by_status_rows = self._session.execute(
            select(OrderModel.status, func.count())
            .group_by(OrderModel.status)
            .order_by(func.count().desc())
        ).all()
        by_product_rows = self._session.execute(
            select(OrderModel.product_name, func.count())
            .group_by(OrderModel.product_name)
            .order_by(func.count().desc())
        ).all()
        return {
            "total_orders": total,
            "by_status": [{"status": status, "count": int(count)} for status, count in by_status_rows],
            "by_product": [
                {"product_name": product_name, "count": int(count)}
                for product_name, count in by_product_rows
            ],
        }

    def sales_summary(self) -> dict:
        orders = list(self._session.scalars(select(OrderModel)).all())
        total_amount = 0.0
        total_qty = 0
        by_product: dict[str, dict] = defaultdict(lambda: {"product_name": "", "order_count": 0, "qty": 0, "amount": 0.0})
        for order in orders:
            data = order.data or {}
            amount = float(data.get("amount") or 0)
            qty = int(data.get("qty") or 1)
            total_amount += amount
            total_qty += qty
            bucket = by_product[order.product_name]
            bucket["product_name"] = order.product_name
            bucket["order_count"] += 1
            bucket["qty"] += qty
            bucket["amount"] += amount
        products = sorted(by_product.values(), key=lambda item: item["amount"], reverse=True)
        return {
            "currency": "CNY",
            "order_count": len(orders),
            "total_qty": total_qty,
            "total_amount": round(total_amount, 2),
            "by_product": [
                {
                    "product_name": item["product_name"],
                    "order_count": item["order_count"],
                    "qty": item["qty"],
                    "amount": round(float(item["amount"]), 2),
                }
                for item in products
            ],
        }

    def ticket_statistics(self) -> dict:
        total = int(self._session.scalar(select(func.count()).select_from(TicketModel)) or 0)
        by_status_rows = self._session.execute(
            select(TicketModel.status, func.count())
            .group_by(TicketModel.status)
            .order_by(func.count().desc())
        ).all()
        category_label = func.coalesce(TicketModel.category, "uncategorized").label("category_label")
        by_category_rows = self._session.execute(
            select(category_label, func.count())
            .group_by(category_label)
            .order_by(func.count().desc())
        ).all()
        open_like = int(
            self._session.scalar(
                select(func.count()).select_from(TicketModel).where(
                    TicketModel.status.in_(["open", "pending_customer", "in_progress"])
                )
            )
            or 0
        )
        return {
            "total_tickets": total,
            "open_like": open_like,
            "by_status": [{"status": status, "count": int(count)} for status, count in by_status_rows],
            "by_category": [
                {"category": category, "count": int(count)} for category, count in by_category_rows
            ],
        }

    def logistics_statistics(self) -> dict:
        total = int(self._session.scalar(select(func.count()).select_from(LogisticsModel)) or 0)
        by_status_rows = self._session.execute(
            select(LogisticsModel.status, func.count())
            .group_by(LogisticsModel.status)
            .order_by(func.count().desc())
        ).all()
        stalled = int(
            self._session.scalar(
                select(func.count())
                .select_from(LogisticsModel)
                .where(LogisticsModel.stalled_days > 0)
            )
            or 0
        )
        avg_stalled = self._session.scalar(
            select(func.avg(LogisticsModel.stalled_days)).where(LogisticsModel.stalled_days > 0)
        )
        return {
            "total_shipments": total,
            "stalled_count": stalled,
            "avg_stalled_days": round(float(avg_stalled or 0), 2),
            "by_status": [{"status": status, "count": int(count)} for status, count in by_status_rows],
        }

    def customer_statistics(self) -> dict:
        total = int(self._session.scalar(select(func.count()).select_from(CustomerModel)) or 0)
        by_tier_rows = self._session.execute(
            select(CustomerModel.tier, func.count())
            .group_by(CustomerModel.tier)
            .order_by(func.count().desc())
        ).all()
        by_status_rows = self._session.execute(
            select(CustomerModel.status, func.count())
            .group_by(CustomerModel.status)
            .order_by(func.count().desc())
        ).all()
        return {
            "total_customers": total,
            "by_tier": [{"tier": tier, "count": int(count)} for tier, count in by_tier_rows],
            "by_status": [{"status": status, "count": int(count)} for status, count in by_status_rows],
        }
