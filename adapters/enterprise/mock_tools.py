"""Enterprise tools facade: Tool Mesh + optional Business Object enrichment."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from adapters.enterprise.tool_mesh import execute_enterprise_tool


def execute_mock_tool(
    tool_code: str,
    input_data: dict[str, Any] | None = None,
    *,
    session: Session | None = None,
) -> dict[str, Any]:
    input_data = input_data or {}
    context = input_data.get("context") if isinstance(input_data.get("context"), dict) else {}
    task_input = context.get("input") if isinstance(context.get("input"), dict) else {}

    from services.analytics.tools import TOOL_CODES as ANALYTICS_TOOL_CODES
    from services.analytics.tools import execute_analytics_tool
    from services.content.tools import TOOL_CODES as CONTENT_TOOL_CODES
    from services.content.tools import execute_content_tool
    from services.customer_service.tools import TOOL_CODES, execute_customer_service_tool
    from services.meeting.tools import TOOL_CODES as MEETING_TOOL_CODES
    from services.meeting.tools import execute_meeting_tool
    from services.research.tools import TOOL_CODES as RESEARCH_TOOL_CODES
    from services.research.tools import execute_research_tool

    merged_input = {**task_input, **{k: v for k, v in input_data.items() if k != "context"}}
    ctx = context if isinstance(context, dict) else None

    if tool_code in TOOL_CODES:
        if session is None:
            raise ValueError(f"Tool {tool_code} requires a database session")
        return execute_customer_service_tool(tool_code, merged_input, session=session, context=ctx)

    if tool_code in ANALYTICS_TOOL_CODES:
        if session is None:
            raise ValueError(f"Tool {tool_code} requires a database session")
        return execute_analytics_tool(tool_code, merged_input, session=session)

    if tool_code in CONTENT_TOOL_CODES:
        if session is None:
            raise ValueError(f"Tool {tool_code} requires a database session")
        return execute_content_tool(tool_code, merged_input, session=session, context=ctx)

    if tool_code in MEETING_TOOL_CODES:
        if session is None:
            raise ValueError(f"Tool {tool_code} requires a database session")
        return execute_meeting_tool(tool_code, merged_input, session=session, context=ctx)

    if tool_code in RESEARCH_TOOL_CODES:
        return execute_research_tool(tool_code, merged_input)

    # User-registered HTTP tools (type api/webhook/custom + endpoint)
    if session is not None:
        http_result = _try_http_tool(tool_code, merged_input, session=session, context=ctx)
        if http_result is not None:
            return http_result

    if session is not None:
        enriched = _try_business_object_read(tool_code, task_input, session)
        if enriched is not None:
            mesh = execute_enterprise_tool(tool_code, {**task_input, **input_data}, context=context)
            return {
                **mesh,
                **enriched,
                "source": "business_object+adapter",
            }

    result = execute_enterprise_tool(tool_code, {**task_input, **input_data}, context=context)
    if session is not None and result.get("written") and tool_code == "CRM.createOpportunity":
        _upsert_opportunity(session, result)
    return result


def _try_http_tool(
    tool_code: str,
    payload: dict[str, Any],
    *,
    session: Session,
    context: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Execute catalog tools that declare an HTTP endpoint (configurable without new Python)."""
    from sqlalchemy import select

    from infrastructure.db.models.tool import ToolModel

    model = session.scalar(select(ToolModel).where(ToolModel.code == tool_code))
    if model is None or not model.enabled:
        return None
    endpoint = (model.endpoint or "").strip()
    if not endpoint:
        return None
    if model.type not in {"api", "webhook", "custom", "http"}:
        return None

    import httpx

    body = {
        "tool": tool_code,
        "input": payload,
        "context": {
            "task_id": (context or {}).get("task_id"),
            "agent_code": (context or {}).get("agent_code"),
        },
    }
    timeout = max(1.0, (model.timeout_ms or 30000) / 1000)
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(endpoint, json=body)
        data: Any
        try:
            data = response.json()
        except Exception:  # noqa: BLE001
            data = {"raw": response.text}
        if response.status_code >= 400:
            return {
                "ok": False,
                "tool": tool_code,
                "status_code": response.status_code,
                "error": data if isinstance(data, dict) else {"message": str(data)},
            }
        if isinstance(data, dict):
            return {"ok": True, "tool": tool_code, "source": "http", **data}
        return {"ok": True, "tool": tool_code, "source": "http", "result": data}
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "tool": tool_code,
            "source": "http",
            "error": {"message": str(exc)},
        }


def _try_business_object_read(
    tool_code: str,
    task_input: dict[str, Any],
    session: Session,
) -> dict[str, Any] | None:
    from services.business_object_service.service import BusinessObjectService

    bos = BusinessObjectService(session)
    if tool_code == "CRM.getCustomer":
        query = str(task_input.get("customer") or "ACME")
        matches = bos.list_objects(object_type="customer", q=query)
        if matches:
            item = matches[0]
            return {
                "ok": True,
                "tool": tool_code,
                "customer_id": item.source_id,
                "name": item.name,
                **(item.data or {}),
                "business_object_id": str(item.id),
            }
    if tool_code == "CRM.getProduct" or tool_code == "ERP.getProduct":
        query = str(task_input.get("product") or "X100")
        matches = bos.list_objects(object_type="product", q=query)
        if matches:
            item = matches[0]
            return {
                "ok": True,
                "tool": tool_code,
                "sku": item.source_id or item.name,
                "name": item.name,
                **(item.data or {}),
                "business_object_id": str(item.id),
            }
    if tool_code == "ERP.getPrice":
        query = str(task_input.get("product") or "X100")
        matches = bos.list_objects(object_type="product", q=query)
        if matches:
            data = matches[0].data or {}
            return {
                "ok": True,
                "tool": tool_code,
                "sku": matches[0].source_id or matches[0].name,
                "currency": data.get("currency", "CNY"),
                "unit_price": data.get("list_price", 12800),
                "moq": 50,
                "business_object_id": str(matches[0].id),
            }
    return None


def _upsert_opportunity(session: Session, result: dict[str, Any]) -> None:
    from services.business_object_service.service import BusinessObjectService

    opportunity_id = str(result.get("opportunity_id") or "")
    if not opportunity_id:
        return
    BusinessObjectService(session).upsert(
        object_type="opportunity",
        name=str(result.get("name") or opportunity_id),
        data={
            "customer": result.get("customer"),
            "product": result.get("product"),
            "quantity": result.get("quantity"),
            "stage": result.get("stage"),
            "amount": result.get("amount"),
            "currency": result.get("currency", "CNY"),
        },
        source_system="mock-crm",
        source_id=opportunity_id,
    )
