from fastapi.testclient import TestClient

from newsroom.api import create_app


def test_health_returns_ok(settings):
    client = TestClient(create_app(settings))
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "newsroom"}
