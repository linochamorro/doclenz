"""CA-05 backend (IMP10): `SearchResult.can_delete` calculado por el servidor."""

from __future__ import annotations

from datetime import date

from app.adapters.db.models import Document, DocumentChunk, Receipt
from conftest import F03ApiContext


def _body(query: str, mode: str = "lexical") -> dict[str, object]:
    return {"query": query, "mode": mode, "page": 1, "page_size": 20}


def _seed_own_document(f03_api: F03ApiContext) -> str:
    document_id = "doc-owned"
    content = "Comprobante propio del usuario con termino exclusivo propio."
    with f03_api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id="factura",
                uploaded_by="user-test",
                title="Factura propia",
                original_filename="propia.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=128,
                sha256="synthetic" * 8,
                storage_rel_path=f"documents/{document_id}.pdf",
                document_date=date(2026, 4, 1),
                ocr_status="ready",
                ocr_engine="PyMuPDF/UTF-8",
                page_count=1,
            )
        )
        session.flush()
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type="factura",
                issue_date=date(2026, 4, 1),
                issuer_name="Proveedor propio",
            )
        )
        session.flush()
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-1-0",
                document_id=document_id,
                page_number=1,
                chunk_index=0,
                content=content,
                char_start=0,
                char_end=len(content),
            )
        )
    return document_id


def test_admin_sees_can_delete_true_for_every_result(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth("admin-test"), json=_body("Suiza")
    )

    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert items
    assert all(item["can_delete"] is True for item in items)


def test_user_sees_can_delete_false_for_foreign_results(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth("user-test"), json=_body("Suiza")
    )

    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert items
    assert all(item["can_delete"] is False for item in items)


def test_user_sees_can_delete_true_for_own_result(f03_api: F03ApiContext) -> None:
    document_id = _seed_own_document(f03_api)

    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth("user-test"), json=_body("exclusivo")
    )

    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["document_id"] for item in items] == [document_id]
    assert items[0]["can_delete"] is True


def test_admin_sees_can_delete_true_for_user_owned_result(f03_api: F03ApiContext) -> None:
    document_id = _seed_own_document(f03_api)

    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth("admin-test"), json=_body("exclusivo")
    )

    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["document_id"] for item in items] == [document_id]
    assert items[0]["can_delete"] is True
