"""IMP20-T01 (CA-04): validación y aplicación transaccional de actualizaciones ZIP."""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import stat
import sys
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))


@pytest.fixture
def work_dir() -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp20-updater-{uuid4().hex}"
    root.mkdir(parents=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _updater():
    from app.modules.settings import updater

    return updater


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _manifest(
    files: dict[str, bytes],
    *,
    version: str = "1.0.1",
    app: str = "doclenz",
    format_version: int = 1,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "format_version": format_version,
        "app": app,
        "version": version,
        "built_at": datetime.now(UTC).isoformat(),
        "files": [
            {"path": path, "sha256": _sha256(content), "size": len(content)}
            for path, content in sorted(files.items())
        ],
    }
    if overrides:
        data.update(overrides)
    return data


def _archive_bytes(
    files: dict[str, bytes],
    *,
    version: str = "1.0.1",
    manifest: dict[str, Any] | None = None,
    raw_entries: list[tuple[zipfile.ZipInfo, bytes]] | None = None,
    include_manifest: bool = True,
) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        if include_manifest:
            manifest_value = manifest if manifest is not None else _manifest(files, version=version)
            archive.writestr(
                "manifest.json",
                json.dumps(manifest_value, sort_keys=True).encode("utf-8"),
            )
        for path, content in sorted(files.items()):
            archive.writestr(path, content)
        for info, content in raw_entries or []:
            archive.writestr(info, content)
    return buffer.getvalue()


def _write_archive(work_dir: Path, payload: bytes, name: str = "update.zip") -> Path:
    path = work_dir / name
    path.write_bytes(payload)
    return path


def _product_files(version: str = "1.0.1") -> dict[str, bytes]:
    return {
        "VERSION": f"{version}\n".encode(),
        "backend/app/main.py": b"print('new main')\n",
        "frontend/dist/index.html": b"<html>new</html>\n",
    }


def test_inspect_valid_update_reports_versions_counts_and_hashes(work_dir: Path) -> None:
    files = _product_files("1.0.1")
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, version="1.0.1")
    )

    result = _updater().inspect_update_archive(archive_path, current_version="1.0.0")

    assert result == {
        "valid": True,
        "current_version": "1.0.0",
        "target_version": "1.0.1",
        "file_count": 3,
        "total_bytes": sum(len(content) for content in files.values()),
        "sha256_verified": True,
        "is_same_version": False,
        "is_downgrade": False,
    }


@pytest.mark.parametrize(
    ("allowed_name", "expected_valid"),
    [("1.0.0", True), ("0.9.9", False)],
)
def test_inspect_flags_same_and_downgrade_versions(
    work_dir: Path, allowed_name: str, expected_valid: bool
) -> None:
    files = _product_files(allowed_name)
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, version=allowed_name)
    )

    result = _updater().inspect_update_archive(archive_path, current_version="1.0.0")

    assert result["valid"] is True
    assert result["is_same_version"] is (allowed_name == "1.0.0")
    assert result["is_downgrade"] is (allowed_name != "1.0.0")
    assert result["target_version"] == allowed_name


def test_inspect_rejects_invalid_archive_and_missing_manifest(work_dir: Path) -> None:
    updater = _updater()
    not_zip = _write_archive(work_dir, b"not a zip archive", "bad.zip")
    with pytest.raises(updater.UpdateError) as not_zip_error:
        updater.inspect_update_archive(not_zip, current_version="1.0.0")
    assert not_zip_error.value.code == "INVALID_UPDATE_ARCHIVE"

    no_manifest = _write_archive(
        work_dir,
        _archive_bytes(_product_files(), include_manifest=False),
        "no-manifest.zip",
    )
    with pytest.raises(updater.UpdateError) as manifest_error:
        updater.inspect_update_archive(no_manifest, current_version="1.0.0")
    assert manifest_error.value.code == "UPDATE_MANIFEST_INVALID"


@pytest.mark.parametrize(
    "manifest_override",
    [
        {"app": "other-app"},
        {"format_version": 2},
        {"version": ""},
        {"files": "not-a-list"},
        {"files": [{"path": "VERSION", "sha256": "bad", "size": 1}]},
    ],
)
def test_inspect_rejects_invalid_manifest_schema(
    work_dir: Path, manifest_override: dict[str, Any]
) -> None:
    updater = _updater()
    files = _product_files()
    manifest = _manifest(files, overrides=manifest_override)
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, manifest=manifest), "schema.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_MANIFEST_INVALID"


def test_inspect_rejects_version_file_not_matching_manifest(work_dir: Path) -> None:
    updater = _updater()
    files = _product_files("1.0.0")
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, version="9.9.9"), "version-mismatch.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_MANIFEST_INVALID"


def test_inspect_rejects_archive_without_version_file(work_dir: Path) -> None:
    updater = _updater()
    files = {
        "backend/app/main.py": b"print('new main')\n",
        "frontend/dist/index.html": b"<html>new</html>\n",
    }
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, version="1.0.1"), "missing-version.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_MANIFEST_INVALID"


def test_inspect_rejects_manifest_with_empty_files_list(work_dir: Path) -> None:
    updater = _updater()
    files: dict[str, bytes] = {}
    manifest = _manifest(files, version="1.0.1")
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, manifest=manifest), "empty-files.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_MANIFEST_INVALID"


def test_inspect_rejects_manifest_file_set_mismatch(work_dir: Path) -> None:
    updater = _updater()
    files = _product_files()
    extra = {**files, ".env.example": b"DOCLENZ_ENV=local\n"}
    manifest = _manifest(files)
    archive_path = _write_archive(
        work_dir, _archive_bytes(extra, manifest=manifest), "mismatch.zip"
    )
    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_MANIFEST_INVALID"

    manifest_extra = _manifest(extra)
    archive_missing = _write_archive(
        work_dir, _archive_bytes(files, manifest=manifest_extra), "missing.zip"
    )
    with pytest.raises(updater.UpdateError) as error_missing:
        updater.inspect_update_archive(archive_missing, current_version="1.0.0")
    assert error_missing.value.code == "UPDATE_MANIFEST_INVALID"


def test_inspect_rejects_hash_and_size_mismatch(work_dir: Path) -> None:
    updater = _updater()
    files = _product_files()
    manifest = _manifest(files)
    manifest["files"][0]["sha256"] = "0" * 64
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, manifest=manifest), "hash.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_HASH_MISMATCH"


@pytest.mark.parametrize(
    "protected_path",
    [
        "data/doclenz.db",
        "data/documents/probe.pdf",
        ".env",
        ".env.local",
        ".backups/doclenz-backup-20261214-01.zip",
        "frontend/dist/leak.db",
        "frontend/dist/leak.sqlite3",
        "frontend/dist/leak.sqlite-wal",
        ".git/config",
        ".venv/pyvenv.cfg",
        "node_modules/pkg/index.js",
        "tests/probe.py",
        "reports/probe.md",
        "temporary/probe.txt",
        ".agents/roles/developer.md",
        ".pi/probe.json",
        "docs/sdd/probe.md",
        "IMP/probe.txt",
        "IMP2/probe.txt",
        "backend/app/.env",
        "backend/app/data/probe.txt",
    ],
)
def test_inspect_rejects_protected_paths(work_dir: Path, protected_path: str) -> None:
    updater = _updater()
    files = {"VERSION": b"1.0.1\n", protected_path: b"synthetic"}
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, version="1.0.1"), "protected.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "UPDATE_PROTECTED_PATH"


@pytest.mark.parametrize(
    ("unsafe_path", "accepted_codes"),
    [
        ("../evil.txt", {"INVALID_UPDATE_ARCHIVE"}),
        ("frontend/../../evil.txt", {"INVALID_UPDATE_ARCHIVE"}),
        ("/abs.txt", {"INVALID_UPDATE_ARCHIVE"}),
        # zipfile normaliza `\` a `/` en Windows antes de escribir la entrada.
        ("frontend\\dist\\index.html", {"INVALID_UPDATE_ARCHIVE", "UPDATE_MANIFEST_INVALID"}),
        ("C:" + "/" + "abs.txt", {"INVALID_UPDATE_ARCHIVE"}),
        ("frontend/dist/./index.html", {"INVALID_UPDATE_ARCHIVE"}),
    ],
)
def test_inspect_rejects_zip_slip_paths(
    work_dir: Path, unsafe_path: str, accepted_codes: set[str]
) -> None:
    updater = _updater()
    files = {"VERSION": b"1.0.1\n"}
    raw = [(zipfile.ZipInfo(unsafe_path), b"malicious")]
    archive_path = _write_archive(
        work_dir, _archive_bytes(files, raw_entries=raw), "slip.zip"
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code in accepted_codes


def test_inspect_rejects_symlink_entries(work_dir: Path) -> None:
    updater = _updater()
    info = zipfile.ZipInfo("frontend/dist/link.js")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    archive_path = _write_archive(
        work_dir,
        _archive_bytes({"VERSION": b"1.0.1\n"}, raw_entries=[(info, b"../../outside")]),
        "symlink.zip",
    )

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "INVALID_UPDATE_ARCHIVE"


def test_inspect_rejects_duplicate_entries(work_dir: Path) -> None:
    updater = _updater()
    files = _product_files()
    manifest = _manifest(files)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("VERSION", files["VERSION"])
        archive.writestr("VERSION", files["VERSION"])
        archive.writestr("backend/app/main.py", files["backend/app/main.py"])
        archive.writestr("frontend/dist/index.html", files["frontend/dist/index.html"])
    archive_path = _write_archive(work_dir, buffer.getvalue(), "duplicates.zip")

    with pytest.raises(updater.UpdateError) as error:
        updater.inspect_update_archive(archive_path, current_version="1.0.0")
    assert error.value.code == "INVALID_UPDATE_ARCHIVE"


def test_inspect_rejects_zip_bombs_by_ratio_and_total_size(
    work_dir: Path, monkeypatch
) -> None:
    updater = _updater()
    bomb_files = {
        "VERSION": b"1.0.1\n",
        "frontend/dist/assets/bomb.js": b"0" * 300_000,
    }
    bomb_archive = _write_archive(
        work_dir, _archive_bytes(bomb_files, version="1.0.1"), "bomb-ratio.zip"
    )
    with pytest.raises(updater.UpdateError) as ratio_error:
        updater.inspect_update_archive(bomb_archive, current_version="1.0.0")
    assert ratio_error.value.code == "UPDATE_TOO_LARGE"

    monkeypatch.setattr(updater, "MAX_UPDATE_UNCOMPRESSED_BYTES", 16)
    small_archive = _write_archive(
        work_dir, _archive_bytes(_product_files(), version="1.0.1"), "bomb-total.zip"
    )
    with pytest.raises(updater.UpdateError) as total_error:
        updater.inspect_update_archive(small_archive, current_version="1.0.0")
    assert total_error.value.code == "UPDATE_TOO_LARGE"


def test_read_app_version_and_status_helpers(work_dir: Path) -> None:
    updater = _updater()
    app_root = work_dir / "app"
    app_root.mkdir()
    assert updater.read_app_version(app_root) == "1.0.3"
    (app_root / "VERSION").write_text("4.2.0\n", encoding="utf-8")
    assert updater.read_app_version(app_root) == "4.2.0"
    assert updater.read_update_status(app_root) is None
    updater.record_update_status(app_root, "applied")
    assert updater.read_update_status(app_root) == "applied"
    (app_root / ".update-status.json").write_text('{"status":"weird"}', encoding="utf-8")
    assert updater.read_update_status(app_root) is None


def _prepare_stage(
    work_dir: Path, *, include_new_file: bool = True
) -> tuple[Path, Path]:
    app_root = work_dir / "app-root"
    (app_root / "backend" / "app").mkdir(parents=True)
    (app_root / "frontend" / "dist").mkdir(parents=True)
    (app_root / "data" / "documents").mkdir(parents=True)
    (app_root / ".backups").mkdir(parents=True)
    (app_root / "VERSION").write_text("1.0.0\n", encoding="utf-8")
    (app_root / "backend" / "app" / "main.py").write_text("old main\n", encoding="utf-8")
    (app_root / "frontend" / "dist" / "index.html").write_text("old html\n", encoding="utf-8")
    (app_root / ".env").write_text("DOCLENZ_ENV=local\n", encoding="utf-8")
    (app_root / "data" / "doclenz.db").write_bytes(b"synthetic-db-marker")
    (app_root / "data" / "documents" / "doc.pdf").write_bytes(b"synthetic-doc-marker")
    (app_root / ".backups" / "existing.zip").write_bytes(b"synthetic-backup-marker")

    job_dir = app_root / ".update-staging" / "job-probe"
    payload = job_dir / "payload"
    targets = {
        "VERSION": b"1.0.1\n",
        "backend/app/main.py": b"new main\n",
        "frontend/dist/index.html": b"new html\n",
    }
    if include_new_file:
        targets["backend/app/new_module.py"] = b"new module\n"
    for relative, content in targets.items():
        target = payload / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return app_root, job_dir


def _specs(job_dir: Path):
    updater = _updater()
    payload = job_dir / "payload"
    specs = []
    for path in sorted(payload.rglob("*")):
        if path.is_file():
            relative = path.relative_to(payload).as_posix()
            content = path.read_bytes()
            specs.append(
                updater.UpdateFileSpec(
                    path=relative, sha256=_sha256(content), size=len(content)
                )
            )
    return specs


def test_apply_staged_update_applies_files_and_calls_migration(work_dir: Path) -> None:
    updater = _updater()
    app_root, job_dir = _prepare_stage(work_dir)
    called: list[Path] = []

    updater.apply_staged_update(
        app_root, job_dir, _specs(job_dir), migration_runner=called.append
    )

    assert called == [app_root.resolve()]
    assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.1\n"
    assert (app_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "new main\n"
    assert (app_root / "backend" / "app" / "new_module.py").is_file()
    assert (app_root / "frontend" / "dist" / "index.html").read_text(encoding="utf-8") == "new html\n"
    assert (app_root / ".env").read_text(encoding="utf-8") == "DOCLENZ_ENV=local\n"
    assert (app_root / "data" / "doclenz.db").read_bytes() == b"synthetic-db-marker"
    assert (app_root / "data" / "documents" / "doc.pdf").read_bytes() == b"synthetic-doc-marker"
    assert (app_root / ".backups" / "existing.zip").read_bytes() == b"synthetic-backup-marker"


def test_apply_staged_update_rolls_back_when_migration_fails(work_dir: Path) -> None:
    updater = _updater()
    app_root, job_dir = _prepare_stage(work_dir)

    def _failing_migration(_root: Path) -> None:
        raise RuntimeError("synthetic migration failure at hidden path")

    with pytest.raises(updater.UpdateError) as error:
        updater.apply_staged_update(
            app_root, job_dir, _specs(job_dir), migration_runner=_failing_migration
        )

    assert error.value.code == "UPDATE_APPLY_FAILED"
    assert error.value.status_code == 500
    assert "synthetic migration failure" not in str(error.value)
    assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert (app_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "old main\n"
    assert (app_root / "frontend" / "dist" / "index.html").read_text(encoding="utf-8") == "old html\n"
    assert not (app_root / "backend" / "app" / "new_module.py").exists()
    assert (app_root / ".env").read_text(encoding="utf-8") == "DOCLENZ_ENV=local\n"
    assert (app_root / "data" / "doclenz.db").read_bytes() == b"synthetic-db-marker"
    assert (app_root / ".backups" / "existing.zip").read_bytes() == b"synthetic-backup-marker"


def test_apply_staged_update_rolls_back_when_copy_fails(
    work_dir: Path, monkeypatch
) -> None:
    updater = _updater()
    app_root, job_dir = _prepare_stage(work_dir)
    original_place = updater._place_file
    calls: list[str] = []

    def _flaky_place(source: Path, target: Path) -> None:
        calls.append(target.name)
        if target.name == "index.html":
            raise OSError("synthetic copy failure at hidden path")
        original_place(source, target)

    monkeypatch.setattr(updater, "_place_file", _flaky_place)

    with pytest.raises(updater.UpdateError) as error:
        updater.apply_staged_update(
            app_root, job_dir, _specs(job_dir), migration_runner=lambda _root: None
        )

    assert error.value.code == "UPDATE_APPLY_FAILED"
    assert error.value.status_code == 500
    assert "synthetic copy failure" not in str(error.value)
    assert "index.html" in calls
    assert (app_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert (app_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "old main\n"
    assert not (app_root / "backend" / "app" / "new_module.py").exists()
    assert (app_root / "frontend" / "dist" / "index.html").read_text(encoding="utf-8") == "old html\n"
    assert (app_root / "data" / "doclenz.db").read_bytes() == b"synthetic-db-marker"
    assert (app_root / ".env").read_text(encoding="utf-8") == "DOCLENZ_ENV=local\n"
