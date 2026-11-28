"""Pure storage quota decisions."""

from dataclasses import dataclass

MIN_QUOTA_BYTES = 512 * 1024 * 1024
MAX_FILE_BYTES = 50 * 1024 * 1024
SYSTEM_FREE_RESERVE_BYTES = 2 * 1024 * 1024 * 1024
WARNING_THRESHOLD = 0.85
WARNING_PERCENT = 85
BYTES_PER_MIB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class StorageDecision:
    allowed: bool
    warning: bool
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class QuotaSnapshot:
    """Vista estrecha de cuota apta para `admin` y `user`.

    ``warning`` y ``blocked`` se calculan con aritmética entera:
    ``used * 100 >= quota * WARNING_PERCENT`` y ``used >= quota``.
    """

    used_bytes: int
    quota_bytes: int
    used_mb: float
    quota_mb: int
    usage_ratio: float
    alert_threshold: float
    warning: bool
    blocked: bool


def quota_snapshot(*, used_bytes: int, quota_bytes: int) -> QuotaSnapshot:
    """Construye la vista de cuota sin `float` en las decisiones de umbral."""

    if (
        isinstance(used_bytes, bool)
        or isinstance(quota_bytes, bool)
        or not isinstance(used_bytes, int)
        or not isinstance(quota_bytes, int)
        or used_bytes < 0
        or quota_bytes < 1
    ):
        raise ValueError("quota measurements must be non-negative integers")
    return QuotaSnapshot(
        used_bytes=used_bytes,
        quota_bytes=quota_bytes,
        used_mb=round(used_bytes / BYTES_PER_MIB, 1),
        quota_mb=quota_bytes // BYTES_PER_MIB,
        usage_ratio=used_bytes / quota_bytes,
        alert_threshold=WARNING_THRESHOLD,
        warning=used_bytes * 100 >= quota_bytes * WARNING_PERCENT,
        blocked=used_bytes >= quota_bytes,
    )


def validate_quota(quota_bytes: int) -> int:
    if isinstance(quota_bytes, bool) or not isinstance(quota_bytes, int):
        raise ValueError("quota must be an integer byte count")
    if quota_bytes < MIN_QUOTA_BYTES:
        raise ValueError("quota is below the 512 MiB minimum")
    return quota_bytes


def assess_storage(
    *, quota_bytes: int, used_bytes: int, incoming_bytes: int, disk_free_bytes: int
) -> StorageDecision:
    try:
        validate_quota(quota_bytes)
    except ValueError:
        return StorageDecision(False, False, "INVALID_QUOTA")
    numbers = (used_bytes, incoming_bytes, disk_free_bytes)
    if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 for value in numbers):
        return StorageDecision(False, False, "INVALID_STORAGE_MEASUREMENT")
    if incoming_bytes > MAX_FILE_BYTES:
        return StorageDecision(False, False, "FILE_TOO_LARGE")
    projected_usage = used_bytes + incoming_bytes
    if projected_usage > quota_bytes:
        return StorageDecision(False, False, "STORAGE_QUOTA_EXCEEDED")
    if disk_free_bytes - incoming_bytes < SYSTEM_FREE_RESERVE_BYTES:
        return StorageDecision(False, False, "DISK_RESERVE_PROTECTED")
    return StorageDecision(
        True,
        projected_usage * 100 >= quota_bytes * WARNING_PERCENT,
    )
