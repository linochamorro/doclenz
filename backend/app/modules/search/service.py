"""Recuperación léxica/vectorial y fusión RRF para `POST /api/v1/search`."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import numpy as np
from sqlalchemy import case, func, select, text
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import Document, DocumentChunk, Receipt
from app.adapters.db.types import VECTOR_DIMENSIONS
from app.adapters.db.vectors import cosine_similarity
from app.domain.chunks import SUMMARY_CHUNK_INDEX
from app.domain.search import (
    EnrichedSearchHit,
    RetrievalCandidate,
    SearchField,
    SearchFilters,
    SearchPage,
    SearchQuery,
    apply_filters,
    build_search_page,
    normalize_text,
    reciprocal_rank_fusion,
    to_search_hit,
)
from app.modules.search.semantic_gate import semantic_enabled_for_session
from app.ports import EmbeddingPort

_FTS_TOKEN = re.compile(r"\w+", re.UNICODE)

_LEXICAL_SQL = text(
    "SELECT c.id, c.document_id, d.title, d.profile_id, "
    "COALESCE(r.issue_date, d.document_date) AS document_date, "
    "c.page_number, c.chunk_index, c.char_start, c.char_end, c.content, r.total_amount "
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

_SUMMARY_RECALL_SQL = text(
    "SELECT c.document_id, d.title, d.profile_id, "
    "COALESCE(r.issue_date, d.document_date) AS document_date, c.content, "
    "r.total_amount "
    "FROM document_chunks_fts "
    "JOIN document_chunks AS c ON c.id = document_chunks_fts.document_chunk_id "
    "JOIN documents AS d ON d.id = c.document_id "
    "JOIN receipts AS r ON r.document_id = d.id "
    "WHERE document_chunks_fts MATCH :match "
    "AND d.review_status = 'confirmed' "
    "AND c.chunk_index = :summary_chunk_index "
    "ORDER BY bm25(document_chunks_fts) ASC, c.document_id ASC"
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


def _coerce_decimal(value: object) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value)
        except InvalidOperation:
            return None
    return None


def build_filters(
    *,
    profile_id: str | None,
    date_eq: str | None,
    date_from: str | None,
    date_to: str | None,
    phrase: str | None,
    review_status: str | None = None,
    amount_min: Decimal | None = None,
    amount_max: Decimal | None = None,
) -> SearchFilters:
    """Construye los filtros de dominio validando fechas y montos."""

    if amount_min is not None and amount_min < 0:
        raise SearchValidationError("INVALID_AMOUNT")
    if amount_max is not None and amount_max < 0:
        raise SearchValidationError("INVALID_AMOUNT")
    if (
        amount_min is not None
        and amount_max is not None
        and amount_min > amount_max
    ):
        raise SearchValidationError("INVALID_AMOUNT_RANGE")
    parsed_from = parse_iso_date(date_from)
    parsed_to = parse_iso_date(date_to)
    if parsed_from is not None and parsed_to is not None and parsed_from > parsed_to:
        raise SearchValidationError("INVALID_DATE_RANGE")
    return SearchFilters(
        profile_id=profile_id or None,
        date_eq=parse_iso_date(date_eq),
        date_from=parsed_from,
        date_to=parsed_to,
        phrase=phrase or None,
        review_status=review_status,
        amount_min=amount_min,
        amount_max=amount_max,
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


def _dedupe_candidates(
    candidates: list[RetrievalCandidate],
) -> list[RetrievalCandidate]:
    seen: set[tuple[str, int, int]] = set()
    unique: list[RetrievalCandidate] = []
    for candidate in candidates:
        key = (candidate.document_id, candidate.page_number, candidate.chunk_index)
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
    return unique


def summary_recall_candidates(session: Session, match: str) -> list[RetrievalCandidate]:
    """Resuelve coincidencias del resumen a un chunk real citable (N-03).

    El resumen nunca se emite como cita: si su texto coincide, se devuelve el
    primer chunk real del documento (menor página, menor índice) para que
    página, offsets y snippet sigan siendo verificables.
    """

    try:
        rows = session.execute(
            _SUMMARY_RECALL_SQL,
            {"match": match, "summary_chunk_index": SUMMARY_CHUNK_INDEX},
        ).all()
    except (OperationalError, ProgrammingError):
        return []
    if not rows:
        return []
    document_ids = list(dict.fromkeys(row.document_id for row in rows))
    first_chunks = session.scalars(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id.in_(document_ids),
            DocumentChunk.chunk_index != SUMMARY_CHUNK_INDEX,
        )
        .order_by(
            DocumentChunk.document_id,
            DocumentChunk.page_number,
            DocumentChunk.chunk_index,
        )
    ).all()
    first_by_document: dict[str, DocumentChunk] = {}
    for chunk in first_chunks:
        first_by_document.setdefault(chunk.document_id, chunk)
    candidates: list[RetrievalCandidate] = []
    for row in rows:
        first_chunk = first_by_document.get(row.document_id)
        if first_chunk is None:
            continue
        candidates.append(
            RetrievalCandidate(
                document_id=row.document_id,
                document_title=row.title,
                profile_id=row.profile_id,
                document_date=_coerce_date(row.document_date),
                review_status="confirmed",
                page_number=first_chunk.page_number,
                chunk_index=first_chunk.chunk_index,
                char_start=first_chunk.char_start,
                char_end=first_chunk.char_end,
                snippet=first_chunk.content,
                total_amount=_coerce_decimal(row.total_amount),
                match_text=row.content,
            )
        )
    return _dedupe_candidates(candidates)


def _filters_active(filters: SearchFilters) -> bool:
    """Indica si hay filtros reales de usuario que justifiquen listar resultados.

    `review_status` es el ámbito de acceso que fija la ruta (`confirmed`), no un
    filtro elegido por el usuario: contarlo hacía que una consulta vacía sin
    filtros devolviera toda la biblioteca (`IMP6-T03-A01`). `phrase` tampoco
    cuenta como filtro: es texto de búsqueda y viaja por FTS/embeddings (el
    camino léxico solo llega a ``_filter_only_candidates`` cuando
    ``fts_match_expression`` no produce expresión, es decir, sin consulta ni
    frase). Sin texto y sin estos filtros la búsqueda devuelve 0 resultados.
    """

    return any(
        value is not None
        for value in (
            filters.profile_id,
            filters.date_eq,
            filters.date_from,
            filters.date_to,
            filters.amount_min,
            filters.amount_max,
        )
    )


def _filter_only_candidates(
    session: Session, filters: SearchFilters
) -> list[RetrievalCandidate]:
    """Devuelve comprobantes por filtros cuando la consulta de texto está vacía.

    IMP6/CA-04 permite buscar solo con tipo, fechas o rango de montos. Cada
    comprobante se ancla a su primer chunk real para conservar citas válidas.
    """

    if not _filters_active(filters):
        return []
    # IMP17/CA-07: la fecha efectiva del comprobante es la de emisión; solo si
    # falta se usa la del documento, de modo que una edición o re-extracción no
    # quede invisible para los filtros por fecha.
    effective_date = func.coalesce(Receipt.issue_date, Document.document_date)
    statement = (
        select(Receipt, Document)
        .join(Document, Document.id == Receipt.document_id)
        .where(Document.review_status == "confirmed")
    )
    if filters.profile_id is not None:
        statement = statement.where(Receipt.receipt_type == filters.profile_id)
    if filters.date_eq is not None:
        statement = statement.where(effective_date == filters.date_eq)
    if filters.date_from is not None:
        statement = statement.where(effective_date >= filters.date_from)
    if filters.date_to is not None:
        statement = statement.where(effective_date <= filters.date_to)
    if filters.amount_min is not None:
        statement = statement.where(Receipt.total_amount >= filters.amount_min)
    if filters.amount_max is not None:
        statement = statement.where(Receipt.total_amount <= filters.amount_max)
    rows = session.execute(
        statement.order_by(
            Receipt.receipt_type.asc(),
            case((effective_date.is_(None), 1), else_=0).asc(),
            effective_date.desc(),
            Receipt.issuer_name.asc(),
            Receipt.receipt_number.asc(),
            Document.id.asc(),
        )
    ).all()
    if not rows:
        return []
    document_ids = [document.id for _, document in rows]
    first_chunks = session.scalars(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id.in_(document_ids),
            DocumentChunk.chunk_index != SUMMARY_CHUNK_INDEX,
        )
        .order_by(
            DocumentChunk.document_id,
            DocumentChunk.page_number,
            DocumentChunk.chunk_index,
        )
    ).all()
    first_by_document: dict[str, DocumentChunk] = {}
    for chunk in first_chunks:
        first_by_document.setdefault(chunk.document_id, chunk)
    summary_contents: dict[str, str] = {
        document_id: content
        for document_id, content in session.execute(
            select(DocumentChunk.document_id, DocumentChunk.content).where(
                DocumentChunk.document_id.in_(document_ids),
                DocumentChunk.chunk_index == SUMMARY_CHUNK_INDEX,
            )
        ).all()
    }
    candidates: list[RetrievalCandidate] = []
    for receipt, document in rows:
        first_chunk = first_by_document.get(document.id)
        if first_chunk is None:
            continue
        candidates.append(
            RetrievalCandidate(
                document_id=document.id,
                document_title=document.title,
                profile_id=document.profile_id,
                document_date=receipt.issue_date or document.document_date,
                review_status=document.review_status,
                page_number=first_chunk.page_number,
                chunk_index=first_chunk.chunk_index,
                char_start=first_chunk.char_start,
                char_end=first_chunk.char_end,
                snippet=first_chunk.content,
                total_amount=_coerce_decimal(receipt.total_amount),
                match_text=summary_contents.get(document.id),
            )
        )
    return apply_filters(candidates, filters)


def _first_real_chunks(
    session: Session, document_ids: list[str]
) -> dict[str, DocumentChunk]:
    """Devuelve el primer chunk real citable por documento (sin resumen)."""

    if not document_ids:
        return {}
    first_chunks = session.scalars(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id.in_(document_ids),
            DocumentChunk.chunk_index != SUMMARY_CHUNK_INDEX,
        )
        .order_by(
            DocumentChunk.document_id,
            DocumentChunk.page_number,
            DocumentChunk.chunk_index,
        )
    ).all()
    first_by_document: dict[str, DocumentChunk] = {}
    for chunk in first_chunks:
        first_by_document.setdefault(chunk.document_id, chunk)
    return first_by_document


def exact_match_needle(text: str) -> str:
    """Normaliza solo espacios y mayúsculas; conserva tildes y diacríticos."""

    return text.strip().casefold()


def _receipt_number_values(receipt: Receipt) -> tuple[str, ...]:
    values: list[str] = []
    for value in (receipt.receipt_number, receipt.series, receipt.correlative):
        if value:
            values.append(value)
    if receipt.series and receipt.correlative:
        values.append(f"{receipt.series}-{receipt.correlative}")
    return tuple(values)


def receipt_field_values(receipt: Receipt, field: SearchField) -> tuple[str, ...]:
    """Valores estructurados que participan según el campo elegido."""

    if field == "issuer_name":
        candidates: tuple[str | None, ...] = (receipt.issuer_name,)
    elif field == "issuer_ruc":
        candidates = (receipt.issuer_ruc,)
    elif field == "customer_name":
        candidates = (receipt.customer_name,)
    elif field == "customer_doc_number":
        candidates = (receipt.customer_doc_number,)
    elif field == "receipt_number":
        return _receipt_number_values(receipt)
    elif field == "items":
        return tuple(
            item.description for item in receipt.items if item.description
        )
    else:
        return (
            *(
                value
                for value in (
                    receipt.issuer_name,
                    receipt.issuer_ruc,
                    receipt.customer_name,
                    receipt.customer_doc_number,
                )
                if value
            ),
            *_receipt_number_values(receipt),
            *(
                item.description
                for item in receipt.items
                if item.description
            ),
        )
    return tuple(value for value in candidates if value)


def receipt_matches_needle(
    receipt: Receipt,
    needle: str,
    *,
    field: SearchField = "all",
    normalize: bool = False,
) -> bool:
    """Coincidencia de subcadena sobre los campos del `field` elegido.

    Con ``normalize=False`` conserva tildes (casefold Unicode); con
    ``normalize=True`` aplica NFKD sin marcas combinatorias + casefold.
    """

    values = receipt_field_values(receipt, field)
    if normalize:
        target = normalize_text(needle)
        return any(target in normalize_text(value) for value in values)
    target = exact_match_needle(needle)
    return any(target in value.casefold() for value in values)


def _filter_only_search_page(session: Session, query: SearchQuery) -> SearchPage:
    candidates = _filter_only_candidates(session, query.filters)
    lexical_hits = [
        to_search_hit(candidate, score=float(rank), match_type="lexical")
        for rank, candidate in enumerate(candidates, start=1)
    ]
    fused = reciprocal_rank_fusion([lexical_hits]) if lexical_hits else []
    return build_search_page(fused, query)


def run_structured_search(
    *,
    session: Session,
    query: SearchQuery,
    field: SearchField,
    normalize: bool,
) -> SearchPage:
    """Busca en un campo estructurado sin FTS5 ni semántica."""

    needle = (
        normalize_text(query.query.strip())
        if normalize
        else exact_match_needle(query.query)
    )
    if not needle:
        return _filter_only_search_page(session, query)
    filters = query.filters
    if filters.review_status is not None and filters.review_status != "confirmed":
        return build_search_page([], query)
    phrase_needle: str | None = None
    if filters.phrase and filters.phrase.strip():
        phrase_needle = (
            normalize_text(filters.phrase.strip())
            if normalize
            else exact_match_needle(filters.phrase)
        )
    effective_date = func.coalesce(Receipt.issue_date, Document.document_date)
    statement = (
        select(Receipt, Document)
        .options(selectinload(Receipt.items))
        .join(Document, Document.id == Receipt.document_id)
        .where(Document.review_status == "confirmed")
    )
    if filters.profile_id is not None:
        statement = statement.where(Receipt.receipt_type == filters.profile_id)
    if filters.date_eq is not None:
        statement = statement.where(effective_date == filters.date_eq)
    if filters.date_from is not None:
        statement = statement.where(effective_date >= filters.date_from)
    if filters.date_to is not None:
        statement = statement.where(effective_date <= filters.date_to)
    if filters.amount_min is not None:
        statement = statement.where(Receipt.total_amount >= filters.amount_min)
    if filters.amount_max is not None:
        statement = statement.where(Receipt.total_amount <= filters.amount_max)
    rows = session.execute(
        statement.order_by(
            case((effective_date.is_(None), 1), else_=0).asc(),
            effective_date.desc(),
            Document.created_at.desc(),
            Document.id.desc(),
        )
    ).all()
    matched = [
        (receipt, document)
        for receipt, document in rows
        if receipt_matches_needle(
            receipt, needle, field=field, normalize=normalize
        )
        and (
            phrase_needle is None
            or receipt_matches_needle(
                receipt, phrase_needle, field=field, normalize=normalize
            )
        )
    ]
    if not matched:
        return build_search_page([], query)
    first_by_document = _first_real_chunks(
        session, [document.id for _, document in matched]
    )
    hits: list[EnrichedSearchHit] = []
    for receipt, document in matched:
        first_chunk = first_by_document.get(document.id)
        if first_chunk is None:
            continue
        candidate = RetrievalCandidate(
            document_id=document.id,
            document_title=document.title,
            profile_id=document.profile_id,
            document_date=receipt.issue_date or document.document_date,
            review_status=document.review_status,
            page_number=first_chunk.page_number,
            chunk_index=first_chunk.chunk_index,
            char_start=first_chunk.char_start,
            char_end=first_chunk.char_end,
            snippet=first_chunk.content,
            total_amount=_coerce_decimal(receipt.total_amount),
        )
        hits.append(to_search_hit(candidate, score=1.0, match_type="lexical"))
    return build_search_page(hits, query)


def run_exact_search(
    *,
    session: Session,
    query: SearchQuery,
    field: SearchField | None = None,
) -> SearchPage:
    """Busca la frase literal en campos estructurados sin FTS5 ni semántica."""

    return run_structured_search(
        session=session,
        query=query,
        field=field if field is not None else query.field,
        normalize=False,
    )


def _lexical_candidates(session: Session, match: str) -> list[RetrievalCandidate]:
    try:
        rows = session.execute(
            _LEXICAL_SQL,
            {"match": match, "summary_chunk_index": SUMMARY_CHUNK_INDEX},
        ).all()
    except (OperationalError, ProgrammingError):
        return []
    direct = [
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
            total_amount=_coerce_decimal(row.total_amount),
        )
        for row in rows
    ]
    summary = summary_recall_candidates(session, match)
    direct_documents = {candidate.document_id for candidate in direct}
    summary_only = [
        candidate for candidate in summary if candidate.document_id not in direct_documents
    ]
    # IMP6/CA-03: el resumen estructurado manda cuando el OCR no contiene el
    # dato (p. ej. un RUC editado); sus coincidencias se emiten primero, sin
    # desplazar las citas verificables de coincidencias directas.
    return _dedupe_candidates([*summary_only, *direct])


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
    summary_scores: dict[str, float] = {}
    rows = session.execute(
        select(DocumentChunk, Document, Receipt.total_amount, Receipt.issue_date)
        .join(Document, DocumentChunk.document_id == Document.id)
        .join(Receipt, Receipt.document_id == Document.id)
        .where(Document.review_status == "confirmed")
    ).all()
    for chunk, document, total_amount, issue_date in rows:
        raw_vector = chunk.embedding_vector
        if raw_vector is None:
            continue
        vector = np.asarray(raw_vector, dtype=np.float32)
        if vector.shape != (VECTOR_DIMENSIONS,) or not np.isfinite(vector).all():
            continue
        similarity = cosine_similarity(query_vector, vector)
        if chunk.chunk_index == SUMMARY_CHUNK_INDEX:
            previous = summary_scores.get(document.id)
            if previous is None or similarity > previous:
                summary_scores[document.id] = similarity
            continue
        scored.append(
            (
                similarity,
                RetrievalCandidate(
                    document_id=document.id,
                    document_title=document.title,
                    profile_id=document.profile_id,
                    document_date=issue_date or document.document_date,
                    review_status=document.review_status,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    char_start=chunk.char_start,
                    char_end=chunk.char_end,
                    snippet=chunk.content,
                    total_amount=_coerce_decimal(total_amount),
                ),
            )
        )

    # IMP6/CA-03: el resumen estructurado se prioriza por documento, pero la
    # cita sigue apuntando a un chunk real y verificable.
    best_index: dict[str, int] = {}
    for index, (similarity, candidate) in enumerate(scored):
        previous_index = best_index.get(candidate.document_id)
        if previous_index is None or similarity > scored[previous_index][0]:
            best_index[candidate.document_id] = index
    for document_id, summary_score in summary_scores.items():
        best = best_index.get(document_id)
        if best is None:
            continue
        current_score, candidate = scored[best]
        if summary_score > current_score:
            scored[best] = (summary_score, candidate)

    scored.sort(
        key=lambda pair: (
            -pair[0],
            pair[1].document_id,
            pair[1].page_number,
            pair[1].chunk_index,
        )
    )
    return scored


def _adapter_available(adapter: EmbeddingPort) -> bool:
    probe = getattr(adapter, "available", None)
    if not callable(probe):
        return True
    try:
        return bool(probe())
    except Exception:
        return False


def run_search(
    *,
    session: Session,
    adapter: EmbeddingPort,
    query: SearchQuery,
    exact: bool = False,
    field: SearchField | None = None,
) -> SearchPage:
    """Ejecuta búsqueda léxica/semántica/híbrida y devuelve todas las coincidencias."""

    effective_field = field if field is not None else query.field
    if exact:
        return run_structured_search(
            session=session, query=query, field=effective_field, normalize=False
        )
    if effective_field != "all":
        return run_structured_search(
            session=session, query=query, field=effective_field, normalize=True
        )
    filters = query.filters
    semantic_ok = (
        query.mode in {"hybrid", "semantic"}
        and semantic_enabled_for_session(session)
        and _adapter_available(adapter)
    )
    use_lexical = query.mode in {"hybrid", "lexical"} or not semantic_ok

    lexical_hits: list[EnrichedSearchHit] = []
    semantic_hits: list[EnrichedSearchHit] = []

    if use_lexical:
        match = fts_match_expression(query.query, filters.phrase)
        if match:
            candidates = apply_filters(_lexical_candidates(session, match), filters)
        else:
            candidates = _filter_only_candidates(session, filters)
        if candidates:
            lexical_hits = [
                to_search_hit(candidate, score=float(rank), match_type="lexical")
                for rank, candidate in enumerate(candidates, start=1)
            ]

    if semantic_ok:
        embedding_text = " ".join(
            part for part in (query.query, filters.phrase or "") if part
        ).strip()
        if embedding_text:
            scored_pairs: list[tuple[float, RetrievalCandidate]] = []
            try:
                scored_pairs = _semantic_candidates(session, adapter, embedding_text)
            except Exception:
                scored_pairs = []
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
