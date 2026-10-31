from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(slots=True)
class Customer:
    id: UUID
    customer_no: str
    name: str
    tier: str
    status: str = "active"
    phone: str | None = None
    email: str | None = None
    data: dict = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class Order:
    id: UUID
    order_no: str
    customer_no: str
    product_name: str
    status: str = "created"
    tracking_no: str | None = None
    data: dict = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class Logistics:
    id: UUID
    tracking_no: str
    carrier: str
    status: str
    stalled_days: int = 0
    current_location: str | None = None
    data: dict = field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class TicketMessage:
    id: UUID
    ticket_no: str
    sender_type: str
    content: str
    sender_name: str | None = None
    data: dict = field(default_factory=dict)
    created_at: datetime | None = None


@dataclass(slots=True)
class Ticket:
    id: UUID
    ticket_no: str
    customer_no: str
    subject: str
    status: str = "open"
    order_no: str | None = None
    description: str | None = None
    category: str | None = None
    data: dict = field(default_factory=dict)
    messages: list[TicketMessage] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
