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
            connection.execute(text("select 1 from agents where code = 'content-agent'"))
            connection.execute(text("select 1 from agents where code = 'meeting-agent'"))
            connection.execute(text("select 1 from content_drafts limit 1"))
        return True
    except Exception:
        # table may be empty but must exist
        try:
            engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
            with engine.connect() as connection:
                connection.execute(text("select 1 from content_drafts where false"))
                connection.execute(text("select 1 from meeting_records where false"))
                connection.execute(text("select 1 from agents where code = 'content-agent'"))
            return True
        except Exception:
            return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL / content-meeting unavailable")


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


def test_visible_agents_include_content_meeting(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    codes = {item["code"] for item in client.get("/api/v1/agents", headers=auth_headers).json()["data"]}
    assert "content-agent" in codes
    assert "meeting-agent" in codes


def test_content_demo_auto_approve(client: TestClient, auth_headers: dict[str, str]) -> None:
    ran = client.post(
        "/api/v1/demos/content-draft/run",
        headers=auth_headers,
        json={"auto_approve": True},
    )
    assert ran.status_code == 200
    payload = ran.json()["data"]
    assert payload["task_status"] == "COMPLETED"
    assert "draft_content" in (payload.get("tool_codes") or [])
    assert "publish_content" in (payload.get("tool_codes") or [])
    assert payload.get("draft_no")

    listed = client.get("/api/v1/business/content-drafts", headers=auth_headers)
    assert listed.status_code == 200
    assert any(item["draft_no"] == payload["draft_no"] for item in listed.json()["data"])


def test_meeting_demo_completes(client: TestClient, auth_headers: dict[str, str]) -> None:
    ran = client.post(
        "/api/v1/demos/meeting-minutes/run",
        headers=auth_headers,
        json={"auto_approve": False},
    )
    assert ran.status_code == 200
    payload = ran.json()["data"]
    assert payload["task_status"] == "COMPLETED"
    assert "summarize_meeting" in (payload.get("tool_codes") or [])
    assert "extract_action_items" in (payload.get("tool_codes") or [])
    assert payload.get("action_items")
