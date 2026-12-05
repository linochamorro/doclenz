from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.main import create_app
from app.modules.ingestion.routes import ingestion_router
from app.modules.profiles.routes import profiles_router
from app.modules.receipts import receipts_router
from app.modules.settings import settings_router
from app.modules.system import system_router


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
    application.include_router(settings_router, prefix="/api/v1")
    application.include_router(system_router, prefix="/api/v1")
    return application
