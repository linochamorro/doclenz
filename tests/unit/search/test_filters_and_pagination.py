"""Pruebas unitarias de filtros, frase exacta, paginación y citas (CA-02/CA-03)."""

from __future__ import annotations

from datetime import date

import pytest
from app.domain.search import (
    EnrichedSearchHit,
    RetrievalCandidate,
    SearchFilters,
    SearchQuery,
    apply_filters,
    build_search_page,
    format_citation,
    paginate,
)


def candidate(
    document_id: str,
    *,
    profile: str = "invoice",
    when: date | None = None,
    page: int = 1,
    chunk: int = 0,
    snippet: str = "texto de prueba",
) -> RetrievalCandidate:
    return RetrievalCandidate(
        document_id=document_id,
        document_title=f"Titulo {document_id}",
        profile_id=profile,
        document_date=when,
        review_status="confirmed",
        page_number=page,
        chunk_index=chunk,
        char_start=3,
        char_end=17,
        snippet=snippet,
    )


def test_apply_filters_profile_id() -> None:
    items = [
        candidate("a", profile="invoice"),
        candidate("b", profile="contract"),
        candidate("c", profile="invoice"),
    ]

    filtered = apply_filters(items, SearchFilters(profile_id="invoice"))

    assert [item.document_id for item in filtered] == ["a", "c"]


def test_apply_filters_date_eq_and_inclusive_ranges() -> None:
    items = [
        candidate("a", when=date(2026, 1, 10)),
        candidate("b", when=date(2026, 2, 20)),
        candidate("c", when=date(2026, 3, 5)),
        candidate("d", when=None),
    ]

    exact = apply_filters(items, SearchFilters(date_eq=date(2026, 2, 20)))
    ranged = apply_filters(
        items, SearchFilters(date_from=date(2026, 1, 10), date_to=date(2026, 2, 20))
    )

    assert [item.document_id for item in exact] == ["b"]
    assert [item.document_id for item in ranged] == ["a", "b"]


def test_phrase_matching_is_literal_case_and_accent_insensitive() -> None:
    items = [
        candidate("a", snippet="La factura de Suiza Labs de enero"),
        candidate("b", snippet="Informe de atencion nino"),
        candidate("c", snippet="Otro documento sin la frase"),
    ]

    exact = apply_filters(items, SearchFilters(phrase="suiza labs"))
    accented = apply_filters(items, SearchFilters(phrase="atención niño"))
    spaced = apply_filters(items, SearchFilters(phrase="Suiza  Labs"))

    assert [item.document_id for item in exact] == ["a"]
    assert [item.document_id for item in accented] == ["b"]
    assert spaced == []


def test_filters_combine_all_dimensions() -> None:
    items = [
        candidate(
            "a",
            profile="invoice",
            when=date(2026, 1, 10),
            snippet="Factura de Suiza Labs",
        ),
        candidate(
            "b",
            profile="contract",
            when=date(2026, 1, 10),
            snippet="Contrato de Suiza Labs",
        ),
        candidate(
            "c",
            profile="invoice",
            when=date(2026, 1, 11),
            snippet="Factura de Suiza Labs",
        ),
        candidate(
            "d",
            profile="invoice",
            when=date(2026, 1, 10),
            snippet="Factura de otra empresa",
        ),
    ]
    filters = SearchFilters(
        profile_id="invoice",
        date_eq=date(2026, 1, 10),
        phrase="Suiza Labs",
    )

    assert [item.document_id for item in apply_filters(items, filters)] == ["a"]


def test_pagination_returns_every_page_exhaustively() -> None:
    items = [candidate(str(index)) for index in range(7)]
    seen: list[str] = []

    for page_number in (1, 2, 3):
        page = paginate(items, page=page_number, page_size=3)
        seen.extend(item.document_id for item in page)

    assert seen == [str(index) for index in range(7)]


def test_pagination_rejects_invalid_page_and_size() -> None:
    items = [candidate("a")]
    with pytest.raises(ValueError, match="page"):
        paginate(items, page=0, page_size=10)
    with pytest.raises(ValueError, match="page_size"):
        paginate(items, page=1, page_size=0)
    with pytest.raises(ValueError, match="page_size"):
        paginate(items, page=1, page_size=1001)


def test_pagination_accepts_page_size_1000() -> None:
    items = [candidate(str(index)) for index in range(5)]

    page = paginate(items, page=1, page_size=1000)

    assert [item.document_id for item in page] == [str(index) for index in range(5)]



def test_build_search_page_reports_real_totals() -> None:
    hits = [
        EnrichedSearchHit(
            document_id=str(index),
            page_number=1,
            chunk_index=0,
            snippet="s",
            score=float(index),
        )
        for index in range(5)
    ]
    page = build_search_page(hits, SearchQuery(query="q", page=2, page_size=2))

    assert page.total == 5
    assert page.page == 2
    assert page.page_size == 2
    assert [item.document_id for item in page.items] == ["2", "3"]


def test_format_citation_contains_all_grounding_fields() -> None:
    hit = EnrichedSearchHit(
        document_id="doc-1",
        page_number=2,
        chunk_index=1,
        snippet="fragmento exacto",
        score=0.5,
        document_title="Factura Suiza Labs",
        char_start=5,
        char_end=40,
    )

    citation = format_citation(hit)

    assert "Factura Suiza Labs" in citation
    assert "pág. 2" in citation
    assert "chunk 1" in citation
    assert "chars 5-40" in citation
    assert "fragmento exacto" in citation
