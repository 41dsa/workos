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
            connection.execute(text("select 1 from agents where code = 'customer-service-agent'"))
            connection.execute(text("select 1 from tools where code = 'reply_customer'"))
            connection.execute(text("select 1 from orders where order_no = 'SO20261030001'"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL / CS agent unavailable")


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


def test_cs_demo_listed(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/demos", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert "cs-complaint" in codes
    assert "inquiry" not in codes


def test_cs_task_waits_for_reply_approval_then_completes(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    cs = next(item for item in agents if item["code"] == "customer-service-agent")
    created = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "处理物流滞留投诉",
            "agent_id": cs["id"],
            "risk_level": "R4",
            "input": {
                "query": "帮我处理物流滞留投诉",
                "customer_no": "CUS10001",
                "order_no": "SO20261030001",
                "tracking_no": "SF123456789",
                "subject": "物流滞留投诉",
                "description": "包裹滞留请处理",
            },
        },
    )
    assert created.status_code == 200
    task = created.json()["data"]
    assert task["status"] == "WAITING_APPROVAL"

    approvals = client.get("/api/v1/approvals?status=pending", headers=auth_headers)
    assert approvals.status_code == 200
    pending = [item for item in approvals.json()["data"] if item["task_id"] == task["id"]]
    assert pending
    assert pending[0]["risk_level"] == "R4"
    assert pending[0]["proposed_action"].get("tool_code") == "reply_customer"
    assert pending[0]["proposed_action"].get("draft_reply")

    blocked = client.post(f"/api/v1/tasks/{task['id']}/resume", headers=auth_headers)
    assert blocked.status_code in {400, 422}
    assert blocked.json().get("success") is False

    approved = client.post(
        f"/api/v1/approvals/{pending[0]['id']}/approve",
        headers=auth_headers,
        json={"comment": "同意回复客户"},
    )
    assert approved.status_code == 200

    refreshed = client.get(f"/api/v1/tasks/{task['id']}", headers=auth_headers)
    assert refreshed.status_code == 200
    done = refreshed.json()["data"]
    assert done["status"] == "COMPLETED"
    assert done["output"].get("need_human") is False
    assert (done["output"].get("result") or {}).get("ticket_no")

    timeline = client.get(f"/api/v1/tasks/{task['id']}/timeline", headers=auth_headers)
    tool_codes = {
        item.get("tool_code")
        for item in timeline.json()["data"]
        if item.get("kind") == "tool_call"
    }
    assert "query_logistics" in tool_codes
    assert "create_ticket" in tool_codes
    assert "reply_customer" in tool_codes
    assert tool_codes & {"runtime.cs_draft", "runtime.cs_draft_fallback"}


def test_cs_demo_auto_approve(client: TestClient, auth_headers: dict[str, str]) -> None:
    ran = client.post(
        "/api/v1/demos/cs-complaint/run",
        headers=auth_headers,
        json={"auto_approve": True},
    )
    assert ran.status_code == 200
    payload = ran.json()["data"]
    assert payload["task_status"] == "COMPLETED"
    assert "reply_customer" in (payload.get("tool_codes") or [])
