import os
from unittest.mock import patch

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
            connection.execute(text("select 1 from agents where code = 'research-agent'"))
            connection.execute(text("select 1 from tools where code = 'web_search'"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL / research-agent unavailable")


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


def test_agents_list_includes_research(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/agents", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert "research-agent" in codes
    assert "data-agent" in codes
    assert "sales-agent" not in codes


def test_research_demo_listed(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/demos", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert "competitor-research" in codes
    assert "knowledge-qa" in codes
    assert "inquiry" not in codes


def test_research_agent_task_with_stubbed_search(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    research = next(item for item in agents if item["code"] == "research-agent")

    stub = {
        "provider": "duckduckgo",
        "query": "智能电热水壶竞品",
        "hit_count": 2,
        "hits": [
            {
                "title": "Competitor Alpha",
                "snippet": "Leading smart kettle brand in APAC",
                "url": "https://example.com/alpha",
                "source": "DuckDuckGo",
            },
            {
                "title": "Market outlook",
                "snippet": "Category growth mid-single digit",
                "url": "https://example.com/outlook",
                "source": "DuckDuckGo",
            },
        ],
        "raw_answer": "Smart kettles are growing.",
    }

    with patch("services.research.service.search_web", return_value=stub):
        created = client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={
                "title": "智能电热水壶竞品市场要点",
                "agent_id": research["id"],
                "input": {"query": "智能电热水壶竞品市场要点与对比"},
                "risk_level": "R2",
            },
        )
    assert created.status_code == 200
    task = created.json()["data"]
    assert task["status"] == "COMPLETED"
    output = task["output"] or {}
    assert output.get("need_human") is False
    assert output.get("summary")
    assert output.get("sources")
    assert any("example.com" in str(item.get("url") or "") for item in output["sources"])

    timeline = client.get(f"/api/v1/tasks/{task['id']}/timeline", headers=auth_headers)
    assert timeline.status_code == 200
    tool_codes = {
        item.get("tool_code")
        for item in timeline.json()["data"]
        if item.get("kind") == "tool_call"
    }
    assert "web_search" in tool_codes
