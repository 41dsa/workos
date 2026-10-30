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
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


@pytest.fixture(scope="module")
def sales_agent_id(client: TestClient, auth_headers: dict[str, str]) -> str:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    sales = next(agent for agent in agents if agent["code"] == "sales-agent")
    return sales["id"]


def test_inquiry_task_waits_for_approval_then_completes(
    client: TestClient,
    auth_headers: dict[str, str],
    sales_agent_id: str,
) -> None:
    created = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "测试 ACME 询盘执行链",
            "agent_id": sales_agent_id,
            "input": {"query": "处理 ACME 500台 X100 询盘"},
            "auto_start": True,
        },
    )
    assert created.status_code == 200
    task = created.json()["data"]
    assert task["status"] == "WAITING_APPROVAL"
    task_id = task["id"]

    timeline = client.get(f"/api/v1/tasks/{task_id}/timeline", headers=auth_headers)
    assert timeline.status_code == 200
    events = timeline.json()["data"]
    assert any(event.get("tool_code") == "CRM.createOpportunity" for event in events)

    resumed = client.post(f"/api/v1/tasks/{task_id}/resume", headers=auth_headers)
    assert resumed.status_code == 200
    assert resumed.json()["data"]["status"] == "COMPLETED"

    executions = client.get(f"/api/v1/tasks/{task_id}/executions", headers=auth_headers)
    assert executions.status_code == 200
    assert executions.json()["data"][0]["status"] == "COMPLETED"


def test_list_tasks_seeded(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/tasks", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()["data"]) >= 20
