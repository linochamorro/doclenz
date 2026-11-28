"""Pruebas unitarias del cálculo de cuota con aritmética entera (A07/C-07)."""

from __future__ import annotations

import pytest

from app.domain.quota import WARNING_THRESHOLD, assess_storage, quota_snapshot

_MIB = 1024 * 1024
_QUOTA = 1000 * _MIB


def test_quota_snapshot_reports_zero_usage() -> None:
    snapshot = quota_snapshot(used_bytes=0, quota_bytes=_QUOTA)

    assert snapshot.warning is False
    assert snapshot.blocked is False
    assert snapshot.used_mb == 0.0
    assert snapshot.quota_mb == 1000
    assert snapshot.usage_ratio == 0.0
    assert snapshot.alert_threshold == WARNING_THRESHOLD


@pytest.mark.parametrize(
    ("used_bytes", "warning", "blocked"),
    [
        (int(_QUOTA * 0.8499), False, False),
        (_QUOTA * 85 // 100, True, False),
        (int(_QUOTA * 0.999), True, False),
        (_QUOTA, True, True),
        (_QUOTA + 1, True, True),
    ],
)
def test_quota_thresholds_use_integer_arithmetic(
    used_bytes: int, warning: bool, blocked: bool
) -> None:
    snapshot = quota_snapshot(used_bytes=used_bytes, quota_bytes=_QUOTA)

    assert snapshot.warning is warning
    assert snapshot.blocked is blocked


def test_quota_used_mb_rounds_to_one_decimal() -> None:
    snapshot = quota_snapshot(used_bytes=int(1.25 * _MIB), quota_bytes=_QUOTA)

    assert snapshot.used_mb == 1.2


def test_assess_storage_and_quota_snapshot_share_the_warning_threshold() -> None:
    used = _QUOTA * 85 // 100
    decision = assess_storage(
        quota_bytes=_QUOTA,
        used_bytes=used,
        incoming_bytes=0,
        disk_free_bytes=10 * 1024 * _MIB,
    )
    snapshot = quota_snapshot(used_bytes=used, quota_bytes=_QUOTA)

    assert decision.warning is True
    assert snapshot.warning is True


def test_quota_snapshot_rejects_invalid_measurements() -> None:
    with pytest.raises(ValueError):
        quota_snapshot(used_bytes=-1, quota_bytes=_QUOTA)
    with pytest.raises(ValueError):
        quota_snapshot(used_bytes=0, quota_bytes=0)
