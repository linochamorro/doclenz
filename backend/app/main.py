import mimetypes
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, TypedDict
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.db.engine import make_engine, make_session_factory
from app.core.config import Settings, settings
from app.core.dependencies import SESSION_COOKIE
from app.modules.auth.routes import router as auth_router
from app.modules.users.routes import router as users_router

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_NOT_FOUND_BODY: dict[str, str] = {"detail": "Not Found"}
_MEDIA_TYPES = {
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".json": "application/json",
    ".html": "text/html; charset=utf-8",
    ".woff2": "font/woff2",
}


def _resolve_frontend_dist(active_settings: Settings) -> Path | None:
    candidate = (
        Path(active_settings.frontend_dist).expanduser()
        if active_settings.frontend_dist
        else _PROJECT_ROOT / "frontend" / "dist"
    )
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not resolved.is_dir() or not (resolved / "index.html").is_file():
        return None
    return resolved


def _is_backend_owned_path(path: str) -> bool:
    if path == "/api" or path.startswith("/api/"):
        return True
    if path == "/docs" or path.startswith("/docs/"):
        return True
    if path == "/redoc" or path.startswith("/redoc/"):
        return True
    return path == "/openapi.json"


def _media_type(path: Path) -> str:
    mapped = _MEDIA_TYPES.get(path.suffix.lower())
    if mapped is not None:
        return mapped
    guessed, _ = mimetypes.guess_type(path.name)
    return guessed or "application/octet-stream"


def _file_response(path: Path, method: str) -> Response:
    media_type = _media_type(path)
    headers = {"X-Content-Type-Options": "nosniff"}
    if path.name == "index.html":
        headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    if method == "HEAD":
        headers["Content-Length"] = str(path.stat().st_size)
        return Response(status_code=200, media_type=media_type, headers=headers)
    return FileResponse(path, media_type=media_type, headers=headers)


def _frontend_response(dist_root: Path, raw_path: str, method: str) -> Response:
    try:
        decoded = unquote(raw_path)
    except Exception:
        return JSONResponse(status_code=404, content=_NOT_FOUND_BODY)
    if (
        not decoded.startswith("/")
        or decoded.startswith("//")
        or "\x00" in decoded
        or "\\" in decoded
    ):
        return JSONResponse(status_code=404, content=_NOT_FOUND_BODY)
    segments = decoded.split("/")
    if any(segment in {".", ".."} for segment in segments):
        return JSONResponse(status_code=404, content=_NOT_FOUND_BODY)
    parts = [segment for segment in segments if segment]
    index_path = dist_root / "index.html"
    if not parts:
        return _file_response(index_path, method)
    candidate = dist_root.joinpath(*parts)
    resolved: Path | None
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError):
        resolved = None
    if resolved is not None and resolved.is_file() and resolved.is_relative_to(dist_root):
        return _file_response(resolved, method)
    if parts[0].lower() == "assets":
        return JSONResponse(status_code=404, content=_NOT_FOUND_BODY)
    return _file_response(index_path, method)


class HealthPayload(TypedDict):
    status: Literal["ok"]
    db_backend: Literal["sqlite", "postgres"]
    llm_enabled: bool
    version: str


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
        if not isinstance(detail, dict):
            return JSONResponse(
                status_code=error.status_code, content={"error": {"code": "HTTP_ERROR"}}
            )
        code = detail.get("code", "HTTP_ERROR")
        payload: dict[str, object] = {"code": code}
        message = detail.get("message")
        if isinstance(message, dict):
            payload["message"] = message
        return JSONResponse(status_code=error.status_code, content={"error": payload})

    @application.middleware("http")
    async def guard_cookie_mutations(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        api_prefix = active_settings.api_prefix.rstrip("/") + "/"
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.url.path.startswith(api_prefix)
            and request.cookies.get(SESSION_COOKIE)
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

    frontend_dist = _resolve_frontend_dist(active_settings)
    if frontend_dist is not None:

        @application.middleware("http")
        async def serve_frontend_spa(
            request: Request,
            call_next: Callable[[Request], Awaitable[Response]],
        ) -> Response:
            if request.method in {"GET", "HEAD"} and not _is_backend_owned_path(
                request.url.path
            ):
                return _frontend_response(frontend_dist, request.url.path, request.method)
            return await call_next(request)

    @application.get("/api/v1/health", response_model=HealthPayload)
    def health() -> HealthPayload:
        from app.modules.settings.updater import read_app_version

        app_root = (
            Path(active_settings.app_root)
            if active_settings.app_root and active_settings.app_root.strip()
            else _PROJECT_ROOT
        )
        return {
            "status": "ok",
            "db_backend": active_settings.db_backend,
            "llm_enabled": active_settings.llm_enabled,
            "version": read_app_version(app_root),
        }

    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(users_router, prefix="/api/v1")

    base_openapi = application.openapi

    def documented_openapi() -> dict[str, Any]:
        if application.openapi_schema is not None:
            return application.openapi_schema
        schema = base_openapi()
        components = schema.setdefault("components", {})
        components["securitySchemes"] = {
            "bearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "JWT aceptado en el encabezado Authorization.",
            },
            "sessionCookie": {
                "type": "apiKey",
                "in": "cookie",
                "name": "doclenz_session",
                "description": "Cookie de sesión HttpOnly emitida por el inicio de sesión.",
            },
        }
        error_schema = "#" + chr(47) + "components" + chr(47) + "schemas" + chr(47) + "ApiError"
        components.setdefault("schemas", {})["ApiError"] = {
            "type": "object",
            "properties": {
                "error": {
                    "type": "object",
                    "properties": {"code": {"type": "string"}},
                    "required": ["code"],
                }
            },
            "required": ["error"],
        }

        public_operations = {
            ("/api/v1/health", "get"),
            ("/api/v1/auth/login", "post"),
        }
        special_operations = {("/api/v1/auth/logout", "post")}
        security_or: list[dict[str, list[str]]] = [
            {"bearerAuth": []},
            {"sessionCookie": []},
        ]
        error_descriptions = {
            "401": "Credenciales ausentes, inválidas, expiradas o revocadas.",
            "403": "Origen no permitido o permisos insuficientes para la operación.",
            "409": "Conflicto de integridad o invariantes de cuentas.",
            "503": "Autenticación o base de datos no disponible.",
        }

        def add_error(operation: dict[str, Any], status: str, description: str) -> None:
            operation.setdefault("responses", {})[status] = {
                "description": description,
                "content": {
                    "application/json": {
                        "schema": {"$ref": error_schema},
                    }
                },
            }

        for path, path_item in schema.get("paths", {}).items():
            if not isinstance(path_item, dict):
                continue
            for method, operation in path_item.items():
                if method.lower() not in {"get", "post", "patch", "delete"} or not isinstance(
                    operation, dict
                ):
                    continue
                key = (path, method.lower())
                if key in public_operations or key in special_operations:
                    continue
                operation["security"] = security_or
                add_error(operation, "401", error_descriptions["401"])
                add_error(operation, "403", error_descriptions["403"])
                add_error(operation, "503", error_descriptions["503"])
                if key in {
                    ("/api/v1/users", "post"),
                    ("/api/v1/users/{user_id}", "patch"),
                    ("/api/v1/users/{user_id}", "delete"),
                }:
                    add_error(operation, "409", error_descriptions["409"])

        login_operation = schema["paths"]["/api/v1/auth/login"]["post"]
        login_operation.pop("security", None)
        add_error(login_operation, "401", "Credenciales de inicio de sesión inválidas.")
        add_error(login_operation, "403", "Origen no permitido.")
        add_error(login_operation, "503", error_descriptions["503"])

        logout_operation = schema["paths"]["/api/v1/auth/logout"]["post"]
        logout_operation["security"] = [{}, *security_or]
        add_error(logout_operation, "403", "Origen no permitido para una solicitud con cookie.")

        login_success = login_operation["responses"].get("200")
        if isinstance(login_success, dict):
            login_success.setdefault("headers", {})["Set-Cookie"] = {
                "description": (
                    "Cookie HttpOnly; SameSite=Lax; Path=/api/v1; Secure si la solicitud usa HTTPS."
                ),
                "schema": {"type": "string"},
            }
        application.openapi_schema = schema
        return schema

    application.openapi = documented_openapi  # type: ignore[method-assign]
    return application


def _build_full_app() -> FastAPI:
    """Compone la API v1 completa reutilizando los factories de F02 y F03.

    La importación es diferida para romper el ciclo
    ``app.main`` → ``app.modules.search.app_factory`` → ``app.main.create_app``:
    ``create_app`` ya está definida cuando ``__getattr__`` invoca esta función.
    """
    from app.modules.search.app_factory import create_f03_app

    return create_f03_app()


if TYPE_CHECKING:  # pragma: no cover -- solo para el analizador de tipos
    app: FastAPI


def __getattr__(name: str) -> Any:
    """Construye la app global bajo demanda, cuando todos los módulos ya cargaron.

    Los factories de F02/F03 importan ``create_app`` desde este módulo; si la app
    se construyera al importar ``app.main`` y el punto de entrada fuera
    ``app.modules.ingestion.app_factory``, el ciclo dejaría ``create_f02_app`` a
    medio definir. Diferir la construcción hasta el primer acceso a ``app``
    garantiza una única app real sin duplicar la lógica de los factories.
    """
    if name != "app":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    application = _build_full_app()
    globals()["app"] = application
    return application
