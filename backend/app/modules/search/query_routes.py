"""Ruta HTTP `POST /api/v1/query` con autorización `admin|user`."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.adapters.db.models import User
from app.adapters.embeddings import NullEmbeddingAdapter
from app.core.dependencies import current_user, database_session
from app.domain.citations import citation_label
from app.modules.search.query_service import QueryProcessingError, run_query
from app.modules.search.schemas import Citation, QueryRequest, QueryResponse

query_router = APIRouter(prefix="/query", tags=["query"])


@query_router.post("", response_model=QueryResponse)
def query(
    payload: QueryRequest,
    request: Request,
    user: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
) -> QueryResponse:
    """Responde en modo extractivo local con citas verificadas contra BD."""

    del user  # la dependencia garantiza que el rol está autorizado (admin|user)
    adapter = getattr(request.app.state, "search_embedding_adapter", None)
    if adapter is None:
        adapter = NullEmbeddingAdapter()
    try:
        result = run_query(
            session=session,
            adapter=adapter,
            question=payload.question,
            filters=payload.filters,
            mode=payload.mode,
        )
    except QueryProcessingError as error:
        raise HTTPException(status_code=422, detail={"code": error.code}) from error

    return QueryResponse(
        answer=result.answer,
        mode_used=result.mode_used,
        provider=result.provider,
        citations=[
            Citation(
                document_id=item.document_id,
                title=item.document_title,
                page=item.page_number,
                snippet=item.snippet,
                citation=citation_label(item),
            )
            for item in result.citations
        ],
    )
