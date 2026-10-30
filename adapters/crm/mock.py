from __future__ import annotations

from typing import Any
from uuid import uuid4


class MockCrmAdapter:
    provider = "mock-crm"
    system_type = "crm"

    def __init__(self) -> None:
        self._opportunities: list[dict[str, Any]] = []
        self._messages: list[dict[str, Any]] = []

    def health_check(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "healthy": True,
            "provider": self.provider,
            "message": "Mock CRM ready",
            "config_keys": sorted(config.keys()),
        }

    def fetch_objects(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        _ = config
        base = [
            {
                "object_type": "customer",
                "source_id": "CUST-ACME",
                "name": "ACME Corporation",
                "data": {
                    "code": "CUST-ACME",
                    "tier": "strategic",
                    "owner": "张敏",
                    "region": "NA",
                },
            },
            {
                "object_type": "customer",
                "source_id": "CUST-GRL",
                "name": "Global Retail Ltd",
                "data": {
                    "code": "CUST-GRL",
                    "tier": "enterprise",
                    "owner": "王伟",
                    "region": "EU",
                },
            },
            {
                "object_type": "customer",
                "source_id": "CUST-HD",
                "name": "华东科技",
                "data": {
                    "code": "CUST-HD",
                    "tier": "growth",
                    "owner": "李娜",
                    "region": "CN-East",
                },
            },
            {
                "object_type": "customer",
                "source_id": "CUST-XH",
                "name": "星海集团",
                "data": {
                    "code": "CUST-XH",
                    "tier": "enterprise",
                    "owner": "陈宇",
                    "region": "CN-South",
                },
            },
            {
                "object_type": "opportunity",
                "source_id": "OPP-10291",
                "name": "ACME X100 询盘",
                "data": {
                    "customer_source_id": "CUST-ACME",
                    "product_source_id": "X100",
                    "quantity": 500,
                    "stage": "proposal",
                    "amount": 6400000,
                },
            },
        ]
        return base + [
            {
                "object_type": "opportunity",
                "source_id": item["opportunity_id"],
                "name": item.get("name") or item["opportunity_id"],
                "data": item,
            }
            for item in self._opportunities
        ]

    def execute(
        self,
        tool_code: str,
        input_data: dict[str, Any],
        *,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        context = context or {}
        task_input = _task_input(context, input_data)
        if tool_code == "CRM.getCustomer":
            query = str(task_input.get("customer") or "ACME")
            customer = self._find_customer(query)
            if customer is None:
                return {"ok": False, "tool": tool_code, "error": f"customer not found: {query}"}
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "customer_id": customer["source_id"],
                "name": customer["name"],
                **(customer.get("data") or {}),
            }
        if tool_code == "CRM.createOpportunity":
            quantity = int(task_input.get("quantity") or 500)
            unit_price = _unit_price_from_context(context)
            amount = int(task_input.get("amount") or quantity * unit_price)
            opportunity_id = f"OPP-{uuid4().hex[:6].upper()}"
            record = {
                "opportunity_id": opportunity_id,
                "name": f"{task_input.get('customer', 'ACME')} {task_input.get('product', 'X100')} 询盘",
                "customer": task_input.get("customer") or "ACME",
                "product": task_input.get("product") or "X100",
                "quantity": quantity,
                "stage": "proposal",
                "amount": amount,
                "currency": "CNY",
            }
            self._opportunities.append(record)
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "written": True,
                **record,
            }
        if tool_code == "CRM.sendMessage":
            message_id = f"MSG-{uuid4().hex[:6].upper()}"
            record = {
                "message_id": message_id,
                "channel": "email",
                "status": "sent",
                "to_customer": task_input.get("customer") or "ACME",
                "subject": f"报价：{task_input.get('product') or 'X100'} x {task_input.get('quantity') or 500}",
                "body": "基于库存与价格策略生成的正式报价已发送。",
            }
            self._messages.append(record)
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "written": True,
                **record,
            }
        return None

    def _find_customer(self, query: str) -> dict[str, Any] | None:
        needle = query.strip().lower()
        for item in self.fetch_objects({}):
            if item["object_type"] != "customer":
                continue
            name = str(item.get("name") or "").lower()
            source_id = str(item.get("source_id") or "").lower()
            code = str((item.get("data") or {}).get("code") or "").lower()
            if needle in {name, source_id, code} or needle in name or needle in source_id:
                return item
        return None


def _task_input(context: dict[str, Any], input_data: dict[str, Any]) -> dict[str, Any]:
    nested = context.get("input") if isinstance(context.get("input"), dict) else {}
    return {**nested, **input_data}


def _unit_price_from_context(context: dict[str, Any]) -> int:
    for value in context.values():
        if isinstance(value, dict) and value.get("tool") == "ERP.getPrice":
            try:
                return int(value.get("unit_price") or 12800)
            except (TypeError, ValueError):
                return 12800
    return 12800
