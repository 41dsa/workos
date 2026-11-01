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


def _context_values(context: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not context:
        return []
    values: list[dict[str, Any]] = []
    for value in context.values():
        if isinstance(value, dict):
            values.append(value)
    return values


def _find_ticket_no(payload: dict[str, Any], context: dict[str, Any] | None) -> str:
    ticket_no = str(payload.get("ticket_no") or "").strip()
    if ticket_no:
        return ticket_no
    for value in _context_values(context):
        if value.get("tool") == "create_ticket" and value.get("ticket_no"):
            return str(value["ticket_no"]).strip()
        if value.get("ticket_no") and value.get("ok"):
            return str(value["ticket_no"]).strip()
    return ""


def _find_reply_content(payload: dict[str, Any], context: dict[str, Any] | None) -> str:
    content = str(
        payload.get("content") or payload.get("reply") or payload.get("message") or ""
    ).strip()
    if content:
        return content
    for value in _context_values(context):
        for key in ("reply_content", "content", "recommendation"):
            text = value.get(key)
            if isinstance(text, str) and text.strip() and value.get("skill"):
                return text.strip()
        if value.get("draft_reply"):
            return str(value["draft_reply"]).strip()
    return ""


def execute_customer_service_tool(
    tool_code: str,
    input_data: dict[str, Any] | None,
    *,
    session: Session,
    context: dict[str, Any] | None = None,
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
                return {
                    "ok": False,
                    "skipped": True,
                    "tool": tool_code,
                    "reason": "未提供 customer_no，已跳过查询",
                }
            data = service.get_customer(customer_no)
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "query_order":
            order_no = str(
                payload.get("order_no") or payload.get("order_id") or payload.get("order") or ""
            ).strip()
            if not order_no:
                return {
                    "ok": False,
                    "skipped": True,
                    "tool": tool_code,
                    "reason": "未提供 order_no，已跳过查询",
                }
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
                return {
                    "ok": False,
                    "skipped": True,
                    "tool": tool_code,
                    "reason": "未提供 tracking_no，已跳过查询",
                }
            data = service.get_logistics(tracking_no)
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "create_ticket":
            customer_no = str(payload.get("customer_no") or payload.get("customer_id") or "").strip()
            subject = str(payload.get("subject") or payload.get("query") or "").strip()
            if not customer_no:
                return {
                    "ok": False,
                    "skipped": True,
                    "tool": tool_code,
                    "reason": "未提供 customer_no，已跳过建单",
                }
            if not subject:
                subject = "客户服务工单"
            description = payload.get("description") or payload.get("query")
            category = payload.get("category")
            if not category:
                text = f"{subject} {description or ''}"
                category = "logistics" if ("物流" in text or "滞留" in text) else "general"
            data = service.create_ticket(
                customer_no=customer_no,
                subject=subject,
                description=description if isinstance(description, str) else None,
                order_no=payload.get("order_no") or payload.get("order_id"),
                category=str(category) if category else None,
                initial_message=payload.get("message") or payload.get("initial_message") or description,
            )
            return {"ok": True, "tool": tool_code, **data}

        if tool_code == "reply_customer":
            ticket_no = _find_ticket_no(payload, context)
            content = _find_reply_content(payload, context)
            if not ticket_no:
                return {
                    "ok": False,
                    "skipped": True,
                    "tool": tool_code,
                    "reason": "未提供 ticket_no，已跳过回复",
                }
            if not content:
                return {
                    "ok": False,
                    "skipped": True,
                    "tool": tool_code,
                    "reason": "未提供回复内容，已跳过回复",
                }
            data = service.reply_ticket(
                ticket_no,
                content=content,
                sender_type=str(payload.get("sender_type") or "agent"),
                sender_name=payload.get("sender_name") or "CS Agent",
            )
            return {"ok": True, "tool": tool_code, **data}
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailedError(str(exc)) from exc

    raise ValidationFailedError(f"未实现 Tool: {tool_code}")
