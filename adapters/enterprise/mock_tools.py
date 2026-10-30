"""Mock enterprise tools. Prefer Business Object store when session is provided."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session


def execute_mock_tool(
    tool_code: str,
    input_data: dict[str, Any] | None = None,
    *,
    session: Session | None = None,
) -> dict[str, Any]:
    input_data = input_data or {}
    context = input_data.get("context") if isinstance(input_data.get("context"), dict) else {}
    task_input = context.get("input") if isinstance(context.get("input"), dict) else {}

    if session is not None:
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
        if tool_code == "ERP.getProduct":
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
        if tool_code == "ERP.getInventory":
            query = str(task_input.get("product") or "X100")
            matches = bos.list_objects(object_type="product", q=query)
            sku = matches[0].source_id if matches else "X100"
            return {
                "ok": True,
                "tool": tool_code,
                "sku": sku,
                "available_qty": 820,
                "warehouse": "SH-01",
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

    catalog: dict[str, dict[str, Any]] = {
        "CRM.getCustomer": {
            "customer_id": "CUST-ACME",
            "name": "ACME Corporation",
            "tier": "strategic",
            "owner": "张敏",
        },
        "ERP.getProduct": {
            "sku": "X100",
            "name": "X100",
            "unit": "台",
        },
        "ERP.getInventory": {
            "sku": "X100",
            "available_qty": 820,
            "warehouse": "SH-01",
        },
        "ERP.getPrice": {
            "sku": "X100",
            "currency": "CNY",
            "unit_price": 12800,
            "moq": 50,
        },
        "CRM.createOpportunity": {
            "opportunity_id": "OPP-10291",
            "stage": "proposal",
            "amount": input_data.get("amount", 6400000),
        },
        "CRM.sendMessage": {
            "message_id": "MSG-9001",
            "channel": "email",
            "status": "queued_for_approval",
        },
    }
    if tool_code not in catalog:
        return {"ok": True, "tool": tool_code, "echo": input_data}
    return {"ok": True, "tool": tool_code, **catalog[tool_code]}
