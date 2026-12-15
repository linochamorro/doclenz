"""IMP20-T01 (CA-01): `DELETE /api/v1/settings/backups/{filename}` seguro."""

from __future__ import annotations

import hashlib
from decimal import Decimal
from pathlib import Path

from app.adapters.db.models import Document, Receipt
from app.core.dependencies import SESSION_COOKIE
from app.modules.settings import routes as settings_routes
from app.modules.settings.backup import PRE_RESTORE_NAME_PREFIX

PDF_CONTENT = b"synthetic receipt body"
BACKUPS_COLLECTION = "/api/v1/settings/backups"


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
                sha256=hashlib.sha256(PDF_CONTENT).hexdigest(),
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


def _create_backup(api) -> str:
    _seed_receipt(api)
    response = api.client.post("/api/v1/settings/backup", headers=_admin(api))
    assert response.status_code == 200, response.text
    return str(response.json()["artifact_name"])


def _backup_path(api, filename: str) -> Path:
    return api.storage_root / ".backups" / filename


def _cookie_headers(api) -> dict[str, str]:
    bearer = api.auth("admin-test")["Authorization"]
    return {"Cookie": f"{SESSION_COOKIE}={bearer.split(' ', 1)[1]}"}


def test_admin_deletes_existing_backup_and_listing_clears(f02_api) -> None:
    filename = _create_backup(f02_api)
    artifact = _backup_path(f02_api, filename)
    assert artifact.is_file()

    response = f02_api.client.delete(f"{BACKUPS_COLLECTION}/{filename}", headers=_admin(f02_api))

    assert response.status_code == 204, response.text
    assert response.content == b""
    assert not artifact.exists()
    listing = f02_api.client.get(BACKUPS_COLLECTION, headers=_admin(f02_api))
    assert listing.status_code == 200
    assert listing.json()["backups"] == []
    download = f02_api.client.get(
        f"{BACKUPS_COLLECTION}/{filename}/download", headers=_admin(f02_api)
    )
    assert download.status_code == 404
    assert download.json()["error"]["code"] == "BACKUP_NOT_FOUND"
    missing = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/{filename}", headers=_admin(f02_api)
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "BACKUP_NOT_FOUND"


def test_delete_missing_backup_returns_404(f02_api) -> None:
    response = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/doclenz-backup-20261214-01.zip", headers=_admin(f02_api)
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "BACKUP_NOT_FOUND"


def test_delete_rejects_invalid_internal_and_traversal_names(f02_api) -> None:
    filename = _create_backup(f02_api)
    backup_dir = f02_api.storage_root / ".backups"
    internal_name = f"{PRE_RESTORE_NAME_PREFIX}{'a' * 32}.zip"
    internal = backup_dir / internal_name
    internal.write_bytes(b"internal marker")
    outside = f02_api.storage_root / "outside.zip"
    outside.write_bytes(b"outside marker")

    invalid_names = [
        "not-a-backup.zip",
        "doclenz-backup-20261214-1.zip",
        "doclenz-backup-20261214-01.ZIP",
        internal_name,
        ".doclenz-backup-20261214-01.zip.part",
    ]
    for name in invalid_names:
        response = f02_api.client.delete(f"{BACKUPS_COLLECTION}/{name}", headers=_admin(f02_api))
        assert response.status_code == 422, (name, response.text)
        assert response.json()["error"]["code"] == "INVALID_BACKUP_NAME"

    traversal = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/..%2Foutside.zip", headers=_admin(f02_api)
    )
    assert traversal.status_code in {404, 422}
    assert outside.read_bytes() == b"outside marker"
    assert internal.read_bytes() == b"internal marker"
    assert _backup_path(f02_api, filename).is_file()


def test_delete_requires_admin(f02_api) -> None:
    filename = _create_backup(f02_api)

    response = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/{filename}", headers=f02_api.auth("user-test")
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert _backup_path(f02_api, filename).is_file()


def test_delete_cookie_write_checks_origin_and_accepts_port_8000(f02_api) -> None:
    filename = _create_backup(f02_api)
    headers = _cookie_headers(f02_api)

    denied = f02_api.client.delete(f"{BACKUPS_COLLECTION}/{filename}", headers=headers)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert _backup_path(f02_api, filename).is_file()

    allowed = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/{filename}",
        headers={**headers, "Origin": "http://127.0.0.1:8000"},
    )
    assert allowed.status_code == 204, allowed.text
    assert not _backup_path(f02_api, filename).exists()


def test_delete_maps_storage_and_unlink_errors_without_leaking_details(
    f02_api, monkeypatch
) -> None:
    from app.adapters.storage.local_quota import StoragePathError

    filename = _create_backup(f02_api)

    def _raise_storage(*_args: object, **_kwargs: object) -> Path:
        raise StoragePathError("synthetic storage detail")

    monkeypatch.setattr(settings_routes, "resolve_backup_artifact", _raise_storage)
    storage_error = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/{filename}", headers=_admin(f02_api)
    )
    assert storage_error.status_code == 503
    assert storage_error.json()["error"]["code"] == "STORAGE_UNAVAILABLE"
    assert "synthetic storage detail" not in storage_error.text

    class _UnlinkFailure:
        def unlink(self) -> None:
            raise OSError("synthetic unlink detail")

    monkeypatch.setattr(
        settings_routes, "resolve_backup_artifact", lambda *_args, **_kwargs: _UnlinkFailure()
    )
    unlink_error = f02_api.client.delete(
        f"{BACKUPS_COLLECTION}/{filename}", headers=_admin(f02_api)
    )
    assert unlink_error.status_code == 500
    assert unlink_error.json()["error"]["code"] == "BACKUP_DELETE_FAILED"
    assert "synthetic unlink detail" not in unlink_error.text
    assert "synthetic" not in unlink_error.text
