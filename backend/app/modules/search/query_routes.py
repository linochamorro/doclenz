"""Ruta HTTP `POST /api/v1/query` con autorización `admin|user`."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.adapters.db.models import SystemSettings, User
from app.adapters.embeddings import NullEmbeddingAdapter
from app.adapters.llm import make_llm_adapter
from app.core.config import Settings
from app.core.dependencies import current_user, database_session, request_settings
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
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> QueryResponse:
    """Responde en modo local o asistido, siempre con citas verificadas contra BD."""

    del user  # la dependencia garantiza que el rol está autorizado (admin|user)
    adapter = getattr(request.app.state, "search_embedding_adapter", None)
    if adapter is None:
        adapter = NullEmbeddingAdapter()
    system = session.get(SystemSettings, "default")
    llm_enabled = system.llm_enabled if system is not None else app_settings.llm_enabled
    provider = system.llm_provider if system is not None else app_settings.llm_provider
    llm_adapter = make_llm_adapter(
        provider=provider,
        transport=getattr(request.app.state, "llm_transport", None),
        api_key=getattr(request.app.state, "llm_api_key", None),
        enabled=llm_enabled,
    )
    try:
        result = run_query(
            session=session,
            adapter=adapter,
            question=payload.question,
            filters=payload.filters,
            mode=payload.mode,
            llm_adapter=llm_adapter,
            external_llm_consent=payload.external_llm_consent,
            llm_enabled=llm_enabled,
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
                chunk_index=item.chunk_index,
                snippet=item.snippet,
                citation=citation_label(item),
            )
            for item in result.citations
        ],
    )
