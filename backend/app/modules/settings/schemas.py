from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

LlmProvider = Literal["disabled", "gemini", "openai", "deepseek"]
MAX_QUOTA_MB = ((2**63) - 1) // (1024 * 1024)


class StrictSettingsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SystemSettingsResponse(StrictSettingsSchema):
    storage_path: str
    quota_mb: int
    semantic_enabled: bool
    llm_enabled: bool
    llm_provider: LlmProvider
    used_bytes: int
    quota_bytes: int
    usage_ratio: float
    warning_active: bool
    disk_free_bytes: int
    reserve_bytes: int


class QuotaResponse(StrictSettingsSchema):
    """Vista estrecha de cuota para `admin` y `user` (sin rutas ni disco)."""

    used_bytes: int
    quota_bytes: int
    used_mb: float
    quota_mb: int
    usage_ratio: float
    alert_threshold: float
    blocked: bool


class SystemSettingsPatch(StrictSettingsSchema):
    storage_path: str | None = Field(default=None, min_length=1, max_length=1024)
    quota_mb: int | None = Field(default=None, ge=512, le=MAX_QUOTA_MB)
    semantic_enabled: bool | None = None
    llm_enabled: bool | None = None
    llm_provider: LlmProvider | None = None


class BackupResponse(StrictSettingsSchema):
    backup_id: str
    artifact_name: str
    size_bytes: int
    sha256: str
    objects_checked: int
    integrity_verified: bool
    retained: Literal[True] = True


class BackupArtifact(StrictSettingsSchema):
    """Entrada pública de ``.backups/``: sin rutas absolutas del host."""

    filename: str
    created_at: datetime
    size_bytes: int


class BackupListResponse(StrictSettingsSchema):
    backups: list[BackupArtifact]


class RestoreResponse(StrictSettingsSchema):
    restored_documents: int
    restored_receipts: int
    pre_restore_backup: str | None


UpdateStatusValue = Literal["applied", "restarting", "failed"]


class UpdateStatusResponse(StrictSettingsSchema):
    current_version: str
    update_supported: bool
    last_update_status: UpdateStatusValue | None


class UpdateInspectionResponse(StrictSettingsSchema):
    valid: bool
    current_version: str
    target_version: str
    file_count: int
    total_bytes: int
    sha256_verified: bool
    is_same_version: bool
    is_downgrade: bool


class UpdateApplyResponse(StrictSettingsSchema):
    status: Literal["applied", "restarting"]
    previous_version: str
    target_version: str
    backup_created: bool
    restart_required: bool
