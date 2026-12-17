"""IMP20-T01 (CA-04): API de actualización ZIP con aislamiento de root y rollback."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import zipfile
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from app.adapters.db.models import Document, Receipt, User
from app.core.dependencies import SESSION_COOKIE
from sqlalchemy import select

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _updater():
    from app.modules.settings import updater

    return updater
STATUS_PATH = "/api/v1/settings/update/status"
INSPECT_PATH = "/api/v1/settings/update/inspect"
APPLY_PATH = "/api/v1/settings/update/apply"
PDF_CONTENT = b"synthetic receipt body"


@pytest.fixture
def update_root(f02_api) -> Iterator[Path]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp20-update-root-{uuid4().hex}"
    root.mkdir(parents=True)
    (root / "VERSION").write_text("1.0.0\n", encoding="utf-8")
    (root / "backend" / "app").mkdir(parents=True)
    (root / "frontend" / "dist").mkdir(parents=True)
    (root / "data" / "documents").mkdir(parents=True)
    (root / ".backups").mkdir(parents=True)
    (root / "backend" / "app" / "main.py").write_text("old main\n", encoding="utf-8")
    (root / "frontend" / "dist" / "index.html").write_text("old html\n", encoding="utf-8")
    (root / ".env").write_text("DOCLENZ_ENV=synthetic-local\n", encoding="utf-8")
    (root / "data" / "doclenz.db").write_bytes(b"synthetic-db-marker")
    (root / "data" / "documents" / "doc.pdf").write_bytes(b"synthetic-doc-marker")
    (root / ".backups" / "existing.zip").write_bytes(b"synthetic-backup-marker")
    f02_api.client.app.state.update_app_root = str(root)
    try:
        yield root
    finally:
        f02_api.client.app.state.update_app_root = None
        shutil.rmtree(root, ignore_errors=True)
        assert not root.exists()


def _admin(api) -> dict[str, str]:
    return api.auth("admin-test")


def _cookie_headers(api) -> dict[str, str]:
    bearer = api.auth("admin-test")["Authorization"]
    return {"Cookie": f"{SESSION_COOKIE}={bearer.split(' ', 1)[1]}"}


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _manifest(files: dict[str, bytes], *, version: str = "1.0.1", overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    data: dict[str, Any] = {
        "format_version": 1,
        "app": "doclenz",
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
) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        manifest_value = manifest if manifest is not None else _manifest(files, version=version)
        archive.writestr("manifest.json", json.dumps(manifest_value, sort_keys=True))
        for path, content in sorted(files.items()):
            archive.writestr(path, content)
    return buffer.getvalue()


def _update_files(version: str = "1.0.1") -> dict[str, bytes]:
    return {
        "VERSION": f"{version}\n".encode(),
        "backend/app/main.py": b"new main\n",
        "backend/app/new_module.py": b"new module\n",
        "frontend/dist/index.html": b"new html\n",
        ".env.example": b"DOCLENZ_ENV=local\n",
    }


def _inspect(api, payload: bytes, *, headers: dict[str, str] | None = None):
    return api.client.post(
        INSPECT_PATH,
        headers=headers if headers is not None else _admin(api),
        files={"file": ("doclenz-update.zip", payload, "application/zip")},
    )


def _apply(
    api,
    payload: bytes | None,
    *,
    confirm: str | None = "true",
    headers: dict[str, str] | None = None,
):
    data = {} if confirm is None else {"confirm": confirm}
    files = None
    if payload is not None:
        files = {"file": ("doclenz-update.zip", payload, "application/zip")}
    return api.client.post(
        APPLY_PATH,
        headers=headers if headers is not None else _admin(api),
        data=data,
        files=files,
    )


def _seed_receipt(api) -> None:
    api.storage_root.mkdir(parents=True, exist_ok=True)
    (api.storage_root / "document-1.pdf").write_bytes(PDF_CONTENT)
    with api.sessions.begin() as session:
        session.add(
            Document(
                id="document-1",
                profile_id="factura",
                uploaded_by="admin-test",
                title="Comprobante sintético",
                original_filename="document-1.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=len(PDF_CONTENT),
                sha256=_sha256(PDF_CONTENT),
                storage_rel_path="document-1.pdf",
            )
        )
        session.flush()
        session.add(
            Receipt(
                id="receipt-1",
                document_id="document-1",
                receipt_type="boleta",
                series="B001",
                correlative="00000001",
                receipt_number="B001-00000001",
                issuer_ruc="20123456786",
                issuer_name="Emisor Sintético S.A.C.",
                total_amount=Decimal("118.00"),
            )
        )


def _backup_artifacts(api) -> list[Path]:
    backup_dir = api.storage_root / ".backups"
    if not backup_dir.is_dir():
        return []
    return [path for path in backup_dir.iterdir() if path.is_file()]


def _status(api, headers: dict[str, str] | None = None):
    return api.client.get(STATUS_PATH, headers=headers if headers is not None else _admin(api))


def test_status_admin_reads_isolated_root_and_enforces_rbac(f02_api, update_root: Path) -> None:
    response = _status(f02_api)

    assert response.status_code == 200, response.text
    assert response.json() == {
        "current_version": "1.0.0",
        "update_supported": True,
        "last_update_status": None,
    }
    assert str(update_root) not in response.text
    assert _status(f02_api, f02_api.auth("user-test")).status_code == 403
    assert _status(f02_api, {}).status_code == 401


def test_status_uses_settings_app_root_when_state_override_is_absent(
    f02_api, update_root: Path
) -> None:
    f02_api.client.app.state.update_app_root = None
    original = f02_api.client.app.state.settings.app_root
    f02_api.client.app.state.settings.app_root = str(update_root)
    try:
        response = _status(f02_api)
    finally:
        f02_api.client.app.state.settings.app_root = original
    assert response.status_code == 200
    assert response.json()["current_version"] == "1.0.0"


def test_inspect_valid_same_downgrade_and_csrf(f02_api, update_root: Path) -> None:
    same = _inspect(f02_api, _archive_bytes(_update_files("1.0.0"), version="1.0.0"))
    assert same.status_code == 200, same.text
    same_body = same.json()
    assert same_body["valid"] is True
    assert same_body["current_version"] == "1.0.0"
    assert same_body["target_version"] == "1.0.0"
    assert same_body["is_same_version"] is True
    assert same_body["is_downgrade"] is False
    assert same_body["sha256_verified"] is True
    assert same_body["file_count"] == 5
    assert same_body["total_bytes"] == sum(len(v) for v in _update_files("1.0.0").values())
    assert str(update_root) not in same.text

    downgrade = _inspect(f02_api, _archive_bytes(_update_files("0.9.9"), version="0.9.9"))
    assert downgrade.status_code == 200
    assert downgrade.json()["is_downgrade"] is True

    upgrade = _inspect(f02_api, _archive_bytes(_update_files("1.0.1"), version="1.0.1"))
    assert upgrade.status_code == 200
    assert upgrade.json()["is_same_version"] is False
    assert upgrade.json()["is_downgrade"] is False

    user_response = _inspect(
        f02_api, _archive_bytes(_update_files(), version="1.0.1"), headers=f02_api.auth("user-test")
    )
    assert user_response.status_code == 403

    cookie_headers = _cookie_headers(f02_api)
    payload = _archive_bytes(_update_files(), version="1.0.1")
    denied = _inspect(f02_api, payload, headers=cookie_headers)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    allowed = _inspect(
        f02_api,
        payload,
        headers={**cookie_headers, "Origin": "http://127.0.0.1:8000"},
    )
    assert allowed.status_code == 200, allowed.text
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []


def test_inspect_rejects_stable_errors_without_leaking_details(
    f02_api, update_root: Path, monkeypatch
) -> None:
    cases = [
        (b"not a zip archive", {}, "INVALID_UPDATE_ARCHIVE"),
        (
            _archive_bytes(
                _update_files(),
                manifest=_manifest(_update_files(), overrides={"app": "other"}),
            ),
            {},
            "UPDATE_MANIFEST_INVALID",
        ),
        (
            _archive_bytes(
                _update_files(),
                manifest={
                    **_manifest(_update_files()),
                    "files": [
                        {**_manifest(_update_files())["files"][0], "sha256": "0" * 64},
                        *_manifest(_update_files())["files"][1:],
                    ],
                },
            ),
            {},
            "UPDATE_HASH_MISMATCH",
        ),
        (
            _archive_bytes(
                {"VERSION": b"1.0.1\n", "data/leak.txt": b"x"}, version="1.0.1"
            ),
            {},
            "UPDATE_PROTECTED_PATH",
        ),
    ]
    for payload, _kwargs, expected_code in cases:
        response = _inspect(f02_api, payload)
        assert response.status_code == 422, response.text
        assert response.json()["error"]["code"] == expected_code
        assert str(update_root) not in response.text
        assert "Traceback" not in response.text
        assert "BadZipFile" not in response.text
        assert "zip" not in response.text.lower() or "UPDATE" in response.text

    monkeypatch.setattr(_updater(), "MAX_UPDATE_ARCHIVE_BYTES", 128)
    oversized = _inspect(f02_api, _archive_bytes(_update_files(), version="1.0.1"))
    assert oversized.status_code == 422
    assert oversized.json()["error"]["code"] == "UPDATE_TOO_LARGE"
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []


def test_apply_requires_confirmation_and_revalidates_archive(
    f02_api, update_root: Path
) -> None:
    payload = _archive_bytes(_update_files(), version="1.0.1")
    for confirm in ("false", None):
        response = _apply(f02_api, payload, confirm=confirm)
        assert response.status_code == 422, (confirm, response.text)
        assert response.json()["error"]["code"] == "UPDATE_CONFIRMATION_REQUIRED"
    assert _backup_artifacts(f02_api) == []
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"

    invalid = _apply(f02_api, b"not a zip archive", confirm="true")
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "INVALID_UPDATE_ARCHIVE"
    assert str(update_root) not in invalid.text
    assert _backup_artifacts(f02_api) == []
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"


def test_update_endpoints_enforce_admin_and_csrf(f02_api, update_root: Path) -> None:
    payload = _archive_bytes(_update_files(), version="1.0.1")
    user_headers = f02_api.auth("user-test")
    cookie_headers = _cookie_headers(f02_api)

    assert _inspect(f02_api, payload, headers=user_headers).status_code == 403
    assert _apply(f02_api, payload, headers=user_headers).status_code == 403
    assert _status(f02_api, user_headers).status_code == 403

    inspect_denied = _inspect(f02_api, payload, headers=cookie_headers)
    assert inspect_denied.status_code == 403
    assert inspect_denied.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    apply_denied = _apply(f02_api, payload, headers=cookie_headers)
    assert apply_denied.status_code == 403
    assert apply_denied.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert _backup_artifacts(f02_api) == []
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"

    allowed = _inspect(
        f02_api,
        payload,
        headers={**cookie_headers, "Origin": "http://localhost:8000"},
    )
    assert allowed.status_code == 200, allowed.text


def test_apply_in_process_preserves_data_env_backups_users_and_receipts(
    f02_api, update_root: Path
) -> None:
    _seed_receipt(f02_api)
    with f02_api.sessions() as session:
        assert session.scalars(select(User.username).order_by(User.username)).all() == [
            "admin-test",
            "user-test",
        ]
        assert session.scalars(select(Receipt.receipt_number)).all() == ["B001-00000001"]
    env_before = (update_root / ".env").read_bytes()
    data_before = (update_root / "data" / "doclenz.db").read_bytes()
    doc_before = (update_root / "data" / "documents" / "doc.pdf").read_bytes()
    backups_before = (update_root / ".backups" / "existing.zip").read_bytes()
    payload = _archive_bytes(_update_files("1.0.1"), version="1.0.1")

    response = _apply(f02_api, payload, confirm="true")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body == {
        "status": "applied",
        "previous_version": "1.0.0",
        "target_version": "1.0.1",
        "backup_created": True,
        "restart_required": False,
    }
    assert str(update_root) not in response.text
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.1\n"
    assert (update_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "new main\n"
    assert (update_root / "backend" / "app" / "new_module.py").read_text(encoding="utf-8") == "new module\n"
    assert (update_root / "frontend" / "dist" / "index.html").read_text(encoding="utf-8") == "new html\n"
    assert (update_root / ".env").read_bytes() == env_before
    assert (update_root / "data" / "doclenz.db").read_bytes() == data_before
    assert (update_root / "data" / "documents" / "doc.pdf").read_bytes() == doc_before
    assert (update_root / ".backups" / "existing.zip").read_bytes() == backups_before
    assert not (update_root / ".env.copy").exists()
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []
    env_entries = {
        path.name for path in update_root.iterdir() if path.name.startswith(".env")
    }
    assert env_entries <= {".env", ".env.example"}
    backups = _backup_artifacts(f02_api)
    assert len(backups) == 1
    assert backups[0].name.startswith("doclenz-backup-")
    with zipfile.ZipFile(backups[0]) as archive:
        assert "manifest.json" in archive.namelist()
    with f02_api.sessions() as session:
        assert session.scalars(select(User.username).order_by(User.username)).all() == [
            "admin-test",
            "user-test",
        ]
        assert session.scalars(select(Receipt.receipt_number)).all() == ["B001-00000001"]
        assert session.scalars(select(Document.id)).all() == ["document-1"]

    status = _status(f02_api)
    assert status.status_code == 200
    assert status.json()["current_version"] == "1.0.1"
    assert status.json()["last_update_status"] == "applied"


def test_apply_rolls_back_on_migration_failure_and_reports_500(
    f02_api, update_root: Path, monkeypatch
) -> None:
    env_before = (update_root / ".env").read_bytes()
    data_before = (update_root / "data" / "doclenz.db").read_bytes()
    (update_root / "backend" / "alembic.ini").write_text("[alembic]\n", encoding="utf-8")

    def _failing_migration(_root: Path) -> None:
        raise RuntimeError("synthetic migration crash at hidden location")

    monkeypatch.setattr(_updater(), "default_migration_runner", _failing_migration)
    payload = _archive_bytes(_update_files("1.0.1"), version="1.0.1")

    response = _apply(f02_api, payload, confirm="true")

    assert response.status_code == 500, response.text
    assert response.json()["error"]["code"] == "UPDATE_APPLY_FAILED"
    assert "synthetic migration crash" not in response.text
    assert str(update_root) not in response.text
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert (update_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "old main\n"
    assert not (update_root / "backend" / "app" / "new_module.py").exists()
    assert (update_root / "frontend" / "dist" / "index.html").read_text(encoding="utf-8") == "old html\n"
    assert (update_root / ".env").read_bytes() == env_before
    assert (update_root / "data" / "doclenz.db").read_bytes() == data_before
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []
    assert _status(f02_api).json()["last_update_status"] == "failed"
    assert len(_backup_artifacts(f02_api)) == 1


def test_apply_rolls_back_on_copy_failure(
    f02_api, update_root: Path, monkeypatch
) -> None:
    original_place = _updater()._place_file

    def _flaky_place(source: Path, target: Path) -> None:
        if target.name == "index.html":
            raise OSError("synthetic copy crash at hidden location")
        original_place(source, target)

    monkeypatch.setattr(_updater(), "_place_file", _flaky_place)
    payload = _archive_bytes(_update_files("1.0.1"), version="1.0.1")

    response = _apply(f02_api, payload, confirm="true")

    assert response.status_code == 500, response.text
    assert response.json()["error"]["code"] == "UPDATE_APPLY_FAILED"
    assert "synthetic copy crash" not in response.text
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert (update_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "old main\n"
    assert not (update_root / "backend" / "app" / "new_module.py").exists()
    assert (update_root / "frontend" / "dist" / "index.html").read_text(encoding="utf-8") == "old html\n"
    assert (update_root / ".env").read_text(encoding="utf-8") == "DOCLENZ_ENV=synthetic-local\n"
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []


def test_apply_managed_mode_spawns_detached_worker_and_keeps_staging(
    f02_api, update_root: Path, monkeypatch
) -> None:
    _seed_receipt(f02_api)
    script = update_root / "tools" / "dist" / "apply-update.ps1"
    script.parent.mkdir(parents=True)
    script.write_text(
        "param([string]$AppRoot, [string]$JobDir, [int]$ServerPid = 0, [int]$Port = 8000)\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(f02_api.client.app.state.settings, "managed_restart", True)
    monkeypatch.setattr(f02_api.client.app.state.settings, "port", 8123)
    calls: list[tuple[list[str], dict[str, Any]]] = []

    class _FakeProcess:
        pid = 424242

    def _fake_popen(argv: list[str], **kwargs: Any) -> _FakeProcess:
        calls.append((argv, kwargs))
        return _FakeProcess()

    monkeypatch.setattr(_updater().subprocess, "Popen", _fake_popen)
    env_before = (update_root / ".env").read_bytes()
    payload = _archive_bytes(_update_files("1.0.1"), version="1.0.1")

    response = _apply(f02_api, payload, confirm="true")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "status": "restarting",
        "previous_version": "1.0.0",
        "target_version": "1.0.1",
        "backup_created": True,
        "restart_required": True,
    }
    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert isinstance(argv, list)
    assert kwargs.get("shell") is False
    assert "powershell.exe" in argv[0].lower()
    assert "-AppRoot" in argv and argv[argv.index("-AppRoot") + 1] == str(update_root.resolve())
    assert "-JobDir" in argv
    job_dir = Path(argv[argv.index("-JobDir") + 1])
    assert job_dir.parent == (update_root / ".update-staging").resolve()
    assert job_dir.is_dir()
    assert "-ServerPid" in argv and argv[argv.index("-ServerPid") + 1] == str(os.getpid())
    assert "-Port" in argv and argv[argv.index("-Port") + 1] == "8123"
    script_argument = argv[argv.index("-File") + 1]
    assert Path(script_argument).name == "apply-update.ps1"
    assert (job_dir / "payload" / "VERSION").read_text(encoding="utf-8") == "1.0.1\n"
    assert (job_dir / "payload" / "backend" / "app" / "new_module.py").is_file()
    assert not (job_dir / "payload" / "manifest.json").exists()
    assert (job_dir / "env.copy").read_bytes() == env_before
    assert not (job_dir / "previous").exists() or not any((job_dir / "previous").iterdir())
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert (update_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "old main\n"
    assert len(_backup_artifacts(f02_api)) == 1
    assert _status(f02_api).json()["last_update_status"] == "restarting"
    assert _status(f02_api).json()["current_version"] == "1.0.0"


def test_inspect_accepts_tools_dist_prefix_and_rejects_generar_release_variants(
    f02_api, update_root: Path
) -> None:
    files = {
        **_update_files("1.0.1"),
        "tools/dist/Iniciar-DocLenz.vbs": b"Option Explicit\n",
        "tools/dist/Detener-DocLenz.bat": b"@echo off\n",
        "tools/dist/README-INSTALACION.txt": b"README synthetic\n",
        "tools/dist/nota-prueba.txt": b"nota sintetica IMP23B\n",
    }
    accepted = _inspect(f02_api, _archive_bytes(files, version="1.0.1"))
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["file_count"] == len(files)

    for variant in (
        "tools/dist/Generar-Release.bat",
        "tools/dist/GENERAR-RELEASE.BAT",
        "tools/dist/generar-release.bat",
        "tools/dist/GeNeRaR-rElEaSe.BaT",
    ):
        rejected = {**_update_files("1.0.1"), variant: b"@echo off\n"}
        payload = _archive_bytes(rejected, version="1.0.1")
        denied = _inspect(f02_api, payload)
        assert denied.status_code == 422, denied.text
        assert denied.json()["error"]["code"] == "INVALID_UPDATE_ARCHIVE"
        assert str(update_root) not in denied.text
        applied = _apply(f02_api, payload, confirm="true")
        assert applied.status_code == 422, applied.text
        assert applied.json()["error"]["code"] == "INVALID_UPDATE_ARCHIVE"
        assert str(update_root) not in applied.text
        assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
        assert _backup_artifacts(f02_api) == []
        staging = update_root / ".update-staging"
        assert not staging.exists() or list(staging.iterdir()) == []


@pytest.mark.parametrize(
    ("relative", "accepted_codes"),
    [
        ("data/leak.txt", {"UPDATE_PROTECTED_PATH"}),
        (".env", {"UPDATE_PROTECTED_PATH"}),
        (".backups/leak.zip", {"UPDATE_PROTECTED_PATH"}),
        ("frontend/dist/leak.db", {"UPDATE_PROTECTED_PATH"}),
        ("frontend/dist/leak.sqlite3", {"UPDATE_PROTECTED_PATH"}),
        ("../escape.txt", {"INVALID_UPDATE_ARCHIVE"}),
        ("C:" + "/abs.txt", {"INVALID_UPDATE_ARCHIVE"}),
    ],
)
def test_inspect_and_apply_reject_protected_rare_paths_via_api(
    f02_api,
    update_root: Path,
    relative: str,
    accepted_codes: set[str],
) -> None:
    files = {**_update_files("1.0.1"), relative: b"synthetic malicious payload\n"}
    payload = _archive_bytes(files, version="1.0.1")
    inspected = _inspect(f02_api, payload)
    assert inspected.status_code == 422, inspected.text
    assert inspected.json()["error"]["code"] in accepted_codes
    applied = _apply(f02_api, payload, confirm="true")
    assert applied.status_code == 422, applied.text
    assert applied.json()["error"]["code"] in accepted_codes
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert _backup_artifacts(f02_api) == []


def test_apply_accepts_new_tools_dist_file_and_preserves_env(
    f02_api, update_root: Path
) -> None:
    _seed_receipt(f02_api)
    env_before = (update_root / ".env").read_bytes()
    files = {
        **_update_files("1.0.1"),
        "tools/dist/nota-prueba.txt": b"nota sintetica IMP23B\n",
        "tools/dist/README-INSTALACION.txt": b"README update sintetico\n",
    }
    response = _apply(f02_api, _archive_bytes(files, version="1.0.1"), confirm="true")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "applied"
    assert body["target_version"] == "1.0.1"
    assert (update_root / "tools" / "dist" / "nota-prueba.txt").read_bytes() == (
        b"nota sintetica IMP23B\n"
    )
    assert (update_root / "tools" / "dist" / "README-INSTALACION.txt").read_bytes() == (
        b"README update sintetico\n"
    )
    assert (update_root / ".env").read_bytes() == env_before
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []


def test_apply_managed_mode_prefers_payload_worker_after_hash_verification(
    f02_api, update_root: Path, monkeypatch
) -> None:
    _seed_receipt(f02_api)
    installed = update_root / "tools" / "dist" / "apply-update.ps1"
    installed.parent.mkdir(parents=True)
    installed.write_text("# installed worker\n", encoding="utf-8")
    monkeypatch.setattr(f02_api.client.app.state.settings, "managed_restart", True)
    monkeypatch.setattr(f02_api.client.app.state.settings, "port", 8124)
    calls: list[tuple[list[str], dict[str, Any]]] = []

    class _FakeProcess:
        pid = 424243

    def _fake_popen(argv: list[str], **kwargs: Any) -> _FakeProcess:
        calls.append((argv, kwargs))
        return _FakeProcess()

    monkeypatch.setattr(_updater().subprocess, "Popen", _fake_popen)
    staged_worker = b"param([string]$AppRoot, [string]$JobDir)\n# staged verified worker\n"
    files = {**_update_files("1.0.1"), "tools/dist/apply-update.ps1": staged_worker}
    response = _apply(f02_api, _archive_bytes(files, version="1.0.1"), confirm="true")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "restarting"
    assert len(calls) == 1
    argv, kwargs = calls[0]
    assert kwargs["shell"] is False
    job_dir = Path(argv[argv.index("-JobDir") + 1])
    worker = Path(argv[argv.index("-File") + 1])
    assert worker == job_dir / "payload" / "tools" / "dist" / "apply-update.ps1"
    assert worker != installed
    assert worker.read_bytes() == staged_worker
    assert (update_root / "tools" / "dist" / "apply-update.ps1").read_text(
        encoding="utf-8"
    ) == "# installed worker\n"


def test_apply_managed_mode_does_not_launch_on_payload_hash_mismatch(
    f02_api, update_root: Path, monkeypatch
) -> None:
    _seed_receipt(f02_api)
    installed = update_root / "tools" / "dist" / "apply-update.ps1"
    installed.parent.mkdir(parents=True)
    installed.write_text("# installed worker\n", encoding="utf-8")
    monkeypatch.setattr(f02_api.client.app.state.settings, "managed_restart", True)
    calls: list[object] = []

    def _fake_popen(*args: Any, **kwargs: Any) -> object:
        calls.append((args, kwargs))
        return object()

    monkeypatch.setattr(_updater().subprocess, "Popen", _fake_popen)
    files = {
        **_update_files("1.0.1"),
        "tools/dist/apply-update.ps1": b"# staged worker\n",
    }
    manifest = _manifest(files, version="1.0.1")
    for item in manifest["files"]:
        if item["path"] == "tools/dist/apply-update.ps1":
            item["sha256"] = "0" * 64
    payload = _archive_bytes(files, version="1.0.1", manifest=manifest)
    response = _apply(f02_api, payload, confirm="true")

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "UPDATE_HASH_MISMATCH"
    assert calls == []
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert _backup_artifacts(f02_api) == []
    staging = update_root / ".update-staging"
    assert not staging.exists() or list(staging.iterdir()) == []


def test_inspect_does_not_modify_root_or_create_backups(f02_api, update_root: Path) -> None:
    payload = _archive_bytes(_update_files("1.0.1"), version="1.0.1")

    response = _inspect(f02_api, payload)

    assert response.status_code == 200
    assert (update_root / "VERSION").read_text(encoding="utf-8") == "1.0.0\n"
    assert (update_root / "backend" / "app" / "main.py").read_text(encoding="utf-8") == "old main\n"
    assert _backup_artifacts(f02_api) == []
    assert not (update_root / "backend" / "app" / "new_module.py").exists()
