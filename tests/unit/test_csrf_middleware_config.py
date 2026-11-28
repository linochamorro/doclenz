"""N-07: el middleware CSRF usa `SESSION_COOKIE` y `Settings.api_prefix`."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings  # noqa: E402
from app.core.dependencies import SESSION_COOKIE  # noqa: E402
from app.main import create_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


def test_middleware_honours_configured_api_prefix_and_session_cookie() -> None:
    settings = Settings(
        _env_file=None,
        api_prefix="/custom",
        cors_allowed_origins=("http://allowed.local",),
    )
    app = create_app(settings_override=settings)
    write_path = f"{settings.api_prefix}/write"
    app.add_api_route(write_path, lambda: {"ok": True}, methods=["POST"])
    client = TestClient(app)

    denied = client.post(
        write_path, headers={"Cookie": f"{SESSION_COOKIE}=synthetic"}
    )
    allowed = client.post(
        write_path,
        headers={
            "Cookie": f"{SESSION_COOKIE}=synthetic",
            "Origin": "http://allowed.local",
        },
    )

    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert allowed.status_code == 200
