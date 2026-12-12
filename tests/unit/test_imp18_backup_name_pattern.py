"""IMP18-T01 (`CA-03`): patrón de nombres `doclenz-backup-AAAAMMDD-XX.zip`.

La compatibilidad con el identificador UUID histórico debe mantenerse intacta,
mientras el respaldo preventivo interno (`.pre-restore-<hex>.zip`) queda fuera
del patrón público.
"""

from __future__ import annotations

import re
from datetime import datetime

import pytest
from app.modules.settings import backup as backup_module

DATED_NAME = re.compile(r"^doclenz-backup-\d{8}-\d{2,}\.zip$")
LEGACY_NAME = re.compile(r"^doclenz-backup-[0-9a-f]{32}\.zip$")


@pytest.mark.parametrize(
    "filename",
    [
        "doclenz-backup-20261211-01.zip",
        "doclenz-backup-20261211-02.zip",
        "doclenz-backup-20261211-10.zip",
        "doclenz-backup-20261211-99.zip",
        "doclenz-backup-20261211-100.zip",
        "doclenz-backup-0123456789abcdef0123456789abcdef.zip",
        "doclenz-backup-00000000000000000000000000000000.zip",
    ],
)
def test_backup_name_pattern_accepts_dated_and_legacy_names(filename: str) -> None:
    assert backup_module.BACKUP_NAME_PATTERN.fullmatch(filename)


@pytest.mark.parametrize(
    "filename",
    [
        "doclenz-backup-20261211-1.zip",
        "doclenz-backup-2026-12-11-01.zip",
        "doclenz-backup-20261211-01.ZIP",
        "doclenz-backup-0123456789ABCDEF0123456789ABCDEF.zip",
        "doclenz-backup-0123456789abcdef0123456789abcde.zip",
        ".pre-restore-0123456789abcdef0123456789abcdef.zip",
        ".pre-restore-20261211-01.zip",
        ".doclenz-backup-20261211-01.zip.part",
        "doclenz-backup-20261211-01.zip.part",
        "../doclenz-backup-20261211-01.zip",
        "doclenz-backup-20261211-01.zip/../x.zip",
        "",
    ],
)
def test_backup_name_pattern_rejects_internal_or_malformed_names(filename: str) -> None:
    assert not backup_module.BACKUP_NAME_PATTERN.fullmatch(filename)


def test_dated_and_legacy_patterns_do_not_overlap() -> None:
    assert DATED_NAME.fullmatch("doclenz-backup-20261211-01.zip")
    assert not LEGACY_NAME.fullmatch("doclenz-backup-20261211-01.zip")
    assert LEGACY_NAME.fullmatch("doclenz-backup-" + "a" * 32 + ".zip")
    assert not DATED_NAME.fullmatch("doclenz-backup-" + "a" * 32 + ".zip")


def test_backup_day_stamp_uses_eight_digit_local_date() -> None:
    stamp = backup_module._backup_day_stamp()

    assert re.fullmatch(r"\d{8}", stamp)
    assert datetime.strptime(stamp, "%Y%m%d")
