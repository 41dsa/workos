"""WorkOS Tools for customer service — always go through CustomerServiceService."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import ValidationFailedError, WorkOSError
from services.customer_service.service import CustomerServiceService

TOOL_CODES = {
    "query_customer",
    "query_order",
    "query_logistics",
    "create_ticket",
    "reply_customer",
}


def execute_customer_service_tool(
    tool_code: str,
    input_data: dict[str, Any] | None,
    *,
    session: Session,
) -> dict[str, Any]:
    if tool_code not in TOOL_CODES:
        raise ValidationFailedError(f"未知客服 Tool: {tool_code}")

    payload = dict(input_data or {})
    # Allow nested input from TaskEngine context
    if isinstance(payload.get("input"), dict):
        nested = payload.pop("input")
        payload = {**nested, **payload}

    service = CustomerServiceService(session)
    try:
        if tool_code == "query_customer":
            customer_no = str(
                payload.get("customer_no")
                or payload.get("customer_id")
                or payload.get("customer")
                or ""
            ).strip()
            if not customer_no:
                raise ValidationFailedError("customer_no 必填")
            data = service.get_customer(customer_no)
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "query_order":
            order_no = str(
                payload.get("order_no") or payload.get("order_id") or payload.get("order") or ""
            ).strip()
            if not order_no:
                raise ValidationFailedError("order_no 必填")
            data = service.get_order(order_no)
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "query_logistics":
            tracking_no = str(
                payload.get("tracking_no")
                or payload.get("tracking")
                or payload.get("logistics_no")
                or ""
            ).strip()
            if not tracking_no:
                raise ValidationFailedError("tracking_no 必填")
            data = service.get_logistics(tracking_no)
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "create_ticket":
            data = service.create_ticket(
                customer_no=str(payload.get("customer_no") or payload.get("customer_id") or ""),
                subject=str(payload.get("subject") or ""),
                description=payload.get("description"),
                order_no=payload.get("order_no") or payload.get("order_id"),
                category=payload.get("category"),
                initial_message=payload.get("message") or payload.get("initial_message"),
            )
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "reply_customer":
            ticket_no = str(payload.get("ticket_no") or "").strip()
            content = str(payload.get("content") or payload.get("reply") or payload.get("message") or "")
            data = service.reply_ticket(
                ticket_no,
                content=content,
                sender_type=str(payload.get("sender_type") or "agent"),
                sender_name=payload.get("sender_name"),
            )
            return {"ok": True, "tool": tool_code, **data}
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailedError(str(exc)) from exc

    raise ValidationFailedError(f"未实现 Tool: {tool_code}")
