from __future__ import annotations

from typing import Any


class MockOaAdapter:
    provider = "mock-oa"
    system_type = "oa"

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
