"""IMP17/CA-07: el filtro de fechas usa `COALESCE(receipt.issue_date, document.document_date)`.

Cubre los tres modos de recuperación (léxico, semántico e híbrido) y el camino
de solo filtros (sin texto) con `document_date` ausente o desfasado.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from app.adapters.db.models import Document, DocumentChunk, Receipt
from conftest import DeterministicEmbeddingAdapter, F03ApiContext

_JUNE_ISSUE_DATE = date(2026, 6, 16)


def _seed(
    context: F03ApiContext,
    document_id: str,
    *,
    issue_date: date | None,
    document_date: date | None,
    content: str,
) -> None:
    """Inserta un comprobante confirmado con fecha de emisión y de documento.

    La fecha de emisión y la fecha del documento se controlan por separado para
    reproducir la deriva real (`document_date=None` o desfasado).
    """

    adapter = DeterministicEmbeddingAdapter()
    vector = adapter.embed([content])[0]
    with context.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id="factura",
                uploaded_by="admin-test",
                title=f"Factura {document_id}",
                original_filename=f"{document_id}.txt",
                mime_type="text/plain",
                detected_format="txt",
                size_bytes=128,
                sha256=(f"synthetic-{document_id}" * 8)[:64],
                storage_rel_path=f"documents/{document_id}.txt",
                document_date=document_date,
                ocr_status="ready",
                ocr_engine="PyMuPDF/UTF-8",
                page_count=1,
                review_status="confirmed",
            )
        )
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type="factura",
                issue_date=issue_date,
                issuer_name="Suiza Junio S.A.C.",
            )
        )
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-1-0",
                document_id=document_id,
                page_number=1,
                chunk_index=0,
                content=content,
                char_start=0,
                char_end=len(content),
                embedding_vector=list(vector),
            )
        )


def _search(context: F03ApiContext, **payload: Any) -> dict[str, Any]:
    body = {"query": "", "mode": "lexical", "page": 1, "page_size": 20, **payload}
    response = context.client.post(
        "/api/v1/search", headers=context.auth(), json=body
    )
    assert response.status_code == 200, response.text
    return response.json()


def _document_ids(payload: dict[str, Any]) -> set[str]:
    return {item["document_id"] for item in payload["items"]}


@pytest.mark.parametrize("mode", ["lexical", "semantic", "hybrid"])
def test_text_search_range_uses_issue_date_when_document_date_is_missing(
    f03_api: F03ApiContext, mode: str
) -> None:
    _seed(
        f03_api,
        "doc-jun",
        issue_date=_JUNE_ISSUE_DATE,
        document_date=None,
        content="Factura Suiza junio servicios de consultoria.",
    )

    payload = _search(
        f03_api,
        query="Suiza",
        mode=mode,
        date_from="2026-01-01",
        date_to="2026-07-31",
    )

    assert "doc-jun" in _document_ids(payload)


@pytest.mark.parametrize("mode", ["lexical", "semantic", "hybrid"])
def test_text_search_range_uses_issue_date_when_document_date_is_stale(
    f03_api: F03ApiContext, mode: str
) -> None:
    _seed(
        f03_api,
        "doc-jun-stale",
        issue_date=_JUNE_ISSUE_DATE,
        document_date=date(2025, 1, 2),
        content="Factura Suiza junio con fecha de documento desfasada.",
    )

    payload = _search(
        f03_api,
        query="Suiza",
        mode=mode,
        date_from="2026-01-01",
        date_to="2026-07-31",
    )

    assert "doc-jun-stale" in _document_ids(payload)


def test_text_search_date_eq_uses_issue_date_when_document_date_is_stale(
    f03_api: F03ApiContext,
) -> None:
    _seed(
        f03_api,
        "doc-jun-stale",
        issue_date=_JUNE_ISSUE_DATE,
        document_date=date(2025, 1, 2),
        content="Factura Suiza junio con fecha de documento desfasada.",
    )

    payload = _search(f03_api, query="Suiza", date_eq="2026-06-16")

    assert _document_ids(payload) == {"doc-jun-stale"}


def test_filter_only_date_eq_uses_issue_date_or_document_date_fallback(
    f03_api: F03ApiContext,
) -> None:
    _seed(
        f03_api,
        "doc-issue-only",
        issue_date=_JUNE_ISSUE_DATE,
        document_date=None,
        content="Comprobante con solo fecha de emision.",
    )
    _seed(
        f03_api,
        "doc-document-only",
        issue_date=None,
        document_date=_JUNE_ISSUE_DATE,
        content="Comprobante con solo fecha de documento.",
    )

    payload = _search(f03_api, query="", date_eq="2026-06-16")

    assert _document_ids(payload) == {"doc-issue-only", "doc-document-only"}


def test_filter_only_range_uses_issue_date_when_document_date_is_missing(
    f03_api: F03ApiContext,
) -> None:
    _seed(
        f03_api,
        "doc-issue-only",
        issue_date=_JUNE_ISSUE_DATE,
        document_date=None,
        content="Comprobante con solo fecha de emision.",
    )

    payload = _search(
        f03_api,
        query="",
        date_from="2026-01-01",
        date_to="2026-07-31",
    )

    assert "doc-issue-only" in _document_ids(payload)
