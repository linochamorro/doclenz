"""CA-09: la biblioteca necesita un listado real GET /api/v1/documents."""

from __future__ import annotations

from typing import Any


def test_list_documents_returns_paginated_summaries(f02_api: Any) -> None:
    from app.adapters.db.models import Document

    with f02_api.sessions.begin() as session:
        session.add(
            Document(
                id="doc-list-test",
                profile_id="invoice",
                uploaded_by="user-test",
                title="Contrato de prueba",
                original_filename="contrato.txt",
                mime_type="text/plain",
                detected_format="txt",
                size_bytes=42,
                sha256="0" * 64,
                storage_rel_path="doc-list-test",
                ocr_status="ready",
                page_count=1,
            )
        )

    response = f02_api.client.get("/api/v1/documents", headers=f02_api.auth("admin-test"))
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 1, payload
    assert payload["page"] == 1 and payload["page_size"] >= 1, payload
    item = payload["items"][0]
    assert item["id"] == "doc-list-test", item
    assert item["title"] == "Contrato de prueba", item
    assert item["status"] == "ready", item
    assert item["page_count"] == 1, item
    assert item["uploaded_by"] == "user-test", item
    assert {"id", "title", "profile_id", "document_date", "status", "page_count", "uploaded_by", "created_at"} <= set(item)
