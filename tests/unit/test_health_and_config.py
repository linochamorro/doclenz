import shutil
from pathlib import Path
from uuid import uuid4

from app.core.config import Settings
from app.core.version import APP_VERSION
from app.main import app, create_app
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_health_returns_ok_status() -> None:
    response = TestClient(app).get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_exposes_local_defaults() -> None:
    expected_version = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    response = TestClient(app).get("/api/v1/health")

    assert response.json() == {
        "status": "ok",
        "db_backend": "sqlite",
        "llm_enabled": False,
        "version": expected_version,
    }


def test_health_version_reads_app_root_and_falls_back() -> None:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp22-health-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        (root / "VERSION").write_text("9.9.9\n", encoding="utf-8")
        app_with_root = create_app(
            settings_override=Settings(_env_file=None, app_root=str(root))
        )
        response = TestClient(app_with_root).get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["version"] == "9.9.9"

        empty = root / "empty"
        empty.mkdir()
        app_without_version = create_app(
            settings_override=Settings(_env_file=None, app_root=str(empty))
        )
        fallback = TestClient(app_without_version).get("/api/v1/health")
        assert fallback.status_code == 200
        assert fallback.json()["version"] == APP_VERSION
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_settings_accept_explicit_values() -> None:
    settings = Settings(_env_file=None, db_backend="sqlite", llm_enabled=True)

    assert settings.db_backend == "sqlite"
    assert settings.llm_enabled is True
