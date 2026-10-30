from __future__ import annotations

from typing import Any


class MockErpAdapter:
    provider = "mock-erp"
    system_type = "erp"

    def __init__(self) -> None:
        self._inventory: dict[str, dict[str, Any]] = {
            "X100": {"available_qty": 820, "warehouse": "SH-01", "reserved_qty": 120},
            "X200": {"available_qty": 340, "warehouse": "SH-01", "reserved_qty": 40},
            "ProMax8": {"available_qty": 55, "warehouse": "SZ-02", "reserved_qty": 10},
            "EnterpriseSuite": {"available_qty": 18, "warehouse": "BJ-01", "reserved_qty": 2},
        }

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
                    "supplier_source_id": "SUP-A",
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
                    "supplier_source_id": "SUP-B",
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
                    "supplier_source_id": "SUP-HD",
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
                    "supplier_source_id": "SUP-XC",
                    "quantity": 8,
                    "status": "delayed",
                },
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
        if tool_code == "ERP.getProduct":
            sku = str(task_input.get("product") or task_input.get("sku") or "X100")
            product = self._find_product(sku)
            if product is None:
                return {"ok": False, "tool": tool_code, "error": f"product not found: {sku}"}
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "sku": product["source_id"],
                "name": product["name"],
                **(product.get("data") or {}),
            }
        if tool_code == "ERP.getInventory":
            sku = str(task_input.get("product") or task_input.get("sku") or "X100")
            product = self._find_product(sku)
            resolved = product["source_id"] if product else sku
            stock = self._inventory.get(resolved, {"available_qty": 0, "warehouse": "UNKNOWN", "reserved_qty": 0})
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "sku": resolved,
                **stock,
            }
        if tool_code == "ERP.getPrice":
            sku = str(task_input.get("product") or task_input.get("sku") or "X100")
            product = self._find_product(sku)
            if product is None:
                return {"ok": False, "tool": tool_code, "error": f"product not found: {sku}"}
            data = product.get("data") or {}
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "sku": product["source_id"],
                "currency": data.get("currency", "CNY"),
                "unit_price": data.get("list_price", 0),
                "moq": 50,
            }
        if tool_code == "ERP.getOrders":
            supplier = str(
                task_input.get("supplier")
                or task_input.get("supplier_source_id")
                or "Supplier A"
            )
            orders = self._orders_for_supplier(supplier)
            return {
                "ok": True,
                "tool": tool_code,
                "system": self.system_type,
                "provider": self.provider,
                "supplier": supplier,
                "orders": orders,
                "count": len(orders),
            }
        return None

    def _find_product(self, query: str) -> dict[str, Any] | None:
        needle = query.strip().lower()
        for item in self.fetch_objects({}):
            if item["object_type"] != "product":
                continue
            name = str(item.get("name") or "").lower()
            source_id = str(item.get("source_id") or "").lower()
            sku = str((item.get("data") or {}).get("sku") or "").lower()
            if needle in {name, source_id, sku} or needle in name or needle in source_id:
                return item
        return None

    def _orders_for_supplier(self, supplier_query: str) -> list[dict[str, Any]]:
        needle = supplier_query.strip().lower()
        supplier_ids: set[str] = set()
        for item in self.fetch_objects({}):
            if item["object_type"] != "supplier":
                continue
            name = str(item.get("name") or "").lower()
            source_id = str(item.get("source_id") or "").lower()
            if needle in {name, source_id} or needle in name or needle in source_id:
                supplier_ids.add(str(item["source_id"]))
        if not supplier_ids and needle:
            supplier_ids.add(supplier_query)
        matched: list[dict[str, Any]] = []
        for item in self.fetch_objects({}):
            if item["object_type"] != "order":
                continue
            data = item.get("data") or {}
            if str(data.get("supplier_source_id") or "") in supplier_ids:
                matched.append(
                    {
                        "order_no": data.get("order_no") or item.get("source_id"),
                        "product_source_id": data.get("product_source_id"),
                        "quantity": data.get("quantity"),
                        "status": data.get("status"),
                        "supplier_source_id": data.get("supplier_source_id"),
                    }
                )
        return matched


def _task_input(context: dict[str, Any], input_data: dict[str, Any]) -> dict[str, Any]:
    nested = context.get("input") if isinstance(context.get("input"), dict) else {}
    event_payload = nested.get("event_payload") if isinstance(nested.get("event_payload"), dict) else {}
    # workflow context may flatten event fields into task input
    merged = {**event_payload, **nested, **input_data}
    if "supplier" not in merged and merged.get("supplier_source_id"):
        merged["supplier"] = merged["supplier_source_id"]
    return merged
