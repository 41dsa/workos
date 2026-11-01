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


def test_list_agents_product_catalog(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/agents", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    codes = {agent["code"] for agent in body["data"]}
    assert "customer-service-agent" in codes
    assert "knowledge-agent" in codes
    assert "sales-agent" not in codes
    hidden = client.get("/api/v1/agents?include_hidden=true", headers=auth_headers)
    assert hidden.status_code == 200
    hidden_codes = {agent["code"] for agent in hidden.json()["data"]}
    assert "sales-agent" in hidden_codes


def test_cs_agent_bindings(client: TestClient, auth_headers: dict[str, str]) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    cs = next(agent for agent in agents if agent["code"] == "customer-service-agent")
    detail = client.get(f"/api/v1/agents/{cs['id']}", headers=auth_headers)
    assert detail.status_code == 200
    data = detail.json()["data"]
    assert data["status"] in {"published", "draft"}
    assert len(data["tool_ids"]) >= 1
    assert len(data["versions"]) >= 1


def test_list_skills_and_tools(client: TestClient, auth_headers: dict[str, str]) -> None:
    skills = client.get("/api/v1/skills", headers=auth_headers)
    tools = client.get("/api/v1/tools", headers=auth_headers)
    assert skills.status_code == 200
    assert tools.status_code == 200
    skill_codes = {item["code"] for item in skills.json()["data"]}
    tool_codes = {item["code"] for item in tools.json()["data"]}
    assert "inquire-quote" in skill_codes
    assert "CRM.sendMessage" in tool_codes


def test_update_agent_marks_draft_and_publish(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    agent = next(item for item in agents if item["code"] == "knowledge-agent")
    original_goal = agent["goal"]
    original_risk = agent["risk_level"]
    new_goal = f"{original_goal} · 可编辑"

    updated = client.put(
        f"/api/v1/agents/{agent['id']}",
        headers=auth_headers,
        json={"goal": new_goal, "risk_level": "R2"},
    )
    assert updated.status_code == 200
    body = updated.json()["data"]
    assert body["goal"] == new_goal
    assert body["status"] == "draft"

    published = client.post(
        f"/api/v1/agents/{agent['id']}/publish",
        headers=auth_headers,
    )
    assert published.status_code == 200
    assert published.json()["data"]["status"] == "published"

    restore = client.put(
        f"/api/v1/agents/{agent['id']}",
        headers=auth_headers,
        json={"goal": original_goal, "risk_level": original_risk},
    )
    assert restore.status_code == 200
    client.post(f"/api/v1/agents/{agent['id']}/publish", headers=auth_headers)


def test_create_http_tool_and_preview_cs_plan(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    suffix = os.urandom(3).hex()
    created = client.post(
        "/api/v1/tools",
        headers=auth_headers,
        json={
            "name": f"Demo Lookup {suffix}",
            "code": f"demo.lookup_{suffix}",
            "type": "api",
            "endpoint": "http://127.0.0.1:9/never",
            "risk_level": "R1",
        },
    )
    assert created.status_code == 200
    tool = created.json()["data"]
    assert tool["code"].startswith("demo.lookup_")

    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    cs = next(agent for agent in agents if agent["code"] == "customer-service-agent")
    preview = client.post(
        f"/api/v1/agents/{cs['id']}/preview-plan",
        headers=auth_headers,
        json={
            "tool_ids": [tool["id"]],
            "version_config": {"enable_runtime_draft": False},
        },
    )
    assert preview.status_code == 200
    steps = preview.json()["data"]["steps"]
    assert [item.get("toolCode") or item.get("tool_code") for item in steps] == [
        tool["code"]
    ]


def test_update_agent_bindings_and_version_config(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    agents = client.get("/api/v1/agents", headers=auth_headers).json()["data"]
    cs = next(agent for agent in agents if agent["code"] == "customer-service-agent")
    detail = client.get(f"/api/v1/agents/{cs['id']}", headers=auth_headers).json()["data"]
    original_tools = list(detail["tool_ids"])
    assert original_tools

    tools = client.get("/api/v1/tools", headers=auth_headers).json()["data"]
    query_customer = next(item for item in tools if item["code"] == "query_customer")
    runtimes = client.get("/api/v1/runtimes", headers=auth_headers).json()["data"]
    dify = next(item for item in runtimes if item["code"] == "dify-runtime")
    resources = client.get(
        f"/api/v1/runtimes/{dify['id']}/resources",
        headers=auth_headers,
    ).json()["data"]
    draft = next(item for item in resources if item["resource_id"] == "cs-reply-draft")

    trimmed = [query_customer["id"]]
    updated = client.put(
        f"/api/v1/agents/{cs['id']}",
        headers=auth_headers,
        json={
            "runtime_id": dify["id"],
            "tool_ids": trimmed,
            "version_config": {
                "draft_resource_id": draft["id"],
                "draft_resource_external_id": draft["resource_id"],
            },
        },
    )
    assert updated.status_code == 200
    body = updated.json()["data"]
    assert body["tool_ids"] == trimmed
    assert body["runtime_id"] == dify["id"]
    version = next(
        item for item in body["versions"] if item["version"] == body["current_version"]
    )
    assert version["config"]["draft_resource_id"] == draft["id"]
    assert version["config"]["draft_resource_external_id"] == "cs-reply-draft"

    # restore bindings so other CS demos keep full tool set
    restore = client.put(
        f"/api/v1/agents/{cs['id']}",
        headers=auth_headers,
        json={
            "tool_ids": original_tools,
            "runtime_id": dify["id"],
            "version_config": {
                "draft_resource_id": draft["id"],
                "draft_resource_external_id": "cs-reply-draft",
            },
        },
    )
    assert restore.status_code == 200
    client.post(f"/api/v1/agents/{cs['id']}/publish", headers=auth_headers)
