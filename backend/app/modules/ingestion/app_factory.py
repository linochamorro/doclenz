from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.main import create_app
from app.modules.ingestion.routes import delete_document, ingestion_router
from app.modules.profiles.routes import profiles_router
from app.modules.receipts import receipts_router
from app.modules.settings import settings_router


def _install_f02_delete_precedence(application: FastAPI) -> None:
    """Add the F02 delete operation as the first public route for its exact path."""
    path = "/api/v1/documents/{document_id}"
    application.add_api_route(
        path,
        delete_document,
        methods=["DELETE"],
        status_code=204,
        include_in_schema=False,
    )
    route = application.router.routes.pop()
    if getattr(route, "path", None) != path or "DELETE" not in getattr(route, "methods", set()):
        raise RuntimeError("F02 delete route registration could not be verified")
    application.router.routes.insert(0, route)


def create_f02_app(
    *,
    settings_override: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    application = create_app(
        settings_override=settings_override,
        session_factory=session_factory,
    )
    application.include_router(ingestion_router, prefix="/api/v1")
    application.include_router(profiles_router, prefix="/api/v1")
    application.include_router(receipts_router, prefix="/api/v1")
    _install_f02_delete_precedence(application)
    application.include_router(settings_router, prefix="/api/v1")
    return application
