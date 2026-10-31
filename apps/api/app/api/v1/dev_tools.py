"""Local/development-only Tool playground API. Disabled in production/staging."""

from __future__ import annotations

from time import perf_counter
from typing import Any

from fastapi import APIRouter, Request

from adapters.enterprise.mock_tools import execute_mock_tool
from apps.api.app.api.v1.schemas.agent_platform import ToolOut
from apps.api.app.api.v1.schemas.dev_tools import DevToolExecuteRequest
from apps.api.app.application.agent_platform_service import AgentPlatformService
from apps.api.app.common.exceptions import NotFoundError, WorkOSError
from apps.api.app.common.response import success_response
from apps.api.app.deps.auth import CurrentUser, DbSession, IdentitySvc
from infrastructure.config.settings import get_settings
from services.analytics.tools import TOOL_CODES as ANALYTICS_TOOL_CODES
from services.customer_service.tools import TOOL_CODES as CS_TOOL_CODES
from services.research.tools import TOOL_CODES as RESEARCH_TOOL_CODES

router = APIRouter(prefix="/dev/tools", tags=["dev-tools"])

SAMPLE_INPUTS: dict[str, dict[str, Any]] = {
    "query_customer": {"customer_no": "CUS10001"},
    "query_order": {"order_no": "SO20261030001"},
    "query_logistics": {"tracking_no": "SF123456789"},
    "create_ticket": {
        "customer_no": "CUS10001",
        "subject": "物流滞留投诉",
        "order_no": "SO20261030001",
        "description": "包裹在杭州转运中心滞留",
        "initial_message": "请尽快处理",
    },
    "reply_customer": {
        "ticket_no": "TK请先 create_ticket",
        "content": "已联系承运商加急处理。",
        "sender_name": "CS Dev",
    },
    "query_order_statistics": {},
    "query_sales_summary": {},
    "query_ticket_statistics": {},
    "query_logistics_statistics": {},
    "query_customer_statistics": {},
    "web_search": {"query": "electric kettle market competitors", "limit": 5},
    "CRM.getCustomer": {"customer": "ACME"},
    "ERP.getProduct": {"product": "X100"},
    "ERP.getInventory": {"product": "X100"},
}


def _require_dev_playground() -> None:
    if not get_settings().is_dev_tool_playground_enabled():
        raise NotFoundError("本地工具试跑未启用（仅 development/local）")


@router.get("")
def list_dev_tools(
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    _require_dev_playground()
    identity_service.require_permission(current_user, "agent", "read")
    service = AgentPlatformService(session)
    tools = []
    for tool in service.list_tools():
        if not tool.enabled:
            continue
        item = ToolOut.model_validate(tool, from_attributes=True).model_dump(mode="json")
        item["sample_input"] = SAMPLE_INPUTS.get(tool.code, {})
        item["is_customer_service"] = tool.code in CS_TOOL_CODES
        item["is_analytics"] = tool.code in ANALYTICS_TOOL_CODES
        item["is_research"] = tool.code in RESEARCH_TOOL_CODES
        tools.append(item)
    tools.sort(
        key=lambda row: (
            0
            if row.get("is_customer_service")
            else 1
            if row.get("is_analytics")
            else 2
            if row.get("is_research")
            else 3,
            row.get("code") or "",
        )
    )
    return success_response(tools, request_id=getattr(request.state, "request_id", ""))


@router.post("/execute")
def execute_dev_tool(
    body: DevToolExecuteRequest,
    request: Request,
    current_user: CurrentUser,
    identity_service: IdentitySvc,
    session: DbSession,
) -> dict:
    _require_dev_playground()
    identity_service.require_permission(current_user, "agent", "read")
    started = perf_counter()
    try:
        result = execute_mock_tool(body.tool_code, dict(body.input or {}), session=session)
    except WorkOSError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise WorkOSError("TOOL_EXECUTE_FAILED", str(exc), status_code=400) from exc
    duration_ms = int((perf_counter() - started) * 1000)
    return success_response(
        {
            "tool_code": body.tool_code,
            "input": body.input,
            "result": result,
            "duration_ms": duration_ms,
            "actor": current_user.username,
            "local_only": True,
        },
        request_id=getattr(request.state, "request_id", ""),
    )
