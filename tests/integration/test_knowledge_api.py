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


def test_list_knowledge_and_search(client: TestClient, auth_headers: dict[str, str]) -> None:
    spaces = client.get("/api/v1/knowledge", headers=auth_headers)
    assert spaces.status_code == 200
    body = spaces.json()
    assert body["success"] is True
    assert len(body["data"]) >= 1
    space_id = body["data"][0]["id"]

    detail = client.get(f"/api/v1/knowledge/{space_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["document_count"] >= 1

    search = client.post(
        f"/api/v1/knowledge/{space_id}/search",
        headers=auth_headers,
        json={"query": "X100 售后政策", "limit": 3, "mode": "hybrid"},
    )
    assert search.status_code == 200
    hits = search.json()["data"]
    assert len(hits) >= 1
    assert "售后" in hits[0]["content"] or hits[0]["score"] > 0


def test_build_context_includes_knowledge(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    knowledge_agent = next(agent for agent in agents if agent["code"] == "knowledge-agent")
    response = client.post(
        "/api/v1/context/build",
        headers=auth_headers,
        json={
            "query": "X100 售后政策是什么？",
            "agent_id": knowledge_agent["id"],
        },
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"]["username"] == "allen"
    assert len(data["knowledge"]) >= 1
    assert data["permissions"]["permissions"]
