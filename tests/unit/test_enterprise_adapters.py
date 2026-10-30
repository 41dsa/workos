from adapters.crm.mock import MockCrmAdapter
from adapters.enterprise.tool_mesh import execute_enterprise_tool
from adapters.erp.mock import MockErpAdapter
from adapters.oa.mock import MockOaAdapter


def test_erp_adapter_inventory_and_orders() -> None:
    erp = MockErpAdapter()
    product = erp.execute("ERP.getProduct", {}, context={"input": {"product": "X100"}})
    assert product is not None
    assert product["sku"] == "X100"
    inventory = erp.execute("ERP.getInventory", {}, context={"input": {"product": "X100"}})
    assert inventory is not None
    assert inventory["available_qty"] >= 1
    orders = erp.execute(
        "ERP.getOrders",
        {},
        context={"input": {"supplier": "Supplier A"}},
    )
    assert orders is not None
    assert orders["count"] >= 1
    assert orders["orders"][0]["order_no"] == "SO-10291"


def test_crm_write_tools() -> None:
    crm = MockCrmAdapter()
    opportunity = crm.execute(
        "CRM.createOpportunity",
        {},
        context={"input": {"customer": "ACME", "product": "X100", "quantity": 500}},
    )
    assert opportunity is not None
    assert opportunity["written"] is True
    message = crm.execute(
        "CRM.sendMessage",
        {},
        context={"input": {"customer": "ACME", "product": "X100"}},
    )
    assert message is not None
    assert message["status"] == "sent"


def test_oa_notify_and_tool_mesh() -> None:
    oa = MockOaAdapter()
    note = oa.execute(
        "OA.notify",
        {},
        context={"input": {"supplier": "Supplier A", "delay_days": 7}},
    )
    assert note is not None
    assert note["to_department"] == "采购部"
    mesh = execute_enterprise_tool(
        "ERP.getPrice",
        {},
        context={"input": {"product": "X100"}},
    )
    assert mesh["unit_price"] == 12800
    assert mesh["provider"] == "mock-erp"
