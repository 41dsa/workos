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
            connection.execute(text("select 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL unavailable")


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
    token = login.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_list_runtimes_includes_mock_and_providers(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/runtimes", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    codes = {item["code"] for item in body["data"]}
    assert "mock-runtime" in codes
    assert "dify-runtime" in codes
    assert "coze-runtime" in codes
    assert "n8n-runtime" in codes
    assert "langgraph-runtime" in codes


def test_mock_runtime_health_and_execute(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    runtimes = client.get("/api/v1/runtimes", headers=auth_headers).json()["data"]
    mock = next(item for item in runtimes if item["code"] == "mock-runtime")

    health = client.post(f"/api/v1/runtimes/{mock['id']}/health", headers=auth_headers)
    assert health.status_code == 200
    assert health.json()["data"]["healthy"] is True

    execute = client.post(
        f"/api/v1/runtimes/{mock['id']}/execute",
        headers=auth_headers,
        json={
            "input": {"query": "处理 ACME 询盘"},
            "context": {"agent_code": "sales-agent"},
        },
    )
    assert execute.status_code == 200
    data = execute.json()["data"]
    assert data["status"] == "success"
    assert data["output"]["runtime"] == "mock"
    assert data.get("execution_id")


def test_update_coze_runtime_endpoint(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    runtimes = client.get("/api/v1/runtimes", headers=auth_headers).json()["data"]
    coze = next(item for item in runtimes if item["code"] == "coze-runtime")

    updated = client.put(
        f"/api/v1/runtimes/{coze['id']}",
        headers=auth_headers,
        json={
            "endpoint": "https://api.coze.cn",
            "api_key": "test-coze-key",
            "config": {"bot_id": "bot-demo", "user_id": "allen"},
        },
    )
    assert updated.status_code == 200
    body = updated.json()["data"]
    assert body["endpoint"] == "https://api.coze.cn"
    assert body["status"] == "active"
    assert body["has_api_key"] is True
    assert body["config"]["bot_id"] == "bot-demo"
    assert "api_key" not in body

    restored = client.put(
        f"/api/v1/runtimes/{coze['id']}",
        headers=auth_headers,
        json={"endpoint": None, "api_key": "", "status": "disconnected", "config": {}},
    )
    assert restored.status_code == 200
    assert restored.json()["data"]["status"] == "disconnected"
    assert restored.json()["data"]["endpoint"] is None


def test_dify_runtime_resources_and_executions(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    runtimes = client.get("/api/v1/runtimes", headers=auth_headers).json()["data"]
    dify = next(item for item in runtimes if item["code"] == "dify-runtime")
    resources = client.get(
        f"/api/v1/runtimes/{dify['id']}/resources",
        headers=auth_headers,
    )
    assert resources.status_code == 200
    items = resources.json()["data"]
    assert any(item["resource_type"] == "workflow" for item in items)

    created = client.post(
        f"/api/v1/runtimes/{dify['id']}/resources",
        headers=auth_headers,
        json={
            "name": "售后工单 Workflow",
            "resource_type": "workflow",
            "resource_id": "after-sales-wf",
            "api_key": "app-resource-key",
            "metadata": {"app_id": "app-after-sales"},
        },
    )
    assert created.status_code == 200
    body = created.json()["data"]
    assert body["name"] == "售后工单 Workflow"
    assert body["has_api_key"] is True
    assert "api_key" not in body.get("metadata", {})

    listed = client.get(
        f"/api/v1/runtimes/{dify['id']}/resources",
        headers=auth_headers,
    ).json()["data"]
    assert len(listed) >= 2

    executions = client.get(
        f"/api/v1/runtimes/{dify['id']}/executions",
        headers=auth_headers,
    )
    assert executions.status_code == 200
    payload = executions.json()["data"]
    assert "items" in payload
    assert "stats" in payload
