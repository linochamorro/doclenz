from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Literal, TypedDict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.db.engine import make_engine, make_session_factory
from app.core.config import Settings, settings
from app.modules.auth.routes import router as auth_router
from app.modules.contracts.routes import router as contracts_router
from app.modules.users.routes import router as users_router


class HealthPayload(TypedDict):
    status: Literal["ok"]
    db_backend: Literal["sqlite", "postgres"]
    llm_enabled: bool


def create_app(
    *,
    settings_override: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    active_settings = settings_override or settings

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        if application.state.session_factory is None:
            application.state.engine = make_engine(active_settings.db_url)
            application.state.session_factory = make_session_factory(application.state.engine)
            application.state.owns_engine = True
        yield
        if application.state.owns_engine:
            application.state.engine.dispose()

    application = FastAPI(title="DocLenz API", lifespan=lifespan)
    application.state.settings = active_settings
    application.state.session_factory = session_factory
    application.state.owns_engine = False
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(active_settings.cors_allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    )

    @application.exception_handler(HTTPException)
    async def http_error(_: Request, error: HTTPException) -> JSONResponse:
        detail = error.detail
        code = detail.get("code", "HTTP_ERROR") if isinstance(detail, dict) else "HTTP_ERROR"
        return JSONResponse(status_code=error.status_code, content={"error": {"code": code}})

    @application.middleware("http")
    async def guard_cookie_mutations(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.url.path.startswith("/api/v1/")
            and request.cookies.get("doclenz_session")
            and request.headers.get("authorization") is None
            and request.headers.get("origin") not in active_settings.cors_allowed_origins
        ):
            return JSONResponse(
                status_code=403,
                content={"error": {"code": "ORIGIN_NOT_ALLOWED"}},
            )
        origin = request.headers.get("origin")
        if origin is not None and origin not in active_settings.cors_allowed_origins:
            return JSONResponse(
                status_code=403,
                content={"error": {"code": "ORIGIN_NOT_ALLOWED"}},
            )
        return await call_next(request)

    @application.get("/api/v1/health", response_model=HealthPayload)
    def health() -> HealthPayload:
        return {
            "status": "ok",
            "db_backend": active_settings.db_backend,
            "llm_enabled": active_settings.llm_enabled,
        }

    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(users_router, prefix="/api/v1")
    application.include_router(contracts_router, prefix="/api/v1")
    return application


app = create_app()
