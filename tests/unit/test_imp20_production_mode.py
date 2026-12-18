"""IMP20-T01 (CA-02): versión canónica, CORS :8000 y SPA de producción local."""

from __future__ import annotations

import re
import shutil
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings
from app.core.dependencies import SESSION_COOKIE
from app.main import create_app

_TEST_KEY = "synthetic-imp20-key-" + "x" * 40
_INDEX = "<!doctype html><html><body><div id='root'>DOCLENZ_SPA_INDEX</div></body></html>"
_JS_PATH = "/" + "assets" + "/app-probe.js"
_CSS_PATH = "/" + "assets" + "/app-probe.css"
_SECRET_OUTSIDE = "TOP-SECRET-OUTSIDE-DIST"


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp20-prod-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "auth_secret": SecretStr(_TEST_KEY),
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


def _dist_tree(root: Path) -> Path:
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(_INDEX, encoding="utf-8")
    (dist / "assets" / "app-probe.js").write_text(
        "console.log('synthetic-app');\n", encoding="utf-8"
    )
    (dist / "assets" / "app-probe.css").write_text(
        "body{color:#0b1220}\n", encoding="utf-8"
    )
    (root / "secret.txt").write_text(_SECRET_OUTSIDE, encoding="utf-8")
    return dist


def test_canonical_version_is_synced_across_artifacts() -> None:
    from app.core import version as version_module

    root_version = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    pyproject = tomllib.loads(
        (PROJECT_ROOT / "backend" / "pyproject.toml").read_text(encoding="utf-8")
    )
    lock_text = (PROJECT_ROOT / "backend" / "uv.lock").read_text(encoding="utf-8")
    lock_match = re.search(
        r'name = "doclenz-backend"\r?\nversion = "([^"]+)"', lock_text
    )

    assert root_version == "1.0.6"
    assert pyproject["project"]["version"] == root_version
    assert lock_match is not None
    assert lock_match.group(1) == root_version
    assert version_module.APP_VERSION == root_version


def test_read_version_reads_root_and_falls_back(work_dir: Path) -> None:
    from app.core.version import read_version

    (work_dir / "VERSION").write_text("2.4.6\n", encoding="utf-8")
    assert read_version(work_dir) == "2.4.6"
    empty = work_dir / "empty"
    empty.mkdir()
    assert read_version(empty) == "1.0.6"


def test_settings_defaults_include_local_production_origins(monkeypatch) -> None:
    monkeypatch.delenv("DOCLENZ_CORS_ALLOWED_ORIGINS", raising=False)
    configured = _settings()

    assert configured.cors_allowed_origins == (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    )
    assert configured.frontend_dist is None
    assert configured.app_root is None
    assert configured.managed_restart is False


def test_settings_accept_comma_separated_origins_from_environment(monkeypatch) -> None:
    monkeypatch.setenv(
        "DOCLENZ_CORS_ALLOWED_ORIGINS",
        "http://127.0.0.1:8000, http://localhost:8000",
    )
    monkeypatch.setenv("DOCLENZ_FRONTEND_DIST", "synthetic-dist")
    monkeypatch.setenv("DOCLENZ_APP_ROOT", "synthetic-root")
    monkeypatch.setenv("DOCLENZ_MANAGED_RESTART", "1")
    configured = _settings()

    assert configured.cors_allowed_origins == (
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    )
    assert configured.frontend_dist == "synthetic-dist"
    assert configured.app_root == "synthetic-root"
    assert configured.managed_restart is True


def test_cors_and_csrf_accept_local_production_origin(work_dir: Path) -> None:
    app = create_app(settings_override=_settings(frontend_dist=str(work_dir / "missing")))
    write_path = "/api/v1/write" + "-probe"
    app.add_api_route(write_path, lambda: {"ok": True}, methods=["POST"])
    client = TestClient(app)

    missing = client.post(write_path, headers={"Cookie": f"{SESSION_COOKIE}=synthetic"})
    denied = client.post(
        write_path,
        headers={
            "Cookie": f"{SESSION_COOKIE}=synthetic",
            "Origin": "http://attacker.invalid",
        },
    )
    ip_origin = client.post(
        write_path,
        headers={
            "Cookie": f"{SESSION_COOKIE}=synthetic",
            "Origin": "http://127.0.0.1:8000",
        },
    )
    localhost_origin = client.post(
        write_path,
        headers={
            "Cookie": f"{SESSION_COOKIE}=synthetic",
            "Origin": "http://localhost:8000",
        },
    )

    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert ip_origin.status_code == 200
    assert ip_origin.headers.get("access-control-allow-origin") == "http://127.0.0.1:8000"
    assert localhost_origin.status_code == 200
    assert localhost_origin.headers.get("access-control-allow-origin") == "http://localhost:8000"


def test_production_dist_serves_spa_assets_and_does_not_shadow_api(
    work_dir: Path,
) -> None:
    dist = _dist_tree(work_dir)
    app = create_app(settings_override=_settings(frontend_dist=str(dist)))
    late_path = "/api/v1/late" + "-probe"
    app.add_api_route(late_path, lambda: {"late": True}, methods=["GET", "POST"])
    client = TestClient(app)

    for spa_path in ("/", "/library", "/login"):
        page = client.get(spa_path)
        assert page.status_code == 200, spa_path
        assert "DOCLENZ_SPA_INDEX" in page.text
        assert page.headers["content-type"].startswith("text/html")

    asset_js = client.get(_JS_PATH)
    assert asset_js.status_code == 200
    assert "synthetic-app" in asset_js.text
    assert "javascript" in asset_js.headers["content-type"]
    asset_css = client.get(_CSS_PATH)
    assert asset_css.status_code == 200
    assert "text/css" in asset_css.headers["content-type"]

    head_index = client.head("/")
    assert head_index.status_code == 200
    assert head_index.content == b""
    head_asset = client.head(_JS_PATH)
    assert head_asset.status_code == 200
    assert head_asset.content == b""

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    late_get = client.get(late_path)
    assert late_get.status_code == 200
    assert late_get.json() == {"late": True}
    late_post = client.post(late_path)
    assert late_post.status_code == 200
    assert late_post.json() == {"late": True}

    missing_api = client.get("/api/v1/inexistente")
    assert missing_api.status_code == 404
    assert missing_api.headers["content-type"].startswith("application/json")
    assert "DOCLENZ_SPA_INDEX" not in missing_api.text

    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "DOCLENZ_SPA_INDEX" not in docs.text
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.headers["content-type"].startswith("application/json")
    assert "paths" in openapi.json()
    redoc = client.get("/redoc")
    assert redoc.status_code == 200
    assert "DOCLENZ_SPA_INDEX" not in redoc.text


def test_production_dist_confines_static_paths_against_traversal(work_dir: Path) -> None:
    dist = _dist_tree(work_dir)
    client = TestClient(create_app(settings_override=_settings(frontend_dist=str(dist))))

    traversal_paths = [
        "/" + ".." + "/secret.txt",
        "/" + "%2e%2e" + "/secret.txt",
        "/" + "%2e%2e%2fsecret.txt",
        "/" + "assets" + "/" + "%2e%2e%2fsecret.txt",
        "/" + "assets" + "/" + "..%5csecret.txt",
        "/" + "..%5csecret.txt",
        "/" + "%2fetc%2fpasswd",
    ]
    for path in traversal_paths:
        response = client.get(path)
        assert _SECRET_OUTSIDE not in response.text, path
        assert response.status_code in {200, 404}, path
        if response.status_code == 200:
            assert "DOCLENZ_SPA_INDEX" in response.text, path

    secret_fallback = client.get("/" + "secret.txt")
    assert _SECRET_OUTSIDE not in secret_fallback.text
    assert "DOCLENZ_SPA_INDEX" in secret_fallback.text


def test_without_dist_root_keeps_json_404(work_dir: Path) -> None:
    missing_dist = work_dir / "not-built-dist"
    client = TestClient(create_app(settings_override=_settings(frontend_dist=str(missing_dist))))

    for path in ("/", "/library"):
        response = client.get(path)
        assert response.status_code == 404, path
        assert response.headers["content-type"].startswith("application/json")
        assert "DOCLENZ_SPA_INDEX" not in response.text
