"""A05/M11: `chunk_index` verificable y corpus citable con `Receipt` (CA-03)."""

from __future__ import annotations

from typing import Any

from app.adapters.db.models import Document, DocumentChunk, Receipt
from conftest import DeterministicEmbeddingAdapter, F03ApiContext

SUMMARY_CHUNK_INDEX = 1_000_000


def _body(query: str, *, mode: str = "lexical", **extra: Any) -> dict[str, Any]:
    return {"query": query, "mode": mode, **extra}


def _chunks(context: F03ApiContext) -> dict[tuple[str, int, int], DocumentChunk]:
    with context.sessions() as session:
        rows = session.query(DocumentChunk).all()
    return {(chunk.document_id, chunk.page_number, chunk.chunk_index): chunk for chunk in rows}


def _insert_summary_chunk(context: F03ApiContext) -> None:
    adapter = DeterministicEmbeddingAdapter()
    content = "resumen invisible sintetico del comprobante"
    vector = adapter.embed([content])[0]
    with context.sessions.begin() as session:
        session.add(
            DocumentChunk(
                id="doc-a-summary-hidden",
                document_id="doc-a",
                page_number=4,
                chunk_index=SUMMARY_CHUNK_INDEX,
                content=content,
                char_start=0,
                char_end=len(content),
                embedding_vector=vector,
            )
        )


def _insert_document_without_receipt(context: F03ApiContext) -> None:
    adapter = DeterministicEmbeddingAdapter()
    content = "Documento huerfano sin comprobante asociado"
    vector = adapter.embed([content])[0]
    with context.sessions.begin() as session:
        session.add(
            Document(
                id="doc-without-receipt",
                profile_id="invoice",
                uploaded_by="admin-test",
                title="Documento sin comprobante",
                original_filename="sin-recibo.txt",
                mime_type="text/plain",
                detected_format="txt",
                size_bytes=128,
                sha256="synthetic" * 8,
                storage_rel_path="documents/sin-recibo.txt",
                review_status="confirmed",
                ocr_status="ready",
                page_count=1,
            )
        )
        session.flush()
        session.add(
            DocumentChunk(
                id="doc-without-receipt-chunk",
                document_id="doc-without-receipt",
                page_number=1,
                chunk_index=0,
                content=content,
                char_start=0,
                char_end=len(content),
                embedding_vector=vector,
            )
        )


def test_search_result_chunk_index_matches_persisted_chunk(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/search", headers=f03_api.auth(), json=_body("Suiza")
    )

    assert response.status_code == 200
    chunks = _chunks(f03_api)
    items = response.json()["items"]
    assert items
    for item in items:
        key = (item["document_id"], item["page"], item["chunk_index"])
        assert key in chunks
        assert item["chunk_index"] == chunks[key].chunk_index


def test_summary_chunk_is_never_returned_by_search(f03_api: F03ApiContext) -> None:
    _insert_summary_chunk(f03_api)

    response = f03_api.client.post(
        "/api/v1/search",
        headers=f03_api.auth(),
        json=_body("resumen invisible sintetico", mode="hybrid", page_size=200),
    )

    assert response.status_code == 200
    assert all(
        item["chunk_index"] != SUMMARY_CHUNK_INDEX for item in response.json()["items"]
    )


def test_summary_chunk_is_never_cited_by_query(f03_api: F03ApiContext) -> None:
    _insert_summary_chunk(f03_api)

    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json={
            "question": "resumen invisible sintetico",
            "mode": "local_extractive",
            "external_llm_consent": False,
        },
    )

    assert response.status_code == 200
    assert all(
        citation["chunk_index"] != SUMMARY_CHUNK_INDEX
        for citation in response.json()["citations"]
    )


def test_document_without_receipt_is_excluded_from_every_channel(
    f03_api: F03ApiContext,
) -> None:
    _insert_document_without_receipt(f03_api)

    for mode in ("lexical", "semantic", "hybrid"):
        response = f03_api.client.post(
            "/api/v1/search",
            headers=f03_api.auth(),
            json=_body("huerfano", mode=mode, page_size=200),
        )
        assert response.status_code == 200
        assert "doc-without-receipt" not in {
            item["document_id"] for item in response.json()["items"]
        }, mode

    query = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json={
            "question": "huerfano",
            "mode": "local_extractive",
            "external_llm_consent": False,
        },
    )
    assert query.status_code == 200
    assert "doc-without-receipt" not in {
        citation["document_id"] for citation in query.json()["citations"]
    }

    listing = f03_api.client.get("/api/v1/documents", headers=f03_api.auth())
    assert listing.status_code == 200
    assert "doc-without-receipt" not in {
        item["id"] for item in listing.json()["items"]
    }


def test_document_with_receipt_appears_in_lexical_semantic_and_hybrid(
    f03_api: F03ApiContext,
) -> None:
    for mode in ("lexical", "semantic", "hybrid"):
        response = f03_api.client.post(
            "/api/v1/search",
            headers=f03_api.auth(),
            json=_body("Suiza Labs", mode=mode, page_size=200),
        )
        assert response.status_code == 200
        assert "doc-a" in {item["document_id"] for item in response.json()["items"]}, mode


def test_query_citation_chunk_index_matches_authoritative_chunk(
    f03_api: F03ApiContext,
) -> None:
    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json={
            "question": "Suiza Labs",
            "mode": "local_extractive",
            "external_llm_consent": False,
        },
    )

    assert response.status_code == 200
    chunks = _chunks(f03_api)
    citations = response.json()["citations"]
    assert citations
    for citation in citations:
        key = (citation["document_id"], citation["page"], citation["chunk_index"])
        assert key in chunks


def test_seeded_documents_have_confirmed_receipts(f03_api: F03ApiContext) -> None:
    with f03_api.sessions() as session:
        receipt_document_ids = {row.document_id for row in session.query(Receipt).all()}

    assert {"doc-a", "doc-b", "doc-c", "doc-d", "doc-e"} <= receipt_document_ids
