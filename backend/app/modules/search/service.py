"""Recuperación léxica/vectorial y fusión RRF para `POST /api/v1/search`."""

from __future__ import annotations

import re
from datetime import date, datetime

import numpy as np
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.adapters.db.models import Document, DocumentChunk, Receipt, SystemSettings
from app.adapters.db.types import VECTOR_DIMENSIONS
from app.adapters.db.vectors import cosine_similarity
from app.domain.chunks import SUMMARY_CHUNK_INDEX
from app.domain.search import (
    EnrichedSearchHit,
    RetrievalCandidate,
    SearchFilters,
    SearchPage,
    SearchQuery,
    apply_filters,
    build_search_page,
    reciprocal_rank_fusion,
    to_search_hit,
)
from app.ports import EmbeddingPort

_FTS_TOKEN = re.compile(r"\w+", re.UNICODE)

_LEXICAL_SQL = text(
    "SELECT c.id, c.document_id, d.title, d.profile_id, d.document_date, "
    "c.page_number, c.chunk_index, c.char_start, c.char_end, c.content "
    "FROM document_chunks_fts "
    "JOIN document_chunks AS c ON c.id = document_chunks_fts.document_chunk_id "
    "JOIN documents AS d ON d.id = c.document_id "
    "JOIN receipts AS r ON r.document_id = d.id "
    "WHERE document_chunks_fts MATCH :match "
    "AND d.review_status = 'confirmed' "
    "AND c.chunk_index <> :summary_chunk_index "
    "ORDER BY bm25(document_chunks_fts) ASC, c.document_id ASC, "
    "c.page_number ASC, c.chunk_index ASC"
)


class SearchValidationError(ValueError):
    """Error de entrada del endpoint, traducible a HTTP 422."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def parse_iso_date(value: str | None) -> date | None:
    """Convierte fechas ISO del DTO, rechazando formatos inválidos."""

    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise SearchValidationError("INVALID_DATE") from error


def build_filters(
    *,
    profile_id: str | None,
    date_eq: str | None,
    date_from: str | None,
    date_to: str | None,
    phrase: str | None,
    review_status: str | None = None,
) -> SearchFilters:
    """Construye los filtros de dominio validando las fechas."""

    return SearchFilters(
        profile_id=profile_id or None,
        date_eq=parse_iso_date(date_eq),
        date_from=parse_iso_date(date_from),
        date_to=parse_iso_date(date_to),
        phrase=phrase or None,
        review_status=review_status,
    )


def _quote_fts(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def fts_match_expression(query: str, phrase: str | None) -> str | None:
    """Construye una expresión MATCH segura para FTS5."""

    parts = [_quote_fts(token) for token in _FTS_TOKEN.findall(query)]
    if phrase and phrase.strip():
        parts.append(_quote_fts(phrase.strip()))
    return " AND ".join(parts) if parts else None


def _coerce_date(value: object) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None
    return None


def _lexical_candidates(session: Session, match: str) -> list[RetrievalCandidate]:
    try:
        rows = session.execute(
            _LEXICAL_SQL,
            {"match": match, "summary_chunk_index": SUMMARY_CHUNK_INDEX},
        ).all()
    except (OperationalError, ProgrammingError):
        return []
    return [
        RetrievalCandidate(
            document_id=row.document_id,
            document_title=row.title,
            profile_id=row.profile_id,
            document_date=_coerce_date(row.document_date),
            review_status="confirmed",
            page_number=int(row.page_number),
            chunk_index=int(row.chunk_index),
            char_start=int(row.char_start),
            char_end=int(row.char_end),
            snippet=row.content,
        )
        for row in rows
    ]


def _semantic_candidates(
    session: Session,
    adapter: EmbeddingPort,
    text: str,
) -> list[tuple[float, RetrievalCandidate]]:
    vectors = adapter.embed([text])
    if not vectors:
        return []
    query_vector = vectors[0]
    if len(query_vector) != VECTOR_DIMENSIONS:
        return []

    scored: list[tuple[float, RetrievalCandidate]] = []
    rows = session.execute(
        select(DocumentChunk, Document)
        .join(Document, DocumentChunk.document_id == Document.id)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(
            Document.review_status == "confirmed",
            DocumentChunk.chunk_index != SUMMARY_CHUNK_INDEX,
        )
    ).all()
    for chunk, document in rows:
        raw_vector = chunk.embedding_vector
        if raw_vector is None:
            continue
        vector = np.asarray(raw_vector, dtype=np.float32)
        if vector.shape != (VECTOR_DIMENSIONS,) or not np.isfinite(vector).all():
            continue
        similarity = cosine_similarity(query_vector, vector)
        scored.append(
            (
                similarity,
                RetrievalCandidate(
                    document_id=document.id,
                    document_title=document.title,
                    profile_id=document.profile_id,
                    document_date=document.document_date,
                    review_status=document.review_status,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    char_start=chunk.char_start,
                    char_end=chunk.char_end,
                    snippet=chunk.content,
                ),
            )
        )
    scored.sort(
        key=lambda pair: (
            -pair[0],
            pair[1].document_id,
            pair[1].page_number,
            pair[1].chunk_index,
        )
    )
    return scored


def _semantic_enabled(session: Session) -> bool:
    value = session.scalar(select(SystemSettings.semantic_enabled).limit(1))
    return True if value is None else bool(value)


def _adapter_available(adapter: EmbeddingPort) -> bool:
    probe = getattr(adapter, "available", None)
    if not callable(probe):
        return True
    try:
        return bool(probe())
    except Exception:
        return False


def run_search(*, session: Session, adapter: EmbeddingPort, query: SearchQuery) -> SearchPage:
    """Ejecuta búsqueda léxica/semántica/híbrida y devuelve todas las coincidencias."""

    filters = query.filters
    semantic_ok = (
        query.mode in {"hybrid", "semantic"}
        and _semantic_enabled(session)
        and _adapter_available(adapter)
    )
    use_lexical = query.mode in {"hybrid", "lexical"} or not semantic_ok

    lexical_hits: list[EnrichedSearchHit] = []
    semantic_hits: list[EnrichedSearchHit] = []

    if use_lexical:
        match = fts_match_expression(query.query, filters.phrase)
        if match:
            candidates = apply_filters(_lexical_candidates(session, match), filters)
            lexical_hits = [
                to_search_hit(candidate, score=float(rank), match_type="lexical")
                for rank, candidate in enumerate(candidates, start=1)
            ]

    if semantic_ok:
        embedding_text = " ".join(
            part for part in (query.query, filters.phrase or "") if part
        ).strip()
        if embedding_text:
            scored_pairs = _semantic_candidates(session, adapter, embedding_text)
            candidates_with_scores = apply_filters(
                [candidate for _, candidate in scored_pairs], filters
            )
            scores_by_key = {
                (candidate.document_id, candidate.page_number, candidate.chunk_index): score
                for score, candidate in scored_pairs
            }
            semantic_hits = [
                to_search_hit(
                    candidate,
                    score=scores_by_key[
                        (candidate.document_id, candidate.page_number, candidate.chunk_index)
                    ],
                    match_type="semantic",
                )
                for candidate in candidates_with_scores
            ]

    rankings: list[list[EnrichedSearchHit]] = []
    if use_lexical:
        rankings.append(lexical_hits)
    if semantic_ok:
        rankings.append(semantic_hits)

    fused = reciprocal_rank_fusion(rankings)
    return build_search_page(fused, query)
