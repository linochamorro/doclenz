"""Pruebas negativas del validador de grounding (CA-05, >= 4)."""

from __future__ import annotations

from dataclasses import replace

from app.domain.citations import (
    AuthoritativeChunk,
    GroundedCitation,
    build_citation,
    validate_grounding,
)


def _fixture() -> tuple[GroundedCitation, dict[tuple[str, int, int], AuthoritativeChunk]]:
    real = AuthoritativeChunk(
        document_id="doc-a",
        document_title="Factura Suiza Labs",
        page_number=1,
        chunk_index=0,
        char_start=0,
        char_end=51,
        content="La factura de Suiza Labs corresponde al mes de enero.",
    )
    authoritative = {(real.document_id, real.page_number, real.chunk_index): real}
    return build_citation(real, 0.9), authoritative


def test_rejects_unknown_document_id() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, document_id="ghost-document")

    result = validate_grounding(bad, authoritative)

    assert not result.valid
    assert result.citation is None
    assert any(issue.code == "UNKNOWN_DOCUMENT" for issue in result.issues)


def test_rejects_unknown_page_number() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, page_number=99)

    result = validate_grounding(bad, authoritative)

    assert not result.valid
    assert any(issue.code == "UNKNOWN_PAGE" for issue in result.issues)


def test_rejects_unknown_chunk_index() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, chunk_index=99)

    result = validate_grounding(bad, authoritative)

    assert not result.valid
    assert any(issue.code == "UNKNOWN_CHUNK" for issue in result.issues)


def test_rejects_char_range_mismatch() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, char_start=5, char_end=999)

    result = validate_grounding(bad, authoritative)

    assert not result.valid
    assert any(issue.code == "CHAR_RANGE_MISMATCH" for issue in result.issues)


def test_rejects_snippet_not_matching_persisted_content() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, snippet="texto inventado que nunca se persistio")

    result = validate_grounding(bad, authoritative)

    assert not result.valid
    assert any(issue.code == "SNIPPET_MISMATCH" for issue in result.issues)


def test_rejects_citation_with_several_tampered_identity_fields() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, document_id="ghost", page_number=99, chunk_index=99)

    result = validate_grounding(bad, authoritative)

    codes = {issue.code for issue in result.issues}
    assert not result.valid
    assert {"UNKNOWN_DOCUMENT", "UNKNOWN_PAGE", "UNKNOWN_CHUNK"} <= codes


def test_rejects_citation_with_tampered_range_and_snippet() -> None:
    citation, authoritative = _fixture()
    bad = replace(citation, char_start=999, char_end=1000, snippet="inventado")

    result = validate_grounding(bad, authoritative)

    codes = {issue.code for issue in result.issues}
    assert not result.valid
    assert {"CHAR_RANGE_MISMATCH", "SNIPPET_MISMATCH"} <= codes
