"""Pure storage quota decisions."""

from dataclasses import dataclass

MIN_QUOTA_BYTES = 512 * 1024 * 1024
MAX_FILE_BYTES = 50 * 1024 * 1024
SYSTEM_FREE_RESERVE_BYTES = 2 * 1024 * 1024 * 1024
WARNING_THRESHOLD = 0.85


@dataclass(frozen=True, slots=True)
class StorageDecision:
    allowed: bool
    warning: bool
    reason: str | None = None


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
        projected_usage * 100 >= quota_bytes * 85,
    )
