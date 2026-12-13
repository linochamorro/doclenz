"""IMP6/CA-05: exportación determinista y segura de comprobantes a `.xlsx`."""

from __future__ import annotations

import io
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import openpyxl
from sqlalchemy import event

from app.adapters.db.models import Document, Receipt, ReceiptItem

COMPROBANTES_HEADERS = [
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
    "Fecha de carga",
]

ITEMS_HEADERS = [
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
]


def _seed(
    api,
    *,
    document_id: str,
    receipt_type: str,
    issue_date: date | None,
    issuer_name: str,
    receipt_number: str,
    total: str | None,
    review_status: str = "confirmed",
    issuer_ruc: str = "20123456786",
    customer_name: str = "Cliente Sintético",
    items: list[tuple[int, str, str, str, str]] | None = None,
    created_at: datetime = datetime(2026, 1, 2, 3, 4),
) -> None:
    with api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id=receipt_type,
                uploaded_by="admin-test",
                title=f"{receipt_type} {receipt_number}",
                original_filename=f"{document_id}.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=128,
                sha256="synthetic" * 8,
                storage_rel_path=f"documents/{document_id}.pdf",
                document_date=issue_date,
                review_status=review_status,
                ocr_status="ready",
                page_count=1,
                created_at=created_at,
            )
        )
        session.flush()
        receipt = Receipt(
            id=f"receipt-{document_id}",
            document_id=document_id,
            receipt_type=receipt_type,
            series=receipt_number.split("-")[0] if "-" in receipt_number else None,
            correlative=receipt_number.split("-")[1] if "-" in receipt_number else None,
            receipt_number=receipt_number,
            issue_date=issue_date,
            issuer_ruc=issuer_ruc,
            issuer_name=issuer_name,
            customer_name=customer_name,
            total_amount=Decimal(total) if total is not None else None,
        )
        session.add(receipt)
        session.flush()
        for line_number, description, quantity, unit_price, line_total in items or []:
            session.add(
                ReceiptItem(
                    id=f"item-{document_id}-{line_number}",
                    receipt_id=receipt.id,
                    line_number=line_number,
                    quantity=Decimal(quantity),
                    unit="NIU",
                    description=description,
                    unit_price=Decimal(unit_price),
                    line_total=Decimal(line_total),
                )
            )


def _seed_library(api) -> None:
    _seed(
        api,
        document_id="doc-factura-a",
        receipt_type="factura",
        issue_date=date(2026, 5, 10),
        issuer_name="Zeta SAC",
        receipt_number="F001-00000001",
        total="118.00",
        items=[(1, "Servicio Zeta", "1", "118.00", "118.00")],
        created_at=datetime(2026, 5, 10, 9, 5),
    )
    _seed(
        api,
        document_id="doc-factura-b",
        receipt_type="factura",
        issue_date=date(2026, 5, 12),
        issuer_name="Alfa SAC",
        receipt_number="F001-00000002",
        total="236.00",
        items=[(1, "Servicio Alfa", "2", "118.00", "236.00")],
        created_at=datetime(2026, 5, 12, 18, 42),
    )
    _seed(
        api,
        document_id="doc-boleta-c",
        receipt_type="boleta",
        issue_date=None,
        issuer_name="Beta SAC",
        receipt_number="B001-00000003",
        total="59.00",
        created_at=datetime(2026, 5, 13, 0, 0),
    )
    _seed(
        api,
        document_id="doc-boleta-d",
        receipt_type="boleta",
        issue_date=date(2026, 6, 1),
        issuer_name="Alfa SAC",
        receipt_number="B001-00000004",
        total="29.50",
        created_at=datetime(2026, 6, 1, 23, 59),
    )
    _seed(
        api,
        document_id="doc-draft",
        receipt_type="factura",
        issue_date=date(2026, 7, 1),
        issuer_name="Borrador SAC",
        receipt_number="F001-00000009",
        total="10.00",
        review_status="draft",
        created_at=datetime(2026, 7, 1, 7, 30),
    )
    with api.sessions.begin() as session:
        session.add(
            Document(
                id="doc-orphan",
                profile_id="factura",
                uploaded_by="admin-test",
                title="Sin comprobante",
                original_filename="orphan.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=128,
                sha256="synthetic" * 8,
                storage_rel_path="documents/orphan.pdf",
                review_status="confirmed",
                ocr_status="ready",
                page_count=1,
            )
        )


def _export(api, *, user: str = "admin-test", **params: Any):
    return api.client.get(
        "/api/v1/receipts/export.xlsx", headers=api.auth(user), params=params
    )


def _sheet_rows(sheet) -> list[tuple[Any, ...]]:
    return list(sheet.iter_rows(min_row=2, values_only=True))


def _receipt_numbers(sheet) -> list[str]:
    return [row[3] for row in _sheet_rows(sheet)]


def _expected_upload_date(naive_utc: datetime) -> str:
    """Esperado independiente del helper: naive UTC → hora local → `DD-MM-AAAA HH:MM`."""

    return naive_utc.replace(tzinfo=UTC).astimezone().strftime("%d-%m-%Y %H:%M")


def test_export_requires_authentication(f02_api) -> None:
    response = f02_api.client.get("/api/v1/receipts/export.xlsx")

    assert response.status_code == 401


def test_export_rejects_foreign_origin(f02_api) -> None:
    response = f02_api.client.get(
        "/api/v1/receipts/export.xlsx",
        headers={**f02_api.auth("admin-test"), "Origin": "https://evil.example"},
    )

    assert response.status_code == 403


def test_export_returns_two_sheet_workbook_with_safe_headers(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(f02_api)

    assert response.status_code == 200
    assert response.headers["content-type"] == (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert response.headers["content-disposition"].startswith("attachment; filename=")
    assert "doclenz-comprobantes-" in response.headers["content-disposition"]
    assert response.headers["content-disposition"].endswith('.xlsx"')
    assert response.headers["x-content-type-options"] == "nosniff"
    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    assert workbook.sheetnames == ["Comprobantes", "Ítems"]
    comprobantes = workbook["Comprobantes"]
    items = workbook["Ítems"]
    assert [cell.value for cell in comprobantes[1]] == COMPROBANTES_HEADERS
    assert [cell.value for cell in items[1]] == ITEMS_HEADERS
    assert comprobantes.freeze_panes == "A2"
    assert items.freeze_panes == "A2"
    assert comprobantes.auto_filter.ref is not None
    assert items.auto_filter.ref is not None
    assert comprobantes.auto_filter.ref.startswith("A1:")
    assert items.auto_filter.ref.startswith("A1:")
    assert comprobantes.column_dimensions["A"].width >= 10
    assert comprobantes.column_dimensions["I"].width >= 20


def test_export_includes_upload_date_for_each_confirmed_receipt(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(f02_api)

    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    comprobantes = workbook["Comprobantes"]
    header = [cell.value for cell in comprobantes[1]]
    assert header == COMPROBANTES_HEADERS
    upload_column = header.index("Fecha de carga")
    rows = {row[3]: row for row in _sheet_rows(comprobantes)}
    assert rows["B001-00000004"][upload_column] == _expected_upload_date(
        datetime(2026, 6, 1, 23, 59)
    )
    assert rows["B001-00000003"][upload_column] == _expected_upload_date(
        datetime(2026, 5, 13, 0, 0)
    )
    assert rows["F001-00000002"][upload_column] == _expected_upload_date(
        datetime(2026, 5, 12, 18, 42)
    )
    assert rows["F001-00000001"][upload_column] == _expected_upload_date(
        datetime(2026, 5, 10, 9, 5)
    )
    for row in rows.values():
        assert isinstance(row[upload_column], str)
        assert len(row[upload_column]) == 16


def test_export_loads_documents_without_per_receipt_queries(f02_api) -> None:
    _seed(
        f02_api,
        document_id="doc-count-a",
        receipt_type="factura",
        issue_date=date(2026, 9, 1),
        issuer_name="Conteo SAC",
        receipt_number="F001-00000101",
        total="100.00",
    )
    engine = f02_api.sessions.kw["bind"]
    statements: list[str] = []

    def _capture(connection: Any, cursor: Any, statement: str, *_: Any) -> None:
        del connection, cursor
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", _capture)
    try:
        single = _export(f02_api)
        single_queries = len(statements)
        statements.clear()
        for index in range(2, 5):
            _seed(
                f02_api,
                document_id=f"doc-count-{index}",
                receipt_type="factura",
                issue_date=date(2026, 9, index),
                issuer_name="Conteo SAC",
                receipt_number=f"F001-0000010{index}",
                total="100.00",
            )
        statements.clear()
        multiple = _export(f02_api)
        multiple_queries = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", _capture)

    assert single.status_code == 200
    assert multiple.status_code == 200
    exported = openpyxl.load_workbook(io.BytesIO(multiple.content))["Comprobantes"]
    assert len(_receipt_numbers(exported)) == 4
    assert multiple_queries == single_queries


def test_export_keeps_only_confirmed_receipts_with_join(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(f02_api)

    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    numbers = _receipt_numbers(workbook["Comprobantes"])
    assert "F001-00000009" not in numbers
    assert len(numbers) == 4
    assert _sheet_rows(workbook["Ítems"])


def test_export_uses_deterministic_order_with_nulls_last(f02_api) -> None:
    _seed_library(f02_api)

    response = _export(f02_api)

    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    assert _receipt_numbers(workbook["Comprobantes"]) == [
        "B001-00000004",
        "B001-00000003",
        "F001-00000002",
        "F001-00000001",
    ]


def test_export_filters_by_type_date_amount_and_text(f02_api) -> None:
    _seed_library(f02_api)

    facturas = openpyxl.load_workbook(io.BytesIO(_export(f02_api, receipt_type="factura").content))
    assert _receipt_numbers(facturas["Comprobantes"]) == [
        "F001-00000002",
        "F001-00000001",
    ]

    dated = openpyxl.load_workbook(
        io.BytesIO(
            _export(f02_api, date_from="2026-05-01", date_to="2026-05-31").content
        )
    )
    assert _receipt_numbers(dated["Comprobantes"]) == ["F001-00000002", "F001-00000001"]

    amounts = openpyxl.load_workbook(
        io.BytesIO(_export(f02_api, amount_min="30", amount_max="60").content)
    )
    assert _receipt_numbers(amounts["Comprobantes"]) == ["B001-00000003"]

    text = openpyxl.load_workbook(io.BytesIO(_export(f02_api, q="Alfa").content))
    assert _receipt_numbers(text["Comprobantes"]) == ["B001-00000004", "F001-00000002"]

    item_text = openpyxl.load_workbook(io.BytesIO(_export(f02_api, q="Zeta").content))
    assert _receipt_numbers(item_text["Comprobantes"]) == ["F001-00000001"]


def test_export_applies_numeric_formats_and_item_values(f02_api) -> None:
    _seed_library(f02_api)

    workbook = openpyxl.load_workbook(io.BytesIO(_export(f02_api).content))
    comprobantes = workbook["Comprobantes"]
    items = workbook["Ítems"]
    header = [cell.value for cell in comprobantes[1]]
    total_column = header.index("Total") + 1
    first_total = comprobantes.cell(row=2, column=total_column)
    assert first_total.number_format == "#,##0.00"
    assert float(first_total.value) == 29.5

    item_header = [cell.value for cell in items[1]]
    quantity_column = item_header.index("Cantidad") + 1
    price_column = item_header.index("Precio unitario") + 1
    assert items.cell(row=2, column=quantity_column).number_format == "#,##0.###"
    assert items.cell(row=2, column=price_column).number_format == "#,##0.00"
    descriptions = [row[8] for row in _sheet_rows(items)]
    assert "Servicio Alfa" in descriptions


def test_export_neutralizes_formula_injection_in_every_text_cell(f02_api) -> None:
    _seed(
        f02_api,
        document_id="doc-formula",
        receipt_type="boleta",
        issue_date=date(2026, 8, 8),
        issuer_name="=1+1",
        receipt_number="B001-00000008",
        total="10.00",
        issuer_ruc="+20123456786",
        customer_name="@HYPERLINK",
        items=[(1, "-2+3", "1", "10.00", "10.00")],
    )

    workbook = openpyxl.load_workbook(io.BytesIO(_export(f02_api).content))
    comprobantes = workbook["Comprobantes"]
    items = workbook["Ítems"]
    header = [cell.value for cell in comprobantes[1]]
    issuer = comprobantes.cell(row=2, column=header.index("Empresa Emisora") + 1)
    ruc = comprobantes.cell(row=2, column=header.index("RUC Emisor") + 1)
    customer = comprobantes.cell(row=2, column=header.index("Cliente") + 1)
    item_header = [cell.value for cell in items[1]]
    description = items.cell(row=2, column=item_header.index("Descripción") + 1)

    for cell in (issuer, ruc, customer, description):
        assert cell.data_type != "f"
        assert isinstance(cell.value, str)
        assert cell.value.startswith("'")
    assert issuer.value == "'=1+1"
    assert ruc.value == "'+20123456786"
    assert customer.value == "'@HYPERLINK"
    assert description.value == "'-2+3"


def test_export_rejects_invalid_amount_and_date_ranges(f02_api) -> None:
    negative = _export(f02_api, amount_min="-1")
    inverted = _export(f02_api, amount_min="10", amount_max="1")
    dates = _export(f02_api, date_from="2026-02-01", date_to="2026-01-01")
    invalid_date = _export(f02_api, date_from="not-a-date")

    assert negative.status_code == 422
    assert negative.json()["error"]["code"] == "INVALID_AMOUNT"
    assert inverted.status_code == 422
    assert inverted.json()["error"]["code"] == "INVALID_AMOUNT_RANGE"
    assert dates.status_code == 422
    assert dates.json()["error"]["code"] == "INVALID_DATE_RANGE"
    assert invalid_date.status_code == 422
    assert invalid_date.json()["error"]["code"] == "INVALID_DATE"
