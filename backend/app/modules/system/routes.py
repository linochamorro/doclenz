"""Endpoint local para abrir el diálogo nativo de carpeta (`CA-02`)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from starlette.concurrency import run_in_threadpool

from app.adapters.db.models import User
from app.core.config import Settings
from app.core.dependencies import (
    current_user,
    request_settings,
    require_cookie_write_origin,
)
from app.modules.ingestion.path_policy import (
    FolderPathError,
    FolderPathPolicy,
    register_picked_root,
)
from app.modules.system.native_picker import (
    native_picker_available,
    run_native_folder_picker,
)
from app.modules.system.schemas import PickFolderResponse

system_router = APIRouter(prefix="/system", tags=["system"])

_LOOPBACK_HOSTS = frozenset(
    {"127.0.0.1", "::1", "localhost", "::ffff:127.0.0.1"}
)


def _is_local_request(request: Request) -> bool:
    client = request.client
    return client is not None and client.host in _LOOPBACK_HOSTS


def _native_picker_available(settings: Settings) -> bool:
    """Punto de corte estable para pruebas de entornos headless/CI."""

    return native_picker_available(settings)


@system_router.post("/pick-folder", response_model=PickFolderResponse)
async def pick_folder(
    request: Request,
    _user: Annotated[User, Depends(current_user)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> PickFolderResponse:
    """Abre el selector solo en local con escritorio; degrada sin error 500."""

    require_cookie_write_origin(request, app_settings)
    if not _is_local_request(request) or not _native_picker_available(app_settings):
        return PickFolderResponse(supported=False, cancelled=False, folder_path=None)
    try:
        folder_path = await run_in_threadpool(run_native_folder_picker)
    except Exception:
        # Nunca se registra ni devuelve el detalle de la excepción original.
        return PickFolderResponse(supported=False, cancelled=False, folder_path=None)
    if folder_path is None:
        return PickFolderResponse(supported=True, cancelled=True, folder_path=None)
    try:
        resolved = register_picked_root(folder_path)
    except FolderPathError:
        # Una selección inválida (raíz de disco, UNC, protegida o enlace) no se
        # autoriza y nunca produce un 500.
        return PickFolderResponse(supported=True, cancelled=False, folder_path=None)
    policy: FolderPathPolicy | None = getattr(request.app.state, "import_folder_policy", None)
    if policy is not None and not policy.contains(resolved):
        request.app.state.import_folder_policy = FolderPathPolicy(
            allowed_roots=(*policy.allowed_roots, resolved)
        )
    return PickFolderResponse(
        supported=True, cancelled=False, folder_path=folder_path
    )


__all__ = ["system_router"]
