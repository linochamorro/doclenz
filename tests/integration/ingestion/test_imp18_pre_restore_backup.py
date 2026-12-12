"""IMP18-T01 (`CA-05`): respaldo preventivo interno invisible y limpieza tras restore."""

from __future__ import annotations

import hashlib
import zipfile
from decimal import Decimal

from app.adapters.db.models import Document, Receipt, ReceiptItem
from app.modules.settings import backup as backup_module
from app.modules.settings.backup import RestoreError
from sqlalchemy import func, select

PDF_CONTENT = b"synthetic receipt body"
PRE_RESTORE_PATTERN = ".pre-restore-"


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


def _create_backup(api) -> dict[str, object]:
    response = api.client.post("/api/v1/settings/backup", headers=_admin(api))
    assert response.status_code == 200, response.text
    return response.json()


def _listing(api) -> list[str]:
    response = api.client.get("/api/v1/settings/backups", headers=_admin(api))
    assert response.status_code == 200, response.text
    return [str(item["filename"]) for item in response.json()["backups"]]


def _hidden_preventives(api) -> list[str]:
    backup_dir = api.storage_root / ".backups"
    if not backup_dir.is_dir():
        return []
    return sorted(
        path.name
        for path in backup_dir.iterdir()
        if path.is_file() and path.name.startswith(PRE_RESTORE_PATTERN)
    )


def _counts(api) -> tuple[int, int, int]:
    with api.sessions() as session:
        documents = session.scalar(select(func.count()).select_from(Document)) or 0
        receipts = session.scalar(select(func.count()).select_from(Receipt)) or 0
        items = session.scalar(select(func.count()).select_from(ReceiptItem)) or 0
    return documents, receipts, items


def test_successful_restore_leaves_exactly_one_visible_backup(f02_api) -> None:
    _seed_receipt(f02_api)
    created = _create_backup(f02_api)
    filename = str(created["artifact_name"])
    assert _listing(f02_api) == [filename]
    with f02_api.sessions.begin() as session:
        session.delete(session.get(Document, "document-1"))
    (f02_api.storage_root / "document-1.pdf").unlink()
    assert _counts(f02_api) == (0, 0, 0)

    response = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": filename},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["restored_documents"] == 1
    assert payload["restored_receipts"] == 1
    assert payload["pre_restore_backup"] is None
    assert _listing(f02_api) == [filename]
    assert _hidden_preventives(f02_api) == []
    with f02_api.sessions() as session:
        assert session.scalars(select(Document.id)).all() == ["document-1"]
        receipt = session.get(Receipt, "receipt-1")
        assert receipt is not None and receipt.total_amount == Decimal("118.00")
    assert (f02_api.storage_root / "document-1.pdf").read_bytes() == PDF_CONTENT


def test_hidden_preventive_is_not_listed_or_downloadable_and_keeps_valid_content(
    f02_api, monkeypatch
) -> None:
    _seed_receipt(f02_api)
    created = _create_backup(f02_api)
    filename = str(created["artifact_name"])

    def _fail(*_args: object, **_kwargs: object) -> dict[str, int]:
        raise RestoreError("RESTORE_APPLY_FAILED", status_code=409)

    monkeypatch.setattr(backup_module, "_restore_database_and_files", _fail)

    response = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": filename},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "RESTORE_APPLY_FAILED"
    hidden = _hidden_preventives(f02_api)
    assert len(hidden) == 1
    preventive = hidden[0]
    assert preventive.startswith(".pre-restore-") and preventive.endswith(".zip")
    assert _listing(f02_api) == [filename]

    download = f02_api.client.get(
        f"/api/v1/settings/backups/{preventive}/download", headers=_admin(f02_api)
    )
    assert download.status_code == 422
    assert download.json()["error"]["code"] == "BACKUP_NAME_INVALID"
    restore_hidden = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": preventive},
    )
    assert restore_hidden.status_code == 422
    assert restore_hidden.json()["error"]["code"] == "RESTORE_INVALID_REQUEST"

    archive_path = f02_api.storage_root / ".backups" / preventive
    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        assert {"metadata.json", "manifest.json", "database/doclenz.db"} <= names
        assert "files/document-1.pdf" in names
        assert archive.read("files/document-1.pdf") == PDF_CONTENT
    assert _counts(f02_api) == (1, 1, 1)


def test_failed_restore_keeps_the_hidden_preventive_for_diagnosis(f02_api, monkeypatch) -> None:
    _seed_receipt(f02_api)
    created = _create_backup(f02_api)
    filename = str(created["artifact_name"])

    def _fail(*_args: object, **_kwargs: object) -> dict[str, int]:
        raise RestoreError("RESTORE_APPLY_FAILED", status_code=409)

    monkeypatch.setattr(backup_module, "_restore_database_and_files", _fail)

    response = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": filename},
    )

    assert response.status_code == 409
    hidden = _hidden_preventives(f02_api)
    assert len(hidden) == 1
    assert _listing(f02_api) == [filename]
    assert _counts(f02_api) == (1, 1, 1)
