"""IMP18-T01 (`CA-03`): nombres diarios `AAAAMMDD-XX`, cruce de día y UUID histórico."""

from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from app.adapters.db.models import Document, Receipt, ReceiptItem, SystemSettings
from app.adapters.storage.local_quota import LocalQuotaStorageAdapter
from app.modules.settings import backup as backup_module
from app.modules.settings.backup import create_local_backup
from sqlalchemy import select

DATED_NAME = re.compile(r"^doclenz-backup-(?P<day>\d{8})-(?P<seq>\d{2,})\.zip$")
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


def _create_backup(api) -> dict[str, object]:
    response = api.client.post("/api/v1/settings/backup", headers=_admin(api))
    assert response.status_code == 200, response.text
    return response.json()


def _listing(api) -> list[str]:
    response = api.client.get("/api/v1/settings/backups", headers=_admin(api))
    assert response.status_code == 200, response.text
    return [str(item["filename"]) for item in response.json()["backups"]]


def _today() -> str:
    return datetime.now().strftime("%Y%m%d")


def _adapter(api) -> LocalQuotaStorageAdapter:
    with api.sessions() as session:
        row = session.get(SystemSettings, "default")
        assert row is not None
        return LocalQuotaStorageAdapter(row.storage_path, quota_bytes=row.quota_bytes)


def test_two_same_day_backups_increment_the_daily_sequence(f02_api) -> None:
    _seed_receipt(f02_api)

    first = _create_backup(f02_api)
    second = _create_backup(f02_api)

    today = _today()
    first_name = str(first["artifact_name"])
    second_name = str(second["artifact_name"])
    assert DATED_NAME.fullmatch(first_name), first_name
    assert DATED_NAME.fullmatch(second_name), second_name
    assert first_name == f"doclenz-backup-{today}-01.zip"
    assert second_name == f"doclenz-backup-{today}-02.zip"
    assert first["backup_id"] == f"{today}-01"
    assert second["backup_id"] == f"{today}-02"
    assert set(_listing(f02_api)) == {first_name, second_name}
    assert (f02_api.storage_root / ".backups" / first_name).is_file()
    assert (f02_api.storage_root / ".backups" / second_name).is_file()


def test_new_day_restarts_the_sequence_and_keeps_previous_day(f02_api, monkeypatch) -> None:
    _seed_receipt(f02_api)
    monkeypatch.setattr(backup_module, "_backup_day_stamp", lambda: "20261211")

    day_one = [_create_backup(f02_api), _create_backup(f02_api)]
    monkeypatch.setattr(backup_module, "_backup_day_stamp", lambda: "20261212")
    day_two = _create_backup(f02_api)

    assert [item["backup_id"] for item in day_one] == ["20261211-01", "20261211-02"]
    assert day_two["backup_id"] == "20261212-01"
    assert str(day_two["artifact_name"]) == "doclenz-backup-20261212-01.zip"
    assert set(_listing(f02_api)) == {
        "doclenz-backup-20261211-01.zip",
        "doclenz-backup-20261211-02.zip",
        "doclenz-backup-20261212-01.zip",
    }


def test_legacy_uuid_backup_is_listed_downloaded_and_restored(f02_api) -> None:
    _seed_receipt(f02_api)
    backup = _create_backup(f02_api)
    current = f02_api.storage_root / ".backups" / str(backup["artifact_name"])
    legacy_name = f"doclenz-backup-{uuid4().hex}.zip"
    legacy = current.with_name(legacy_name)
    current.rename(legacy)
    assert legacy.is_file()

    assert _listing(f02_api) == [legacy_name]
    download = f02_api.client.get(
        f"/api/v1/settings/backups/{legacy_name}/download", headers=_admin(f02_api)
    )
    assert download.status_code == 200
    assert download.content == legacy.read_bytes()

    with f02_api.sessions.begin() as session:
        session.delete(session.get(Document, "document-1"))
    (f02_api.storage_root / "document-1.pdf").unlink()

    response = f02_api.client.post(
        "/api/v1/settings/restore",
        headers=_admin(f02_api),
        data={"backup_name": legacy_name},
    )

    assert response.status_code == 200, response.text
    assert response.json()["restored_documents"] == 1
    assert response.json()["pre_restore_backup"] is None
    with f02_api.sessions() as session:
        assert session.scalars(select(Document.id)).all() == ["document-1"]
    assert (f02_api.storage_root / "document-1.pdf").read_bytes() == PDF_CONTENT
    assert _listing(f02_api) == [legacy_name]


def test_concurrent_backups_are_serialized_without_collisions(f02_api) -> None:
    _seed_receipt(f02_api)
    adapter = _adapter(f02_api)

    def _run(_: int) -> str:
        with f02_api.sessions() as session:
            created = create_local_backup(session, adapter)
        return str(created["artifact_name"])

    with ThreadPoolExecutor(max_workers=5) as pool:
        names = list(pool.map(_run, range(5)))

    today = _today()
    expected = {f"doclenz-backup-{today}-{index:02d}.zip" for index in range(1, 6)}
    assert set(names) == expected
    assert len(set(names)) == 5
    stored = {path.name for path in (f02_api.storage_root / ".backups").iterdir() if path.is_file()}
    assert stored == expected
    assert set(_listing(f02_api)) == expected
