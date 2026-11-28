"""CA-09: la biblioteca necesita un listado real GET /api/v1/documents."""

from __future__ import annotations

from typing import Any


def test_list_documents_returns_paginated_summaries(f02_api: Any) -> None:
    from app.adapters.db.models import Document, Receipt

    with f02_api.sessions.begin() as session:
        session.add_all(
            [
                Document(
                    id="doc-list-test",
                    profile_id="factura",
                    uploaded_by="user-test",
                    title="Factura sintética F001-00000001",
                    original_filename="factura.pdf",
                    mime_type="application/pdf",
                    detected_format="pdf",
                    size_bytes=42,
                    sha256="0" * 64,
                    storage_rel_path="doc-list-test.pdf",
                    ocr_status="ready",
                    page_count=1,
                ),
                Receipt(
                    id="rcpt-list-test",
                    document_id="doc-list-test",
                    receipt_type="factura",
                    currency="PEN",
                ),
            ]
        )

    response = f02_api.client.get("/api/v1/documents", headers=f02_api.auth("admin-test"))
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 1, payload
    assert payload["page"] == 1 and payload["page_size"] >= 1, payload
    item = payload["items"][0]
    assert item["id"] == "doc-list-test", item
    assert item["title"] == "Factura sintética F001-00000001", item
    assert item["status"] == "ready", item
    assert item["page_count"] == 1, item
    assert item["uploaded_by"] == "user-test", item
    assert item["receipt"]["id"] == "rcpt-list-test", item
    assert item["receipt"]["receipt_type"] == "factura", item
    assert {"id", "title", "profile_id", "document_date", "status", "page_count", "uploaded_by", "created_at"} <= set(item)
