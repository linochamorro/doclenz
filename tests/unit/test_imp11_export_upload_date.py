"""IMP11/CA-03: columna «Fecha de carga» en la hoja «Comprobantes» del export."""

from __future__ import annotations

import io
from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import openpyxl

from app.adapters.db.models import Document, Receipt
from app.modules.receipts.export import (
    _COMPROBANTES_WIDTHS,
    COMPROBANTES_HEADERS,
    _timestamp_text,
    build_workbook,
)

_UPLOAD_DATE_HEADER = "Fecha de carga"
_LIMA = ZoneInfo("America/Lima")


def _transient_receipt(
    *,
    created_at: datetime | None,
    issue_date: date | None = None,
    due_date: date | None = None,
) -> Receipt:
    document = Document(id="doc-synthetic", created_at=created_at)
    receipt = Receipt(
        id="receipt-synthetic",
        document_id=document.id,
        receipt_type="boleta",
        is_manually_edited=False,
        issue_date=issue_date,
        due_date=due_date,
        document=document,
    )
    receipt.items = []
    return receipt


def _comprobantes_sheet(created_at: datetime | None):
    receipt = _transient_receipt(created_at=created_at)
    workbook = openpyxl.load_workbook(io.BytesIO(build_workbook([receipt])))
    return workbook["Comprobantes"]


def test_upload_date_header_is_last_and_widths_stay_aligned() -> None:
    assert COMPROBANTES_HEADERS[-1] == _UPLOAD_DATE_HEADER
    assert len(COMPROBANTES_HEADERS) == len(_COMPROBANTES_WIDTHS)
    assert _COMPROBANTES_WIDTHS[-1] >= 16


def test_upload_date_formats_document_created_at_as_minutes() -> None:
    sheet = _comprobantes_sheet(datetime(2026, 3, 4, 15, 7, 59))
    header = [cell.value for cell in sheet[1]]
    column = header.index(_UPLOAD_DATE_HEADER) + 1
    cell = sheet.cell(row=2, column=column)
    expected = (
        datetime(2026, 3, 4, 15, 7, 59, tzinfo=UTC)
        .astimezone()
        .strftime("%d-%m-%Y %H:%M")
    )

    assert cell.value == expected
    assert isinstance(cell.value, str)
    assert cell.data_type != "f"


def test_upload_date_treats_naive_created_at_as_utc() -> None:
    assert (
        _timestamp_text(datetime(2026, 12, 4, 5, 13, 33), tz=_LIMA)
        == "04-12-2026 00:13"
    )


def test_upload_date_accepts_aware_utc_created_at() -> None:
    assert (
        _timestamp_text(datetime(2026, 12, 4, 5, 13, 33, tzinfo=UTC), tz=_LIMA)
        == "04-12-2026 00:13"
    )


def test_upload_date_converts_foreign_offset_to_target_timezone() -> None:
    lima_noon = datetime(
        2026, 12, 4, 0, 13, tzinfo=timezone(timedelta(hours=-5))
    )

    assert _timestamp_text(lima_noon, tz=_LIMA) == "04-12-2026 00:13"


def test_issue_and_due_dates_use_dmy_number_format() -> None:
    receipt = _transient_receipt(
        created_at=None,
        issue_date=date(2026, 10, 20),
        due_date=date(2026, 11, 5),
    )
    workbook = openpyxl.load_workbook(io.BytesIO(build_workbook([receipt])))
    sheet = workbook["Comprobantes"]

    assert sheet.cell(row=2, column=5).number_format == "DD-MM-YYYY"
    assert sheet.cell(row=2, column=7).number_format == "DD-MM-YYYY"


def test_upload_date_is_empty_when_created_at_is_missing() -> None:
    sheet = _comprobantes_sheet(None)
    header = [cell.value for cell in sheet[1]]
    column = header.index(_UPLOAD_DATE_HEADER) + 1

    assert sheet.cell(row=2, column=column).value is None
    assert _timestamp_text(None, tz=_LIMA) is None
