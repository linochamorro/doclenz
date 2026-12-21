"""IMP23-T01 (CA-01/CA-03/CA-04): scripts dist, whitelists y sincronía de versión."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = PROJECT_ROOT / "tools" / "dist"
BUILD_RELEASE_PATH = PROJECT_ROOT / "tools" / "scripts" / "build-release.py"
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

EXPECTED_EXACT = {
    "VERSION",
    "backend/alembic.ini",
    "backend/pyproject.toml",
    "backend/uv.lock",
    ".env.example",
}
EXPECTED_PREFIXES = ("backend/app/", "backend/alembic/", "frontend/dist/", "tools/dist/")
EXCLUDED_UPDATE_DIST = (
    "tools/dist/Generar-Release.bat",
    "tools/dist/Instalar-DocLenz.bat",
    "tools/dist/install-doclenz.ps1",
)


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp23-scripts-{__import__('uuid').uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _load_build_release() -> ModuleType:
    spec = importlib.util.spec_from_file_location("imp23_build_release", BUILD_RELEASE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _synthetic_source(root: Path, *, version: str = "3.2.1") -> Path:
    files = {
        "VERSION": f"{version}\n",
        "backend/app/main.py": "print('synthetic app')\n",
        "backend/alembic.ini": "[alembic]\nscript_location = alembic\n",
        "backend/alembic/env.py": "# synthetic alembic\n",
        "backend/pyproject.toml": (
            f'[project]\nname = "doclenz-backend"\nversion = "{version}"\n'
        ),
        "backend/uv.lock": (
            'version = 1\n[[package]]\nname = "doclenz-backend"\n'
            f'version = "{version}"\n'
        ),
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


def _ps_array(text: str, name: str) -> list[str]:
    match = re.search(
        rf"\${re.escape(name)}\s*=\s*@\((.*?)\)",
        text,
        flags=re.DOTALL,
    )
    assert match is not None, name
    return re.findall(r"'([^']+)'", match.group(1))


def test_whitelists_are_synchronized_across_release_updater_and_scripts() -> None:
    build_release = _load_build_release()
    from app.modules.settings import updater

    assert set(build_release._UPDATE_EXACT) == EXPECTED_EXACT
    assert tuple(build_release._UPDATE_PREFIXES) == EXPECTED_PREFIXES
    assert set(updater.UPDATE_WHITELIST_EXACT) == EXPECTED_EXACT
    assert tuple(updater.UPDATE_WHITELIST_PREFIXES) == EXPECTED_PREFIXES

    for name in ("install-doclenz.ps1", "apply-update.ps1"):
        text = (DIST_DIR / name).read_text(encoding="utf-8")
        assert set(_ps_array(text, "allowedExact")) == EXPECTED_EXACT, name
        assert tuple(_ps_array(text, "allowedPrefix")) == EXPECTED_PREFIXES, name
        assert "invoke-expression" not in text.lower(), name

    assert set(build_release._UPDATE_EXACT) == EXPECTED_EXACT
    assert tuple(build_release._UPDATE_PREFIXES) == EXPECTED_PREFIXES
    for excluded in EXCLUDED_UPDATE_DIST:
        assert build_release._is_whitelisted_update_path(excluded) is False, excluded
        assert build_release._is_whitelisted_update_path(excluded.upper()) is False, excluded
    assert build_release._is_whitelisted_update_path("tools/dist/nota-prueba.txt") is True
    assert build_release._is_whitelisted_update_path("tools/dist/README-INSTALACION.txt") is True


def test_build_release_packages_new_tools_dist_file_and_omits_excluded_scripts(
    work_dir: Path,
) -> None:
    build_release = _load_build_release()
    source = _synthetic_source(work_dir / "source", version="3.2.1")
    (source / "tools" / "dist" / "nota-prueba.txt").write_bytes(
        b"nota sintetica IMP23B\n"
    )
    output = work_dir / "out"
    repo_version_before = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8")

    result = build_release.build_release(
        source_root=source,
        output_dir=output,
        version="9.9.9",
        skip_build=True,
    )

    assert result == {
        "version": "9.9.9",
        "update_zip": "doclenz-update-v9.9.9.zip",
        "installer_zip": "doclenz-installer-v9.9.9.zip",
    }
    update_zip = output / "doclenz-update-v9.9.9.zip"
    assert update_zip.is_file()
    with zipfile.ZipFile(update_zip) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        listed = {item["path"]: item for item in manifest["files"]}
        assert "tools/dist/nota-prueba.txt" in names
        assert "tools/dist/README-INSTALACION.txt" in names
        assert "tools/dist/apply-update.ps1" in names
        assert "tools/dist/Iniciar-DocLenz.vbs" in names
        assert "tools/dist/Detener-DocLenz.bat" in names
        for excluded in EXCLUDED_UPDATE_DIST:
            assert excluded not in names
        content = archive.read("tools/dist/nota-prueba.txt")
        expected = b"nota sintetica IMP23B\n"
        assert content == expected
        assert listed["tools/dist/nota-prueba.txt"] == {
            "path": "tools/dist/nota-prueba.txt",
            "sha256": hashlib.sha256(expected).hexdigest(),
            "size": len(expected),
        }
        assert manifest["version"] == "9.9.9"
        assert set(listed) == names - {"manifest.json"}
        for path, item in listed.items():
            lower = path.lower()
            assert not lower.startswith(("data/", ".backups/", "tests/", "reports/", "temporary/"))
            assert not lower.endswith((".db", ".sqlite", ".sqlite3", ".sqlite-wal"))
            assert lower not in {".env", ".env.local"}
            stored = archive.read(path)
            assert item["sha256"] == hashlib.sha256(stored).hexdigest()
            assert item["size"] == len(stored)
        assert archive.read("VERSION") == b"9.9.9\n"
    assert (source / "VERSION").read_text(encoding="utf-8") == "3.2.1\n"
    assert (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8") == repo_version_before
    assert repo_version_before.strip() == "1.0.0"

    with pytest.raises(build_release.ReleaseError):
        build_release.validate_release_entries(["tools/dist/Generar-Release.bat"])
    with pytest.raises(build_release.ReleaseError):
        build_release.validate_release_entries(["tools/dist/GENERAR-RELEASE.BAT"])


def test_build_release_cli_explicit_version_keeps_repo_version(
    work_dir: Path,
) -> None:
    if not (PROJECT_ROOT / "frontend" / "dist" / "index.html").is_file():
        pytest.skip("frontend/dist no construido en este entorno; cubierto por arbol sintetico")
    build_release = _load_build_release()
    repo_version_before = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8")
    code = build_release.main(
        ["--version", "1.0.4", "--skip-build", "--output-dir", str(work_dir)]
    )
    assert code == 0
    update_zip = work_dir / "doclenz-update-v1.0.4.zip"
    installer_zip = work_dir / "doclenz-installer-v1.0.4.zip"
    assert update_zip.is_file() and installer_zip.is_file()
    with zipfile.ZipFile(update_zip) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        assert manifest["version"] == "1.0.4"
        assert archive.read("VERSION") == b"1.0.4\n"
        assert len(names) == 118
        assert len(manifest["files"]) == 117
        assert "tools/dist/README-INSTALACION.txt" in names
        for excluded in EXCLUDED_UPDATE_DIST:
            assert excluded not in names
    assert (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8") == repo_version_before
    assert repo_version_before.strip() == "1.0.0"


def test_build_release_rejects_desynchronized_source_versions(work_dir: Path) -> None:
    build_release = _load_build_release()
    cases = {
        "frontend/package.json": '{"name": "doclenz-frontend", "version": "3.2.0"}\n',
        "backend/pyproject.toml": (
            '[project]\nname = "doclenz-backend"\nversion = "3.2.0"\n'
        ),
        "backend/uv.lock": (
            'version = 1\n[[package]]\nname = "doclenz-backend"\nversion = "3.2.0"\n'
        ),
    }
    for relative, replacement in cases.items():
        source = _synthetic_source(work_dir / f"source-{len(relative)}")
        (source / relative).write_text(replacement, encoding="utf-8")
        output = work_dir / f"out-{len(relative)}"
        with pytest.raises(build_release.ReleaseError):
            build_release.build_release(source_root=source, output_dir=output, skip_build=True)
        assert not list(output.glob("*.zip")) if output.exists() else True


def test_build_release_allows_explicit_version_override_with_consistent_sources(
    work_dir: Path,
) -> None:
    build_release = _load_build_release()
    source = _synthetic_source(work_dir / "source", version="3.2.1")
    output = work_dir / "out"

    result = build_release.build_release(
        source_root=source,
        output_dir=output,
        version="9.9.9",
        skip_build=True,
    )

    assert result["version"] == "9.9.9"
    assert (output / "doclenz-update-v9.9.9.zip").is_file()


def test_install_script_provisions_models_and_adds_fastembed_cache_env() -> None:
    install = (DIST_DIR / "install-doclenz.ps1").read_text(encoding="utf-8")
    readme = (DIST_DIR / "README-INSTALACION.txt").read_text(encoding="utf-8")

    assert "FASTEMBED_CACHE_PATH=$forwardRoot/data/models/embeddings" in install
    assert "app.adapters.ocr.model_assets" in install
    assert "app.adapters.embeddings.model_assets" in install
    env_index = install.index("Import-DotEnvToProcess -Path $envPath")
    migrations_index = install.index("& $venvPython -m alembic upgrade head")
    ocr_index = install.index("& $venvPython -m app.adapters.ocr.model_assets")
    embeddings_index = install.index("& $venvPython -m app.adapters.embeddings.model_assets")
    bootstrap_index = install.index("& $venvPython -m app.modules.auth.bootstrap")
    shortcut_index = install.index("New-DocLenzShortcut -LinkPath")
    assert (
        env_index
        < migrations_index
        < ocr_index
        < embeddings_index
        < bootstrap_index
        < shortcut_index
    )
    assert "wscript.exe" in install
    assert "Iniciar-DocLenz.vbs" in install
    assert "Detener DocLenz.lnk" in install
    assert "Detener-DocLenz.bat" in install

    normalized = readme.lower()
    for needle in (
        "data/models/ocr",
        "data/models/embeddings",
        "data/logs/doclenz.log",
        "detener doclenz",
        "internet",
        "silencios",
        "1.0.0",
        "1.0.3",
        "1.0.5",
        "1.0.6",
        "1.0.7",
        "administrador inicial",
        "nombre visible",
        "email opcional",
        "12 caracteres",
        "dos veces",
    ):
        assert needle in normalized, needle


def test_apply_update_script_provisions_ocr_and_embeddings_and_relaunches_silently() -> None:
    script = (DIST_DIR / "apply-update.ps1").read_text(encoding="utf-8")

    alembic_index = script.index("alembic upgrade head")
    ocr_index = script.index("app.adapters.ocr.model_assets")
    embeddings_index = script.index("app.adapters.embeddings.model_assets")
    assert alembic_index < ocr_index < embeddings_index
    assert "FASTEMBED_CACHE_PATH" in script
    assert "PP-OCRv6_rec_small.onnx" in script
    assert "ppocrv6_dict.txt" in script
    assert "Iniciar-DocLenz.vbs" in script
    assert "wscript" in script.lower()
    assert "Iniciar-DocLenz.bat" in script
    assert "Detener DocLenz.lnk" in script
    assert "Iniciar DocLenz" not in script
    assert "Update-DocLenzShortcuts" in script
    assert "Write-Warning" in script
    assert "DOCLENZ_DESKTOP_DIR" in script
    assert "DOCLENZ_PROGRAMS_DIR" in script
    assert "invoke-expression" not in script.lower()


def test_apply_update_script_cleanup_retries_and_never_blocks_relaunch() -> None:
    script = (DIST_DIR / "apply-update.ps1").read_text(encoding="utf-8")

    applied_index = script.index("Set-UpdateStatus -Root $root -Status 'applied'")
    cleanup_index = script.index("foreach ($attempt in 1..5)", applied_index)
    shortcuts_index = script.index("Update-DocLenzShortcuts -Root $root", cleanup_index)
    start_index = script.index(
        "Start-DocLenzServer -Root $root -Port $Port -NoBrowser $NoBrowser", shortcuts_index
    )
    assert applied_index < cleanup_index < shortcuts_index < start_index
    assert "Remove-Item -LiteralPath $job -Recurse -Force -ErrorAction Stop" in script
    assert "Start-Sleep -Milliseconds 250" in script
    assert "Write-Warning" in script
    rollback_index = script.index("Set-UpdateStatus -Root $root -Status 'failed'")
    error_log_index = script.index("$logPath = Join-Path $job 'update-error.log'")
    rollback_relaunch_index = script.index(
        "Start-DocLenzServer -Root $root -Port $Port -NoBrowser $true", error_log_index
    )
    assert rollback_index < error_log_index < rollback_relaunch_index
    assert "exit 1" in script[rollback_relaunch_index:]
    assert "invoke-expression" not in script.lower()


def test_launcher_vbs_and_bats_are_silent_and_confined() -> None:
    vbs = (DIST_DIR / "Iniciar-DocLenz.vbs").read_text(encoding="utf-8")
    bat = (DIST_DIR / "Iniciar-DocLenz.bat").read_text(encoding="utf-8")
    stop = (DIST_DIR / "Detener-DocLenz.bat").read_text(encoding="utf-8")

    assert "WshShell.Run" in vbs
    assert ", 0, False" in vbs
    assert "WScript.Arguments" in vbs
    assert "Iniciar-DocLenz.bat" in vbs
    assert "WScript.ScriptFullName" in vbs
    assert "QuoteArgument" in vbs
    assert "Chr(34)" in vbs
    assert "Chr(92)" in vbs

    assert "-WindowStyle Hidden" in bat
    assert "WindowStyle Minimized" not in bat
    assert r"data\logs" in bat
    assert "doclenz.log" in bat
    assert "5242880" in bat
    assert "if not exist" in bat.lower()
    assert "DOCLENZ_MANAGED_RESTART=1" in bat
    assert "DOCLENZ_APP_ROOT=%APP_ROOT%" in bat
    assert "--no-browser" in bat.lower()
    assert "DOCLENZ_PORT" in bat
    assert "api/v1/health" in bat

    assert ".venv" in stop
    assert "python.exe" in stop
    assert "OrdinalIgnoreCase" in stop
    assert "Stop-Process" in stop
    assert "-WindowStyle Hidden" in stop
    assert "exit /b 0" in stop.lower()


def _extract_powershell_function(text: str, name: str) -> str:
    start = text.index(f"function {name} {{")
    depth = 0
    for index in range(start, len(text)):
        character = text[index]
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise AssertionError(f"unterminated function {name}")


def test_install_whitelist_rejects_paths_outside_allowed_list_in_powershell() -> None:
    executable = shutil.which("powershell.exe") or shutil.which("pwsh")
    if executable is None:
        pytest.skip("PowerShell no disponible en este entorno")
    install = (DIST_DIR / "install-doclenz.ps1").read_text(encoding="utf-8")
    apply_update = (DIST_DIR / "apply-update.ps1").read_text(encoding="utf-8")
    scripts = (
        ("Assert-SafePayloadRelativePath", install),
        ("Assert-SafeRelativePath", apply_update),
    )
    allowed = [
        "VERSION",
        "tools/dist/Iniciar-DocLenz.vbs",
        "tools/dist/Detener-DocLenz.bat",
        "tools/dist/README-INSTALACION.txt",
        "tools/dist/nota-prueba.txt",
        "tools/dist/futuro/recurso.bin",
        "backend/app/core/config.py",
        "frontend/dist/index.html",
    ]
    rejected = [
        "docs/sdd/probe.md",
        "manifest.json",
        "frontend/src/App.tsx",
        "tools/dist/Generar-Release.bat",
        "tools/dist/GENERAR-RELEASE.BAT",
        "tools/dist/generar-release.bat",
        "tools/dist/GeNeRaR-rElEaSe.BaT",
        "data/doclenz.db",
        ".env",
        "../escape.txt",
        "C" + ":/absolute.txt",
    ]
    for function_name, source_text in scripts:
        function_source = _extract_powershell_function(source_text, function_name)
        probe = function_source + "\n"
        for path in allowed:
            probe += f"{function_name} -Relative '{path}'\n"
        probe += "$failed = 0\n"
        for path in rejected:
            probe += (
                f"try {{ {function_name} -Relative '{path}'; $failed++ }} catch {{ }}\n"
            )
        probe += "if ($failed -ne 0) { exit 2 }\nexit 0\n"
        result = subprocess.run(
            [executable, "-NoProfile", "-Command", probe],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        assert result.returncode == 0, (function_name, result.stdout, result.stderr)


def test_readme_installation_has_no_host_absolute_paths() -> None:
    readme = (DIST_DIR / "README-INSTALACION.txt").read_text(encoding="utf-8")
    assert not re.search(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]", readme)
    assert (
        "1.0.0" in readme
        and "1.0.2" in readme
        and "1.0.3" in readme
        and "1.0.5" in readme
        and "1.0.6" in readme
        and "1.0.7" in readme
    )


def test_version_metadata_is_synchronized_to_1_0_0() -> None:
    root_version = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()
    package = json.loads((PROJECT_ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))
    assert root_version == "1.0.0"
    assert package["version"] == root_version
