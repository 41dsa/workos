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
            connection.execute(text("select 1 from agents where code = 'knowledge-agent'"))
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


def test_agents_list_hides_legacy(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/agents", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert "knowledge-agent" in codes
    assert "customer-service-agent" in codes
    assert "sales-agent" not in codes
    assert "scm-agent" not in codes
    assert "finance-agent" not in codes


def test_demos_list_visible_product_demos(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/demos", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert codes == {
        "cs-complaint",
        "knowledge-qa",
        "ops-analytics",
        "competitor-research",
        "content-draft",
        "meeting-minutes",
    }
    assert "inquiry" not in codes
    assert "supplier-risk" not in codes


def test_knowledge_agent_task_fallback_and_protocol(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    knowledge = next(item for item in agents if item["code"] == "knowledge-agent")
    created = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "X100 售后政策是什么？",
            "agent_id": knowledge["id"],
            "input": {"query": "X100 售后政策是什么？"},
        },
    )
    assert created.status_code == 200
    task = created.json()["data"]
    assert task["status"] == "COMPLETED"
    output = task["output"] or {}
    assert output.get("summary")
    assert "sources" in output
    assert output.get("need_human") is False
    assert output.get("task_id") == task["id"]

    timeline = client.get(f"/api/v1/tasks/{task['id']}/timeline", headers=auth_headers)
    assert timeline.status_code == 200
    kinds = {item.get("kind") for item in timeline.json()["data"]}
    assert "plan_step" in kinds
    tool_codes = {
        item.get("tool_code")
        for item in timeline.json()["data"]
        if item.get("kind") == "tool_call"
    }
    assert tool_codes & {
        "runtime.dify_rag",
        "runtime.knowledge_fallback",
        "runtime.knowledge_fallback_llm",
    }
