from __future__ import annotations

from typing import Any


class MockCrmAdapter:
    provider = "mock-crm"
    system_type = "crm"

    def health_check(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "healthy": True,
            "provider": self.provider,
            "message": "Mock CRM ready",
            "config_keys": sorted(config.keys()),
        }

    def fetch_objects(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        _ = config
        return [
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
