"""Exportación `.xlsx` de comprobantes confirmados con protección anti-inyección."""

from __future__ import annotations

import io
from collections.abc import Sequence
from datetime import UTC, date, datetime, tzinfo
from decimal import Decimal
from typing import Any, Literal

from openpyxl import Workbook  # type: ignore[import-untyped]
from openpyxl.styles import Alignment, Font, PatternFill  # type: ignore[import-untyped]
from openpyxl.utils import get_column_letter  # type: ignore[import-untyped]
from sqlalchemy import Select, case, or_, select
from sqlalchemy.orm import Session, selectinload

from app.adapters.db.models import Document, Receipt, ReceiptItem

XLSX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
MAX_EXPORT_DOCUMENT_IDS = 1000
MAX_DOCUMENT_ID_LENGTH = 64
_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


class DocumentIdSelectionError(ValueError):
    """Selección de ids no válida para exportar, con código estable."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def normalize_document_ids(values: Sequence[str] | None) -> list[str] | None:
    """Acepta parámetros repetidos y/o separados por comas, deduplicando."""

    if values is None:
        return None
    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        for part in value.split(","):
            candidate = part.strip()
            if not candidate:
                continue
            if len(candidate) > MAX_DOCUMENT_ID_LENGTH:
                raise DocumentIdSelectionError("INVALID_DOCUMENT_IDS")
            if candidate not in seen:
                seen.add(candidate)
                normalized.append(candidate)
    if not normalized:
        raise DocumentIdSelectionError("INVALID_DOCUMENT_IDS")
    if len(normalized) > MAX_EXPORT_DOCUMENT_IDS:
        raise DocumentIdSelectionError("TOO_MANY_DOCUMENT_IDS")
    return normalized

COMPROBANTES_HEADERS = (
    "Tipo",
    "Serie",
    "Correlativo",
    "N.º Comprobante",
    "Fecha de emisión",
    "Hora",
    "Vencimiento",
    "RUC Emisor",
    "Empresa Emisora",
    "Dirección Emisor",
    "Tipo Doc. Cliente",
    "N.º Doc. Cliente",
    "Cliente",
    "Moneda",
    "Forma de pago",
    "Subtotal",
    "IGV",
    "Descuentos",
    "Otros cargos",
    "Total",
    "Editado manualmente",
    # IMP11/CA-03: metadato del documento (no del comprobante SUNAT); se añade
    # al final para no alterar los índices 1..21 ya consumidos por la hoja.
    "Fecha de carga",
)

ITEMS_HEADERS = (
    "Tipo",
    "N.º Comprobante",
    "Fecha de emisión",
    "RUC Emisor",
    "Empresa Emisora",
    "N.º Ítem",
    "Cantidad",
    "Unidad",
    "Descripción",
    "Precio unitario",
    "Importe",
)

_COMPROBANTES_WIDTHS = (
    10,
    12,
    14,
    20,
    18,
    10,
    14,
    16,
    32,
    40,
    12,
    18,
    32,
    10,
    22,
    14,
    12,
    14,
    14,
    14,
    20,
    18,
)
_ITEMS_WIDTHS = (10, 20, 18, 16, 32, 10, 12, 10, 50, 16, 14)
_MONEY_FORMAT = "#,##0.00"
_QUANTITY_FORMAT = "#,##0.###"
_DATE_FORMAT = "DD/MM/YYYY"


def sanitize_text(value: str) -> str:
    """Neutraliza Excel Formula Injection con un prefijo de texto seguro."""

    if value.startswith(_DANGEROUS_PREFIXES):
        return "'" + value
    return value


def _text(value: str | None) -> str | None:
    return sanitize_text(value) if value is not None else None


def _kind(receipt_type: str) -> str:
    return "Factura" if receipt_type == "factura" else "Boleta"


def _case_insensitive(pattern: str) -> str:
    escaped = pattern.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _apply_text_filter(
    statement: Select[tuple[Receipt]], q: str
) -> Select[tuple[Receipt]]:
    pattern = _case_insensitive(q)
    return statement.where(
        or_(
            Receipt.issuer_name.ilike(pattern, escape="\\"),
            Receipt.issuer_ruc.ilike(pattern, escape="\\"),
            Receipt.receipt_number.ilike(pattern, escape="\\"),
            Receipt.series.ilike(pattern, escape="\\"),
            Receipt.correlative.ilike(pattern, escape="\\"),
            Receipt.customer_name.ilike(pattern, escape="\\"),
            Receipt.customer_doc_number.ilike(pattern, escape="\\"),
            Receipt.items.any(ReceiptItem.description.ilike(pattern, escape="\\")),
        )
    )


def query_receipts(
    session: Session,
    *,
    receipt_type: Literal["boleta", "factura"] | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    amount_min: Decimal | None = None,
    amount_max: Decimal | None = None,
    q: str | None = None,
    document_ids: Sequence[str] | None = None,
) -> list[Receipt]:
    """Comprobantes confirmados con `JOIN receipts` y orden determinista."""

    statement = (
        select(Receipt)
        .join(Document, Document.id == Receipt.document_id)
        .where(Document.review_status == "confirmed")
        .options(selectinload(Receipt.items), selectinload(Receipt.document))
    )
    if document_ids is not None:
        statement = statement.where(Document.id.in_(document_ids))
    if receipt_type is not None:
        statement = statement.where(Receipt.receipt_type == receipt_type)
    if date_from is not None:
        statement = statement.where(Receipt.issue_date >= date_from)
    if date_to is not None:
        statement = statement.where(Receipt.issue_date <= date_to)
    if amount_min is not None:
        statement = statement.where(Receipt.total_amount >= amount_min)
    if amount_max is not None:
        statement = statement.where(Receipt.total_amount <= amount_max)
    if q:
        statement = _apply_text_filter(statement, q)
    return list(
        session.scalars(
            statement.order_by(
                Receipt.receipt_type.asc(),
                case((Receipt.issue_date.is_(None), 1), else_=0).asc(),
                Receipt.issue_date.desc(),
                Receipt.issuer_name.asc(),
                Receipt.receipt_number.asc(),
                Receipt.id.asc(),
            )
        ).all()
    )


def _style_header(
    sheet: Any, headers: tuple[str, ...], widths: tuple[int, ...]
) -> None:
    fill = PatternFill("solid", fgColor="DCE6F1")
    for index, _header in enumerate(headers, start=1):
        cell = sheet.cell(row=1, column=index)
        cell.font = Font(bold=True)
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        sheet.column_dimensions[get_column_letter(index)].width = widths[index - 1]
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions


def _money_cell(sheet: Any, row: int, column: int, value: Decimal | None) -> None:
    cell = sheet.cell(row=row, column=column, value=value)
    cell.number_format = _MONEY_FORMAT


def _quantity_cell(sheet: Any, row: int, column: int, value: Decimal | None) -> None:
    cell = sheet.cell(row=row, column=column, value=value)
    cell.number_format = _QUANTITY_FORMAT


def _date_cell(sheet: Any, row: int, column: int, value: date | None) -> None:
    cell = sheet.cell(row=row, column=column, value=value)
    if value is not None:
        cell.number_format = _DATE_FORMAT


def _timestamp_text(
    value: datetime | None, tz: tzinfo | None = None
) -> str | None:
    """Formatea la fecha de carga como `YYYY-MM-DD HH:MM` en hora local.

    `documents.created_at` se persiste en UTC (`func.now()`). Un datetime
    naive se interpreta como UTC; con `tz=None` se usa la zona local del
    servidor. Un valor ausente deja la celda vacía.
    """

    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(tz).strftime("%Y-%m-%d %H:%M")


def build_workbook(receipts: list[Receipt]) -> bytes:
    """Construye el libro de dos hojas con cabecera estilizada y filtros."""

    workbook = Workbook()
    comprobantes = workbook.active
    comprobantes.title = "Comprobantes"
    items_sheet = workbook.create_sheet("Ítems")
    comprobantes.append(COMPROBANTES_HEADERS)
    items_sheet.append(ITEMS_HEADERS)
    _style_header(comprobantes, COMPROBANTES_HEADERS, _COMPROBANTES_WIDTHS)
    _style_header(items_sheet, ITEMS_HEADERS, _ITEMS_WIDTHS)

    for receipt in receipts:
        row = comprobantes.max_row + 1
        values = [
            _kind(receipt.receipt_type),
            _text(receipt.series),
            _text(receipt.correlative),
            _text(receipt.receipt_number),
            receipt.issue_date,
            _text(receipt.issue_time),
            receipt.due_date,
            _text(receipt.issuer_ruc),
            _text(receipt.issuer_name),
            _text(receipt.issuer_address),
            _text(receipt.customer_doc_type),
            _text(receipt.customer_doc_number),
            _text(receipt.customer_name),
            _text(receipt.currency),
            _text(receipt.payment_method),
            receipt.subtotal,
            receipt.tax_igv,
            receipt.discount_amount,
            receipt.other_charges,
            receipt.total_amount,
            "Sí" if receipt.is_manually_edited else "No",
            _timestamp_text(receipt.document.created_at),
        ]
        for column, value in enumerate(values, start=1):
            comprobantes.cell(row=row, column=column, value=value)
        _date_cell(comprobantes, row, 5, receipt.issue_date)
        _date_cell(comprobantes, row, 7, receipt.due_date)
        _money_cell(comprobantes, row, 16, receipt.subtotal)
        _money_cell(comprobantes, row, 17, receipt.tax_igv)
        _money_cell(comprobantes, row, 18, receipt.discount_amount)
        _money_cell(comprobantes, row, 19, receipt.other_charges)
        _money_cell(comprobantes, row, 20, receipt.total_amount)
        for item in sorted(receipt.items, key=lambda entry: entry.line_number):
            item_row = items_sheet.max_row + 1
            item_values = [
                _kind(receipt.receipt_type),
                _text(receipt.receipt_number),
                receipt.issue_date,
                _text(receipt.issuer_ruc),
                _text(receipt.issuer_name),
                item.line_number,
                item.quantity,
                _text(item.unit),
                _text(item.description),
                item.unit_price,
                item.line_total,
            ]
            for item_column, item_value in enumerate(item_values, start=1):
                items_sheet.cell(row=item_row, column=item_column, value=item_value)
            _date_cell(items_sheet, item_row, 3, receipt.issue_date)
            _quantity_cell(items_sheet, item_row, 7, item.quantity)
            _money_cell(items_sheet, item_row, 10, item.unit_price)
            _money_cell(items_sheet, item_row, 11, item.line_total)

    comprobantes.auto_filter.ref = comprobantes.dimensions
    items_sheet.auto_filter.ref = items_sheet.dimensions
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


__all__ = [
    "COMPROBANTES_HEADERS",
    "ITEMS_HEADERS",
    "MAX_EXPORT_DOCUMENT_IDS",
    "XLSX_MEDIA_TYPE",
    "build_workbook",
    "normalize_document_ids",
    "query_receipts",
    "sanitize_text",
]
