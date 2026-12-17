"""Consulta extractiva determinista con citas verificadas contra la BD real."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

import numpy as np
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.adapters.db.models import Document, DocumentChunk, Receipt
from app.adapters.db.types import VECTOR_DIMENSIONS
from app.adapters.db.vectors import cosine_similarity
from app.adapters.llm.errors import LlmAdapterError
from app.domain.chunks import SUMMARY_CHUNK_INDEX
from app.domain.citations import (
    AuthoritativeChunk,
    GroundedCitation,
    QueryMode,
    build_citation,
    filter_grounded_citations,
    synthesize_extractive_answer,
)
from app.domain.search import (
    EnrichedSearchHit,
    RetrievalCandidate,
    SearchFilters,
    apply_filters,
    reciprocal_rank_fusion,
    to_search_hit,
)
from app.modules.search.schemas import QueryFilters
from app.modules.search.semantic_gate import semantic_enabled_for_session
from app.modules.search.service import (
    SearchValidationError,
    build_filters,
    summary_recall_candidates,
)
from app.ports import EmbeddingPort, LlmProviderPort, RetrievedPassage

_QUERY_LEXICAL_SQL = text(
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

_STOPWORDS = frozenset(
    {
        "que",
        "qué",
        "cual",
        "cuál",
        "cuales",
        "cuáles",
        "quien",
        "quién",
        "quienes",
        "cuando",
        "cuándo",
        "donde",
        "dónde",
        "como",
        "cómo",
        "porque",
        "para",
        "por",
        "del",
        "de",
        "la",
        "el",
        "los",
        "las",
        "un",
        "una",
        "unos",
        "unas",
        "y",
        "o",
        "es",
        "son",
        "se",
        "su",
        "sus",
        "al",
        "a",
        "en",
        "con",
        "sobre",
        "acerca",
        "según",
        "dice",
        "dicen",
        "indica",
        "muestra",
        "sabemos",
        "sabe",
        "ver",
        "detalle",
        "detalles",
        "dame",
        "di",
        "info",
        "informacion",
        "información",
        "pregunta",
        "consultar",
        "consulta",
        "documento",
        "documentos",
        "texto",
        "referente",
        "respecto",
        "what",
        "which",
        "who",
        "when",
        "where",
        "why",
        "how",
        "the",
        "is",
        "are",
        "of",
        "to",
        "in",
        "about",
        "tell",
        "me",
        "show",
        "give",
        "document",
    }
)


class QueryProcessingError(ValueError):
    """Error de proceso de la consulta, traducible a HTTP 422."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class QueryResult:
    """Resultado de dominio devuelto por `run_query`."""

    answer: str
    mode_used: QueryMode
    provider: str | None
    citations: tuple[GroundedCitation, ...]


def question_terms(question: str) -> list[str]:
    """Extrae términos con contenido, descartando preguntas y palabras vacías."""

    tokens = re.findall(r"\w+", question.casefold(), re.UNICODE)
    return [token for token in tokens if len(token) > 1 and token not in _STOPWORDS]


def _or_match(terms: Sequence[str]) -> str | None:
    if not terms:
        return None
    return " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)


def _as_date(value: object) -> date | None:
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


def _candidate(
    document_id: str,
    document_title: str,
    profile_id: str,
    document_date: date | None,
    review_status: str,
    page_number: int,
    chunk_index: int,
    char_start: int,
    char_end: int,
    content: str,
) -> RetrievalCandidate:
    return RetrievalCandidate(
        document_id=document_id,
        document_title=document_title,
        profile_id=profile_id,
        document_date=document_date,
        review_status=review_status,
        page_number=page_number,
        chunk_index=chunk_index,
        char_start=char_start,
        char_end=char_end,
        snippet=content,
    )


def _lexical_hits(
    session: Session, terms: Sequence[str], filters: SearchFilters
) -> list[EnrichedSearchHit]:
    match = _or_match(terms)
    if not match:
        return []
    try:
        rows = session.execute(
            _QUERY_LEXICAL_SQL,
            {"match": match, "summary_chunk_index": SUMMARY_CHUNK_INDEX},
        ).all()
    except (OperationalError, ProgrammingError):
        return []
    candidates = [
        _candidate(
            row.document_id,
            row.title,
            row.profile_id,
            _as_date(row.document_date),
            "confirmed",
            int(row.page_number),
            int(row.chunk_index),
            int(row.char_start),
            int(row.char_end),
            row.content,
        )
        for row in rows
    ]
    candidates.extend(summary_recall_candidates(session, match))
    deduped: list[RetrievalCandidate] = []
    seen: set[tuple[str, int, int]] = set()
    for candidate in candidates:
        key = (candidate.document_id, candidate.page_number, candidate.chunk_index)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(candidate)
    accepted = apply_filters(deduped, filters)
    return [to_search_hit(item, score=1.0, match_type="lexical") for item in accepted]


def _load_chunk_rows(session: Session) -> list[tuple[DocumentChunk, Document]]:
    """Carga una única vez los pares chunk/documento reales de la BD."""

    rows = session.execute(
        select(DocumentChunk, Document)
        .join(Document, DocumentChunk.document_id == Document.id)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(
            Document.review_status == "confirmed",
            DocumentChunk.chunk_index != SUMMARY_CHUNK_INDEX,
        )
    ).all()
    return [(chunk, document) for chunk, document in rows]


def _semantic_hits(
    session: Session, adapter: EmbeddingPort, text: str, filters: SearchFilters
) -> list[EnrichedSearchHit]:
    if not text:
        return []
    vectors = adapter.embed([text])
    if not vectors or len(vectors[0]) != VECTOR_DIMENSIONS:
        return []
    query_vector = np.asarray(vectors[0], dtype=np.float32)
    scored: list[tuple[float, RetrievalCandidate]] = []
    for chunk, document in _load_chunk_rows(session):
        raw_vector = chunk.embedding_vector
        if raw_vector is None:
            continue
        vector = np.asarray(raw_vector, dtype=np.float32)
        if vector.shape != (VECTOR_DIMENSIONS,) or not np.isfinite(vector).all():
            continue
        similarity = cosine_similarity(query_vector, vector)
        if similarity <= 0:
            continue
        scored.append(
            (
                similarity,
                _candidate(
                    document.id,
                    document.title,
                    document.profile_id,
                    document.document_date,
                    document.review_status,
                    chunk.page_number,
                    chunk.chunk_index,
                    chunk.char_start,
                    chunk.char_end,
                    chunk.content,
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
    accepted = apply_filters([candidate for _, candidate in scored], filters)
    scores = {
        (candidate.document_id, candidate.page_number, candidate.chunk_index): similarity
        for similarity, candidate in scored
    }
    return [
        to_search_hit(
            candidate,
            score=scores[(candidate.document_id, candidate.page_number, candidate.chunk_index)],
            match_type="semantic",
        )
        for candidate in accepted
    ]


def _authoritative(
    session: Session,
) -> dict[tuple[str, int, int], AuthoritativeChunk]:
    return {
        (chunk.document_id, chunk.page_number, chunk.chunk_index): AuthoritativeChunk(
            document_id=chunk.document_id,
            document_title=document.title,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            char_start=chunk.char_start,
            char_end=chunk.char_end,
            content=chunk.content,
        )
        for chunk, document in _load_chunk_rows(session)
    }


def _citation_from_hit(hit: EnrichedSearchHit) -> GroundedCitation:
    return GroundedCitation(
        document_id=hit.document_id,
        document_title=hit.document_title,
        page_number=hit.page_number,
        chunk_index=hit.chunk_index,
        char_start=hit.char_start,
        char_end=hit.char_end,
        snippet=hit.snippet,
        score=hit.score,
    )


def _passages_and_grounding(
    hits: Sequence[EnrichedSearchHit],
    authoritative: dict[tuple[str, int, int], AuthoritativeChunk],
) -> tuple[list[RetrievedPassage], dict[tuple[str, int, str], GroundedCitation]]:
    """Prepara el payload mínimo del LLM y el mapa inverso de citas autoritativas."""

    passages: list[RetrievedPassage] = []
    grounding: dict[tuple[str, int, str], GroundedCitation] = {}
    for hit in hits:
        real = authoritative.get((hit.document_id, hit.page_number, hit.chunk_index))
        if real is None:
            continue
        passages.append(
            RetrievedPassage(
                document_id=hit.document_id,
                page_number=hit.page_number,
                text=real.content,
            )
        )
        grounding.setdefault(
            (hit.document_id, hit.page_number, real.content),
            build_citation(real, hit.score),
        )
    return passages, grounding


def _query_filters(filters: QueryFilters | None) -> SearchFilters:
    if filters is None:
        return build_filters(
            profile_id=None,
            date_eq=None,
            date_from=None,
            date_to=None,
            phrase=None,
            review_status="confirmed",
        )
    return build_filters(
        profile_id=filters.profile_id,
        date_eq=filters.date_eq,
        date_from=filters.date_from,
        date_to=filters.date_to,
        phrase=None,
        review_status="confirmed",
    )


def run_query(
    *,
    session: Session,
    adapter: EmbeddingPort,
    question: str,
    filters: QueryFilters | None,
    mode: QueryMode,
    llm_adapter: LlmProviderPort | None = None,
    external_llm_consent: bool = False,
    llm_enabled: bool = False,
) -> QueryResult:
    """Recupera fragmentos, valida cada cita contra BD y sintetiza la respuesta."""

    if mode == "llm_assisted":
        if not llm_enabled:
            raise QueryProcessingError("LLM_DISABLED")
        if not external_llm_consent:
            raise QueryProcessingError("EXTERNAL_CONSENT_REQUIRED")
        if llm_adapter is None:
            raise QueryProcessingError("LLM_DISABLED")

    try:
        search_filters = _query_filters(filters)
    except SearchValidationError as error:
        raise QueryProcessingError(error.code) from error

    terms = question_terms(question)
    lexical = _lexical_hits(session, terms, search_filters)
    semantic: list[EnrichedSearchHit] = []
    if semantic_enabled_for_session(session):
        try:
            semantic = _semantic_hits(session, adapter, " ".join(terms), search_filters)
        except Exception:
            semantic = []
    rankings = [ranking for ranking in (lexical, semantic) if ranking]
    hits = reciprocal_rank_fusion(rankings)

    authoritative = _authoritative(session)
    if mode == "llm_assisted":
        assert llm_adapter is not None  # garantizado por la guarda de entrada
        passages, grounding = _passages_and_grounding(hits, authoritative)
        try:
            response = llm_adapter.generate(
                prompt=question,
                passages=passages,
                external_llm_consent=external_llm_consent,
            )
        except LlmAdapterError as error:
            raise QueryProcessingError(error.code) from error
        candidates = [
            grounding[(hit.document_id, hit.page_number, hit.snippet)]
            for hit in response.citations
            if (hit.document_id, hit.page_number, hit.snippet) in grounding
        ]
        citations = filter_grounded_citations(candidates, authoritative)
        return QueryResult(
            answer=response.text,
            mode_used=mode,
            provider=response.provider,
            citations=tuple(citations),
        )

    citations = filter_grounded_citations([_citation_from_hit(hit) for hit in hits], authoritative)
    return QueryResult(
        answer=synthesize_extractive_answer(citations),
        mode_used=mode,
        provider=None,
        citations=tuple(citations),
    )


__all__ = ["QueryProcessingError", "QueryResult", "question_terms", "run_query"]
