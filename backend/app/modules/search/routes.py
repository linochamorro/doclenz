"""Ruta HTTP `POST /api/v1/search` con autorización `admin|user`."""

from __future__ import annotations

from dataclasses import replace
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import Document, Receipt, User
from app.adapters.embeddings import NullEmbeddingAdapter
from app.core.dependencies import current_user, database_session
from app.domain.search import SearchField, SearchQuery, format_citation
from app.modules.search.schemas import SearchRequest, SearchResponse, SearchResult
from app.modules.search.service import SearchValidationError, build_filters, run_search
from app.modules.search.structured import (
    build_search_receipt,
    clean_snippet,
    query_terms,
    receipt_display_title,
)

search_router = APIRouter(prefix="/search", tags=["search"])


@search_router.post("", response_model=SearchResponse)
def search(
    payload: SearchRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    exact: Annotated[bool, Query()] = False,
    field: Annotated[SearchField, Query()] = "all",
) -> SearchResponse:
    """Busca fragmentos con filtros combinables, paginación y campo opcional."""

    try:
        filters = build_filters(
            profile_id=payload.profile_id,
            date_eq=payload.date_eq,
            date_from=payload.date_from,
            date_to=payload.date_to,
            phrase=payload.phrase,
            review_status="confirmed",
            amount_min=payload.amount_min,
            amount_max=payload.amount_max,
        )
    except SearchValidationError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error

    query = SearchQuery(
        query=payload.query,
        mode=payload.mode,
        filters=filters,
        page=payload.page,
        page_size=payload.page_size,
        field=field,
    )
    adapter = getattr(request.app.state, "search_embedding_adapter", None)
    if adapter is None:
        adapter = NullEmbeddingAdapter()
    page = run_search(session=session, adapter=adapter, query=query, exact=exact)

    document_ids = [hit.document_id for hit in page.items]
    receipts = (
        session.scalars(
            select(Receipt)
            .options(selectinload(Receipt.items))
            .where(Receipt.document_id.in_(document_ids))
        ).all()
        if document_ids
        else []
    )
    receipts_by_document = {receipt.document_id: receipt for receipt in receipts}
    documents = (
        session.scalars(
            select(Document).where(Document.id.in_(document_ids))
        ).all()
        if document_ids
        else []
    )
    documents_by_id = {document.id: document for document in documents}
    terms = query_terms(payload.query, payload.phrase)

    items: list[SearchResult] = []
    for hit in page.items:
        receipt = receipts_by_document.get(hit.document_id)
        document = documents_by_id.get(hit.document_id)
        block = build_search_receipt(receipt, terms) if receipt is not None else None
        snippet = (
            clean_snippet(
                block,
                chunk_snippet=hit.snippet,
                query=payload.query,
                phrase=payload.phrase,
            )
            if block is not None
            else hit.snippet
        )
        title = (
            receipt_display_title(receipt)
            if receipt is not None
            else hit.document_title
        )
        items.append(
            SearchResult(
                document_id=hit.document_id,
                title=title,
                page=hit.page_number,
                chunk_index=hit.chunk_index,
                snippet=snippet,
                score=hit.score,
                citation=format_citation(replace(hit, document_title=title)),
                receipt=block,
                can_delete=user.role == "admin"
                or (document is not None and document.uploaded_by == user.id),
            )
        )

    return SearchResponse(
        items=items,
        total=page.total,
        page=page.page,
        page_size=page.page_size,
    )
