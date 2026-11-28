"""Ruta HTTP `POST /api/v1/search` con autorización `admin|user`."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.adapters.db.models import User
from app.adapters.embeddings import NullEmbeddingAdapter
from app.core.dependencies import current_user, database_session
from app.domain.search import SearchQuery, format_citation
from app.modules.search.schemas import SearchRequest, SearchResponse, SearchResult
from app.modules.search.service import SearchValidationError, build_filters, run_search

search_router = APIRouter(prefix="/search", tags=["search"])


@search_router.post("", response_model=SearchResponse)
def search(
    payload: SearchRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> SearchResponse:
    """Busca fragmentos con filtros combinables y paginación exhaustiva."""

    del user  # la dependencia garantiza que el rol está autorizado (admin|user)
    try:
        filters = build_filters(
            profile_id=payload.profile_id,
            date_eq=payload.date_eq,
            date_from=payload.date_from,
            date_to=payload.date_to,
            phrase=payload.phrase,
            review_status="confirmed",
        )
    except SearchValidationError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error

    query = SearchQuery(
        query=payload.query,
        mode=payload.mode,
        filters=filters,
        page=payload.page,
        page_size=payload.page_size,
    )
    adapter = getattr(request.app.state, "search_embedding_adapter", None)
    if adapter is None:
        adapter = NullEmbeddingAdapter()
    page = run_search(session=session, adapter=adapter, query=query)

    return SearchResponse(
        items=[
            SearchResult(
                document_id=hit.document_id,
                title=hit.document_title,
                page=hit.page_number,
                chunk_index=hit.chunk_index,
                snippet=hit.snippet,
                score=hit.score,
                citation=format_citation(hit),
            )
            for hit in page.items
        ],
        total=page.total,
        page=page.page,
        page_size=page.page_size,
    )
