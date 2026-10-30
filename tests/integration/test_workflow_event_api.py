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


def test_list_workflows_and_subscriptions(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    workflows = client.get("/api/v1/workflows", headers=auth_headers)
    subscriptions = client.get("/api/v1/event-subscriptions", headers=auth_headers)
    assert workflows.status_code == 200
    assert subscriptions.status_code == 200
    codes = {item["code"] for item in workflows.json()["data"]}
    assert "supplier-delay-risk" in codes
    types = {item["event_type"] for item in subscriptions.json()["data"]}
    assert "erp.supplier.delayed" in types


def test_publish_supplier_delay_dispatches_workflow(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/v1/events",
        headers=auth_headers,
        json={
            "type": "erp.supplier.delayed",
            "source": "mock-erp",
            "subject_type": "supplier",
            "subject_id": "SUP-A",
            "payload": {
                "supplier": "Supplier A",
                "delay_days": 5,
                "impacted_orders": ["SO-10291"],
            },
            "dispatch": True,
        },
    )
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["event"]["status"] == "processed"
    assert len(body["dispatches"]) >= 1
    assert body["dispatches"][0]["action"] == "workflow_run"
    assert body["dispatches"][0]["status"] == "COMPLETED"

    runs = client.get("/api/v1/workflow-runs", headers=auth_headers)
    assert runs.status_code == 200
    assert len(runs.json()["data"]) >= 1
