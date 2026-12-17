"""IMP23-T03 hotfix: puente de compatibilidad para instalaciones legadas v1.0.2."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from uuid import uuid4

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BUILD_RELEASE_PATH = PROJECT_ROOT / "tools" / "scripts" / "build-release.py"

# Whitelist real del actualizador empaquetado en v1.0.2 (commit d8892c9).
LEGACY_V1_0_2_EXACT = {
    "VERSION",
    "backend/alembic.ini",
    "backend/pyproject.toml",
    "backend/uv.lock",
    ".env.example",
    "tools/dist/Iniciar-DocLenz.bat",
    "tools/dist/apply-update.ps1",
}
LEGACY_V1_0_2_PREFIXES = ("backend/app/", "backend/alembic/", "frontend/dist/")
BRIDGE_PAYLOAD_FILES = {
    "VERSION",
    "backend/app/modules/settings/updater.py",
    "tools/dist/apply-update.ps1",
    "tools/dist/Iniciar-DocLenz.bat",
}


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp23-bridge-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _load_build_release() -> ModuleType:
    spec = importlib.util.spec_from_file_location("imp23_build_release_bridge", BUILD_RELEASE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _legacy_allows(relative: str) -> bool:
    return relative in LEGACY_V1_0_2_EXACT or relative.startswith(LEGACY_V1_0_2_PREFIXES)


def test_legacy_v102_whitelist_rejects_new_v103_entries() -> None:
    # Causa raíz del fallo real: v1.0.2 valida con esta whitelist antes de aplicar.
    assert not _legacy_allows("tools/dist/Iniciar-DocLenz.vbs")
    assert not _legacy_allows("tools/dist/Detener-DocLenz.bat")

    sys.path.insert(0, str(PROJECT_ROOT / "backend"))
    from app.modules.settings import updater

    assert "tools/dist/" in updater.UPDATE_WHITELIST_PREFIXES
    assert "tools/dist/Iniciar-DocLenz.vbs" not in updater.UPDATE_WHITELIST_EXACT
    assert "tools/dist/Detener-DocLenz.bat" not in updater.UPDATE_WHITELIST_EXACT
    assert updater._is_whitelisted_path("tools/dist/Iniciar-DocLenz.vbs") is True
    assert updater._is_whitelisted_path("tools/dist/Detener-DocLenz.bat") is True


def test_build_legacy_bridge_is_accepted_by_v102_and_updates_worker(work_dir: Path) -> None:
    module = _load_build_release()
    result = module.build_legacy_bridge(source_root=PROJECT_ROOT, output_dir=work_dir)

    assert result == {
        "version": "1.0.2",
        "bridge_zip": "doclenz-update-v1.0.2-bridge.zip",
    }
    bridge = work_dir / "doclenz-update-v1.0.2-bridge.zip"
    assert bridge.is_file()
    with zipfile.ZipFile(bridge) as archive:
        names = set(archive.namelist())
        assert names == BRIDGE_PAYLOAD_FILES | {"manifest.json"}
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        assert manifest["format_version"] == 1
        assert manifest["app"] == "doclenz"
        assert manifest["version"] == "1.0.2"
        listed = {item["path"]: item for item in manifest["files"]}
        assert set(listed) == BRIDGE_PAYLOAD_FILES
        assert archive.read("VERSION") == b"1.0.2\n"
        for relative, item in listed.items():
            assert _legacy_allows(relative), relative
            content = archive.read(relative)
            assert hashlib.sha256(content).hexdigest() == item["sha256"]
            assert len(content) == item["size"]

        updater_source = archive.read("backend/app/modules/settings/updater.py").decode("utf-8")
        assert '"tools/dist/"' in updater_source
        assert "UPDATE_WHITELIST_PREFIXES" in updater_source
        assert "_EXCLUDED_UPDATE_PATHS" in updater_source
        assert "generar-release.bat" in updater_source.lower()
        apply_source = archive.read("tools/dist/apply-update.ps1").decode("utf-8")
        assert "app.adapters.ocr.model_assets" in apply_source
        assert "Update-DocLenzShortcuts" in apply_source
        bat_source = archive.read("tools/dist/Iniciar-DocLenz.bat").decode("utf-8")
        assert "-WindowStyle Hidden" in bat_source
        assert "doclenz.log" in bat_source


def test_build_legacy_bridge_cli_writes_only_bridge(
    work_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_build_release()
    code = module.main(["--legacy-bridge", "--output-dir", str(work_dir)])
    captured = capsys.readouterr()
    assert code == 0
    assert "doclenz-update-v1.0.2-bridge.zip" in captured.out
    names = sorted(path.name for path in work_dir.iterdir())
    assert names == ["doclenz-update-v1.0.2-bridge.zip"]


def test_build_legacy_bridge_rejects_missing_source_file(work_dir: Path) -> None:
    module = _load_build_release()
    source = work_dir / "source"
    source.mkdir(parents=True)
    (source / "VERSION").write_text("1.0.3\n", encoding="utf-8")
    target = source / "backend" / "app" / "modules" / "settings" / "updater.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("# synthetic updater\n", encoding="utf-8")
    with pytest.raises(module.ReleaseError):
        module.build_legacy_bridge(source_root=source, output_dir=work_dir / "out")
