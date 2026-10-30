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
    return next(agent["id"] for agent in agents if agent["code"] == "sales-agent")


def test_inquiry_creates_approval_and_approve_completes(
    client: TestClient,
    auth_headers: dict[str, str],
    sales_agent_id: str,
) -> None:
    created = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Stage5 ACME 询盘审批链",
            "agent_id": sales_agent_id,
            "input": {"query": "处理 ACME 500台 X100 询盘", "customer": "ACME", "product": "X100"},
            "auto_start": True,
        },
    )
    assert created.status_code == 200
    task = created.json()["data"]
    assert task["status"] == "WAITING_APPROVAL"
    task_id = task["id"]

    # resume directly should be blocked
    blocked = client.post(f"/api/v1/tasks/{task_id}/resume", headers=auth_headers)
    assert blocked.status_code == 422

    approvals = client.get("/api/v1/approvals?status=pending", headers=auth_headers)
    assert approvals.status_code == 200
    pending = [item for item in approvals.json()["data"] if item["task_id"] == task_id]
    assert pending
    approval_id = pending[0]["id"]
    assert pending[0]["risk_level"] == "R4"
    assert pending[0]["action_type"] == "CRM.sendMessage"

    approved = client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        headers=auth_headers,
        json={"comment": "同意发送"},
    )
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "approved"

    task_after = client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert task_after.status_code == 200
    assert task_after.json()["data"]["status"] == "COMPLETED"


def test_list_policies(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/policies", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()["data"]) >= 1
