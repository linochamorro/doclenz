"""Composición de la app de pruebas F01+F02+F03 sin tocar `app/main.py`."""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.embeddings import FastEmbedAdapter
from app.adapters.embeddings.fastembed_adapter import DEFAULT_CACHE_DIR
from app.core.config import Settings
from app.core.config import settings as global_settings
from app.modules.evals import evals_router
from app.modules.ingestion.app_factory import create_f02_app
from app.modules.search.query_routes import query_router
from app.modules.search.routes import search_router
from app.ports import EmbeddingPort


def create_f03_app(
    *,
    settings_override: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
    embedding_adapter: EmbeddingPort | None = None,
    llm_transport: object | None = None,
    llm_api_key: str | None = None,
) -> FastAPI:
    """Combina `create_f02_app()` con el router de búsqueda de F03."""

    application = create_f02_app(
        settings_override=settings_override,
        session_factory=session_factory,
    )
    active_settings = settings_override or global_settings
    configured_cache = getattr(active_settings, "fastembed_cache_path", None)
    cache_dir = (
        configured_cache.strip()
        if isinstance(configured_cache, str) and configured_cache.strip()
        else DEFAULT_CACHE_DIR
    )
    application.state.search_embedding_adapter = (
        embedding_adapter
        if embedding_adapter is not None
        else FastEmbedAdapter(cache_dir=cache_dir)
    )
    application.state.llm_transport = llm_transport
    application.state.llm_api_key = llm_api_key
    application.include_router(search_router, prefix="/api/v1")
    application.include_router(query_router, prefix="/api/v1")
    application.include_router(evals_router, prefix="/api/v1")
    return application
