"""IMP4-T06: consistencia Inicio ↔ Biblioteca y borrado tolerante a archivo ausente.

CA-01: un ``Document`` ``confirmed`` sin fila ``Receipt`` no aparece ni en
``GET /api/v1/documents`` ni en ``GET /api/v1/receipts/summary`` (0/0).
CA-02: ``DELETE /api/v1/documents/{id}`` con el archivo físico ausente elimina
la fila con cascadas y responde 204 (sin huérfanos).
"""

from __future__ import annotations

from sqlalchemy import func, select

from app.adapters.db.models import (
    Document,
    DocumentChunk,
    DocumentPage,
    Receipt,
    ReceiptItem,
)


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _orphan_document() -> Document:
    return Document(
        id="doc-orphan-consistency",
        profile_id="factura",
        uploaded_by="admin-test",
        title="Factura sintética sin comprobante",
        original_filename="huerfano.pdf",
        mime_type="application/pdf",
        detected_format="pdf",
        size_bytes=42,
        sha256="0" * 64,
        storage_rel_path="doc-orphan-consistency.pdf",
        review_status="confirmed",
        ocr_status="ready",
        page_count=1,
    )


def test_confirmed_document_without_receipt_is_hidden_everywhere(f02_api) -> None:
    with f02_api.sessions.begin() as session:
        session.add(_orphan_document())

    summary = f02_api.client.get(
        "/api/v1/receipts/summary", headers=_headers(f02_api)
    )
    assert summary.status_code == 200, summary.text
    assert summary.json()["total_count"] == 0, summary.json()

    listing = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    assert listing.status_code == 200, listing.text
    payload = listing.json()
    assert payload["total"] == 0, payload
    assert payload["items"] == [], payload


def test_delete_document_with_missing_file_removes_row_and_cascades(f02_api) -> None:
    created = f02_api.client.post(
        "/api/v1/documents",
        headers=_headers(f02_api),
        files={
            "file": (
                "comprobante.pdf",
                _pdf_bytes(),
                "application/pdf",
            )
        },
    )
    assert created.status_code == 201, created.text
    document_id = created.json()["id"]
    with f02_api.sessions() as session:
        document = session.get(Document, document_id)
        assert document is not None
        storage_rel_path = document.storage_rel_path
        assert session.scalar(
            select(func.count()).select_from(Receipt).where(Receipt.document_id == document_id)
        )
    physical = f02_api.storage_root / storage_rel_path
    assert physical.is_file()
    physical.unlink()
    assert not physical.exists()

    response = f02_api.client.delete(
        f"/api/v1/documents/{document_id}", headers=_headers(f02_api)
    )

    assert response.status_code == 204, response.text
    with f02_api.sessions() as session:
        receipt_ids = list(
            session.scalars(select(Receipt.id).where(Receipt.document_id == document_id))
        )
        counts = {
            "documents": session.scalar(
                select(func.count()).select_from(Document).where(Document.id == document_id)
            ),
            "receipts": session.scalar(
                select(func.count()).select_from(Receipt).where(Receipt.document_id == document_id)
            ),
            "receipt_items": session.scalar(
                select(func.count())
                .select_from(ReceiptItem)
                .where(ReceiptItem.receipt_id.in_(receipt_ids))
            )
            if receipt_ids
            else 0,
            "document_pages": session.scalar(
                select(func.count())
                .select_from(DocumentPage)
                .where(DocumentPage.document_id == document_id)
            ),
            "document_chunks": session.scalar(
                select(func.count())
                .select_from(DocumentChunk)
                .where(DocumentChunk.document_id == document_id)
            ),
        }
    assert counts == {
        "documents": 0,
        "receipts": 0,
        "receipt_items": 0,
        "document_pages": 0,
        "document_chunks": 0,
    }, counts


def _pdf_bytes() -> bytes:
    import pymupdf

    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload
