from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Annotated, cast
from uuid import uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.db.models import Document, SystemSettings, User
from app.adapters.storage.local_quota import (
    MIN_QUOTA_BYTES,
    DiskReserveProtected,
    LocalQuotaStorageAdapter,
    StorageMetricsError,
    StoragePathError,
)
from app.core.config import Settings
from app.core.dependencies import (
    current_user,
    database_session,
    request_settings,
    require_admin,
    require_cookie_write_origin,
)
from app.domain.quota import BYTES_PER_MIB, quota_snapshot
from app.modules.settings import updater
from app.modules.settings.backup import (
    MAX_RESTORE_ARCHIVE_BYTES,
    BackupBackendUnsupported,
    BackupIntegrityError,
    BackupNameError,
    RestoreError,
    create_local_backup,
    list_local_backups,
    resolve_backup_artifact,
    restore_local_backup,
)
from app.modules.settings.schemas import (
    BackupArtifact,
    BackupListResponse,
    BackupResponse,
    LlmProvider,
    QuotaResponse,
    RestoreResponse,
    SystemSettingsPatch,
    SystemSettingsResponse,
    UpdateApplyResponse,
    UpdateInspectionResponse,
    UpdateStatusResponse,
)

settings_router = APIRouter(prefix="/settings", tags=["settings"])

_BACKUP_DELETE_PATH = "/backups" + "/{filename}"
_UPDATE_STATUS_PATH = "/update" + "/status"
_UPDATE_INSPECT_PATH = "/update" + "/inspect"
_UPDATE_APPLY_PATH = "/update" + "/apply"


def _update_app_root(request: Request, app_settings: Settings) -> Path:
    override = getattr(request.app.state, "update_app_root", None)
    if override is not None and str(override).strip():
        return Path(str(override))
    if app_settings.app_root:
        return Path(app_settings.app_root)
    return updater.PROJECT_ROOT


def _load_system_settings(session: Session, app_settings: Settings) -> SystemSettings:
    row = session.get(SystemSettings, "default")
    if row is None:
        row = SystemSettings(
            id="default",
            storage_path=app_settings.storage_path,
            quota_bytes=app_settings.storage_quota_mb * 1024 * 1024,
            llm_enabled=app_settings.llm_enabled,
            llm_provider=app_settings.llm_provider,
            semantic_enabled=True,
        )
        session.add(row)
        session.commit()
        session.refresh(row)
    return row


def _storage_adapter(row: SystemSettings) -> LocalQuotaStorageAdapter:
    try:
        return LocalQuotaStorageAdapter(row.storage_path, quota_bytes=row.quota_bytes)
    except StoragePathError as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_STORAGE_PATH"}) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail={"code": "INVALID_STORAGE_QUOTA"}) from error


def _settings_response(
    row: SystemSettings, adapter: LocalQuotaStorageAdapter
) -> SystemSettingsResponse:
    try:
        metrics = adapter.metrics()
    except (StorageMetricsError, StoragePathError) as error:
        raise HTTPException(
            status_code=503, detail={"code": "STORAGE_METRICS_UNAVAILABLE"}
        ) from error
    except DiskReserveProtected as error:
        raise HTTPException(status_code=503, detail={"code": "DISK_SPACE_UNAVAILABLE"}) from error
    return SystemSettingsResponse(
        storage_path=str(adapter.root),
        quota_mb=row.quota_bytes // (1024 * 1024),
        semantic_enabled=row.semantic_enabled,
        llm_enabled=row.llm_enabled,
        llm_provider=cast(LlmProvider, row.llm_provider),
        used_bytes=metrics.used_bytes,
        quota_bytes=metrics.quota_bytes,
        usage_ratio=metrics.usage_ratio,
        warning_active=metrics.warning_active,
        disk_free_bytes=metrics.disk_free_bytes,
        reserve_bytes=metrics.reserve_bytes,
    )


@settings_router.get("/system", response_model=SystemSettingsResponse)
def get_system_settings(
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> SystemSettingsResponse:
    row = _load_system_settings(session, app_settings)
    return _settings_response(row, _storage_adapter(row))


@settings_router.get("/quota", response_model=QuotaResponse)
def get_storage_quota(
    _: Annotated[User, Depends(current_user)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> QuotaResponse:
    """Cuota real de solo lectura para `admin` y `user`, sin config sensible."""

    row = session.get(SystemSettings, "default")
    storage_path = row.storage_path if row is not None else app_settings.storage_path
    quota_bytes = (
        row.quota_bytes
        if row is not None
        else app_settings.storage_quota_mb * BYTES_PER_MIB
    )
    try:
        metrics = LocalQuotaStorageAdapter(
            storage_path, quota_bytes=quota_bytes
        ).metrics()
    except (StorageMetricsError, StoragePathError, DiskReserveProtected, ValueError) as error:
        raise HTTPException(
            status_code=503, detail={"code": "STORAGE_METRICS_UNAVAILABLE"}
        ) from error
    snapshot = quota_snapshot(
        used_bytes=metrics.used_bytes, quota_bytes=metrics.quota_bytes
    )
    return QuotaResponse(
        used_bytes=snapshot.used_bytes,
        quota_bytes=snapshot.quota_bytes,
        used_mb=snapshot.used_mb,
        quota_mb=snapshot.quota_mb,
        usage_ratio=snapshot.usage_ratio,
        alert_threshold=snapshot.alert_threshold,
        blocked=snapshot.blocked,
    )


@settings_router.patch("/system", response_model=SystemSettingsResponse)
def patch_system_settings(
    payload: SystemSettingsPatch,
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> SystemSettingsResponse:
    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return _settings_response(row, _storage_adapter(row))
    if "storage_path" in payload.model_fields_set and payload.storage_path is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_STORAGE_PATH"})
    if "quota_mb" in payload.model_fields_set and payload.quota_mb is None:
        raise HTTPException(status_code=422, detail={"code": "INVALID_STORAGE_QUOTA"})

    current_adapter = _storage_adapter(row)
    try:
        current_metrics = current_adapter.metrics()
    except (StorageMetricsError, StoragePathError, DiskReserveProtected) as error:
        raise HTTPException(
            status_code=503, detail={"code": "STORAGE_METRICS_UNAVAILABLE"}
        ) from error

    new_quota_bytes = row.quota_bytes
    if payload.quota_mb is not None:
        new_quota_bytes = payload.quota_mb * 1024 * 1024
        if new_quota_bytes < MIN_QUOTA_BYTES:
            raise HTTPException(status_code=422, detail={"code": "INVALID_STORAGE_QUOTA"})
        if new_quota_bytes < current_metrics.used_bytes:
            raise HTTPException(status_code=409, detail={"code": "STORAGE_QUOTA_BELOW_USAGE"})

    target_path = payload.storage_path if payload.storage_path is not None else row.storage_path
    try:
        target_adapter = LocalQuotaStorageAdapter(target_path, quota_bytes=new_quota_bytes)
    except StoragePathError as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_STORAGE_PATH"}) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail={"code": "INVALID_STORAGE_QUOTA"}) from error

    if target_adapter.root != current_adapter.root:
        documents = session.scalars(select(Document).order_by(Document.id)).all()
        for document in documents:
            try:
                target_adapter.verify_object(
                    document.storage_rel_path,
                    document.sha256,
                    document.size_bytes,
                )
            except (FileNotFoundError, OSError, StoragePathError) as error:
                raise HTTPException(
                    status_code=409,
                    detail={"code": "STORAGE_PATH_CHANGE_REQUIRES_COPY"},
                ) from error

    row.storage_path = str(target_adapter.root)
    row.quota_bytes = new_quota_bytes
    if payload.semantic_enabled is not None:
        row.semantic_enabled = payload.semantic_enabled
    if payload.llm_enabled is not None:
        row.llm_enabled = payload.llm_enabled
    if payload.llm_provider is not None:
        row.llm_provider = payload.llm_provider
    session.commit()
    session.refresh(row)
    return _settings_response(row, target_adapter)


@settings_router.post("/backup", response_model=BackupResponse)
def backup_system_data(
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> BackupResponse:
    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    adapter = _storage_adapter(row)
    try:
        result = create_local_backup(session, adapter)
    except BackupIntegrityError as error:
        raise HTTPException(status_code=409, detail={"code": "BACKUP_INTEGRITY_FAILED"}) from error
    except BackupBackendUnsupported as error:
        raise HTTPException(
            status_code=501, detail={"code": "BACKUP_BACKEND_UNSUPPORTED"}
        ) from error
    except DiskReserveProtected as error:
        raise HTTPException(status_code=413, detail={"code": "DISK_RESERVE_PROTECTED"}) from error
    except StoragePathError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    return BackupResponse(**result)


@settings_router.get("/backups", response_model=BackupListResponse)
def list_backups(
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> BackupListResponse:
    """Lista los respaldos locales retenidos sin exponer rutas del host."""

    row = _load_system_settings(session, app_settings)
    adapter = _storage_adapter(row)
    try:
        items = list_local_backups(adapter)
    except StoragePathError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    return BackupListResponse(backups=[BackupArtifact(**item) for item in items])


@settings_router.delete(
    _BACKUP_DELETE_PATH,
    status_code=204,
    response_class=Response,
    operation_id="delete_backup",
    responses={
        404: {"description": "Respaldo inexistente."},
        422: {"description": "Nombre de respaldo inválido."},
        500: {"description": "No se pudo eliminar el respaldo."},
        503: {"description": "Almacenamiento no disponible."},
    },
)
def delete_backup(
    filename: str,
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> Response:
    """Elimina un respaldo local existente validando estrictamente su nombre."""

    require_cookie_write_origin(request, app_settings)
    row = _load_system_settings(session, app_settings)
    adapter = _storage_adapter(row)
    try:
        with adapter._lock:
            artifact = resolve_backup_artifact(adapter, filename)
            artifact.unlink()
    except BackupNameError as error:
        raise HTTPException(
            status_code=422, detail={"code": "INVALID_BACKUP_NAME"}
        ) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail={"code": "BACKUP_NOT_FOUND"}) from error
    except StoragePathError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    except OSError as error:
        raise HTTPException(
            status_code=500, detail={"code": "BACKUP_DELETE_FAILED"}
        ) from error
    return Response(status_code=204)


@settings_router.get("/backups/{filename}/download")
def download_backup(
    filename: str,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> FileResponse:
    """Descarga un respaldo existente validando estrictamente su nombre."""

    row = _load_system_settings(session, app_settings)
    adapter = _storage_adapter(row)
    try:
        artifact = resolve_backup_artifact(adapter, filename)
    except BackupNameError as error:
        raise HTTPException(status_code=422, detail={"code": "BACKUP_NAME_INVALID"}) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail={"code": "BACKUP_NOT_FOUND"}) from error
    except StoragePathError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    return FileResponse(
        artifact,
        media_type="application/zip",
        filename=filename,
        headers={"X-Content-Type-Options": "nosniff"},
    )


async def _stage_restore_upload(
    upload: UploadFile, storage: LocalQuotaStorageAdapter
) -> tuple[Path, Path]:
    directory = storage.root / f".restore-upload-{uuid4().hex}"
    try:
        storage._verify_root()
        os.mkdir(directory, 0o700)
        target = directory / "upload.zip"
        flags = (
            os.O_CREAT
            | os.O_EXCL
            | os.O_WRONLY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_BINARY", 0)
        )
        descriptor = os.open(target, flags, 0o600)
    except OSError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    total = 0
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as output:
            while chunk := await upload.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_RESTORE_ARCHIVE_BYTES:
                    raise RestoreError("RESTORE_ZIP_BOMB")
                output.write(chunk)
            output.flush()
            os.fsync(descriptor)
    except Exception:
        os.close(descriptor)
        shutil.rmtree(directory, ignore_errors=True)
        raise
    os.close(descriptor)
    if total == 0:
        shutil.rmtree(directory, ignore_errors=True)
        raise RestoreError("RESTORE_INVALID_ZIP")
    return target, directory


@settings_router.post("/restore", response_model=RestoreResponse)
async def restore_backup(
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
    file: Annotated[UploadFile | None, File()] = None,
    backup_name: Annotated[str | None, Form()] = None,
) -> RestoreResponse:
    """Restaura un respaldo completo con validación previa y respaldo preventivo."""

    require_cookie_write_origin(request, app_settings)
    if (file is None) == (backup_name is None):
        raise HTTPException(status_code=422, detail={"code": "RESTORE_INVALID_REQUEST"})
    row = _load_system_settings(session, app_settings)
    adapter = _storage_adapter(row)
    upload_directory: Path | None = None
    try:
        if backup_name is not None:
            try:
                archive_path = resolve_backup_artifact(adapter, backup_name)
            except BackupNameError as error:
                raise HTTPException(
                    status_code=422, detail={"code": "RESTORE_INVALID_REQUEST"}
                ) from error
            except FileNotFoundError as error:
                raise HTTPException(
                    status_code=404, detail={"code": "BACKUP_NOT_FOUND"}
                ) from error
        else:
            assert file is not None
            archive_path, upload_directory = await _stage_restore_upload(file, adapter)
        result = restore_local_backup(session, adapter, archive_path)
    except RestoreError as error:
        raise HTTPException(status_code=error.status_code, detail={"code": error.code}) from error
    except BackupIntegrityError as error:
        raise HTTPException(status_code=409, detail={"code": "BACKUP_INTEGRITY_FAILED"}) from error
    except BackupBackendUnsupported as error:
        raise HTTPException(
            status_code=501, detail={"code": "BACKUP_BACKEND_UNSUPPORTED"}
        ) from error
    except DiskReserveProtected as error:
        raise HTTPException(status_code=413, detail={"code": "DISK_RESERVE_PROTECTED"}) from error
    except StoragePathError as error:
        raise HTTPException(status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}) from error
    finally:
        if file is not None:
            try:
                await file.close()
            except Exception:
                pass
        if upload_directory is not None:
            shutil.rmtree(upload_directory, ignore_errors=True)
    return RestoreResponse(**result)


async def _stage_update_upload(upload: UploadFile, target: Path) -> None:
    try:
        flags = (
            os.O_CREAT
            | os.O_EXCL
            | os.O_WRONLY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_BINARY", 0)
        )
        descriptor = os.open(target, flags, 0o600)
    except OSError as error:
        raise updater.UpdateError("UPDATE_APPLY_FAILED", status_code=500) from error
    total = 0
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as output:
            while chunk := await upload.read(1024 * 1024):
                total += len(chunk)
                if total > updater.MAX_UPDATE_ARCHIVE_BYTES:
                    raise updater.UpdateError("UPDATE_TOO_LARGE")
                output.write(chunk)
            output.flush()
            os.fsync(descriptor)
    except Exception:
        os.close(descriptor)
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    os.close(descriptor)
    if total == 0:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        raise updater.UpdateError("INVALID_UPDATE_ARCHIVE")


@settings_router.get(
    _UPDATE_STATUS_PATH,
    response_model=UpdateStatusResponse,
    operation_id="get_update_status",
)
def get_update_status(
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    app_settings: Annotated[Settings, Depends(request_settings)],
) -> UpdateStatusResponse:
    """Estado de actualización local visible solo para `admin`."""

    app_root = _update_app_root(request, app_settings)
    supported = app_root.is_dir() and os.access(app_root, os.W_OK)
    return UpdateStatusResponse(
        current_version=updater.read_app_version(app_root),
        update_supported=supported,
        last_update_status=updater.read_update_status(app_root),
    )


@settings_router.post(
    _UPDATE_INSPECT_PATH,
    response_model=UpdateInspectionResponse,
    operation_id="inspect_update",
    responses={
        422: {"description": "Archivo de actualización inválido o inseguro."},
        500: {"description": "No se pudo preparar la inspección."},
    },
)
async def inspect_update(
    request: Request,
    _: Annotated[User, Depends(require_admin)],
    app_settings: Annotated[Settings, Depends(request_settings)],
    file: Annotated[UploadFile, File()],
) -> UpdateInspectionResponse:
    """Inspecciona un ZIP de actualización sin modificar la instalación."""

    require_cookie_write_origin(request, app_settings)
    app_root = _update_app_root(request, app_settings)
    job_dir: Path | None = None
    try:
        try:
            _job_id, job_dir = updater.prepare_update_job(app_root)
            archive_path = job_dir / "archive.zip"
            await _stage_update_upload(file, archive_path)
            validated = updater.validate_update_archive(
                archive_path,
                current_version=updater.read_app_version(app_root),
            )
        except updater.UpdateError as error:
            raise HTTPException(
                status_code=error.status_code, detail={"code": error.code}
            ) from error
        return UpdateInspectionResponse(
            valid=True,
            current_version=validated.current_version,
            target_version=validated.target_version,
            file_count=validated.file_count,
            total_bytes=validated.total_bytes,
            sha256_verified=True,
            is_same_version=validated.is_same_version,
            is_downgrade=validated.is_downgrade,
        )
    finally:
        try:
            await file.close()
        except Exception:
            pass
        if job_dir is not None:
            updater.cleanup_update_job(job_dir)


@settings_router.post(
    _UPDATE_APPLY_PATH,
    response_model=UpdateApplyResponse,
    operation_id="apply_update",
    responses={
        422: {"description": "Actualización inválida o confirmación ausente."},
        500: {"description": "No se pudo aplicar la actualización; se revirtió."},
    },
)
async def apply_update(
    request: Request,
    background_tasks: BackgroundTasks,
    _: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(database_session)],
    app_settings: Annotated[Settings, Depends(request_settings)],
    file: Annotated[UploadFile, File()],
    confirm: Annotated[bool, Form()] = False,
) -> UpdateApplyResponse:
    """Aplica una actualización ZIP verificada con respaldo preventivo y rollback."""

    require_cookie_write_origin(request, app_settings)
    job_dir: Path | None = None
    keep_job = False
    try:
        if not confirm:
            raise HTTPException(
                status_code=422, detail={"code": "UPDATE_CONFIRMATION_REQUIRED"}
            )
        app_root = _update_app_root(request, app_settings)
        try:
            _job_id, job_dir = updater.prepare_update_job(app_root)
            archive_path = job_dir / "archive.zip"
            await _stage_update_upload(file, archive_path)
            row = _load_system_settings(session, app_settings)
            adapter = _storage_adapter(row)
            outcome = updater.apply_update_archive(
                app_root=app_root,
                job_dir=job_dir,
                archive_path=archive_path,
                current_version=updater.read_app_version(app_root),
                session=session,
                storage=adapter,
                managed=updater.managed_restart_enabled(app_settings.managed_restart),
                port=app_settings.port,
            )
        except updater.UpdateError as error:
            raise HTTPException(
                status_code=error.status_code, detail={"code": error.code}
            ) from error
        except BackupIntegrityError as error:
            raise HTTPException(
                status_code=409, detail={"code": "BACKUP_INTEGRITY_FAILED"}
            ) from error
        except BackupBackendUnsupported as error:
            raise HTTPException(
                status_code=501, detail={"code": "BACKUP_BACKEND_UNSUPPORTED"}
            ) from error
        except DiskReserveProtected as error:
            raise HTTPException(
                status_code=413, detail={"code": "DISK_RESERVE_PROTECTED"}
            ) from error
        except StoragePathError as error:
            raise HTTPException(
                status_code=503, detail={"code": "STORAGE_UNAVAILABLE"}
            ) from error
        except HTTPException:
            raise
        except Exception as error:
            updater.record_update_status(app_root, "failed")
            raise HTTPException(
                status_code=500, detail={"code": "UPDATE_APPLY_FAILED"}
            ) from error
        if outcome.status == "restarting":
            keep_job = True
            if updater.running_under_uvicorn():
                background_tasks.add_task(updater.schedule_process_shutdown)
        return UpdateApplyResponse(
            status=outcome.status,
            previous_version=outcome.previous_version,
            target_version=outcome.target_version,
            backup_created=outcome.backup_created,
            restart_required=outcome.restart_required,
        )
    finally:
        try:
            await file.close()
        except Exception:
            pass
        if job_dir is not None and not keep_job:
            updater.cleanup_update_job(job_dir)
