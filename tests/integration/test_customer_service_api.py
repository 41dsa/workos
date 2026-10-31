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
            connection.execute(text("select 1 from customers where customer_no = 'CUS10001'"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL/CS seed unavailable")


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


def test_get_customer(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/business/customers/CUS10001", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["customer_id"] == "CUS10001"
    assert data["name"] == "张三"
    assert data["tier"] == "VIP"


def test_get_order(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/business/orders/SO20261030001", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["order_id"] == "SO20261030001"
    assert data["customer_id"] == "CUS10001"
    assert data["tracking_no"] == "SF123456789"
    assert data["product_name"] == "智能电热水壶 X100"


def test_get_logistics(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/business/logistics/SF123456789", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["tracking_no"] == "SF123456789"
    assert data["status"] == "stalled"
    assert data["current_location"] == "杭州转运中心"
    assert data["stalled_days"] == 3
    assert data["carrier"] == "顺丰速运"


def test_create_ticket_get_and_reply(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/business/tickets",
        headers=auth_headers,
        json={
            "customer_no": "CUS10001",
            "subject": "API 物流投诉",
            "order_no": "SO20261030001",
            "description": "滞留投诉",
            "category": "logistics",
            "initial_message": "包裹未更新",
        },
    )
    assert created.status_code == 200
    ticket = created.json()["data"]
    ticket_no = ticket["ticket_no"]
    assert ticket["status"] == "open"
    assert len(ticket["messages"]) >= 1

    fetched = client.get(f"/api/v1/business/tickets/{ticket_no}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["ticket_no"] == ticket_no

    replied = client.post(
        f"/api/v1/business/tickets/{ticket_no}/reply",
        headers=auth_headers,
        json={"content": "正在催促承运商处理", "sender_type": "agent"},
    )
    assert replied.status_code == 200
    payload = replied.json()["data"]
    assert payload["message"]["content"] == "正在催促承运商处理"
    assert payload["ticket"]["status"] == "pending_customer"
