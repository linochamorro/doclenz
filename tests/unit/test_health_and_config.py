from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app


def test_health_returns_ok_status() -> None:
    response = TestClient(app).get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_exposes_local_defaults() -> None:
    response = TestClient(app).get("/api/v1/health")

    assert response.json() == {
        "status": "ok",
        "db_backend": "sqlite",
        "llm_enabled": False,
    }


def test_settings_accept_explicit_values() -> None:
    settings = Settings(_env_file=None, db_backend="sqlite", llm_enabled=True)

    assert settings.db_backend == "sqlite"
    assert settings.llm_enabled is True
