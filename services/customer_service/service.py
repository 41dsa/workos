from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import NotFoundError, ValidationFailedError
from domain.customer_service.entities import Customer, Logistics, Order, Ticket, TicketMessage
from infrastructure.db.repositories.customer_service_repository import CustomerServiceRepository


class CustomerServiceService:
    """Business service for CS tables. Tools and API must call this — never the DB directly."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = CustomerServiceRepository(session)

    def get_customer(self, customer_no: str) -> dict:
        customer = self._repo.get_customer_by_no(customer_no)
        if customer is None:
            raise NotFoundError(f"客户不存在: {customer_no}")
        return self._customer_payload(customer)

    def get_order(self, order_no: str) -> dict:
        order = self._repo.get_order_by_no(order_no)
        if order is None:
            raise NotFoundError(f"订单不存在: {order_no}")
        return self._order_payload(order)

    def get_logistics(self, tracking_no: str) -> dict:
        logistics = self._repo.get_logistics_by_tracking_no(tracking_no)
        if logistics is None:
            raise NotFoundError(f"物流不存在: {tracking_no}")
        return self._logistics_payload(logistics)

    def get_ticket(self, ticket_no: str) -> dict:
        ticket = self._repo.get_ticket_by_no(ticket_no)
        if ticket is None:
            raise NotFoundError(f"工单不存在: {ticket_no}")
        return self._ticket_payload(ticket)

    def create_ticket(
        self,
        *,
        customer_no: str,
        subject: str,
        description: str | None = None,
        order_no: str | None = None,
        category: str | None = None,
        initial_message: str | None = None,
    ) -> dict:
        if not customer_no or not subject:
            raise ValidationFailedError("customer_no 与 subject 必填")
        if self._repo.get_customer_by_no(customer_no) is None:
            raise NotFoundError(f"客户不存在: {customer_no}")
        if order_no and self._repo.get_order_by_no(order_no) is None:
            raise NotFoundError(f"订单不存在: {order_no}")

        ticket_no = self._next_ticket_no()
        ticket = self._repo.create_ticket(
            ticket_no=ticket_no,
            customer_no=customer_no,
            subject=subject,
            description=description,
            order_no=order_no,
            category=category,
            initial_message=initial_message or description,
            sender_name=customer_no,
        )
        self._session.commit()
        return self._ticket_payload(ticket)

    def reply_ticket(
        self,
        ticket_no: str,
        *,
        content: str,
        sender_type: str = "agent",
        sender_name: str | None = None,
    ) -> dict:
        if not content or not content.strip():
            raise ValidationFailedError("回复内容不能为空")
        try:
            message = self._repo.add_ticket_reply(
                ticket_no=ticket_no,
                content=content.strip(),
                sender_type=sender_type,
                sender_name=sender_name,
            )
        except KeyError as exc:
            raise NotFoundError(f"工单不存在: {ticket_no}") from exc
        self._session.commit()
        ticket = self._repo.get_ticket_by_no(ticket_no)
        assert ticket is not None
        return {
            "ticket": self._ticket_payload(ticket),
            "message": self._message_payload(message),
        }

    def _next_ticket_no(self) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        return f"TK{stamp}{str(uuid4().int)[-4:]}"

    @staticmethod
    def _customer_payload(customer: Customer) -> dict:
        return {
            "customer_id": customer.customer_no,
            "customer_no": customer.customer_no,
            "name": customer.name,
            "tier": customer.tier,
            "phone": customer.phone,
            "email": customer.email,
            "status": customer.status,
            "data": customer.data,
        }

    @staticmethod
    def _order_payload(order: Order) -> dict:
        return {
            "order_id": order.order_no,
            "order_no": order.order_no,
            "customer_id": order.customer_no,
            "customer_no": order.customer_no,
            "product_name": order.product_name,
            "tracking_no": order.tracking_no,
            "status": order.status,
            "data": order.data,
        }

    @staticmethod
    def _logistics_payload(logistics: Logistics) -> dict:
        return {
            "tracking_no": logistics.tracking_no,
            "carrier": logistics.carrier,
            "status": logistics.status,
            "current_location": logistics.current_location,
            "stalled_days": logistics.stalled_days,
            "data": logistics.data,
        }

    @staticmethod
    def _message_payload(message: TicketMessage) -> dict:
        return {
            "id": str(message.id),
            "ticket_no": message.ticket_no,
            "sender_type": message.sender_type,
            "sender_name": message.sender_name,
            "content": message.content,
            "created_at": message.created_at.isoformat() if message.created_at else None,
        }

    def _ticket_payload(self, ticket: Ticket) -> dict:
        return {
            "ticket_no": ticket.ticket_no,
            "customer_no": ticket.customer_no,
            "order_no": ticket.order_no,
            "subject": ticket.subject,
            "description": ticket.description,
            "status": ticket.status,
            "category": ticket.category,
            "messages": [self._message_payload(item) for item in ticket.messages],
            "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
            "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,
        }
