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


def test_list_demos(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/demos", headers=auth_headers)
    assert response.status_code == 200
    codes = {item["code"] for item in response.json()["data"]}
    assert codes == {"knowledge-qa"}
    hidden = client.get("/api/v1/demos?include_hidden=true", headers=auth_headers)
    assert hidden.status_code == 200
    assert {item["code"] for item in hidden.json()["data"]} == {
        "inquiry",
        "supplier-risk",
        "knowledge-qa",
    }


def test_demo_inquiry_auto_approve(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/demos/inquiry/run",
        headers=auth_headers,
        json={"auto_approve": True},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["task_status"] == "COMPLETED"
    assert "CRM.getCustomer" in data["tool_codes"]
    assert "CRM.sendMessage" in data["tool_codes"]
    assert data["systems_touched"] == ["mock-crm", "mock-erp"]


def test_demo_supplier_risk(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/demos/supplier-risk/run",
        headers=auth_headers,
        json={},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "completed"
    assert data["workflow_run_id"]
    assert data["task_id"]
    assert "ERP.getOrders" in data["tool_codes"]
    assert "OA.notify" in data["tool_codes"]


def test_demo_knowledge_qa(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.post(
        "/api/v1/demos/knowledge-qa/run",
        headers=auth_headers,
        json={},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["task_status"] == "COMPLETED"
    assert data["answer"]
    assert data["sources"]
    assert data["context_knowledge_hits"] >= 1
