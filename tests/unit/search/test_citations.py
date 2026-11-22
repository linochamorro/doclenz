"""Pruebas unitarias del motor de citas y la síntesis extractiva (CA-04)."""

from __future__ import annotations

from dataclasses import fields, replace

from app.domain.citations import (
    EMPTY_ANSWER,
    GROUNDING_FIELDS,
    AuthoritativeChunk,
    build_citation,
    citation_label,
    filter_grounded_citations,
    synthesize_extractive_answer,
    validate_grounding,
)


def _chunk() -> AuthoritativeChunk:
    return AuthoritativeChunk(
        document_id="doc-a",
        document_title="Factura Suiza Labs",
        page_number=2,
        chunk_index=1,
        char_start=12,
        char_end=48,
        content="Suiza Labs facturo los servicios de consultoria.",
    )


def test_build_citation_exposes_eight_grounding_fields() -> None:
    citation = build_citation(_chunk(), score=0.25)

    assert tuple(field.name for field in fields(citation)) == GROUNDING_FIELDS
    assert len(GROUNDING_FIELDS) == 8
    assert citation.score == 0.25


def test_citation_label_contains_all_grounding_fields() -> None:
    label = citation_label(build_citation(_chunk(), score=0.5))

    assert "Factura Suiza Labs" in label
    assert "pág. 2" in label
    assert "chunk 1" in label
    assert "12-48" in label
    assert _chunk().content in label


def test_synthesize_extractive_answer_is_deterministic() -> None:
    citations = [build_citation(_chunk(), score=0.5)]

    first = synthesize_extractive_answer(citations)
    second = synthesize_extractive_answer(citations)

    assert first == second
    assert _chunk().content in first
    assert "Factura Suiza Labs" in first


def test_synthesize_extractive_answer_uses_stable_ordering() -> None:
    other = AuthoritativeChunk(
        document_id="doc-b",
        document_title="Recibo",
        page_number=1,
        chunk_index=0,
        char_start=0,
        char_end=10,
        content="Recibo de servicios.",
    )
    first = build_citation(_chunk(), 0.9)
    second = build_citation(other, 0.1)

    answer = synthesize_extractive_answer([first, second])

    assert answer.index(_chunk().content) < answer.index(other.content)


def test_synthesize_extractive_answer_empty_returns_deterministic_message() -> None:
    answer = synthesize_extractive_answer([])

    assert answer == EMPTY_ANSWER
    assert isinstance(answer, str) and answer


def test_filter_grounded_citations_keeps_valid_and_drops_tampered() -> None:
    real = _chunk()
    authoritative = {(real.document_id, real.page_number, real.chunk_index): real}
    valid = build_citation(real, 0.8)
    tampered = replace(valid, snippet="fragmento inventado")

    result = filter_grounded_citations([valid, tampered], authoritative)

    assert result == [valid]
    assert all(item.snippet == real.content for item in result)


def test_citation_built_from_authoritative_chunk_is_valid() -> None:
    real = _chunk()
    citation = build_citation(real, 0.7)
    authoritative = {(real.document_id, real.page_number, real.chunk_index): real}

    result = validate_grounding(citation, authoritative)

    assert result.valid
    assert result.issues == ()
    assert result.citation == citation
