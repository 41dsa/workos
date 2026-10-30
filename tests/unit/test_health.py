from fastapi.testclient import TestClient

from apps.api.app.main import app

client = TestClient(app)


def test_health_envelope() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["status"] == "ok"
    assert body["error"] is None
    assert body["request_id"]
    assert response.headers.get("X-Request-ID") == body["request_id"]
