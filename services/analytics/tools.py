"""WorkOS Tools for analytics — always go through AnalyticsService → Repository → PG."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from apps.api.app.common.exceptions import ValidationFailedError, WorkOSError
from services.analytics.service import AnalyticsService

TOOL_CODES = {
    "query_order_statistics",
    "query_sales_summary",
    "query_ticket_statistics",
    "query_logistics_statistics",
    "query_customer_statistics",
}


def execute_analytics_tool(
    tool_code: str,
    input_data: dict[str, Any] | None,
    *,
    session: Session,
) -> dict[str, Any]:
    if tool_code not in TOOL_CODES:
        raise ValidationFailedError(f"未知数据分析 Tool: {tool_code}")

    service = AnalyticsService(session)
    try:
        if tool_code == "query_order_statistics":
            data = service.order_statistics()
        elif tool_code == "query_sales_summary":
            data = service.sales_summary()
        elif tool_code == "query_ticket_statistics":
            data = service.ticket_statistics()
        elif tool_code == "query_logistics_statistics":
            data = service.logistics_statistics()
        elif tool_code == "query_customer_statistics":
            data = service.customer_statistics()
        else:
            raise ValidationFailedError(f"未实现 Tool: {tool_code}")
        return {"ok": True, "tool": tool_code, **data}
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValidationFailedError(str(exc)) from exc
