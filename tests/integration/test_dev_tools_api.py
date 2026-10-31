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
            connection.execute(text("select 1 from orders where order_no = 'SO20261030001'"))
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


def test_dev_tools_list_and_query_order(client: TestClient, auth_headers: dict[str, str]) -> None:
    from infrastructure.config.settings import get_settings

    assert get_settings().is_dev_tool_playground_enabled() is True

    listed = client.get("/api/v1/dev/tools", headers=auth_headers)
    assert listed.status_code == 200
    codes = {item["code"] for item in listed.json()["data"]}
    assert "query_order" in codes

    executed = client.post(
        "/api/v1/dev/tools/execute",
        headers=auth_headers,
        json={"tool_code": "query_order", "input": {"order_no": "SO20261030001"}},
    )
    assert executed.status_code == 200
    payload = executed.json()["data"]
    assert payload["local_only"] is True
    assert payload["result"]["order_id"] == "SO20261030001"
    assert payload["result"]["tracking_no"] == "SF123456789"
