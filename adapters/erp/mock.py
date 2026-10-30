from __future__ import annotations

from typing import Any


class MockErpAdapter:
    provider = "mock-erp"
    system_type = "erp"

    def health_check(self, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "healthy": True,
            "provider": self.provider,
            "message": "Mock ERP ready",
            "config_keys": sorted(config.keys()),
        }

    def fetch_objects(self, config: dict[str, Any]) -> list[dict[str, Any]]:
        _ = config
        return [
            {
                "object_type": "product",
                "source_id": "X100",
                "name": "X100",
                "data": {"sku": "X100", "unit": "台", "list_price": 12800, "currency": "CNY"},
            },
            {
                "object_type": "product",
                "source_id": "X200",
                "name": "X200",
                "data": {"sku": "X200", "unit": "台", "list_price": 16800, "currency": "CNY"},
            },
            {
                "object_type": "product",
                "source_id": "ProMax8",
                "name": "ProMax 8",
                "data": {"sku": "ProMax 8", "unit": "套", "list_price": 42000, "currency": "CNY"},
            },
            {
                "object_type": "product",
                "source_id": "EnterpriseSuite",
                "name": "Enterprise Suite",
                "data": {
                    "sku": "Enterprise Suite",
                    "unit": "套",
                    "list_price": 98000,
                    "currency": "CNY",
                },
            },
            {
                "object_type": "supplier",
                "source_id": "SUP-A",
                "name": "Supplier A",
                "data": {"code": "SUP-A", "lead_time_days": 14, "risk": "medium"},
            },
            {
                "object_type": "supplier",
                "source_id": "SUP-B",
                "name": "Supplier B",
                "data": {"code": "SUP-B", "lead_time_days": 21, "risk": "low"},
            },
            {
                "object_type": "supplier",
                "source_id": "SUP-HD",
                "name": "华东供应链",
                "data": {"code": "SUP-HD", "lead_time_days": 10, "risk": "low"},
            },
            {
                "object_type": "supplier",
                "source_id": "SUP-XC",
                "name": "星辰制造",
                "data": {"code": "SUP-XC", "lead_time_days": 18, "risk": "high"},
            },
            {
                "object_type": "order",
                "source_id": "SO-10291",
                "name": "SO-10291",
                "data": {
                    "order_no": "SO-10291",
                    "customer_source_id": "CUST-ACME",
                    "product_source_id": "X100",
                    "quantity": 500,
                    "status": "open",
                },
            },
            {
                "object_type": "order",
                "source_id": "SO-10292",
                "name": "SO-10292",
                "data": {
                    "order_no": "SO-10292",
                    "customer_source_id": "CUST-GRL",
                    "product_source_id": "X200",
                    "quantity": 120,
                    "status": "fulfilled",
                },
            },
            {
                "object_type": "order",
                "source_id": "SO-10293",
                "name": "SO-10293",
                "data": {
                    "order_no": "SO-10293",
                    "customer_source_id": "CUST-HD",
                    "product_source_id": "ProMax8",
                    "quantity": 30,
                    "status": "open",
                },
            },
            {
                "object_type": "order",
                "source_id": "SO-10294",
                "name": "SO-10294",
                "data": {
                    "order_no": "SO-10294",
                    "customer_source_id": "CUST-XH",
                    "product_source_id": "EnterpriseSuite",
                    "quantity": 8,
                    "status": "delayed",
                },
            },
        ]
