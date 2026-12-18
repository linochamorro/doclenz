"""Lógica pura de recuperación híbrida: RRF determinista, filtros y paginación.

Este módulo no depende de FastAPI, SQLAlchemy ni de ningún adaptador de
infraestructura. Toma candidatos ya recuperados y produce resultados
ordenados, filtrados y paginados de forma reproducible.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Literal

from app.ports import SearchHit

SearchMode = Literal["hybrid", "lexical", "semantic"]
MatchType = Literal["lexical", "semantic", "hybrid"]
SearchField = Literal[
    "all",
    "issuer_name",
    "issuer_ruc",
    "customer_name",
    "customer_doc_number",
    "receipt_number",
    "items",
]

RRF_K = 60
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 1000


@dataclass(frozen=True)
class SearchFilters:
    """Filtros combinables aplicables a cualquier canal de recuperación."""

    profile_id: str | None = None
    date_eq: date | None = None
    date_from: date | None = None
    date_to: date | None = None
    phrase: str | None = None
    review_status: str | None = None
    amount_min: Decimal | None = None
    amount_max: Decimal | None = None


@dataclass(frozen=True)
class SearchQuery:
    """Consulta de dominio, independiente del transporte HTTP."""

    query: str
    mode: SearchMode = "hybrid"
    filters: SearchFilters = field(default_factory=SearchFilters)
    page: int = 1
    page_size: int = DEFAULT_PAGE_SIZE
    field: SearchField = "all"


@dataclass(frozen=True)
class RetrievalCandidate:
    """Fragmento recuperado con metadatos de filtrado y *grounding*."""

    document_id: str
    document_title: str
    profile_id: str
    document_date: date | None
    review_status: str
    page_number: int
    chunk_index: int
    char_start: int
    char_end: int
    snippet: str
    total_amount: Decimal | None = None
    match_text: str | None = None


@dataclass(frozen=True)
class EnrichedSearchHit(SearchHit):
    """`SearchHit` del puerto enriquecido con título, tipo de match y offsets."""

    document_title: str = ""
    match_type: MatchType = "lexical"
    char_start: int = 0
    char_end: int = 0


@dataclass(frozen=True)
class SearchPage:
    """Resultado paginado con totales reales."""

    items: tuple[EnrichedSearchHit, ...]
    total: int
    page: int
    page_size: int


def _hit_key(hit: SearchHit) -> tuple[str, int, int]:
    return (hit.document_id, hit.page_number, hit.chunk_index)


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[EnrichedSearchHit]],
    *,
    k: int = RRF_K,
) -> list[EnrichedSearchHit]:
    """Funde rankings por RRF con ``score = sum(1 / (k + rank))``.

    El rank empieza en 1. Un mismo documento/fragmento repetido dentro de un
    mismo ranking se contabiliza una sola vez. El orden es determinista:
    puntaje descendente y desempate por ``(document_id, page_number,
    chunk_index)``.
    """

    if k <= 0:
        raise ValueError("RRF k must be a positive integer")

    scores: dict[tuple[str, int, int], float] = {}
    best_rank: dict[tuple[str, int, int], int] = {}
    representatives: dict[tuple[str, int, int], EnrichedSearchHit] = {}
    channels: dict[tuple[str, int, int], set[str]] = {}

    for ranking in rankings:
        seen: set[tuple[str, int, int]] = set()
        for rank, hit in enumerate(ranking, start=1):
            key = _hit_key(hit)
            if key in seen:
                continue
            seen.add(key)
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
            channels.setdefault(key, set()).add(hit.match_type)
            previous_rank = best_rank.get(key)
            if previous_rank is None or rank < previous_rank:
                best_rank[key] = rank
                representatives[key] = hit

    ordered_keys = sorted(
        scores,
        key=lambda key: (-scores[key], key[0], key[1], key[2]),
    )
    fused: list[EnrichedSearchHit] = []
    for key in ordered_keys:
        representative = representatives[key]
        match_type: MatchType = "hybrid" if len(channels[key]) > 1 else representative.match_type
        fused.append(replace(representative, score=scores[key], match_type=match_type))
    return fused


def normalize_text(text: str) -> str:
    """Normaliza para comparación literal insensible a mayúsculas y tildes."""

    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


def phrase_matches(snippet: str, phrase: str) -> bool:
    """Comprueba que la frase aparezca literalmente en el fragmento."""

    needle = phrase.strip()
    if not needle:
        return True
    return normalize_text(needle) in normalize_text(snippet)


def apply_filters(
    candidates: Sequence[RetrievalCandidate],
    filters: SearchFilters,
) -> list[RetrievalCandidate]:
    """Aplica todos los filtros con semántica AND, conservando el orden."""

    accepted: list[RetrievalCandidate] = []
    for candidate in candidates:
        if filters.profile_id is not None and candidate.profile_id != filters.profile_id:
            continue
        if filters.date_eq is not None and candidate.document_date != filters.date_eq:
            continue
        if filters.date_from is not None and (
            candidate.document_date is None or candidate.document_date < filters.date_from
        ):
            continue
        if filters.date_to is not None and (
            candidate.document_date is None or candidate.document_date > filters.date_to
        ):
            continue
        if filters.phrase is not None and not (
            phrase_matches(candidate.snippet, filters.phrase)
            or (
                candidate.match_text is not None
                and phrase_matches(candidate.match_text, filters.phrase)
            )
        ):
            continue
        if filters.amount_min is not None and (
            candidate.total_amount is None or candidate.total_amount < filters.amount_min
        ):
            continue
        if filters.amount_max is not None and (
            candidate.total_amount is None or candidate.total_amount > filters.amount_max
        ):
            continue
        if filters.review_status is not None and candidate.review_status != filters.review_status:
            continue
        accepted.append(candidate)
    return accepted


def to_search_hit(
    candidate: RetrievalCandidate,
    *,
    score: float,
    match_type: MatchType,
) -> EnrichedSearchHit:
    """Convierte un candidato en un hit enriquecido del puerto."""

    return EnrichedSearchHit(
        document_id=candidate.document_id,
        page_number=candidate.page_number,
        chunk_index=candidate.chunk_index,
        snippet=candidate.snippet,
        score=score,
        document_title=candidate.document_title,
        match_type=match_type,
        char_start=candidate.char_start,
        char_end=candidate.char_end,
    )


def paginate(
    items: Sequence[EnrichedSearchHit], *, page: int, page_size: int
) -> list[EnrichedSearchHit]:
    """Devuelve la página solicitada sin truncar el conjunto completo."""

    if page < 1:
        raise ValueError("page must be >= 1")
    if page_size < 1 or page_size > MAX_PAGE_SIZE:
        raise ValueError("page_size must be between 1 and 1000")
    start = (page - 1) * page_size
    return list(items[start : start + page_size])


def build_search_page(items: Sequence[EnrichedSearchHit], query: SearchQuery) -> SearchPage:
    """Construye la página final con ``total`` real y metadatos de paginación."""

    return SearchPage(
        items=tuple(paginate(items, page=query.page, page_size=query.page_size)),
        total=len(items),
        page=query.page,
        page_size=query.page_size,
    )


def format_citation(hit: EnrichedSearchHit) -> str:
    """Serializa los 8 campos de grounding en una cita legible."""

    return (
        f"[{hit.document_title}, pág. {hit.page_number}, "
        f"chunk {hit.chunk_index}, chars {hit.char_start}-{hit.char_end}, {hit.snippet}]"
    )


__all__ = [
    "DEFAULT_PAGE_SIZE",
    "MAX_PAGE_SIZE",
    "RRF_K",
    "EnrichedSearchHit",
    "MatchType",
    "RetrievalCandidate",
    "SearchField",
    "SearchFilters",
    "SearchMode",
    "SearchPage",
    "SearchQuery",
    "apply_filters",
    "build_search_page",
    "format_citation",
    "normalize_text",
    "paginate",
    "phrase_matches",
    "reciprocal_rank_fusion",
    "to_search_hit",
]
