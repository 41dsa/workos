"""Smoke three Stage12 demos against a running API + seeded DB."""

from __future__ import annotations

import os
import sys

import httpx

BASE = os.getenv("SMOKE_API_BASE", "http://localhost:8002/api/v1")
USERNAME = os.getenv("SMOKE_USERNAME", "allen")
PASSWORD = os.getenv("SMOKE_PASSWORD", "WorkOS@2026")


def main() -> int:
    client = httpx.Client(base_url=BASE, timeout=60.0)
    login = client.post("/auth/login", json={"username": USERNAME, "password": PASSWORD})
    login.raise_for_status()
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    demos = client.get("/demos", headers=headers)
    demos.raise_for_status()
    codes = {item["code"] for item in demos.json()["data"]}
    assert codes == {"inquiry", "supplier-risk", "knowledge-qa"}, codes

    inquiry = client.post("/demos/inquiry/run", headers=headers, json={"auto_approve": True})
    inquiry.raise_for_status()
    assert inquiry.json()["data"]["task_status"] == "COMPLETED"

    scm = client.post("/demos/supplier-risk/run", headers=headers, json={})
    scm.raise_for_status()
    assert scm.json()["data"]["workflow_run_id"]

    kb = client.post("/demos/knowledge-qa/run", headers=headers, json={})
    kb.raise_for_status()
    assert kb.json()["data"]["task_status"] == "COMPLETED"
    assert kb.json()["data"]["answer"]

    print("smoke demos OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"smoke failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
