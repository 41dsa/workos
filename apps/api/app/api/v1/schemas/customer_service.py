from typing import Any

from pydantic import BaseModel, Field


class TicketCreateRequest(BaseModel):
    customer_no: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    description: str | None = None
    order_no: str | None = None
    category: str | None = None
    initial_message: str | None = None


class TicketReplyRequest(BaseModel):
    content: str = Field(min_length=1)
    sender_type: str = "agent"
    sender_name: str | None = None


class BusinessDictOut(BaseModel):
    """Loose envelope for CS payloads already shaped by the service."""

    data: dict[str, Any]
