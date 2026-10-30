from __future__ import annotations

from typing import Any
from uuid import uuid4


class MockOaAdapter:
    provider = "mock-oa"
    system_type = "oa"

    def __init__(self) -> None:
        self._notifications: list[dict[str, Any]] = []

    def health_check(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "healthy": True,
            "provider": self.provider,
            "message": "Mock OA ready",
            "config_keys": sorted(config.keys()),
        }

    def fetch_objects(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        _ = config
        return [
            {
                "object_type": "employee",
                "source_id": "EMP-ALLEN",
                "name": "Allen",
                "data": {"title": "平台管理员", "department": "运营部"},
            },
            {
                "object_type": "employee",
                "source_id": "EMP-ZHANGMIN",
                "name": "张敏",
                "data": {"title": "销售经理", "department": "销售部"},
            },
            {
                "object_type": "ticket",
                "source_id": "TKT-1001",
                "name": "X100 售后咨询",
                "data": {
                    "customer_source_id": "CUST-ACME",
                    "priority": "medium",
                    "status": "open",
                },
            },
            {
                "object_type": "project",
                "source_id": "PRJ-IPD-01",
                "name": "ProMax 8 发布项目",
                "data": {"owner": "IPD", "status": "active"},
            },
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
        if tool_code == "OA.notify":
            notification_id = f"NTF-{uuid4().hex[:6].upper()}"
            supplier = task_input.get("supplier") or task_input.get("supplier_source_id") or "Supplier A"
            delay_days = task_input.get("delay_days") or 7
            impacted = task_input.get("impacted_orders") or ["SO-10291"]
            record = {
                "notification_id": notification_id,
                "channel": task_input.get("channel") or "inbox",
                "to_department": "采购部",
                "title": f"供应商延期风险：{supplier}",
                "message": (
                    task_input.get("message")
                    or f"{supplier} 延期 {delay_days} 天，影响订单 {', '.join(map(str, impacted))}，请采购跟进。"
                ),
                "status": "delivered",
            }
            self._notifications.append(record)
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "written": True,
                **record,
            }
        return None

    @property
    def notifications(self) -> list[dict[str, Any]]:
        return list(self._notifications)


def _task_input(context: dict[str, Any], input_data: dict[str, Any]) -> dict[str, Any]:
    nested = context.get("input") if isinstance(context.get("input"), dict) else {}
    return {**nested, **input_data}
