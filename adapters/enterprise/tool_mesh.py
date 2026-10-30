"""Route enterprise tool calls through ERP / CRM / OA adapters."""

from __future__ import annotations

from typing import Any

from adapters.crm.mock import MockCrmAdapter
from adapters.erp.mock import MockErpAdapter
from adapters.oa.mock import MockOaAdapter

_ERP = MockErpAdapter()
_CRM = MockCrmAdapter()
_OA = MockOaAdapter()

ADAPTERS = (_CRM, _ERP, _OA)

TOOL_OWNERS: dict[str, str] = {
    "CRM.getCustomer": "crm",
    "CRM.createOpportunity": "crm",
    "CRM.sendMessage": "crm",
    "ERP.getProduct": "erp",
    "ERP.getInventory": "erp",
    "ERP.getPrice": "erp",
    "ERP.getOrders": "erp",
    "OA.notify": "oa",
}


def execute_enterprise_tool(
    tool_code: str,
    input_data: dict[str, Any] | None = None,
    *,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = input_data or {}
    for adapter in ADAPTERS:
        result = adapter.execute(tool_code, payload, context=context)
        if result is not None:
            return result
    return {
        "ok": True,
        "tool": tool_code,
        "system": "unknown",
        "echo": payload,
        "warning": "no adapter owned this tool",
    }


def adapter_for_tool(tool_code: str):
    owner = TOOL_OWNERS.get(tool_code)
    if owner == "crm":
        return _CRM
    if owner == "erp":
        return _ERP
    if owner == "oa":
        return _OA
    return None
