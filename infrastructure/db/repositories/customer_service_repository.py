from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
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
