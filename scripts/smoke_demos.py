"""Smoke the six product demos against a running API + seeded DB."""

from __future__ import annotations

import os
import sys

import httpx

BASE = os.getenv("SMOKE_API_BASE", "http://localhost:8002/api/v1")
USERNAME = os.getenv("SMOKE_USERNAME", "allen")
PASSWORD = os.getenv("SMOKE_PASSWORD", "WorkOS@2026")

PRODUCT_DEMOS = {
    "cs-complaint",
    "knowledge-qa",
    "ops-analytics",
    "competitor-research",
    "content-draft",
    "meeting-minutes",
}


def main() -> int:
    client = httpx.Client(base_url=BASE, timeout=90.0)
    login = client.post("/auth/login", json={"username": USERNAME, "password": PASSWORD})
    login.raise_for_status()
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    demos = client.get("/demos", headers=headers)
    demos.raise_for_status()
    codes = {item["code"] for item in demos.json()["data"]}
    assert codes == PRODUCT_DEMOS, codes

    agents = client.get("/agents", headers=headers)
    agents.raise_for_status()
    agent_codes = {item["code"] for item in agents.json()["data"]}
    for required in (
        "customer-service-agent",
        "knowledge-agent",
        "data-agent",
        "research-agent",
        "content-agent",
        "meeting-agent",
    ):
        assert required in agent_codes, f"missing visible agent {required}"

    # Approval-gated demos
    for code in ("cs-complaint", "content-draft"):
        response = client.post(f"/demos/{code}/run", headers=headers, json={"auto_approve": True})
        response.raise_for_status()
        payload = response.json()["data"]
        assert payload["task_status"] == "COMPLETED", (code, payload.get("task_status"))

    # Auto R1/R2 demos
    for code in ("knowledge-qa", "ops-analytics", "competitor-research", "meeting-minutes"):
        response = client.post(f"/demos/{code}/run", headers=headers, json={})
        response.raise_for_status()
        payload = response.json()["data"]
        assert payload["task_status"] == "COMPLETED", (code, payload.get("task_status"))
        if code == "knowledge-qa":
            assert payload.get("answer")
        if code == "ops-analytics":
            assert (payload.get("metrics") or {}).get("orders")
        if code == "meeting-minutes":
            assert payload.get("action_items")

    print("smoke six product demos OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"smoke failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
