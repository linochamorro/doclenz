"""Pruebas de integración HTTP de `POST /api/v1/query` (CA-04)."""

from __future__ import annotations

import re
from typing import Any

from collections.abc import Sequence

from app.adapters.db.models import Document, DocumentChunk
from app.domain.citations import EMPTY_ANSWER
from conftest import F03ApiContext
from sqlalchemy import select


class _CountingEmbeddingAdapter:
    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        return [[0.0] * 384 for _ in texts]

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return 384


def _body(question: str, **extra: Any) -> dict[str, Any]:
    return {
        "question": question,
        "mode": "local_extractive",
        "external_llm_consent": False,
        **extra,
    }


def _real_chunks(context: F03ApiContext) -> dict[tuple[str, int, int], tuple[DocumentChunk, Document]]:
    with context.sessions() as session:
        rows = session.execute(
            select(DocumentChunk, Document).join(Document, DocumentChunk.document_id == Document.id)
        ).all()
    return {
        (chunk.document_id, chunk.page_number, chunk.chunk_index): (chunk, document)
        for chunk, document in rows
    }


def test_query_dto_matches_planned_contract(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth(), json=_body("Suiza Labs")
    )

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"answer", "mode_used", "provider", "citations"}
    assert payload["citations"]
    citation = payload["citations"][0]
    assert set(citation) == {
        "document_id",
        "title",
        "page",
        "chunk_index",
        "snippet",
        "citation",
    }
    assert "pág." in citation["citation"]


def test_query_defaults_to_local_extractive_without_provider(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth(), json={"question": "Suiza Labs"}
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode_used"] == "local_extractive"
    assert payload["provider"] is None


def test_query_citations_resolve_to_real_persisted_chunks(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth(), json=_body("Suiza Labs")
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["citations"]
    real = _real_chunks(f03_api)
    for citation in payload["citations"]:
        label = citation["citation"]
        match = re.search(r"chunk (\d+), chars (\d+)-(\d+),", label)
        assert match is not None
        chunk_index, char_start, char_end = (int(part) for part in match.groups())
        key = (citation["document_id"], citation["page"], chunk_index)
        assert key in real
        chunk, document = real[key]
        assert citation["title"] == document.title
        assert citation["snippet"] == chunk.content
        assert (char_start, char_end) == (chunk.char_start, chunk.char_end)


def test_query_answer_is_deterministic_across_calls(f03_api: F03ApiContext) -> None:
    request = _body("Suiza Labs")
    first = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=request)
    second = f03_api.client.post("/api/v1/query", headers=f03_api.auth(), json=request)

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()


def test_query_filters_limit_citations(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_body(
            "Suiza Labs",
            filters={
                "profile_id": "invoice",
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
            },
        ),
    )

    assert response.status_code == 200
    citations = response.json()["citations"]
    assert citations
    assert {item["document_id"] for item in citations} == {"doc-a"}


def test_query_without_matches_returns_empty_citations(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth(), json=_body("xyzzy inexistente")
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["citations"] == []
    assert payload["answer"] == EMPTY_ANSWER


def test_query_respects_semantic_disabled_without_calling_embeddings(
    f03_api: F03ApiContext,
) -> None:
    f03_api.set_semantic_enabled(False)
    adapter = _CountingEmbeddingAdapter()
    f03_api.client.app.state.search_embedding_adapter = adapter

    response = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth(), json=_body("Suiza Labs")
    )

    assert response.status_code == 200
    assert response.json()["citations"]
    assert adapter.calls == 0


def test_query_requires_authentication(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post("/api/v1/query", json=_body("Suiza Labs"))

    assert response.status_code == 401


def test_query_allows_user_role(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth("user-test"), json=_body("Suiza Labs")
    )

    assert response.status_code == 200
    assert response.json()["mode_used"] == "local_extractive"


def test_query_external_consent_is_ignored_in_local_mode(f03_api: F03ApiContext) -> None:
    refused = f03_api.client.post(
        "/api/v1/query", headers=f03_api.auth(), json=_body("Suiza Labs")
    )
    granted = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_body("Suiza Labs", external_llm_consent=True),
    )

    assert refused.status_code == granted.status_code == 200
    assert refused.json() == granted.json()
    assert granted.json()["provider"] is None


def test_query_llm_assisted_mode_returns_clear_error(f03_api: F03ApiContext) -> None:
    response = f03_api.client.post(
        "/api/v1/query",
        headers=f03_api.auth(),
        json=_body("Suiza Labs", mode="llm_assisted", external_llm_consent=True),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "LLM_DISABLED"
