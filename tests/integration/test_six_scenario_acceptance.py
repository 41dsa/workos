"""Acceptance: six contracted product scenarios are listed and runnable."""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://workos:workos@localhost:5433/workos",
)

PRODUCT_DEMOS = {
    "cs-complaint",
    "knowledge-qa",
    "ops-analytics",
    "competitor-research",
    "content-draft",
    "meeting-minutes",
}

VISIBLE_AGENTS = {
    "customer-service-agent",
    "knowledge-agent",
    "data-agent",
    "research-agent",
    "content-agent",
    "meeting-agent",
}


def _db_available() -> bool:
    try:
        engine = create_engine(DATABASE_URL, connect_args={"connect_timeout": 3})
        with engine.connect() as connection:
            connection.execute(text("select 1 from agents where code = 'meeting-agent'"))
            connection.execute(text("select 1 from content_drafts where false"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL / six-scenario seed unavailable")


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


def test_product_surface_lists(client: TestClient, auth_headers: dict[str, str]) -> None:
    demos = {item["code"] for item in client.get("/api/v1/demos", headers=auth_headers).json()["data"]}
    assert demos == PRODUCT_DEMOS
    agents = {item["code"] for item in client.get("/api/v1/agents", headers=auth_headers).json()["data"]}
    assert VISIBLE_AGENTS <= agents
    assert "sales-agent" not in agents
    assert "finance-agent" not in agents


def test_six_demos_run(client: TestClient, auth_headers: dict[str, str]) -> None:
    research_stub = {
        "provider": "duckduckgo",
        "query": "智能电热水壶竞品",
        "hit_count": 1,
        "hits": [
            {
                "title": "Market note",
                "snippet": "Category growing",
                "url": "https://example.com/market",
                "source": "DuckDuckGo",
            }
        ],
        "raw_answer": "Growing category",
    }

    with patch("services.research.service.search_web", return_value=research_stub):
        for code in ("cs-complaint", "content-draft"):
            response = client.post(
                f"/api/v1/demos/{code}/run",
                headers=auth_headers,
                json={"auto_approve": True},
            )
            assert response.status_code == 200, code
            assert response.json()["data"]["task_status"] == "COMPLETED", code

        for code in ("knowledge-qa", "ops-analytics", "competitor-research", "meeting-minutes"):
            response = client.post(
                f"/api/v1/demos/{code}/run",
                headers=auth_headers,
                json={},
            )
            assert response.status_code == 200, code
            assert response.json()["data"]["task_status"] == "COMPLETED", code
