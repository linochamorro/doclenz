"""IMP19/CA-04: la Biblioteca ordena por fecha de emisión descendente."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from app.adapters.db.models import Document, Receipt


def _add_document(
    api: Any,
    document_id: str,
    *,
    issue_date: date | None,
    document_date: date | None,
    created_at: datetime,
) -> None:
    with api.sessions.begin() as session:
        document = Document(
            id=document_id,
            profile_id="factura",
            uploaded_by="admin-test",
            title=f"Comprobante {document_id}",
            original_filename=f"{document_id}.pdf",
            mime_type="application/pdf",
            detected_format="pdf",
            size_bytes=10,
            sha256="0" * 64,
            storage_rel_path=f"{document_id}.pdf",
            document_date=document_date,
            ocr_status="ready",
            page_count=1,
            review_status="confirmed",
            created_at=created_at,
        )
        receipt = Receipt(
            id=f"receipt-{document_id}",
            document_id=document_id,
            receipt_type="factura",
            currency="PEN",
            issue_date=issue_date,
            document=document,
        )
        receipt.items = []
        session.add_all([document, receipt])


def _ids(api: Any, *, page: int = 1, page_size: int = 50) -> list[str]:
    response = api.client.get(
        f"/api/v1/documents?page={page}&page_size={page_size}",
        headers=api.auth("admin-test"),
    )
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["items"]]


def test_library_orders_by_effective_issue_date_desc_with_nulls_last(f02_api) -> None:
    _add_document(
        f02_api,
        "doc-new",
        issue_date=date(2026, 6, 15),
        document_date=date(2026, 1, 1),
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-fallback",
        issue_date=None,
        document_date=date(2026, 6, 1),
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-old",
        issue_date=date(2026, 5, 10),
        document_date=None,
        created_at=datetime(2026, 1, 3, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-null",
        issue_date=None,
        document_date=None,
        created_at=datetime(2026, 1, 4, tzinfo=UTC),
    )

    assert _ids(f02_api) == ["doc-new", "doc-fallback", "doc-old", "doc-null"]


def test_library_pagination_preserves_issue_date_order(f02_api) -> None:
    _add_document(
        f02_api,
        "doc-new",
        issue_date=date(2026, 6, 15),
        document_date=None,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-fallback",
        issue_date=None,
        document_date=date(2026, 6, 1),
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-old",
        issue_date=date(2026, 5, 10),
        document_date=None,
        created_at=datetime(2026, 1, 3, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-null",
        issue_date=None,
        document_date=None,
        created_at=datetime(2026, 1, 4, tzinfo=UTC),
    )

    assert _ids(f02_api, page=1, page_size=2) == ["doc-new", "doc-fallback"]
    assert _ids(f02_api, page=2, page_size=2) == ["doc-old", "doc-null"]


def test_library_breaks_ties_by_created_at_then_id_desc(f02_api) -> None:
    same_issue = date(2026, 4, 1)
    _add_document(
        f02_api,
        "doc-tie-old",
        issue_date=same_issue,
        document_date=None,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-tie-new",
        issue_date=same_issue,
        document_date=None,
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-tie-a",
        issue_date=same_issue,
        document_date=None,
        created_at=datetime(2026, 1, 3, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-tie-b",
        issue_date=same_issue,
        document_date=None,
        created_at=datetime(2026, 1, 3, tzinfo=UTC),
    )

    assert _ids(f02_api) == [
        "doc-tie-b",
        "doc-tie-a",
        "doc-tie-new",
        "doc-tie-old",
    ]


def test_library_both_null_records_stay_at_the_end(f02_api) -> None:
    _add_document(
        f02_api,
        "doc-null-only",
        issue_date=None,
        document_date=None,
        created_at=datetime(2026, 2, 1, tzinfo=UTC),
    )
    _add_document(
        f02_api,
        "doc-dated",
        issue_date=date(2020, 1, 1),
        document_date=None,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    assert _ids(f02_api) == ["doc-dated", "doc-null-only"]
