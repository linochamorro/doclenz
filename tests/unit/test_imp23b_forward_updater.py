"""IMP23B-T01 (CA-01/CA-02): prefijo `tools/dist/`, exclusión y worker del payload."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

EXPECTED_EXACT = {
    "VERSION",
    "backend/alembic.ini",
    "backend/pyproject.toml",
    "backend/uv.lock",
    ".env.example",
}
EXPECTED_PREFIXES = ("backend/app/", "backend/alembic/", "frontend/dist/", "tools/dist/")
_EXCLUDED_GENERAR_VARIANTS = (
    "tools/dist/Generar-Release.bat",
    "tools/dist/GENERAR-RELEASE.BAT",
    "tools/dist/generar-release.bat",
    "tools/dist/GeNeRaR-rElEaSe.BaT",
)


def _updater():
    from app.modules.settings import updater

    return updater


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp23b-updater-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _remove_link(link: Path) -> None:
    if not link.exists() and not link.is_symlink():
        return
    if os.name == "nt" and getattr(link, "is_junction", lambda: False)():
        try:
            link.rmdir()
            return
        except OSError:
            pass
    try:
        link.rmdir() if link.is_dir() and not link.is_symlink() else link.unlink()
    except OSError:
        shutil.rmtree(link, ignore_errors=True)


def _archive_bytes(files: dict[str, bytes], *, version: str = "1.0.4") -> bytes:
    import hashlib
    import io
    import json
    from datetime import UTC, datetime

    manifest = {
        "format_version": 1,
        "app": "doclenz",
        "version": version,
        "built_at": datetime.now(UTC).isoformat(),
        "files": [
            {
                "path": path,
                "sha256": hashlib.sha256(content).hexdigest(),
                "size": len(content),
            }
            for path, content in sorted(files.items())
        ],
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, sort_keys=True))
        for path, content in sorted(files.items()):
            archive.writestr(path, content)
    return buffer.getvalue()


def _write_archive(work_dir: Path, payload: bytes, name: str = "update.zip") -> Path:
    path = work_dir / name
    path.write_bytes(payload)
    return path


def test_whitelist_constants_are_exact_five_and_four_prefixes_with_tools_dist() -> None:
    updater = _updater()
    assert set(updater.UPDATE_WHITELIST_EXACT) == EXPECTED_EXACT
    assert tuple(updater.UPDATE_WHITELIST_PREFIXES) == EXPECTED_PREFIXES
    assert "tools/dist/" in updater.UPDATE_WHITELIST_PREFIXES


@pytest.mark.parametrize(
    "relative",
    [
        "tools/dist/nota-prueba.txt",
        "tools/dist/README-INSTALACION.txt",
        "tools/dist/futuro/recurso.bin",
    ],
)
def test_inspect_accepts_new_files_under_tools_dist_prefix(
    work_dir: Path, relative: str
) -> None:
    updater = _updater()
    files = {"VERSION": b"1.0.4\n", relative: b"synthetic new content\n"}
    archive_path = _write_archive(work_dir, _archive_bytes(files), "nuevo.zip")

    result = updater.inspect_update_archive(archive_path, current_version="1.0.3")

    assert result["valid"] is True
    assert result["target_version"] == "1.0.4"
    assert result["file_count"] == 2
    assert result["sha256_verified"] is True


@pytest.mark.parametrize("relative", _EXCLUDED_GENERAR_VARIANTS)
def test_inspect_rejects_generar_release_case_insensitively(
    work_dir: Path, relative: str
) -> None:
    updater = _updater()
    files = {"VERSION": b"1.0.4\n", relative: b"@echo off\n"}
    archive_path = _write_archive(work_dir, _archive_bytes(files), "generar.zip")

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.3")

    assert error.value.code == "INVALID_UPDATE_ARCHIVE"
    assert error.value.status_code == 422


@pytest.mark.parametrize("relative", _EXCLUDED_GENERAR_VARIANTS)
def test_manifest_cannot_list_generar_release_and_protected_paths_stay_rejected(
    work_dir: Path, relative: str
) -> None:
    updater = _updater()
    assert updater._is_whitelisted_path(relative) is False
    for protected in (
        "data/leak.txt",
        ".env",
        ".env.local",
        ".backups/leak.zip",
        "frontend/dist/leak.db",
        "frontend/dist/leak.sqlite3",
        "docs/sdd/leak.md",
    ):
        assert updater._is_protected_path(protected) is True


def _capture_popen(monkeypatch: pytest.MonkeyPatch) -> list[tuple[list[str], dict[str, Any]]]:
    updater = _updater()
    calls: list[tuple[list[str], dict[str, Any]]] = []

    class _FakeProcess:
        pid = 525252

    def _fake_popen(argv: list[str], **kwargs: Any) -> _FakeProcess:
        calls.append((argv, kwargs))
        return _FakeProcess()

    monkeypatch.setattr(updater.subprocess, "Popen", _fake_popen)
    return calls


def _create_script(path: Path, marker: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        marker
        + "\n"
        + "param([string]$AppRoot, [string]$JobDir, [int]$ServerPid = 0, [int]$Port = 8000)\n",
        encoding="utf-8",
    )


def _job_layout(work_dir: Path) -> tuple[Path, Path, Path, Path]:
    app_root = work_dir / "app"
    app_root.mkdir(parents=True)
    job_dir = app_root / ".update-staging" / "job-imp23b"
    installed = app_root / "tools" / "dist" / "apply-update.ps1"
    staged = job_dir / "payload" / "tools" / "dist" / "apply-update.ps1"
    return app_root, job_dir, installed, staged


def test_launch_managed_update_prefers_payload_worker_when_safe(
    work_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    updater = _updater()
    app_root, job_dir, installed, staged = _job_layout(work_dir)
    _create_script(installed, "# installed worker")
    _create_script(staged, "# staged verified worker")
    calls = _capture_popen(monkeypatch)

    updater.launch_managed_update(app_root, job_dir, port=8231)

    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert argv[0].lower() == "powershell.exe"
    assert Path(argv[argv.index("-File") + 1]) == staged
    assert Path(argv[argv.index("-File") + 1]) != installed
    assert argv[argv.index("-AppRoot") + 1] == str(app_root)
    assert argv[argv.index("-JobDir") + 1] == str(job_dir)
    assert argv[argv.index("-ServerPid") + 1] == str(os.getpid())
    assert argv[argv.index("-Port") + 1] == "8231"
    assert kwargs["shell"] is False
    assert kwargs["stdin"] is subprocess.DEVNULL
    assert kwargs["stdout"] is subprocess.DEVNULL
    assert kwargs["stderr"] is subprocess.DEVNULL
    assert kwargs["close_fds"] is True
    if os.name == "nt":
        flags = int(kwargs["creationflags"])
        assert flags & getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        assert flags & getattr(subprocess, "CREATE_NO_WINDOW", 0)


def test_launch_managed_update_falls_back_to_installed_when_staged_missing(
    work_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    updater = _updater()
    app_root, job_dir, installed, _staged = _job_layout(work_dir)
    _create_script(installed, "# installed worker")
    calls = _capture_popen(monkeypatch)

    updater.launch_managed_update(app_root, job_dir, port=8232)

    assert len(calls) == 1
    argv, _kwargs = calls[0]
    assert Path(argv[argv.index("-File") + 1]) == installed


def test_launch_managed_update_falls_back_when_staged_is_directory(
    work_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    updater = _updater()
    app_root, job_dir, installed, staged = _job_layout(work_dir)
    _create_script(installed, "# installed worker")
    staged.mkdir(parents=True)
    calls = _capture_popen(monkeypatch)

    updater.launch_managed_update(app_root, job_dir)

    assert len(calls) == 1
    argv, _kwargs = calls[0]
    assert Path(argv[argv.index("-File") + 1]) == installed


def test_launch_managed_update_falls_back_when_staged_is_reparse_point(
    work_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    updater = _updater()
    app_root, job_dir, installed, staged = _job_layout(work_dir)
    _create_script(installed, "# installed worker")
    _create_script(staged, "# staged reparse worker")
    calls = _capture_popen(monkeypatch)

    def _is_reparse(path: Path) -> bool:
        return Path(path) == staged

    monkeypatch.setattr(updater, "_is_reparse_point", _is_reparse)

    updater.launch_managed_update(app_root, job_dir)

    assert len(calls) == 1
    argv, _kwargs = calls[0]
    assert Path(argv[argv.index("-File") + 1]) == installed


def test_launch_managed_update_falls_back_when_staged_escapes_job_dir(
    work_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    updater = _updater()
    app_root, job_dir, installed, staged = _job_layout(work_dir)
    _create_script(installed, "# installed worker")
    external = work_dir / "external-dist"
    _create_script(external / "apply-update.ps1", "# external escaped worker")
    staged.parent.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(staged.parent), str(external)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
    else:
        os.symlink(external, staged.parent, target_is_directory=True)
    calls = _capture_popen(monkeypatch)
    try:
        assert staged.is_file()
        assert staged.resolve(strict=True) == (external / "apply-update.ps1").resolve(strict=True)
        assert not staged.resolve(strict=True).is_relative_to(job_dir.resolve(strict=True))

        updater.launch_managed_update(app_root, job_dir)

        assert len(calls) == 1
        argv, _kwargs = calls[0]
        assert Path(argv[argv.index("-File") + 1]) == installed
    finally:
        _remove_link(staged.parent)


@pytest.mark.parametrize("installed_present", [True, False])
def test_launch_managed_update_rejects_missing_or_unsafe_installed_script(
    work_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    installed_present: bool,
) -> None:
    updater = _updater()
    app_root, job_dir, installed, _staged = _job_layout(work_dir)
    if installed_present:
        _create_script(installed, "# installed worker")
        monkeypatch.setattr(updater, "_is_reparse_point", lambda _path: True)
    calls = _capture_popen(monkeypatch)

    with pytest.raises(updater.UpdateError) as error:
        updater.launch_managed_update(app_root, job_dir)

    assert error.value.code == "UPDATE_APPLY_FAILED"
    assert error.value.status_code == 500
    assert calls == []


def test_apply_staged_update_rejects_excluded_dist_script_even_if_staged(
    work_dir: Path,
) -> None:
    updater = _updater()
    app_root = work_dir / "app"
    (app_root / "tools" / "dist").mkdir(parents=True)
    job_dir = app_root / ".update-staging" / "job"

    specs: list[Any] = []
    for path in ("VERSION", "tools/dist/Generar-Release.bat"):
        source = job_dir / "payload" / path
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b"x")
        specs.append(updater.UpdateFileSpec(path=path, sha256="0" * 64, size=1))

    with pytest.raises(updater.UpdateError) as error:
        updater.apply_staged_update(
            app_root, job_dir, specs, migration_runner=lambda _root: None
        )

    assert error.value.code == "UPDATE_APPLY_FAILED"
    assert not (app_root / "tools" / "dist" / "Generar-Release.bat").exists()
