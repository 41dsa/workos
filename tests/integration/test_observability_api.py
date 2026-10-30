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


def test_metrics_and_traces(client: TestClient, auth_headers: dict[str, str]) -> None:
    metrics = client.get("/api/v1/observability/metrics", headers=auth_headers)
    assert metrics.status_code == 200
    data = metrics.json()["data"]
    assert data["task_count"] >= 1
    assert "total_tokens" in data

    traces = client.get("/api/v1/observability/traces", headers=auth_headers)
    assert traces.status_code == 200
    items = traces.json()["data"]
    assert len(items) >= 1

    detail = client.get(f"/api/v1/observability/traces/{items[0]['id']}", headers=auth_headers)
    assert detail.status_code == 200
    tree = detail.json()["data"]
    assert tree["spans"]
    assert tree["total_tokens"] >= 0


def test_audit_logs_include_login(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/audit-logs?limit=50", headers=auth_headers)
    assert response.status_code == 200
    actions = {item["action"] for item in response.json()["data"]}
    assert "auth.login" in actions
