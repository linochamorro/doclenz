"""IMP15-T01/CA-03: parser SUNAT peruano multi-formato 100 % sintético.

Seis arquetipos (ticket 80 mm, A4 de 2 columnas con bloques separados, A4
Nubefact, A4 Efact/OSE, A4 SUNAT SOL y factura al crédito con vencimiento) más
la matriz de variantes de etiquetas, fechas, montos, moneda, pago e ítems.
Cero datos reales: RUCs válidos módulo 11 y nombres inventados.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from app.domain.receipts import classify_receipt

RUC_EMISOR = "20123456786"
RUC_CLIENTE = "20987654326"

# --- Arquetipo 1: ticket térmico 80 mm -------------------------------------------


TICKET_80MM = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Bodega Sintetica E.I.R.L.
Av. Siempre Viva 742, Lima
F. Emisión: 15-05-2026
Hora: 09:12 AM
Serie B049-00000123
Señor(es): Ana García
DNI: 87654321
Moneda: S/
Producto        Cant  U.M   P.UN   Imp
Cafe con leche  2     UNI   5.00   10.00
Galletas        1     UNI   3.50   3.50
Op. Gravada          Si 11.44
IGV 18%              Si 2.06
Total                Si 13.50
Condición de pago: AL CONTADO
"""

# --- Arquetipo 2: A4 de 2 columnas con bloques etiquetas/valores separados -------


A4_DOS_COLUMNAS = """\
FACTURA ELECTRONICA
RUC: 20123456786
Clinica Sintetica S.A.C.
Señores:
Dirección:
Tipo de Doc:
N° Documento:
Fecha de Emisión:
Fecha de Vencimiento:
Moneda:
Condición de Pago:
Constructora Andina S.A.C.
Av. Los Alamos 123, Surco
RUC
20987654326
03/06/2026
03.07.2026
NUEVOS SOLES
CREDITO
Serie E001-00000042
Item Cant. Descripción Precio Unitario Importe
1 Servicio de consultoría 100.00 100.00
2 Licencia anual 50.00 100.00
OPERACIONES GRAVADAS
TOTAL VALOR VENTA
IGV 18%
IMPORTE TOTAL
200.00
200.00
36.00
236.00
"""

# --- Arquetipo 3: A4 Nubefact ----------------------------------------------------


A4_NUBEFACT = """\
FACTURA ELECTRONICA
RUC: 20123456786
NUBEFACT SOLUCIONES S.A.C.
Av. Ricardo Palma 123, Miraflores
Fecha de Emisión: 07 de diciembre de 2026
Hora: 11:20:00
Serie F001-00001234
Señor(es): Constructora Andina S.A.C.
Tipo de Doc: RUC
N° Documento: 20987654326
Moneda: SOL
Forma de Pago: CONTADO
Item Cant. Unid. Código Descripción Valor Unit. P. Unit. Importe
1 1.0000 NIU 12345 Servicio de consultoría 100.00 118.00 118.00
y soporte remoto
2 2.5000 ZZ 67890 Material de oficina 40.00 47.20 118.00
Operaciones Gravadas 200.00
I.G.V. 18% 36.00
Importe Total 236.00
"""

# --- Arquetipo 4: A4 Efact / OSE -------------------------------------------------


A4_EFACT = """\
FACTURA ELECTRONICA
RUC: 20123456786
Razón Social: Efact Servicios S.A.C.
Domicilio Fiscal: Jr. Comercio 456, Lima
Fecha Emisión: 2026-06-03
Serie: E001-00000042
Adquiriente: Constructora Lima S.A.C.
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Av. Las Flores 78, Miraflores
Moneda: DOLARES
Condición de Pago: CREDITO
F. Vencimiento: 2026-07-03
Item Cant Descripcion Val.Unit V.Bruto Dscto U.M Importe
1 2 Servicio de consultoria 50.00 100.00 0.00 UND 100.00
2 1 Licencia de software 80.00 80.00 5.00 UND 75.00
Sub Total 175.00
I.G.V. 31.50
TOTAL A PAGAR 206.50
"""

# --- Arquetipo 5: A4 SUNAT SOL ---------------------------------------------------


A4_SUNAT_SOL = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Servicios SUNAT S.A.C.
Dom. Fiscal: Av. Los Álamos 123, Ñuñoa
F. de Emisión: 14-08-2026
Hora: 10:35:20
Serie E001-1472
Señor(es): Juan Pérez
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Jr. Miraflores 45, Lima
Tipo de Moneda: SOLES
Condición: Crédito
Vencimiento: 14-09-2026
Cantidad Descripción Precio Unitario Importe
1.0000 Servicio de consultoría 100.00 100.00
2.0000 Licencia anual 500.00 1000.00
Op. Gravada 1100.00
I.G.V. (18%) 198.00
IMPORTE TOTAL 1298.00
"""

# --- Arquetipo 6: factura al crédito con vencimiento y tabla de 6 columnas --------


FACTURA_CREDITO = """\
FACTURA ELECTRONICA
RUC: 20123456786
EMISOR: Distribuidora Andina S.A.C.
DIRECCION: Av. Industrial 456, Lima
Emitido el: 2026-04-30
Serie F001-00009999
Adquiriente: Cliente Crédito S.A.C.
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Jr. Comercio 12, Lima
Moneda: PEN
CONDICION DE PAGO: CREDITO
Fec. Venc.: 30/05/2026
Cant. Descripción Precio base IGV Precio unitario Subtotal
1.0000 Servicio integral 1000.00 180.00 1180.00 1180.00
2.5000 Soporte mensual 200.00 36.00 236.00 590.00
TOTAL OP. GRAVADAS
IGV (18.00%)
TOTAL A PAGAR
1380.00
248.40
1628.40
"""


def _base(series: str = "F001-00012345") -> str:
    """Cabecera mínima con señales válidas (PRE-03) y sin fecha."""

    return f"FACTURA ELECTRONICA\nRUC: {RUC_EMISOR}\nSerie {series}\n"


# --- Arquetipo 1 ------------------------------------------------------------------


def test_ticket_80mm_header_dates_currency_and_payment() -> None:
    receipt = classify_receipt(TICKET_80MM)

    assert receipt.receipt_type == "boleta"
    assert receipt.receipt_number == "B049-00000123"
    assert receipt.issue_date == date(2026, 5, 15)
    assert receipt.currency == "PEN"
    assert receipt.payment_method == "Contado"


def test_ticket_80mm_issuer_and_customer() -> None:
    receipt = classify_receipt(TICKET_80MM)

    assert receipt.issuer_name == "Bodega Sintetica E.I.R.L."
    assert receipt.issuer_ruc == RUC_EMISOR
    assert receipt.customer_name == "Ana García"
    assert receipt.customer_doc_type == "DNI"
    assert receipt.customer_doc_number == "87654321"


def test_ticket_80mm_amounts_and_items() -> None:
    receipt = classify_receipt(TICKET_80MM)

    assert receipt.subtotal == Decimal("11.44")
    assert receipt.tax_igv == Decimal("2.06")
    assert receipt.total_amount == Decimal("13.50")
    assert [item.line_total for item in receipt.items] == [Decimal("10.00"), Decimal("3.50")]
    assert receipt.items[0].unit == "UNI"


# --- Arquetipo 2 ------------------------------------------------------------------


def test_a4_two_columns_pairs_label_and_value_blocks() -> None:
    receipt = classify_receipt(A4_DOS_COLUMNAS)

    assert receipt.receipt_type == "factura"
    assert receipt.receipt_number == "E001-00000042"
    assert receipt.issue_date == date(2026, 6, 3)
    assert receipt.due_date == date(2026, 7, 3)
    assert receipt.currency == "PEN"
    assert receipt.payment_method == "Crédito"


def test_a4_two_columns_issuer_customer_and_addresses() -> None:
    receipt = classify_receipt(A4_DOS_COLUMNAS)

    assert receipt.issuer_name == "Clinica Sintetica S.A.C."
    assert receipt.issuer_ruc == RUC_EMISOR
    assert receipt.customer_name == "Constructora Andina S.A.C."
    assert receipt.customer_doc_type == "RUC"
    assert receipt.customer_doc_number == RUC_CLIENTE
    assert receipt.customer_address == "Av. Los Alamos 123, Surco"


def test_a4_two_columns_amount_block_and_items() -> None:
    receipt = classify_receipt(A4_DOS_COLUMNAS)

    assert receipt.subtotal == Decimal("200.00")
    assert receipt.tax_igv == Decimal("36.00")
    assert receipt.total_amount == Decimal("236.00")
    assert [item.description for item in receipt.items] == [
        "Servicio de consultoría",
        "Licencia anual",
    ]
    assert [item.line_total for item in receipt.items] == [Decimal("100.00"), Decimal("100.00")]


# --- Arquetipo 3 ------------------------------------------------------------------


def test_nubefact_header_spanish_date_and_currency() -> None:
    receipt = classify_receipt(A4_NUBEFACT)

    assert receipt.receipt_number == "F001-00001234"
    assert receipt.issue_date == date(2026, 12, 7)
    assert receipt.currency == "PEN"
    assert receipt.payment_method == "Contado"


def test_nubefact_issuer_and_customer() -> None:
    receipt = classify_receipt(A4_NUBEFACT)

    assert receipt.issuer_name == "NUBEFACT SOLUCIONES S.A.C."
    assert receipt.customer_name == "Constructora Andina S.A.C."
    assert receipt.customer_doc_number == RUC_CLIENTE


def test_nubefact_amounts_items_with_code_units_and_multiline_description() -> None:
    receipt = classify_receipt(A4_NUBEFACT)

    assert receipt.subtotal == Decimal("200.00")
    assert receipt.tax_igv == Decimal("36.00")
    assert receipt.total_amount == Decimal("236.00")
    assert [item.description for item in receipt.items] == [
        "Servicio de consultoría y soporte remoto",
        "Material de oficina",
    ]
    assert [item.unit for item in receipt.items] == ["NIU", "ZZ"]
    assert [item.quantity for item in receipt.items] == [Decimal("1.0000"), Decimal("2.5000")]
    assert [item.line_total for item in receipt.items] == [Decimal("118.00"), Decimal("118.00")]


# --- Arquetipo 4 ------------------------------------------------------------------


def test_efact_header_due_date_currency_and_payment() -> None:
    receipt = classify_receipt(A4_EFACT)

    assert receipt.receipt_type == "factura"
    assert receipt.receipt_number == "E001-00000042"
    assert receipt.issue_date == date(2026, 6, 3)
    assert receipt.due_date == date(2026, 7, 3)
    assert receipt.currency == "USD"
    assert receipt.payment_method == "Crédito"


def test_efact_issuer_customer_and_amounts() -> None:
    receipt = classify_receipt(A4_EFACT)

    assert receipt.issuer_name == "Efact Servicios S.A.C."
    assert receipt.customer_name == "Constructora Lima S.A.C."
    assert receipt.customer_address == "Av. Las Flores 78, Miraflores"
    assert receipt.subtotal == Decimal("175.00")
    assert receipt.tax_igv == Decimal("31.50")
    assert receipt.total_amount == Decimal("206.50")


def test_efact_columnar_items_with_unit_before_final_amount() -> None:
    receipt = classify_receipt(A4_EFACT)

    assert [item.quantity for item in receipt.items] == [Decimal(2), Decimal(1)]
    assert [item.unit for item in receipt.items] == ["UND", "UND"]
    assert [item.line_total for item in receipt.items] == [Decimal("100.00"), Decimal("75.00")]


# --- Arquetipo 5 ------------------------------------------------------------------


def test_sunat_sol_header_dates_currency_and_payment() -> None:
    receipt = classify_receipt(A4_SUNAT_SOL)

    assert receipt.receipt_number == "E001-1472"
    assert receipt.issue_date == date(2026, 8, 14)
    assert receipt.due_date == date(2026, 9, 14)
    assert receipt.currency == "PEN"
    assert receipt.payment_method == "Crédito"


def test_sunat_sol_emission_is_not_confused_with_due_date() -> None:
    receipt = classify_receipt(A4_SUNAT_SOL)

    assert receipt.issue_date != receipt.due_date
    assert receipt.issue_date == date(2026, 8, 14)


def test_sunat_sol_items_with_four_decimal_quantities() -> None:
    receipt = classify_receipt(A4_SUNAT_SOL)

    assert [item.description for item in receipt.items] == [
        "Servicio de consultoría",
        "Licencia anual",
    ]
    assert [item.quantity for item in receipt.items] == [Decimal("1.0000"), Decimal("2.0000")]
    assert [item.line_total for item in receipt.items] == [Decimal("100.00"), Decimal("1000.00")]
    assert receipt.total_amount == Decimal("1298.00")


# --- Arquetipo 6 ------------------------------------------------------------------


def test_credit_invoice_dates_currency_and_payment() -> None:
    receipt = classify_receipt(FACTURA_CREDITO)

    assert receipt.receipt_number == "F001-00009999"
    assert receipt.issue_date == date(2026, 4, 30)
    assert receipt.due_date == date(2026, 5, 30)
    assert receipt.currency == "PEN"
    assert receipt.payment_method == "Crédito"


def test_credit_invoice_six_column_items_without_unit() -> None:
    receipt = classify_receipt(FACTURA_CREDITO)

    assert [item.description for item in receipt.items] == ["Servicio integral", "Soporte mensual"]
    assert [item.quantity for item in receipt.items] == [Decimal("1.0000"), Decimal("2.5000")]
    assert [item.unit for item in receipt.items] == [None, None]
    assert [item.unit_price for item in receipt.items] == [Decimal("1180.00"), Decimal("236.00")]
    assert [item.line_total for item in receipt.items] == [Decimal("1180.00"), Decimal("590.00")]


def test_credit_invoice_amount_block_and_physically_consistent_total() -> None:
    receipt = classify_receipt(FACTURA_CREDITO)

    assert receipt.subtotal == Decimal("1380.00")
    assert receipt.tax_igv == Decimal("248.40")
    assert receipt.total_amount == Decimal("1628.40")
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json


# --- Variantes de fechas ----------------------------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "Fecha de Emisión:",
        "F. Emisión:",
        "Fec. Emisión:",
        "Fecha Emisión:",
        "F. de Emisión:",
        "Emitido el:",
    ],
)
def test_issue_date_label_variants(label: str) -> None:
    receipt = classify_receipt(_base() + f"{label} 2026-06-03\n")

    assert receipt.issue_date == date(2026, 6, 3)


@pytest.mark.parametrize(
    "label",
    [
        "Fecha de Vencimiento:",
        "F. Vencimiento:",
        "Fec. Venc.:",
        "Vencimiento:",
    ],
)
def test_due_date_label_variants_do_not_replace_issue_date(label: str) -> None:
    text = _base() + "Fecha de Emisión: 2026-06-03\n" + f"{label} 2026-07-03\n"
    receipt = classify_receipt(text)

    assert receipt.issue_date == date(2026, 6, 3)
    assert receipt.due_date == date(2026, 7, 3)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-06-03", date(2026, 6, 3)),
        ("03/06/2026", date(2026, 6, 3)),
        ("03-06-2026", date(2026, 6, 3)),
        ("03.06.2026", date(2026, 6, 3)),
        ("03 de junio de 2026", date(2026, 6, 3)),
        ("03 Jun 2026", date(2026, 6, 3)),
    ],
)
def test_issue_date_formats(raw: str, expected: date) -> None:
    receipt = classify_receipt(_base() + f"Fecha de Emisión: {raw}\n")

    assert receipt.issue_date == expected


def test_due_date_only_never_becomes_issue_date() -> None:
    receipt = classify_receipt(_base() + "Fecha de Vencimiento: 2026-07-03\n")

    assert receipt.issue_date is None
    assert receipt.due_date == date(2026, 7, 3)


def test_two_column_block_pairs_date_labels_and_values() -> None:
    text = (
        _base()
        + "Fecha de Emisión:"
        + "\nFecha de Vencimiento:"
        + "\n2026-06-03\n2026-07-03\n"
    )
    receipt = classify_receipt(text)

    assert receipt.issue_date == date(2026, 6, 3)
    assert receipt.due_date == date(2026, 7, 3)


# --- Variantes de montos y tributos ----------------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "OPERACIONES GRAVADAS",
        "OP. GRAVADAS",
        "TOTAL OP. GRAVADAS",
        "TOTAL VALOR VENTA",
        "VALOR VENTA",
    ],
)
def test_subtotal_plural_label_variants(label: str) -> None:
    text = _base() + f"{label} 100.00\nIGV 18.00\nIMPORTE TOTAL 118.00\n"

    assert classify_receipt(text).subtotal == Decimal("100.00")


@pytest.mark.parametrize(
    "label",
    ["IGV 18%", "I.G.V.", "IGV (18.00%)", "IMPUESTO GENERAL"],
)
def test_igv_label_variants(label: str) -> None:
    text = _base() + f"GRAVADA 100.00\n{label} 18.00\nIMPORTE TOTAL 118.00\n"

    assert classify_receipt(text).tax_igv == Decimal("18.00")


@pytest.mark.parametrize(
    "label",
    [
        "IMPORTE TOTAL",
        "PRECIO DE VENTA TOTAL",
        "TOTAL A PAGAR",
        "MONTO TOTAL",
        "TOTAL VENTA",
    ],
)
def test_total_label_variants(label: str) -> None:
    text = _base() + f"GRAVADA 100.00\nIGV 18.00\n{label} 118.00\n"

    assert classify_receipt(text).total_amount == Decimal("118.00")


@pytest.mark.parametrize("label", ["DESCUENTO", "DESCUENTOS", "TOTAL DESCUENTOS"])
def test_discount_label_variants(label: str) -> None:
    text = _base() + f"GRAVADA 100.00\n{label} 10.00\nTOTAL 90.00\n"

    assert classify_receipt(text).discount_amount == Decimal("10.00")


@pytest.mark.parametrize("label", ["ICBPER", "ISC", "OTROS CARGOS", "OTROS TRIBUTOS"])
def test_other_charge_label_variants_sum_into_other_charges(label: str) -> None:
    text = _base() + f"GRAVADA 100.00\nIGV 18.00\n{label} 0.50\nTOTAL 118.50\n"

    assert classify_receipt(text).other_charges == Decimal("0.50")


def test_amount_two_column_block_pairs_labels_and_values() -> None:
    text = (
        _base()
        + "OPERACIONES GRAVADAS\nIGV 18%\nIMPORTE TOTAL\n100.00\n18.00\n118.00\n"
    )
    receipt = classify_receipt(text)

    assert receipt.subtotal == Decimal("100.00")
    assert receipt.tax_igv == Decimal("18.00")
    assert receipt.total_amount == Decimal("118.00")


# --- Moneda y forma de pago -------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("SOL", "PEN"),
        ("SOLES", "PEN"),
        ("NUEVOS SOLES", "PEN"),
        ("PEN", "PEN"),
        ("S/", "PEN"),
        ("USD", "USD"),
        ("US$", "USD"),
        ("DOLARES", "USD"),
        ("EUR", "EUR"),
    ],
)
def test_currency_variants(raw: str, expected: str) -> None:
    text = _base() + f"Moneda: {raw}\n"

    assert classify_receipt(text).currency == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("AL CONTADO", "Contado"),
        ("CONTADO", "Contado"),
        ("CREDITO", "Crédito"),
        ("TRANSFERENCIA", "Transferencia"),
        ("DEPOSITO", "Depósito"),
        ("EFECTIVO", "Efectivo"),
        ("TARJETA", "Tarjeta"),
        ("YAPE", "Yape"),
        ("PLIN", "Plin"),
    ],
)
def test_payment_method_variants(raw: str, expected: str) -> None:
    text = _base() + f"CONDICION DE PAGO: {raw}\n"

    assert classify_receipt(text).payment_method == expected


# --- Ítems multi-formato ----------------------------------------------------------


@pytest.mark.parametrize("unit", ["NIU", "ZZ", "UND", "KGM", "CJA"])
def test_item_units_with_code_and_four_decimals(unit: str) -> None:
    text = (
        _base()
        + "Cant. Unid. Código Descripción Valor Unit. P. Unit. Importe\n"
        + f"1 2.0000 {unit} 12345 Producto sintético 10.00 11.80 23.60\n"
        + "GRAVADA 20.00\nIGV 3.60\nTOTAL 23.60\n"
    )
    items = classify_receipt(text).items

    assert len(items) == 1
    assert items[0].unit == unit
    assert items[0].quantity == Decimal("2.0000")
    assert items[0].description == "Producto sintético"
    assert items[0].line_total == Decimal("23.60")


def test_six_column_layout_without_unit_keeps_item_rows() -> None:
    text = (
        _base()
        + "Cant. Descripción Precio base IGV Precio unitario Subtotal\n"
        + "1.0000 Servicio integral 1000.00 180.00 1180.00 1180.00\n"
        + "GRAVADA 1000.00\nIGV 180.00\nTOTAL 1180.00\n"
    )
    items = classify_receipt(text).items

    assert len(items) == 1
    assert items[0].quantity == Decimal("1.0000")
    assert items[0].unit is None
    assert items[0].description == "Servicio integral"
    assert items[0].unit_price == Decimal("1180.00")
    assert items[0].line_total == Decimal("1180.00")


def test_multiline_description_continues_previous_item() -> None:
    text = (
        _base()
        + "Cant. Descripción Precio Unitario Importe\n"
        + "1 Servicio base 100.00 100.00\n"
        + "con monitoreo remoto incluido\n"
        + "GRAVADA 100.00\nIGV 18.00\nTOTAL 118.00\n"
    )
    items = classify_receipt(text).items

    assert len(items) == 1
    assert items[0].description == "Servicio base con monitoreo remoto incluido"
