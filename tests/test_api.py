from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app


def override_settings() -> Settings:
    return Settings(mimo_api_key="test-key", agent_api_token="test-token")


SAMPLE_INSPECTION = {
    "status": "healthy",
    "hostname": "linux-test-01",
    "collected_at": "2026-07-26T00:00:00+00:00",
    "checks": {
        "cpu": {"percent": 10},
        "memory": {"percent": 20},
        "disk": {"percent": 30},
        "failed_systemd_units": [],
        "network": {"reachable": True},
    },
}


def test_health() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_raw_inspection(monkeypatch) -> None:
    monkeypatch.setattr("app.main.collect_inspection", lambda settings: SAMPLE_INSPECTION)
    app.dependency_overrides[get_settings] = override_settings
    try:
        with TestClient(app) as client:
            response = client.get(
                "/inspect/raw",
                headers={"X-Agent-Token": "test-token"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["hostname"] == "linux-test-01"


def test_inspection_calls_model(monkeypatch) -> None:
    async def fake_chat(message, system_prompt, settings):
        assert "linux-test-01" in message
        return "服务器整体健康。"

    monkeypatch.setattr("app.main.collect_inspection", lambda settings: SAMPLE_INSPECTION)
    monkeypatch.setattr("app.main.chat_with_mimo", fake_chat)
    app.dependency_overrides[get_settings] = override_settings
    try:
        with TestClient(app) as client:
            response = client.post(
                "/inspect",
                headers={"X-Agent-Token": "test-token"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["model_called"] is True
    assert response.json()["analysis"] == "服务器整体健康。"


def test_inspection_requires_token() -> None:
    app.dependency_overrides[get_settings] = override_settings
    try:
        with TestClient(app) as client:
            response = client.get("/inspect/raw")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
