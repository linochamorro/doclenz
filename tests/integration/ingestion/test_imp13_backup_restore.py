"""IMP13-T01 (CA-03): respaldo v2 completo y recuperación segura."""

from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from app.adapters.db.models import Document, Receipt, ReceiptItem, SystemSettings
from app.modules.settings import backup as backup_module
from sqlalchemy import func, select

BACKUP_NAME = re.compile(r"^doclenz-backup-[0-9a-f]{32}\.zip$")
PDF_CONTENT = b"synthetic receipt body"


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _admin(api) -> dict[str, str]:
    return api.auth("admin-test")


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
        session.flush()
        session.add(
            ReceiptItem(
                id="item-1",
                receipt_id="receipt-1",
                line_number=1,
                description="Servicio sintético",
                quantity=Decimal(1),
                unit_price=Decimal("100.00"),
                line_total=Decimal("100.00"),
            )
        )


def _counts(api) -> tuple[int, int, int]:
    with api.sessions() as session:
        documents = session.scalar(select(func.count()).select_from(Document)) or 0
        receipts = session.scalar(select(func.count()).select_from(Receipt)) or 0
        items = session.scalar(select(func.count()).select_from(ReceiptItem)) or 0
    return documents, receipts, items


def _create_backup(api) -> dict[str, object]:
    response = api.client.post("/api/v1/settings/backup", headers=_admin(api))
    assert response.status_code == 200, response.text
    return response.json()


def _archive_path(api, body: dict[str, object]):
    return api.storage_root / ".backups" / str(body["artifact_name"])


def _zip(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def _metadata() -> bytes:
    return json.dumps(
        {"format_version": 2, "documents": [], "tables": {}}, sort_keys=True
    ).encode("utf-8")


def _manifest(
    database_bytes: bytes,
    files: dict[str, bytes] | None = None,
    *,
    version: int = 2,
    database_sha: str | None = None,
) -> bytes:
    objects = [
        {"object_key": key, "size_bytes": len(content), "sha256": _sha256(content)}
        for key, content in (files or {}).items()
    ]
    data: dict[str, object] = {
        "format_version": version,
        "created_at": datetime.now(UTC).isoformat(),
        "objects": objects,
    }
    if version == 2:
        data["database"] = {
            "path": "database/doclenz.db",
            "size_bytes": len(database_bytes),
            "sha256": database_sha or _sha256(database_bytes),
        }
    return json.dumps(data, sort_keys=True).encode("utf-8")


def _restore_upload(api, payload: bytes, name: str = "backup.zip"):
    return api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(api),
        files={"file": (name, payload, "application/zip")},
    )


def _add_document(session, document_id: str, object_key: str, content: bytes) -> None:
    session.add(
        Document(
            id=document_id,
            profile_id="factura",
            uploaded_by="admin-test",
            title=document_id,
            original_filename=object_key,
            mime_type="application/pdf",
            detected_format="pdf",
            size_bytes=len(content),
            sha256=_sha256(content),
            storage_rel_path=object_key,
        )
    )


def _set_storage_path(api, storage_path: Path) -> None:
    with api.sessions.begin() as session:
        row = session.get(SystemSettings, "default")
        assert row is not None
        row.storage_path = str(storage_path)


def _rewrite_metadata(path: Path, transform) -> bytes:
    with zipfile.ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}
    metadata = json.loads(entries["metadata.json"])
    entries["metadata.json"] = json.dumps(transform(metadata), sort_keys=True).encode("utf-8")
    return _zip(entries)


def test_backup_v2_contains_database_files_and_every_product_table(f02_api) -> None:
    _seed_receipt(f02_api)

    body = _create_backup(f02_api)

    archive_path = _archive_path(f02_api, body)
    assert BACKUP_NAME.fullmatch(archive_path.name)
    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        assert {"metadata.json", "manifest.json", "database/doclenz.db"} <= names
        assert "files/document-1.pdf" in names
        assert archive.read("files/document-1.pdf") == PDF_CONTENT
        manifest = json.loads(archive.read("manifest.json"))
        metadata = json.loads(archive.read("metadata.json"))
        database_bytes = archive.read("database/doclenz.db")

    assert manifest["format_version"] == 2
    assert manifest["database"] == {
        "path": "database/doclenz.db",
        "size_bytes": len(database_bytes),
        "sha256": _sha256(database_bytes),
    }
    assert manifest["objects"] == [
        {
            "object_key": "document-1.pdf",
            "size_bytes": len(PDF_CONTENT),
            "sha256": _sha256(PDF_CONTENT),
        }
    ]
    assert metadata["format_version"] == 2
    assert metadata["receipts"][0]["receipt_number"] == "B001-00000001"
    assert metadata["receipt_items"][0]["description"] == "Servicio sintético"
    assert metadata["documents"][0]["storage_rel_path"] == "document-1.pdf"
    serialized = json.dumps(metadata)
    assert "password_hash" not in serialized
    assert str(f02_api.storage_root) not in serialized


def test_admin_lists_and_downloads_the_retained_backup(f02_api) -> None:
    _seed_receipt(f02_api)
    body = _create_backup(f02_api)
    filename = str(body["artifact_name"])

    listing = f02_api.client.get("/api/v1/settings/backups", headers=_admin(f02_api))

    assert listing.status_code == 200
    payload = listing.json()
    assert [item["filename"] for item in payload["backups"]] == [filename]
    item = payload["backups"][0]
    assert item["size_bytes"] == body["size_bytes"]
    datetime.fromisoformat(item["created_at"])
    assert str(f02_api.storage_root) not in listing.text

    download = f02_api.client.get(
        f"/api/v1/settings/backups/{filename}/download", headers=_admin(f02_api)
    )

    assert download.status_code == 200
    assert download.headers["content-type"] == "application/zip"
    assert download.headers["x-content-type-options"] == "nosniff"
    assert download.headers["content-disposition"].startswith("attachment;")
    assert download.content == _archive_path(f02_api, body).read_bytes()

    invalid = f02_api.client.get(
        "/api/v1/settings/backups/evil.zip/download", headers=_admin(f02_api)
    )
    missing = f02_api.client.get(
        "/api/v1/settings/backups/doclenz-backup-" + "0" * 32 + ".zip/download",
        headers=_admin(f02_api),
    )

    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "BACKUP_NAME_INVALID"
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "BACKUP_NOT_FOUND"


def test_admin_restores_complete_state_with_a_preventive_backup(f02_api) -> None:
    _seed_receipt(f02_api)
    body = _create_backup(f02_api)
    with f02_api.sessions.begin() as session:
        session.delete(session.get(Document, "document-1"))
        session.add(
            Document(
                id="document-2",
                profile_id="factura",
                uploaded_by="admin-test",
                title="Otro",
                original_filename="document-2.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=5,
                sha256=_sha256(b"other"),
                storage_rel_path="document-2.pdf",
            )
        )
    (f02_api.storage_root / "document-2.pdf").write_bytes(b"other")
    assert _counts(f02_api) == (1, 0, 0)

    response = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": str(body["artifact_name"])},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["restored_documents"] == 1
    assert payload["restored_receipts"] == 1
    assert BACKUP_NAME.fullmatch(payload["pre_restore_backup"])
    assert (f02_api.storage_root / ".backups" / payload["pre_restore_backup"]).is_file()
    with f02_api.sessions() as session:
        document_ids = session.scalars(select(Document.id)).all()
        receipt = session.get(Receipt, "receipt-1")
        item = session.get(ReceiptItem, "item-1")
    assert document_ids == ["document-1"]
    assert receipt is not None and receipt.total_amount == Decimal("118.00")
    assert item is not None and item.description == "Servicio sintético"
    assert (f02_api.storage_root / "document-1.pdf").read_bytes() == PDF_CONTENT
    assert not (f02_api.storage_root / "document-2.pdf").exists()
    assert _counts(f02_api) == (1, 1, 1)


def test_admin_restores_from_an_uploaded_archive(f02_api) -> None:
    _seed_receipt(f02_api)
    body = _create_backup(f02_api)
    archive_bytes = _archive_path(f02_api, body).read_bytes()
    with f02_api.sessions.begin() as session:
        session.delete(session.get(Document, "document-1"))
    assert _counts(f02_api) == (0, 0, 0)

    response = _restore_upload(f02_api, archive_bytes)

    assert response.status_code == 200, response.text
    assert response.json()["restored_documents"] == 1
    assert response.json()["restored_receipts"] == 1
    assert _counts(f02_api) == (1, 1, 1)


def test_user_cannot_list_download_restore_or_bypass_origin(f02_api) -> None:
    _seed_receipt(f02_api)
    body = _create_backup(f02_api)
    filename = str(body["artifact_name"])
    user = f02_api.auth("user-test")
    token = _admin(f02_api)["Authorization"].split(" ", 1)[1]

    listing = f02_api.client.get("/api/v1/settings/backups", headers=user)
    download = f02_api.client.get(
        f"/api/v1/settings/backups/{filename}/download", headers=user
    )
    restore = f02_api.client.post(
        "/api/v1/settings/restore", headers=user, data={"backup_name": filename}
    )
    cookie_restore = f02_api.client.post(
        "/api/v1/settings/restore",
        cookies={"doclenz_session": token},
        data={"backup_name": filename},
    )

    assert listing.status_code == 403
    assert download.status_code == 403
    assert restore.status_code == 403
    assert cookie_restore.status_code == 403
    assert cookie_restore.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert _counts(f02_api) == (1, 1, 1)


def test_restore_rejects_an_invalid_zip_without_changing_state(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)

    response = _restore_upload(f02_api, b"this is not a zip archive")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_INVALID_ZIP"
    assert _counts(f02_api) == before


def test_restore_rejects_zip_slip_without_writing_outside_the_storage_root(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    database_bytes = b"snapshot"
    manifest = json.loads(_manifest(database_bytes))
    manifest["objects"] = [
        {
            "object_key": "document-1.pdf",
            "size_bytes": 1,
            "sha256": _sha256(b"x"),
        }
    ]
    payload = _zip(
        {
            "metadata.json": _metadata(),
            "manifest.json": json.dumps(manifest).encode("utf-8"),
            "database/doclenz.db": database_bytes,
            "files/": b"",
            "files/../evil.pdf": b"x",
        }
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_ZIP_SLIP"
    assert not (f02_api.storage_root.parent / "evil.pdf").exists()
    assert _counts(f02_api) == before


def test_restore_rejects_zip_bombs_before_touching_state(
    f02_api, monkeypatch
) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    monkeypatch.setattr(backup_module, "MAX_RESTORE_UNCOMPRESSED_BYTES", 1024)
    database_bytes = b"snapshot"
    files = {"document-1.pdf": b"0" * 4096}
    payload = _zip(
        {
            "metadata.json": _metadata(),
            "manifest.json": _manifest(database_bytes, files),
            "database/doclenz.db": database_bytes,
            "files/": b"",
            "files/document-1.pdf": files["document-1.pdf"],
        }
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_ZIP_BOMB"
    assert _counts(f02_api) == before


def test_restore_rejects_manifest_hash_mismatch_without_changing_state(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    database_bytes = b"snapshot"
    payload = _zip(
        {
            "metadata.json": _metadata(),
            "manifest.json": _manifest(database_bytes, database_sha="0" * 64),
            "database/doclenz.db": database_bytes,
            "files/": b"",
        }
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_HASH_MISMATCH"
    assert _counts(f02_api) == before


def test_restore_rejects_an_invalid_manifest_and_v1_without_changing_state(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    database_bytes = b"snapshot"
    invalid_manifest = json.loads(_manifest(database_bytes))
    invalid_manifest["format_version"] = 99
    invalid_payload = _zip(
        {
            "metadata.json": _metadata(),
            "manifest.json": json.dumps(invalid_manifest).encode("utf-8"),
            "database/doclenz.db": database_bytes,
            "files/": b"",
        }
    )
    v1_payload = _zip(
        {
            "metadata.json": json.dumps({"format_version": 1, "tables": {}}).encode("utf-8"),
            "manifest.json": _manifest(database_bytes, version=1),
            "files/": b"",
        }
    )

    invalid = _restore_upload(f02_api, invalid_payload)
    v1 = _restore_upload(f02_api, v1_payload)

    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "RESTORE_MANIFEST_INVALID"
    assert v1.status_code == 422
    assert v1.json()["error"]["code"] == "RESTORE_UNSUPPORTED"
    assert _counts(f02_api) == before


def test_restore_requires_exactly_one_source(f02_api) -> None:
    _seed_receipt(f02_api)
    body = _create_backup(f02_api)
    archive_bytes = _archive_path(f02_api, body).read_bytes()

    neither = f02_api.client.post("/api/v1/settings/restore", headers=_admin(f02_api))
    both = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": str(body["artifact_name"])},
        files={"file": ("backup.zip", archive_bytes, "application/zip")},
    )

    assert neither.status_code == 422
    assert neither.json()["error"]["code"] == "RESTORE_INVALID_REQUEST"
    assert both.status_code == 422
    assert both.json()["error"]["code"] == "RESTORE_INVALID_REQUEST"


def test_restore_preserves_database_and_foreign_files_when_storage_is_the_db_directory(
    f02_api,
) -> None:
    storage_root = f02_api.folder_root.parent
    _set_storage_path(f02_api, storage_root)
    (storage_root / "document-1.pdf").write_bytes(PDF_CONTENT)
    with f02_api.sessions.begin() as session:
        _add_document(session, "document-1", "document-1.pdf", PDF_CONTENT)
    body = _create_backup(f02_api)
    (storage_root / "notas.txt").write_text("archivo ajeno", encoding="utf-8")
    with f02_api.sessions.begin() as session:
        _add_document(session, "document-2", "document-2.pdf", b"other")
    (storage_root / "document-2.pdf").write_bytes(b"other")

    response = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": str(body["artifact_name"])},
    )

    assert response.status_code == 200, response.text
    assert (storage_root / "metadata.sqlite3").is_file()
    assert (storage_root / "notas.txt").read_text(encoding="utf-8") == "archivo ajeno"
    assert (storage_root / "document-1.pdf").read_bytes() == PDF_CONTENT
    assert not (storage_root / "document-2.pdf").exists()
    assert _counts(f02_api) == (1, 0, 0)


def test_restore_rejects_metadata_format_version_mismatch(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    body = _create_backup(f02_api)
    payload = _rewrite_metadata(
        _archive_path(f02_api, body),
        lambda metadata: {**metadata, "format_version": 1},
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_MANIFEST_INVALID"
    assert _counts(f02_api) == before


def test_restore_rejects_metadata_documents_that_do_not_match_the_snapshot(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    body = _create_backup(f02_api)
    payload = _rewrite_metadata(
        _archive_path(f02_api, body),
        lambda metadata: {**metadata, "documents": []},
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_METADATA_MISMATCH"
    assert _counts(f02_api) == before


def test_restore_rejects_prefix_conflicts_as_invalid_zip(f02_api) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    database_bytes = b"snapshot"
    payload = _zip(
        {
            "metadata.json": _metadata(),
            "manifest.json": _manifest(database_bytes),
            "database/doclenz.db": database_bytes,
            "files/": b"",
            "files/a": b"x",
            "files/a/b": b"y",
        }
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_INVALID_ZIP"
    assert _counts(f02_api) == before


def test_restore_is_busy_while_another_restore_holds_the_lock(f02_api) -> None:
    _seed_receipt(f02_api)
    body = _create_backup(f02_api)
    lock = backup_module._RESTORE_LOCK
    assert lock.acquire(blocking=False)
    try:
        busy = f02_api.client.post(
            "/api/v1/settings/restore",
            headers=_admin(f02_api),
            data={"backup_name": str(body["artifact_name"])},
        )
    finally:
        lock.release()

    assert busy.status_code == 409
    assert busy.json()["error"]["code"] == "RESTORE_BUSY"
    retry = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": str(body["artifact_name"])},
    )
    assert retry.status_code == 200, retry.text


def test_backup_falls_back_when_hardlinks_are_unsupported(f02_api, monkeypatch) -> None:
    _seed_receipt(f02_api)

    def unsupported_link(*_args: object, **_kwargs: object) -> None:
        raise OSError("hardlinks are not supported")

    monkeypatch.setattr(backup_module.os, "link", unsupported_link)

    response = f02_api.client.post("/api/v1/settings/backup", headers=_admin(f02_api))

    assert response.status_code == 200, response.text
    artifact = _archive_path(f02_api, response.json())
    assert artifact.is_file()
    restore = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": str(response.json()["artifact_name"])},
    )
    assert restore.status_code == 200, restore.text


@pytest.mark.parametrize(
    "object_key",
    ["CON", "PRN", "AUX", "NUL", "COM1", "LPT9", "file.", "file "],
)
def test_restore_rejects_reserved_or_trailing_object_names(f02_api, object_key) -> None:
    _seed_receipt(f02_api)
    before = _counts(f02_api)
    database_bytes = b"snapshot"
    content = b"x"
    payload = _zip(
        {
            "metadata.json": _metadata(),
            "manifest.json": _manifest(database_bytes, {object_key: content}),
            "database/doclenz.db": database_bytes,
            "files/": b"",
            f"files/{object_key}": content,
        }
    )

    response = _restore_upload(f02_api, payload)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "RESTORE_MANIFEST_INVALID"
    assert _counts(f02_api) == before
