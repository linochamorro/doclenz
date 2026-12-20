"""IMP25-T01 (CA-03): Cache-Control sin caché para index.html y caché normal en assets."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.config import Settings
from app.main import create_app

_TEST_KEY = "synthetic-imp25-key-" + "x" * 40
_INDEX = "<!doctype html><html><body><div id='root'>DOCLENZ_IMP25_INDEX</div></body></html>"
_ASSET_JS = "/" + "assets" + "/app-abc123def456.js"
_ASSET_CSS = "/" + "assets" + "/app-abc123def456.css"
_SPA_ROUTE = "/" + "receipts" + "/42"
_NO_CACHE = "no-cache, no-store, must-revalidate"


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp25-cache-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)
        try:
            (PROJECT_ROOT / "tests" / ".tmp").rmdir()
        except OSError:
            pass


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "auth_secret": SecretStr(_TEST_KEY),
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


def _dist(root: Path) -> Path:
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(_INDEX, encoding="utf-8")
    (dist / "assets" / "app-abc123def456.js").write_text(
        "console.log('synthetic-imp25');\n", encoding="utf-8"
    )
    (dist / "assets" / "app-abc123def456.css").write_text(
        "body{color:#0b1220}\n", encoding="utf-8"
    )
    return dist


def test_index_html_no_cache_and_hashed_assets_keep_normal_cache(work_dir: Path) -> None:
    dist = _dist(work_dir)
    client = TestClient(create_app(settings_override=_settings(frontend_dist=str(dist))))

    for path in ("/", "/library", _SPA_ROUTE, "/index.html"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert "DOCLENZ_IMP25_INDEX" in response.text, path
        assert response.headers["cache-control"] == _NO_CACHE, path
        assert response.headers["x-content-type-options"] == "nosniff", path

        head = client.head(path)
        assert head.status_code == 200, path
        assert head.content == b"", path
        assert head.headers["cache-control"] == _NO_CACHE, path
        assert head.headers["x-content-type-options"] == "nosniff", path

    for asset in (_ASSET_JS, _ASSET_CSS):
        response = client.get(asset)
        assert response.status_code == 200, asset
        cache = response.headers.get("cache-control", "").lower()
        assert "no-store" not in cache, asset
        assert "no-cache" not in cache, asset
        assert response.headers["x-content-type-options"] == "nosniff", asset

        head = client.head(asset)
        assert head.status_code == 200, asset
        cache = head.headers.get("cache-control", "").lower()
        assert "no-store" not in cache, asset
        assert "no-cache" not in cache, asset
        assert head.headers["x-content-type-options"] == "nosniff", asset
