"""IMP12-T01 (CA-04): exportación `.xlsx` filtrada por `document_ids`."""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal
from typing import Any

import openpyxl
from app.adapters.db.models import Document, Receipt


def _seed(
    api,
    *,
    document_id: str,
    receipt_type: str,
    receipt_number: str,
    issue_date: date,
    total: str,
    review_status: str = "confirmed",
) -> None:
    with api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id=receipt_type,
                uploaded_by="admin-test",
                title=f"{receipt_type} {receipt_number}",
                original_filename=f"{document_id}.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=128,
                sha256="synthetic" * 8,
                storage_rel_path=f"documents/{document_id}.pdf",
                document_date=issue_date,
                review_status=review_status,
                ocr_status="ready",
                page_count=1,
            )
        )
        session.flush()
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type=receipt_type,
                series=receipt_number.split("-")[0],
                correlative=receipt_number.split("-")[1],
                receipt_number=receipt_number,
                issue_date=issue_date,
                issuer_ruc="20123456786",
                issuer_name=f"Emisor {document_id}",
                total_amount=Decimal(total),
            )
        )


def _seed_library(api) -> None:
    _seed(
        api,
        document_id="doc-fa",
        receipt_type="factura",
        receipt_number="F001-00000001",
        issue_date=date(2026, 5, 10),
        total="118.00",
    )
    _seed(
        api,
        document_id="doc-fb",
        receipt_type="factura",
        receipt_number="F001-00000002",
        issue_date=date(2026, 5, 12),
        total="236.00",
    )
    _seed(
        api,
        document_id="doc-bc",
        receipt_type="boleta",
        receipt_number="B001-00000003",
        issue_date=date(2026, 5, 13),
        total="59.00",
    )
    _seed(
        api,
        document_id="doc-draft",
        receipt_type="factura",
        receipt_number="F001-00000009",
        issue_date=date(2026, 7, 1),
        total="10.00",
        review_status="draft",
    )


def _export(api, *, user: str = "admin-test", **params: Any):
    return api.client.get(
        "/api/v1/receipts/export.xlsx", headers=api.auth(user), params=params
    )


def _numbers(response) -> list[str]:
    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    sheet = workbook["Comprobantes"]
    return [row[3] for row in sheet.iter_rows(min_row=2, values_only=True)]


def test_export_with_repeated_document_ids_only_includes_selection(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(f02_api, document_ids=["doc-fa", "doc-fb"])

    assert response.status_code == 200, response.text
    assert _numbers(response) == ["F001-00000002", "F001-00000001"]


def test_export_accepts_mixed_comma_and_repeated_document_ids_without_duplicates(
    f02_api,
) -> None:
    _seed_library(f02_api)

    response = f02_api.client.get(
        "/api/v1/receipts/export.xlsx",
        headers=f02_api.auth("admin-test"),
        params=[
            ("document_ids", "doc-fa,doc-fb"),
            ("document_ids", "doc-fa"),
        ],
    )

    assert response.status_code == 200, response.text
    assert _numbers(response) == ["F001-00000002", "F001-00000001"]


def test_export_ignores_unknown_and_draft_ids(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(
        f02_api, document_ids=["missing-id", "doc-draft", "doc-bc"]
    )

    assert response.status_code == 200, response.text
    assert _numbers(response) == ["B001-00000003"]


def test_export_keeps_other_filters_when_document_ids_are_present(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(
        f02_api,
        document_ids=["doc-fa", "doc-bc"],
        receipt_type="factura",
    )

    assert response.status_code == 200, response.text
    assert _numbers(response) == ["F001-00000001"]


def test_export_without_matching_ids_returns_empty_two_sheet_workbook(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(f02_api, document_ids=["missing-id"])

    assert response.status_code == 200, response.text
    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    assert workbook.sheetnames == ["Comprobantes", "Ítems"]
    assert _numbers(response) == []


def test_export_rejects_too_many_or_blank_document_ids(f02_api) -> None:
    too_many = [f"missing-{index}" for index in range(1001)]
    over_limit = _export(f02_api, document_ids=too_many)
    blank = _export(f02_api, document_ids=["", " , "])

    assert over_limit.status_code == 422
    assert over_limit.json()["error"]["code"] == "TOO_MANY_DOCUMENT_IDS"
    assert blank.status_code == 422
    assert blank.json()["error"]["code"] == "INVALID_DOCUMENT_IDS"
