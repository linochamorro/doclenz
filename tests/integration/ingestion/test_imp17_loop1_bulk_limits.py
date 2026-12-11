"""IMP17-T01 Loop 1 (`M01`): topes de export/edición/borrado alineados a 1000.

«Ver todos» carga hasta 1000 comprobantes; exportación, `bulk-update` y
`bulk-delete` deben aceptar esa misma selección completa y rechazar > 1000.
"""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal
from typing import Any

import openpyxl
from app.adapters.db.models import Document, Receipt
from sqlalchemy import func, select

_SELECTION = 256
_LIBRARY = 260
_LIMIT = 1001


def _seed_library(api: Any, count: int) -> list[str]:
    document_ids = [f"bulk-{index:04d}" for index in range(count)]
    with api.sessions.begin() as session:
        for index, document_id in enumerate(document_ids):
            session.add(
                Document(
                    id=document_id,
                    profile_id="factura",
                    uploaded_by="admin-test",
                    title=f"Factura {index}",
                    original_filename=f"{document_id}.pdf",
                    mime_type="application/pdf",
                    detected_format="pdf",
                    size_bytes=128,
                    sha256="synthetic" * 8,
                    storage_rel_path=f"documents/{document_id}.pdf",
                    document_date=date(2026, 6, 16),
                    review_status="confirmed",
                    ocr_status="ready",
                    page_count=1,
                )
            )
            session.add(
                Receipt(
                    id=f"receipt-{document_id}",
                    document_id=document_id,
                    receipt_type="factura",
                    series="F001",
                    correlative=f"{index:08d}",
                    receipt_number=f"F001-{index:08d}",
                    issue_date=date(2026, 6, 16),
                    issuer_ruc="20123456786",
                    issuer_name=f"Emisor {index}",
                    total_amount=Decimal("118.00"),
                )
            )
    return document_ids


def _export(api: Any, document_ids: list[str]) -> Any:
    return api.client.get(
        "/api/v1/receipts/export.xlsx",
        headers=api.auth("admin-test"),
        params=[("document_ids", ",".join(document_ids))],
    )


def _bulk_update(api: Any, document_ids: list[str]) -> Any:
    return api.client.post(
        "/api/v1/receipts/bulk-update",
        headers=api.auth("admin-test"),
        json={"document_ids": document_ids, "fields": {"issuer_name": "Lote 256 S.A.C."}},
    )


def _bulk_delete(api: Any, document_ids: list[str]) -> Any:
    return api.client.post(
        "/api/v1/documents/bulk-delete",
        headers=api.auth("admin-test"),
        json={"document_ids": document_ids},
    )


def _exported_numbers(response: Any) -> list[str]:
    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    sheet = workbook["Comprobantes"]
    return [row[3] for row in sheet.iter_rows(min_row=2, values_only=True)]


def test_export_accepts_256_selected_ids_and_excludes_the_rest(f02_api) -> None:
    document_ids = _seed_library(f02_api, _LIBRARY)
    selected = document_ids[:_SELECTION]

    response = _export(f02_api, selected)

    assert response.status_code == 200, response.text
    numbers = _exported_numbers(response)
    assert len(numbers) == _SELECTION
    assert set(numbers) == {f"F001-{index:08d}" for index in range(_SELECTION)}


def test_bulk_update_accepts_256_ids_and_updates_all(f02_api) -> None:
    document_ids = _seed_library(f02_api, _LIBRARY)
    selected = document_ids[:_SELECTION]

    response = _bulk_update(f02_api, selected)

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body["updated_ids"]) == set(selected)
    with f02_api.sessions() as session:
        updated = session.scalar(
            select(func.count())
            .select_from(Receipt)
            .where(Receipt.issuer_name == "Lote 256 S.A.C.")
        )
    assert updated == _SELECTION


def test_bulk_delete_accepts_256_ids_and_deletes_all(f02_api) -> None:
    document_ids = _seed_library(f02_api, _LIBRARY)
    selected = document_ids[:_SELECTION]

    response = _bulk_delete(f02_api, selected)

    assert response.status_code == 200, response.text
    assert response.json()["deleted_ids"] == selected
    with f02_api.sessions() as session:
        remaining = session.scalar(
            select(func.count()).select_from(Document).where(Document.id.in_(selected))
        )
    assert remaining == 0


def test_export_rejects_more_than_1000_ids(f02_api) -> None:
    response = _export(f02_api, [f"missing-{index}" for index in range(_LIMIT)])

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "TOO_MANY_DOCUMENT_IDS"


def test_bulk_update_rejects_more_than_1000_ids(f02_api) -> None:
    response = _bulk_update(f02_api, [f"missing-{index}" for index in range(_LIMIT)])

    assert response.status_code == 422, response.text


def test_bulk_delete_rejects_more_than_1000_ids(f02_api) -> None:
    response = _bulk_delete(f02_api, [f"missing-{index}" for index in range(_LIMIT)])

    assert response.status_code == 422, response.text
