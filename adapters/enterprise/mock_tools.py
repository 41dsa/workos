"""Mock enterprise tools. Real ERP/CRM adapters replace these later."""

from __future__ import annotations

from typing import Any


def execute_mock_tool(tool_code: str, input_data: dict[str, Any] | None = None) -> dict[str, Any]:
    input_data = input_data or {}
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
