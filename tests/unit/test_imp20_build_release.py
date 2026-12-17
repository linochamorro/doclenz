"""IMP20-T01 (CA-03): empaquetador reproducible, guardia de prohibidos e instalador."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from types import ModuleType
from uuid import uuid4

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = PROJECT_ROOT / "tools" / "scripts" / "build-release.py"
DIST_DIR = PROJECT_ROOT / "tools" / "dist"
_PROHIBITED_ENTRIES = [
    "data/doclenz.db",
    ".env",
    ".env.local",
    ".backups/doclenz-backup-20261214-01.zip",
    ".git/config",
    ".venv/pyvenv.cfg",
    "node_modules/pkg/index.js",
    "tests/unit/test_probe.py",
    "reports/probe.md",
    "temporary/probe.txt",
    ".agents/roles/developer.md",
    ".pi/probe.json",
    "docs/sdd/probe.md",
    "IMP/probe.txt",
    "IMP2/probe.txt",
    "frontend/dist/leak.db",
    "frontend/dist/leak.sqlite3",
    "frontend/dist/leak.sqlite-wal",
    "backend/app/.env",
    "tools/dist/Generar-Release.bat",
    "tools/dist/GENERAR-RELEASE.BAT",
]


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp20-release-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _load_build_release() -> ModuleType:
    spec = importlib.util.spec_from_file_location("imp20_build_release", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _synthetic_source(root: Path, *, version: str = "3.2.1") -> Path:
    files = {
        "VERSION": f"{version}\n",
        "backend/app/main.py": "print('synthetic app')\n",
        "backend/app/core/config.py": "VALUE = 1\n",
        "backend/alembic.ini": "[alembic]\nscript_location = alembic\n",
        "backend/alembic/env.py": "# synthetic alembic\n",
        "backend/pyproject.toml": f'[project]\nname = "doclenz-backend"\nversion = "{version}"\n',
        "backend/uv.lock": 'version = 1\n[[package]]\nname = "doclenz-backend"\nversion = "' + version + '"\n',
        "frontend/dist/index.html": "<!doctype html><title>synthetic</title>\n",
        "frontend/dist/assets/app.js": "console.log('synthetic');\n",
        "frontend/package.json": (
            '{\n  "name": "doclenz-frontend",\n'
            f'  "version": "{version}",\n  "private": true\n}}\n'
        ),
        "tools/dist/Iniciar-DocLenz.bat": "@echo off\n",
        "tools/dist/Iniciar-DocLenz.vbs": "Option Explicit\n",
        "tools/dist/Detener-DocLenz.bat": "@echo off\n",
        "tools/dist/apply-update.ps1": "param([string]$AppRoot)\n",
        "tools/dist/Instalar-DocLenz.bat": "@echo off\n",
        "tools/dist/install-doclenz.ps1": "Set-StrictMode -Version Latest\n",
        "tools/dist/README-INSTALACION.txt": "DocLenz synthetic installer\n",
        "tools/dist/Generar-Release.bat": "@echo off\n",
        ".env.example": "DOCLENZ_ENV=local\n",
    }
    for relative, content in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


def _manifest_from_archive(archive: zipfile.ZipFile) -> dict[str, object]:
    return json.loads(archive.read("manifest.json").decode("utf-8"))


def _verify_update_zip(update_zip: Path, expected_version: str | None = None) -> None:
    with zipfile.ZipFile(update_zip) as archive:
        names = archive.namelist()
        assert "manifest.json" in names
        assert len(names) == len(set(names))
        manifest = _manifest_from_archive(archive)
        assert manifest["format_version"] == 1
        assert manifest["app"] == "doclenz"
        assert isinstance(manifest["version"], str) and manifest["version"]
        if expected_version is not None:
            assert manifest["version"] == expected_version
        built_at = manifest["built_at"]
        assert isinstance(built_at, str)
        parsed = datetime.fromisoformat(built_at)
        assert parsed.tzinfo is not None
        files = manifest["files"]
        assert isinstance(files, list) and files
        listed: dict[str, dict[str, object]] = {}
        for item in files:
            assert isinstance(item, dict)
            path = item["path"]
            assert isinstance(path, str)
            assert path not in listed
            listed[path] = item
        assert "manifest.json" not in listed
        assert "VERSION" in listed
        assert ".env.example" in listed
        assert set(names) - {"manifest.json"} == set(listed)
        for path, item in listed.items():
            content = archive.read(path)
            assert isinstance(item["size"], int) and item["size"] == len(content)
            assert item["sha256"] == hashlib.sha256(content).hexdigest()
        for path in names:
            normalized = path.lower()
            assert not normalized.startswith(("data/", ".backups/", ".git/", "tests/", "reports/", "temporary/", ".agents/", ".pi/"))
            assert not normalized.endswith((".db", ".sqlite", ".sqlite3", ".sqlite-wal", ".sqlite-shm"))
            assert path not in {".env", ".env.local"}


def test_gitignore_excludes_dist_releases() -> None:
    lines = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "dist-releases/" in {line.strip() for line in lines}


def test_validate_release_entries_rejects_every_prohibited_path() -> None:
    module = _load_build_release()
    allowed = [
        "manifest.json",
        "VERSION",
        ".env.example",
        "backend/app/main.py",
        "backend/alembic/versions/abc.py",
        "backend/alembic.ini",
        "backend/pyproject.toml",
        "backend/uv.lock",
        "frontend/dist/index.html",
        "frontend/dist/assets/app.js",
        "tools/dist/Iniciar-DocLenz.bat",
        "tools/dist/Iniciar-DocLenz.vbs",
        "tools/dist/Detener-DocLenz.bat",
        "tools/dist/apply-update.ps1",
    ]
    module.validate_release_entries(allowed)
    for entry in _PROHIBITED_ENTRIES:
        with pytest.raises(module.ReleaseError):
            module.validate_release_entries([entry])


def test_build_release_synthetic_tree_writes_manifest_and_installer(work_dir: Path) -> None:
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source")
    (source / ".env").write_text("DOCLENZ_AUTH_SECRET=synthetic-leak\n", encoding="utf-8")
    (source / "data").mkdir()
    (source / "data" / "doclenz.db").write_text("synthetic db leak", encoding="utf-8")
    (source / "tests").mkdir()
    (source / "tests" / "probe.py").write_text("assert True\n", encoding="utf-8")
    output = work_dir / "out"

    module.build_release(
        source_root=source, output_dir=output, skip_build=True
    )

    update_zip = output / "doclenz-update-v3.2.1.zip"
    installer_zip = output / "doclenz-installer-v3.2.1.zip"
    assert update_zip.is_file()
    assert installer_zip.is_file()
    _verify_update_zip(update_zip, expected_version="3.2.1")
    with zipfile.ZipFile(update_zip) as archive:
        names = set(archive.namelist())
        assert "backend/app/main.py" in names
        assert "frontend/dist/index.html" in names
        assert "tools/dist/Iniciar-DocLenz.bat" in names
        assert "tools/dist/Iniciar-DocLenz.vbs" in names
        assert "tools/dist/Detener-DocLenz.bat" in names
        assert "tools/dist/apply-update.ps1" in names
        assert "tools/dist/README-INSTALACION.txt" in names
        assert "tools/dist/Generar-Release.bat" not in names
        assert "tools/dist/Instalar-DocLenz.bat" not in names
        assert "tools/dist/install-doclenz.ps1" not in names
        assert ".env" not in names
        assert not any(name.startswith("data/") for name in names)
        assert not any(name.startswith("tests/") for name in names)

    with zipfile.ZipFile(installer_zip) as installer:
        installer_names = set(installer.namelist())
        assert installer_names == {
            "Instalar-DocLenz.bat",
            "scripts/install-doclenz.ps1",
            "README-INSTALACION.txt",
            "doclenz-update-v3.2.1.zip",
        }
        assert "Generar-Release.bat" not in installer_names
        assert installer.read("doclenz-update-v3.2.1.zip") == update_zip.read_bytes()


def test_build_release_with_explicit_version_rewrites_packaged_version(
    work_dir: Path,
) -> None:
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source", version="3.2.1")
    output = work_dir / "out"

    module.build_release(
        source_root=source,
        output_dir=output,
        version="9.9.9",
        skip_build=True,
    )

    update_zip = output / "doclenz-update-v9.9.9.zip"
    assert update_zip.is_file()
    expected_content = b"9.9.9\n"
    expected_sha = hashlib.sha256(expected_content).hexdigest()
    with zipfile.ZipFile(update_zip) as archive:
        version_content = archive.read("VERSION")
        assert version_content == expected_content
        assert version_content.decode("utf-8").replace("\r\n", "\n") == "9.9.9\n"
        manifest = _manifest_from_archive(archive)
        assert manifest["version"] == "9.9.9"
        files = manifest["files"]
        assert isinstance(files, list)
        listed = {
            item["path"]: item
            for item in files
            if isinstance(item, dict) and isinstance(item.get("path"), str)
        }
        assert listed["VERSION"] == {
            "path": "VERSION",
            "sha256": expected_sha,
            "size": len(expected_content),
        }
    assert (source / "VERSION").read_text(encoding="utf-8") == "3.2.1\n"

    backend_path = str(PROJECT_ROOT / "backend")
    if backend_path not in sys.path:
        sys.path.insert(0, backend_path)
    from app.modules.settings import updater

    inspected = updater.inspect_update_archive(update_zip, current_version="3.2.1")
    assert inspected["valid"] is True
    assert inspected["target_version"] == "9.9.9"
    validated = updater.validate_update_archive(update_zip, current_version="3.2.1")
    assert validated.target_version == "9.9.9"
    version_specs = [spec for spec in validated.files if spec.path == "VERSION"]
    assert len(version_specs) == 1
    assert version_specs[0].sha256 == expected_sha
    assert version_specs[0].size == len(expected_content)


def test_build_release_aborts_when_prohibited_file_is_inside_whitelisted_tree(
    work_dir: Path,
) -> None:
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source")
    leak = source / "frontend" / "dist" / "data" / "leak.txt"
    leak.parent.mkdir(parents=True)
    leak.write_text("synthetic leak", encoding="utf-8")
    output = work_dir / "out"

    with pytest.raises(module.ReleaseError):
        module.build_release(source_root=source, output_dir=output, skip_build=True)

    assert not update_zip_exists(output, "3.2.1")


def update_zip_exists(output: Path, version: str) -> bool:
    return (output / f"doclenz-update-v{version}.zip").exists()


def _remove_link(link: Path) -> None:
    if not link.exists() and not link.is_symlink():
        return
    try:
        link.unlink()
    except OSError:
        try:
            os.rmdir(link)
        except OSError:
            pass


def _assert_no_release_zips(output: Path) -> None:
    if output.exists():
        assert [path.name for path in output.iterdir() if path.suffix == ".zip"] == []
        assert list(output.iterdir()) == []


def test_build_release_rejects_nested_directory_junction(work_dir: Path) -> None:
    if os.name != "nt":
        pytest.skip("Las junctions reales solo están disponibles en Windows")
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source")
    external = work_dir / "external-junction"
    external.mkdir()
    (external / "marker.txt").write_text("external marker\n", encoding="utf-8")
    link = source / "frontend" / "dist" / "junction-link"
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(external)],
        capture_output=True,
        text=True,
        check=False,
    )
    is_junction = getattr(link, "is_junction", lambda: False)()
    if result.returncode != 0 or not is_junction:
        pytest.skip("No se pudo crear la junction real en este entorno")
    output = work_dir / "out"
    try:
        with pytest.raises(module.ReleaseError):
            module.build_release(source_root=source, output_dir=output, skip_build=True)
        _assert_no_release_zips(output)
    finally:
        _remove_link(link)


def test_build_release_rejects_whitelisted_root_directory_junction(work_dir: Path) -> None:
    if os.name != "nt":
        pytest.skip("Las junctions reales solo están disponibles en Windows")
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source")
    dist_dir = source / "frontend" / "dist"
    shutil.rmtree(dist_dir)
    external = work_dir / "external-dist"
    (external / "assets").mkdir(parents=True)
    (external / "index.html").write_text("external index\n", encoding="utf-8")
    (external / "assets" / "marker.js").write_text("external marker\n", encoding="utf-8")
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(dist_dir), str(external)],
        capture_output=True,
        text=True,
        check=False,
    )
    is_junction = getattr(dist_dir, "is_junction", lambda: False)()
    if result.returncode != 0 or not is_junction:
        pytest.skip("No se pudo crear la junction real en este entorno")
    output = work_dir / "out"
    try:
        with pytest.raises(module.ReleaseError):
            module.build_release(source_root=source, output_dir=output, skip_build=True)
        _assert_no_release_zips(output)
    finally:
        _remove_link(dist_dir)


def test_build_release_rejects_directory_symlink_outside_source_root(
    work_dir: Path,
) -> None:
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source")
    external = work_dir / "external-symlink"
    external.mkdir()
    (external / "marker.txt").write_text("external marker\n", encoding="utf-8")
    link = source / "frontend" / "dist" / "symlink-link"
    try:
        os.symlink(external, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks no disponibles o sin permisos en este entorno")
    output = work_dir / "out"
    try:
        with pytest.raises(module.ReleaseError):
            module.build_release(source_root=source, output_dir=output, skip_build=True)
        _assert_no_release_zips(output)
    finally:
        _remove_link(link)


def test_build_release_rejects_file_symlink_outside_source_root(work_dir: Path) -> None:
    module = _load_build_release()
    source = _synthetic_source(work_dir / "source")
    external_file = work_dir / "external-file.txt"
    external_file.write_text("external marker\n", encoding="utf-8")
    link = source / "frontend" / "dist" / "assets" / "linked.js"
    try:
        os.symlink(external_file, link)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks no disponibles o sin permisos en este entorno")
    output = work_dir / "out"
    try:
        with pytest.raises(module.ReleaseError):
            module.build_release(source_root=source, output_dir=output, skip_build=True)
        _assert_no_release_zips(output)
    finally:
        _remove_link(link)


def test_build_release_real_repo_with_skip_build(work_dir: Path) -> None:
    if not (PROJECT_ROOT / "frontend" / "dist" / "index.html").is_file():
        pytest.skip("frontend/dist no construido en este entorno; cubierto por árbol sintético")
    module = _load_build_release()
    output = work_dir / "out"
    version = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()

    module.build_release(
        source_root=PROJECT_ROOT, output_dir=output, skip_build=True
    )

    update_zip = output / f"doclenz-update-v{version}.zip"
    installer_zip = output / f"doclenz-installer-v{version}.zip"
    assert update_zip.is_file()
    assert installer_zip.is_file()
    _verify_update_zip(update_zip, expected_version=version)
    with zipfile.ZipFile(update_zip) as archive:
        names = set(archive.namelist())
        assert len(names) == 118
        manifest = _manifest_from_archive(archive)
        assert len(manifest["files"]) == 117
        assert "backend/app/main.py" in names
        assert "backend/app/core/version.py" in names
        assert "backend/app/modules/settings/updater.py" in names
        assert "backend/app/adapters/embeddings/model_assets.py" in names
        assert "tools/dist/Iniciar-DocLenz.vbs" in names
        assert "tools/dist/Detener-DocLenz.bat" in names
        assert "tools/dist/README-INSTALACION.txt" in names
        assert "tools/dist/Generar-Release.bat" not in names
        assert "tools/dist/Instalar-DocLenz.bat" not in names
        assert "tools/dist/install-doclenz.ps1" not in names
        assert not any(name.startswith(("tests/", "reports/", "temporary/", ".agents/", "data/")) for name in names)
        assert not any(name.endswith(("__pycache__", ".pyc")) for name in names)
        assert ".env" not in names
    with zipfile.ZipFile(installer_zip) as installer:
        assert set(installer.namelist()) == {
            "Instalar-DocLenz.bat",
            "scripts/install-doclenz.ps1",
            "README-INSTALACION.txt",
            f"doclenz-update-v{version}.zip",
        }


def _dist_texts() -> dict[str, str]:
    return {
        "Instalar-DocLenz.bat": (DIST_DIR / "Instalar-DocLenz.bat").read_text(encoding="utf-8"),
        "install-doclenz.ps1": (DIST_DIR / "install-doclenz.ps1").read_text(encoding="utf-8"),
        "Iniciar-DocLenz.bat": (DIST_DIR / "Iniciar-DocLenz.bat").read_text(encoding="utf-8"),
        "Iniciar-DocLenz.vbs": (DIST_DIR / "Iniciar-DocLenz.vbs").read_text(encoding="utf-8"),
        "Detener-DocLenz.bat": (DIST_DIR / "Detener-DocLenz.bat").read_text(encoding="utf-8"),
        "apply-update.ps1": (DIST_DIR / "apply-update.ps1").read_text(encoding="utf-8"),
        "README-INSTALACION.txt": (DIST_DIR / "README-INSTALACION.txt").read_text(encoding="utf-8"),
        "Generar-Release.bat": (DIST_DIR / "Generar-Release.bat").read_text(encoding="utf-8"),
    }


def test_tools_dist_static_security_contract() -> None:
    texts = _dist_texts()
    for name, content in texts.items():
        assert content.strip(), name
        assert "invoke-expression" not in content.lower(), name
        assert not re.search(r"\biex\b", content, flags=re.IGNORECASE), name
        assert not re.search(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]", content), name
    bat = texts["Instalar-DocLenz.bat"]
    assert "-STA" in bat
    assert "-ExecutionPolicy Bypass" in bat
    assert "scripts\\install-doclenz.ps1" in bat
    install = texts["install-doclenz.ps1"]
    assert "Set-StrictMode" in install
    assert "FolderBrowserDialog" in install
    assert "Get-Sha256Hex" in install
    assert "SHA256" in install
    assert "DOCLENZ_AUTH_SECRET" in install
    assert "DOCLENZ_JWT_SECRET" not in install
    assert "jwtSecret" not in install
    assert "Test-DevelopmentFolderOrAncestor" in install
    assert "Test-DevelopmentFolderOrAncestor -Path $destination" in install
    assert "Split-Path -Parent" in install
    assert "frontend\\src" in install
    assert "DOCLENZ_MANAGED_RESTART=1" in install
    assert "FASTEMBED_CACHE_PATH=$forwardRoot/data/models/embeddings" in install
    assert "app.adapters.ocr.model_assets" in install
    assert "app.adapters.embeddings.model_assets" in install
    assert "uv-x86_64-pc-windows-msvc.zip" in install
    assert "alembic" in install
    assert "-LiteralPath" in install
    assert "Iniciar-DocLenz.vbs" in install
    assert "Detener DocLenz.lnk" in install
    assert "Detener-DocLenz.bat" in install
    assert "wscript.exe" in install
    assert "$allowedExact" in install
    assert "backend/app/" in install
    release_bat = texts["Generar-Release.bat"]
    assert "VERSION" in release_bat
    assert "uv run --project backend python tools/scripts/build-release.py --version" in release_bat
    assert "dist-releases" in release_bat
    assert "explorer" in release_bat.lower()
    assert "pause" in release_bat.lower()
    assert "if errorlevel 1" in release_bat.lower()
    start = texts["Iniciar-DocLenz.bat"]
    assert "uvicorn" in start
    assert "app.main:app" in start
    assert "127.0.0.1" in start
    assert "8000" in start
    assert "DOCLENZ_MANAGED_RESTART=1" in start
    assert "DOCLENZ_APP_ROOT=%APP_ROOT%" in start
    assert "api/v1/health" in start
    assert "--no-browser" in start.lower()
    assert "DOCLENZ_PORT" in start
    assert "if not defined DOCLENZ_PORT" in start
    assert 'set "DOCLENZ_PORT=8000"' in start
    assert "http://127.0.0.1:%DOCLENZ_PORT%/api/v1/health" in start
    assert "'--port','%DOCLENZ_PORT%'" in start
    assert "127.0.0.1:8000" not in start
    assert "-WindowStyle Hidden" in start
    assert "WindowStyle Minimized" not in start
    assert "data\\logs" in start
    assert "doclenz.log" in start
    assert "5242880" in start
    assert "DOCLENZ_LOG_FILE" in start
    vbs = texts["Iniciar-DocLenz.vbs"]
    assert "WshShell.Run" in vbs
    assert ", 0, False" in vbs
    assert "WScript.Arguments" in vbs
    assert "Iniciar-DocLenz.bat" in vbs
    stop = texts["Detener-DocLenz.bat"]
    assert ".venv" in stop
    assert "python.exe" in stop
    assert "OrdinalIgnoreCase" in stop
    assert "Stop-Process" in stop
    assert "-WindowStyle Hidden" in stop
    apply_update = texts["apply-update.ps1"]
    assert "param(" in apply_update
    assert "$AppRoot" in apply_update
    assert "$JobDir" in apply_update
    assert "$ServerPid" in apply_update
    assert "[int]$Port = 8000" in apply_update
    assert "[bool]$NoBrowser = $true" in apply_update
    assert "AddSeconds(12)" in apply_update
    assert "AddSeconds(5)" in apply_update
    assert "Stop-Process -Id $ServerPid -Force" in apply_update
    assert ".venv" in apply_update
    assert "python.exe" in apply_update
    assert "--no-dev --frozen" in apply_update
    assert "--no-browser" in apply_update
    assert "Start-DocLenzServer" in apply_update
    assert "DOCLENZ_PORT" in apply_update
    assert "update-error.log" in apply_update
    assert "-LiteralPath" in apply_update
    assert "alembic" in apply_update
    assert "Iniciar-DocLenz.bat" in apply_update
    assert "Assert-PayloadMatchesArchive" in apply_update
    assert "manifest.json" in apply_update
    assert "archive.zip" in apply_update
    assert "Get-Sha256Hex" in apply_update
    assert "SHA256" in apply_update
    assert "DOCLENZ_AUTH_SECRET" not in apply_update or "update-error.log" in apply_update
    assert "Iniciar-DocLenz.vbs" in apply_update
    assert "Detener DocLenz.lnk" in apply_update
    assert "app.adapters.ocr.model_assets" in apply_update
    assert "app.adapters.embeddings.model_assets" in apply_update
    assert "FASTEMBED_CACHE_PATH" in apply_update
    assert "Ensure-FastembedCachePath" in apply_update
    assert "Update-DocLenzShortcuts" in apply_update
    assert "$allowedExact" in apply_update
    assert "wscript.exe" in apply_update


def test_install_script_pins_uv_version_and_verifies_sha256_before_extracting() -> None:
    install = (DIST_DIR / "install-doclenz.ps1").read_text(encoding="utf-8")
    expected_url = (
        "https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip"
    )
    expected_sha = "acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c"

    assert expected_url in install
    assert expected_sha in install
    assert "/latest/" not in install
    assert "releases/latest" not in install
    assert "Get-Command" not in install
    assert "$uvCommand" not in install
    download_index = install.index("Invoke-WebRequest -Uri $uvDownloadUrl -OutFile $uvZip -UseBasicParsing")
    # `L02` del Auditor: nunca se reutiliza un uv.exe previo sin rehash.
    assert "Test-Path -LiteralPath $uvExe" not in install[:download_index]
    assert "Remove-Item -LiteralPath $uvDir -Recurse -Force" in install
    assert install.index("if (Test-Path -LiteralPath $uvDir)") < download_index
    assert install.index("New-Item -ItemType Directory -Path $uvDir -Force") < download_index
    hash_index = install.index("$actualUvSha256 = Get-Sha256Hex -FilePath $uvZip")
    check_index = install.index("if ($actualUvSha256 -ne $uvExpectedSha256)")
    extract_index = install.index("Expand-Archive -LiteralPath $uvZip -DestinationPath $uvDir -Force")
    assert download_index < hash_index < check_index < extract_index
    finally_cleanup = install.index("Remove-Item -LiteralPath $uvZip -Force")
    assert extract_index < finally_cleanup


def test_install_script_creates_initial_admin_after_migrations_before_shortcuts() -> None:
    install = (DIST_DIR / "install-doclenz.ps1").read_text(encoding="utf-8")
    readme_install = (DIST_DIR / "README-INSTALACION.txt").read_text(encoding="utf-8")
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")

    assert "Crea el administrador inicial de DocLenz" in install
    assert "& $venvPython -m app.modules.auth.bootstrap" in install
    assert "$attempt -le 3" in install
    env_index = install.index("Import-DotEnvToProcess -Path $envPath")
    migrations_index = install.index("alembic upgrade head")
    bootstrap_index = install.index("& $venvPython -m app.modules.auth.bootstrap")
    shortcut_index = install.index("New-DocLenzShortcut -LinkPath")
    assert env_index < migrations_index < bootstrap_index < shortcut_index
    assert "No se pudo crear el administrador inicial" in install
    assert "Ya puedes iniciar sesion" in install

    for docs_name, docs in (
        ("README-INSTALACION.txt", readme_install),
        ("README.md", readme),
    ):
        normalized = docs.lower()
        assert "administrador inicial" in normalized, docs_name
        assert "usuario" in normalized, docs_name
        assert "nombre visible" in normalized, docs_name
        assert "email opcional" in normalized, docs_name
        assert "12 caracteres" in normalized, docs_name
        assert "dos veces" in normalized, docs_name

    assert "reutiliza `tools/uv/uv.exe`" not in readme


def test_powershell_scripts_parse_without_syntax_errors() -> None:
    executable = shutil.which("powershell.exe") or shutil.which("pwsh")
    if executable is None:
        pytest.skip("PowerShell no disponible en este entorno")
    for name in ("install-doclenz.ps1", "apply-update.ps1"):
        script_path = DIST_DIR / name
        command = (
            "$errors=$null; "
            "[System.Management.Automation.Language.Parser]::ParseFile("
            "$env:DL_PS_SCRIPT, [ref]$null, [ref]$errors) | Out-Null; "
            "if ($errors.Count -gt 0) { $errors | ForEach-Object { $_.Message }; exit 1 }"
        )
        result = subprocess.run(
            [executable, "-NoProfile", "-Command", command],
            env={**__import__("os").environ, "DL_PS_SCRIPT": str(script_path)},
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, (name, result.stdout, result.stderr)
