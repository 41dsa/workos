import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://workos:workos@localhost:5433/workos",
)


def _db_available() -> bool:
    try:
        engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect() as connection:
            connection.execute(text("select 1 from agents where code = 'data-agent'"))
            connection.execute(text("select 1 from orders limit 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL / data-agent unavailable")


@pytest.fixture(scope="module")
def client() -> TestClient:
    from apps.api.app.main import app

    return TestClient(app)


@pytest.fixture(scope="module")
def auth_headers(client: TestClient) -> dict[str, str]:
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "allen", "password": "WorkOS@2026"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


def test_agents_list_includes_data_agent(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/agents", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert "data-agent" in codes
    assert "knowledge-agent" in codes
    assert "sales-agent" not in codes


def test_ops_analytics_demo_run(client: TestClient, auth_headers: dict[str, str]) -> None:
    listed = client.get("/api/v1/demos", headers=auth_headers)
    assert listed.status_code == 200
    codes = {item["code"] for item in listed.json()["data"]}
    assert "ops-analytics" in codes

    ran = client.post(
        "/api/v1/demos/ops-analytics/run",
        headers=auth_headers,
        json={"auto_approve": False},
    )
    assert ran.status_code == 200
    payload = ran.json()["data"]
    assert payload["task_status"] == "COMPLETED"
    assert payload.get("answer")
    assert (payload.get("metrics") or {}).get("orders", {}).get("total_orders", 0) >= 1
    assert "query_sales_summary" in (payload.get("tool_codes") or [])


def test_analytics_api_returns_pg_stats(client: TestClient, auth_headers: dict[str, str]) -> None:
    overview = client.get("/api/v1/business/analytics/overview", headers=auth_headers)
    assert overview.status_code == 200
    data = overview.json()["data"]
    assert data["orders"]["total_orders"] >= 1
    assert data["sales"]["total_amount"] >= 0
    assert "tickets" in data
    assert "logistics" in data

    sales = client.get("/api/v1/business/analytics/sales", headers=auth_headers)
    assert sales.status_code == 200
    assert "by_product" in sales.json()["data"]


def test_analytics_tools_via_dev_execute(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/dev/tools/execute",
        headers=auth_headers,
        json={"tool_code": "query_sales_summary", "input": {}},
    )
    if response.status_code == 404:
        pytest.skip("dev tools playground disabled")
    assert response.status_code == 200
    payload = response.json()["data"]
    result = payload["result"]
    assert result["ok"] is True
    assert result["tool"] == "query_sales_summary"
    assert "total_amount" in result


def test_data_agent_task_completes_with_metrics(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    data_agent = next(item for item in agents if item["code"] == "data-agent")
    created = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "本周订单与物流滞留统计",
            "agent_id": data_agent["id"],
            "input": {"query": "统计本周订单量、销售额和物流滞留情况"},
            "risk_level": "R2",
        },
    )
    assert created.status_code == 200
    task = created.json()["data"]
    assert task["status"] == "COMPLETED"
    output = task["output"] or {}
    assert output.get("summary")
    assert output.get("need_human") is False
    assert output.get("task_id") == task["id"]
    metrics = (output.get("result") or {}).get("metrics") or {}
    assert "orders" in metrics
    assert "sales" in metrics
    assert metrics["orders"].get("total_orders", 0) >= 1

    timeline = client.get(f"/api/v1/tasks/{task['id']}/timeline", headers=auth_headers)
    assert timeline.status_code == 200
    tool_codes = {
        item.get("tool_code")
        for item in timeline.json()["data"]
        if item.get("kind") == "tool_call"
    }
    assert "query_order_statistics" in tool_codes
    assert "query_sales_summary" in tool_codes
    assert "query_logistics_statistics" in tool_codes
