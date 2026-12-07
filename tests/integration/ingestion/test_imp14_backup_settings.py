"""IMP14-T01 (CA-03): respaldo operativo sin ``system_settings`` y restore que
preserva la configuración local vigente (``R-M01``)."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import zipfile
from decimal import Decimal
from pathlib import Path

from app.adapters.db.models import (
    Base,
    Document,
    EvalCaseResult,
    EvalRun,
    Receipt,
    ReceiptItem,
    SystemSettings,
)
from sqlalchemy import func, select

BACKUP_NAME = re.compile(r"^doclenz-backup-[0-9a-f]{32}\.zip$")
PDF_CONTENT = b"synthetic receipt body"
OPERATIONAL_TABLES = {
    "users",
    "document_profiles",
    "profile_fields",
    "documents",
    "document_pages",
    "document_chunks",
    "document_field_values",
    "receipts",
    "receipt_items",
    "eval_runs",
}


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _admin(api) -> dict[str, str]:
    return api.auth("admin-test")


def _seed_receipt(api, content: bytes = PDF_CONTENT, document_id: str = "document-1") -> None:
    api.storage_root.mkdir(parents=True, exist_ok=True)
    object_key = f"{document_id}.pdf"
    (api.storage_root / object_key).write_bytes(content)
    with api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id="factura",
                uploaded_by="admin-test",
                title="Comprobante sintético",
                original_filename=object_key,
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=len(content),
                sha256=_sha256(content),
                storage_rel_path=object_key,
            )
        )
        session.flush()
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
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
                id=f"item-{document_id}",
                receipt_id=f"receipt-{document_id}",
                line_number=1,
                description="Servicio sintético",
                quantity=Decimal(1),
                unit_price=Decimal("100.00"),
                line_total=Decimal("100.00"),
            )
        )


def _seed_eval_run(api) -> str:
    run_id = "20261207-01"
    with api.sessions.begin() as session:
        session.add(
            EvalRun(
                id=run_id,
                dataset_name="synthetic-imp14",
                status="completed",
                metrics_json={"ocr_cer": 0.0},
            )
        )
        session.flush()
        session.add(
            EvalCaseResult(
                id="eval-case-1",
                eval_run_id=run_id,
                case_id="ocr:synthetic",
                metrics_json={"cer": 0.0},
            )
        )
    return run_id


def _create_backup(api) -> tuple[dict[str, object], Path]:
    response = api.client.post("/api/v1/settings/backup", headers=_admin(api))
    assert response.status_code == 200, response.text
    body = response.json()
    return body, api.storage_root / ".backups" / str(body["artifact_name"])


def _restore_upload(api, payload: bytes, name: str = "backup.zip"):
    return api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(api),
        files={"file": (name, payload, "application/zip")},
    )


def _counts(api) -> tuple[int, int, int]:
    with api.sessions() as session:
        documents = session.scalar(select(func.count()).select_from(Document)) or 0
        receipts = session.scalar(select(func.count()).select_from(Receipt)) or 0
        items = session.scalar(select(func.count()).select_from(ReceiptItem)) or 0
    return documents, receipts, items


def _settings_row(api) -> SystemSettings:
    with api.sessions() as session:
        row = session.get(SystemSettings, "default")
        assert row is not None
        session.expunge(row)
        return row


def test_backup_metadata_excludes_system_settings_but_keeps_operational_tables(
    f02_api,
) -> None:
    _seed_receipt(f02_api)
    run_id = _seed_eval_run(f02_api)

    _, archive_path = _create_backup(f02_api)

    with zipfile.ZipFile(archive_path) as archive:
        metadata = json.loads(archive.read("metadata.json"))
        manifest = json.loads(archive.read("manifest.json"))
        snapshot_bytes = archive.read("database/doclenz.db")

    assert "system_settings" not in metadata
    assert OPERATIONAL_TABLES <= set(metadata)
    assert set(metadata) == (
        {table for table in Base.metadata.tables if table != "system_settings"}
        | {"format_version"}
    )
    assert metadata["format_version"] == 2
    assert metadata["receipts"][0]["receipt_number"] == "B001-00000001"
    assert metadata["receipt_items"][0]["description"] == "Servicio sintético"
    assert metadata["eval_runs"][0]["id"] == run_id
    assert metadata["eval_case_results"][0]["case_id"] == "ocr:synthetic"
    assert manifest["format_version"] == 2
    assert str(f02_api.storage_root) not in json.dumps(metadata)

    snapshot_path = f02_api.folder_root / "imp14-snapshot.db"
    snapshot_path.write_bytes(snapshot_bytes)
    connection = sqlite3.connect(snapshot_path)
    try:
        tables = {
            str(row[0])
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        settings = connection.execute(
            "SELECT storage_path FROM system_settings"
        ).fetchall()
    finally:
        connection.close()
    assert "system_settings" in tables
    assert "document_chunks_fts" in tables
    assert settings == [(str(f02_api.storage_root),)]


def test_restore_preserves_local_settings_and_restores_files_in_current_root(
    f02_api,
) -> None:
    _seed_receipt(f02_api)
    _, archive_path = _create_backup(f02_api)
    archive_bytes = archive_path.read_bytes()

    new_root = f02_api.folder_root / "nueva-raiz"
    new_root.mkdir()
    (new_root / "document-1.pdf").write_bytes(PDF_CONTENT)
    with f02_api.sessions.begin() as session:
        row = session.get(SystemSettings, "default")
        assert row is not None
        row.storage_path = str(new_root)
        row.quota_bytes = 4096 * 1024**2
        row.semantic_enabled = False
    (new_root / "document-2.pdf").write_bytes(b"other")
    with f02_api.sessions.begin() as session:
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
    assert _counts(f02_api) == (2, 1, 1)

    response = _restore_upload(f02_api, archive_bytes)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["restored_documents"] == 1
    assert payload["restored_receipts"] == 1
    assert BACKUP_NAME.fullmatch(payload["pre_restore_backup"])
    assert (new_root / ".backups" / payload["pre_restore_backup"]).is_file()

    with f02_api.sessions() as session:
        rows = session.scalars(select(SystemSettings)).all()
        document_ids = session.scalars(select(Document.id)).all()
    assert len(rows) == 1
    settings = rows[0]
    assert settings.id == "default"
    assert settings.storage_path == str(new_root)
    assert settings.quota_bytes == 4096 * 1024**2
    assert settings.semantic_enabled is False
    assert settings.llm_enabled is False
    assert settings.llm_provider == "disabled"
    assert document_ids == ["document-1"]
    assert (new_root / "document-1.pdf").read_bytes() == PDF_CONTENT
    assert not (new_root / "document-2.pdf").exists()
    assert _counts(f02_api) == (1, 1, 1)


def test_restore_keeps_local_settings_from_a_backup_with_other_quota(f02_api) -> None:
    _seed_receipt(f02_api)
    _, archive_path = _create_backup(f02_api)
    archive_bytes = archive_path.read_bytes()
    previous = _settings_row(f02_api)
    assert previous.quota_bytes == 2048 * 1024**2

    with f02_api.sessions.begin() as session:
        row = session.get(SystemSettings, "default")
        assert row is not None
        row.quota_bytes = 6144 * 1024**2

    response = _restore_upload(f02_api, archive_bytes)

    assert response.status_code == 200, response.text
    restored = _settings_row(f02_api)
    assert restored.quota_bytes == 6144 * 1024**2
    assert restored.storage_path == previous.storage_path
    assert _counts(f02_api) == (1, 1, 1)
