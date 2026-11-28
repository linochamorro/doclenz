from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException, Request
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
from app.modules.settings.backup import (
    BackupBackendUnsupported,
    BackupIntegrityError,
    create_local_backup,
)
from app.modules.settings.schemas import (
    BackupResponse,
    LlmProvider,
    QuotaResponse,
    SystemSettingsPatch,
    SystemSettingsResponse,
)

settings_router = APIRouter(prefix="/settings", tags=["settings"])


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
