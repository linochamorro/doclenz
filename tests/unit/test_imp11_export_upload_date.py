"""IMP11/CA-03: columna «Fecha de carga» en la hoja «Comprobantes» del export."""

from __future__ import annotations

import io
from datetime import datetime

import openpyxl
from app.adapters.db.models import Document, Receipt
from app.modules.receipts.export import (
    _COMPROBANTES_WIDTHS,
    COMPROBANTES_HEADERS,
    build_workbook,
)

_UPLOAD_DATE_HEADER = "Fecha de carga"


def _transient_receipt(*, created_at: datetime | None) -> Receipt:
    document = Document(id="doc-synthetic", created_at=created_at)
    receipt = Receipt(
        id="receipt-synthetic",
        document_id=document.id,
        receipt_type="boleta",
        is_manually_edited=False,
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

    assert cell.value == "2026-03-04 15:07"
    assert isinstance(cell.value, str)
    assert cell.data_type != "f"


def test_upload_date_is_empty_when_created_at_is_missing() -> None:
    sheet = _comprobantes_sheet(None)
    header = [cell.value for cell in sheet[1]]
    column = header.index(_UPLOAD_DATE_HEADER) + 1

    assert sheet.cell(row=2, column=column).value is None
