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


def test_customers_products_orders_seeded(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    customers = client.get("/api/v1/customers", headers=auth_headers)
    products = client.get("/api/v1/products", headers=auth_headers)
    orders = client.get("/api/v1/orders", headers=auth_headers)
    suppliers = client.get("/api/v1/suppliers", headers=auth_headers)
    assert customers.status_code == 200
    assert products.status_code == 200
    assert orders.status_code == 200
    assert suppliers.status_code == 200
    customer_names = {item["name"] for item in customers.json()["data"]}
    product_names = {item["name"] for item in products.json()["data"]}
    order_ids = {item["source_id"] for item in orders.json()["data"]}
    assert "ACME Corporation" in customer_names
    assert "X100" in product_names
    assert "SO-10291" in order_ids
    assert len(suppliers.json()["data"]) >= 4


def test_business_object_relations(client: TestClient, auth_headers: dict[str, str]) -> None:
    orders = client.get("/api/v1/orders", headers=auth_headers).json()["data"]
    order = next(item for item in orders if item["source_id"] == "SO-10291")
    relations = client.get(
        f"/api/v1/business-objects/{order['id']}/relations",
        headers=auth_headers,
    )
    assert relations.status_code == 200
    types = {item["relation_type"] for item in relations.json()["data"]}
    assert "customer_of" in types
    assert "product_of" in types


def test_integrations_test_and_sync(client: TestClient, auth_headers: dict[str, str]) -> None:
    listed = client.get("/api/v1/integrations", headers=auth_headers)
    assert listed.status_code == 200
    items = listed.json()["data"]
    assert len(items) >= 3
    erp = next(item for item in items if item["provider"] == "mock-erp")

    health = client.post(f"/api/v1/integrations/{erp['id']}/test", headers=auth_headers)
    assert health.status_code == 200
    assert health.json()["data"]["healthy"] is True

    sync = client.post(f"/api/v1/integrations/{erp['id']}/sync", headers=auth_headers)
    assert sync.status_code == 200
    assert sync.json()["data"]["upserted"] >= 1
