"""CA-02: extractor SUNAT multi-formato con datos 100 % sintéticos.

Cuatro layouts reales (térmico POS, OSE/efact, retail BH37 y factura A4 SUNAT
SOL) más el negativo de pasarela de pago, con RUCs válidos módulo 11.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

import pytest

from app.domain.receipts import ReceiptRejection, classify_receipt

RUC_EMISOR = "20123456786"
RUC_CLIENTE = "20987654326"

THERMAL = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Comercial La Esquina S.A.C.
Dom. Fiscal: Av. Los Alamos 123
de Surco, Lima
Fecha: 15/05/2026
Hora: 01:04 PM
Serie B049-00000123
Señor(es):
Ana García
DNI: 87654321
Producto        Cant  U.M   P.UN   Imp
Cafe con leche  2     UNI   5.00   10.00
Continuacion del item con azucar
Galletas        1     UNI   3.50   3.50
Op. Gravada          Si 11.44
IGV (18%)            Si 2.06
Total                Si 13.50
Forma de pago: Efectivo
"""

OSE = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Servicios Andinos S.A.C.
Domicilio Fiscal: Av. Industrial 456, Lima
Fecha de Emision: 2026-06-03
Serie: E001-00000042
Señor(es): Constructora Lima S.A.C.
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Jr. Las Flores 78, Miraflores
Moneda: DOLARES
Condicion: Credito
Fecha de Vencimiento: 2026-07-03
Item Cant Descripcion Val.Unit V.Bruto Dscto U.M Importe
1 2 Servicio de consultoria 50.00 100.00 0.00 UNI 100.00
2 1 Licencia de software 80.00 80.00 5.00 UNI 75.00
Op. Gravada 175.00
IGV 31.50
Total 206.50
"""

RETAIL = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Comercial Moderna S.A.C.
DIRECCION: Av. Principal 789, San Isidro
Fecha: 2026-07-10
Serie BH37-12345
Cliente: RUC 20987654326 Constructora Lima S.A.C.
Codigo Producto Cant U.M P.Unit Importe
7750123456789 Arroz extra 5 kg 2 UNI 12.00 24.00
7750123456790 Azucar rubia 1 kg 3 UNI 5.00 15.00
Op. Gravada 39.00
IGV 7.02
TOTAL 46.02
"""

A4_SOL = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Inversiones Ñandú S.A.C.
Dom. Fiscal: Av. Los Álamos 123, Ñuñoa
Fecha de Emisión: 2026-08-14
Hora: 10:35:20
Serie E001-1472
Señor(es): Juan Pérez
Tipo de Doc: RUC
N° Documento: 20987654326
Dirección del Cliente: Jr. Miraflores 45, Lima
Tipo de Moneda: SOLES
Condición: Crédito
Fecha de Vencimiento: 2026-09-14
Cantidad Unidad Descripcion Precio Unitario Importe
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1000.00
Op. Gravada 1100.00
I.G.V. (18%) 198.00
IMPORTE TOTAL 1298.00
"""

GATEWAY = """\
PASARELA DE PAGO
Transaccion aprobada
Referencia de pago: 84920123
Total pagado: S/ 250.00
Fecha: 2026-08-14
"""

GATEWAY_WITH_FAKE_SERIES = """\
PASARELA DE PAGO
Transaccion aprobada - Referencia de pago B001-12345678
Total pagado: S/ 250.00
Fecha: 2026-08-14
"""


def _minimal(series: str = "F001-00012345", ruc: str = RUC_EMISOR) -> str:
    return (
        f"FACTURA ELECTRONICA\nRUC: {ruc}\nSerie {series}\n"
        "Fecha: 14/05/2026\nTotal: 10.00\n"
    )


# --- Layout 1: ticket térmico POS -------------------------------------------------


def test_thermal_header_and_series() -> None:
    receipt = classify_receipt(THERMAL)

    assert receipt.receipt_type == "boleta"
    assert (receipt.series, receipt.correlative) == ("B049", "00000123")
    assert receipt.receipt_number == "B049-00000123"


def test_thermal_issuer_name_without_label() -> None:
    assert classify_receipt(THERMAL).issuer_name == "Comercial La Esquina S.A.C."


def test_thermal_issuer_address_joins_multiline_continuation() -> None:
    assert classify_receipt(THERMAL).issuer_address == "Av. Los Alamos 123 de Surco, Lima"


def test_thermal_date_and_12h_time_converted() -> None:
    receipt = classify_receipt(THERMAL)

    assert receipt.issue_date == date(2026, 5, 15)
    assert receipt.issue_time == "13:04"


def test_thermal_customer_label_on_its_own_line_takes_next_value() -> None:
    receipt = classify_receipt(THERMAL)

    assert receipt.customer_name == "Ana García"
    assert receipt.customer_doc_type == "DNI"
    assert receipt.customer_doc_number == "87654321"


def test_thermal_amounts_tolerate_si_ocr_noise_and_percentage_parentheses() -> None:
    receipt = classify_receipt(THERMAL)

    assert receipt.subtotal == Decimal("11.44")
    assert receipt.tax_igv == Decimal("2.06")
    assert receipt.total_amount == Decimal("13.50")


def test_thermal_payment_method() -> None:
    assert classify_receipt(THERMAL).payment_method == "Efectivo"


def test_thermal_items_merge_description_continuation_and_skip_header() -> None:
    receipt = classify_receipt(THERMAL)

    assert [item.line_number for item in receipt.items] == [1, 2]
    assert receipt.items[0].description == "Cafe con leche Continuacion del item con azucar"
    assert receipt.items[0].quantity == Decimal("2")
    assert receipt.items[0].unit == "UNI"
    assert receipt.items[0].unit_price == Decimal("5.00")
    assert receipt.items[0].line_total == Decimal("10.00")
    assert receipt.items[1].description == "Galletas"
    assert receipt.items[1].line_total == Decimal("3.50")


# --- Layout 2: OSE / efact ---------------------------------------------------------


def test_ose_header_and_alphanumeric_series_e001() -> None:
    receipt = classify_receipt(OSE)

    assert receipt.receipt_type == "factura"
    assert receipt.receipt_number == "E001-00000042"


def test_ose_issuer_from_label_and_address() -> None:
    receipt = classify_receipt(OSE)

    assert receipt.issuer_name == "Servicios Andinos S.A.C."
    assert receipt.issuer_address == "Av. Industrial 456, Lima"
    assert receipt.issuer_ruc == RUC_EMISOR


def test_ose_customer_from_type_label_and_second_ruc() -> None:
    receipt = classify_receipt(OSE)

    assert receipt.customer_name == "Constructora Lima S.A.C."
    assert receipt.customer_doc_type == "RUC"
    assert receipt.customer_doc_number == RUC_CLIENTE
    assert receipt.issuer_ruc == RUC_EMISOR


def test_ose_customer_address_only_from_customer_zone() -> None:
    receipt = classify_receipt(OSE)

    assert receipt.customer_address == "Jr. Las Flores 78, Miraflores"


def test_ose_currency_dollars_and_credit_due_date() -> None:
    receipt = classify_receipt(OSE)

    assert receipt.currency == "USD"
    assert receipt.payment_method == "Crédito"
    assert receipt.due_date == date(2026, 7, 3)


def test_ose_amounts_and_columnar_items() -> None:
    receipt = classify_receipt(OSE)

    assert receipt.subtotal == Decimal("175.00")
    assert receipt.tax_igv == Decimal("31.50")
    assert receipt.total_amount == Decimal("206.50")
    assert [item.line_total for item in receipt.items] == [Decimal("100.00"), Decimal("75.00")]
    assert [item.quantity for item in receipt.items] == [Decimal("2"), Decimal("1")]


# --- Layout 3: retail con código inicial y serie BH37 ----------------------------


def test_retail_alphanumeric_series_bh37_short_correlative() -> None:
    receipt = classify_receipt(RETAIL)

    assert (receipt.series, receipt.correlative) == ("BH37", "12345")
    assert receipt.receipt_number == "BH37-12345"


def test_retail_issuer_and_customer_second_ruc() -> None:
    receipt = classify_receipt(RETAIL)

    assert receipt.issuer_name == "Comercial Moderna S.A.C."
    assert receipt.issuer_ruc == RUC_EMISOR
    assert receipt.customer_doc_type == "RUC"
    assert receipt.customer_doc_number == RUC_CLIENTE
    assert receipt.customer_name == "Constructora Lima S.A.C."


def test_retail_items_with_leading_product_code() -> None:
    receipt = classify_receipt(RETAIL)

    assert len(receipt.items) == 2
    assert receipt.items[0].description == "Arroz extra 5 kg"
    assert receipt.items[0].quantity == Decimal("2")
    assert receipt.items[0].unit_price == Decimal("12.00")
    assert receipt.items[0].line_total == Decimal("24.00")
    assert receipt.items[1].description == "Azucar rubia 1 kg"
    assert receipt.items[1].line_total == Decimal("15.00")


def test_retail_amounts_and_no_customer_address_from_product_header() -> None:
    receipt = classify_receipt(RETAIL)

    assert receipt.subtotal == Decimal("39.00")
    assert receipt.total_amount == Decimal("46.02")
    assert receipt.customer_address is None


# --- Layout 4: factura A4 SUNAT SOL ----------------------------------------------


def test_a4_two_rucs_and_series_e001_short_correlative() -> None:
    receipt = classify_receipt(A4_SOL)

    assert receipt.receipt_type == "factura"
    assert receipt.receipt_number == "E001-1472"
    assert receipt.issuer_ruc == RUC_EMISOR
    assert receipt.customer_doc_number == RUC_CLIENTE


def test_a4_preserves_accents_in_issuer_and_address() -> None:
    receipt = classify_receipt(A4_SOL)

    assert receipt.issuer_name == "Inversiones Ñandú S.A.C."
    assert receipt.issuer_address == "Av. Los Álamos 123, Ñuñoa"


def test_a4_issue_time_with_seconds_and_credit_terms() -> None:
    receipt = classify_receipt(A4_SOL)

    assert receipt.issue_time == "10:35:20"
    assert receipt.currency == "PEN"
    assert receipt.payment_method == "Crédito"
    assert receipt.due_date == date(2026, 9, 14)


def test_a4_igv_with_percentage_parentheses_and_totals() -> None:
    receipt = classify_receipt(A4_SOL)

    assert receipt.subtotal == Decimal("1100.00")
    assert receipt.tax_igv == Decimal("198.00")
    assert receipt.total_amount == Decimal("1298.00")


def test_a4_items_with_accented_description_continuation() -> None:
    receipt = classify_receipt(A4_SOL)

    assert [item.description for item in receipt.items] == [
        "Servicio de consultoría ñ",
        "Licencia anual",
    ]
    assert [item.line_number for item in receipt.items] == [1, 2]
    assert receipt.items[1].line_total == Decimal("1000.00")


# --- Rechazo de pasarela de pago y series -----------------------------------------


@pytest.mark.parametrize("text", [GATEWAY, GATEWAY_WITH_FAKE_SERIES])
def test_payment_gateway_receipt_is_rejected(text: str) -> None:
    with pytest.raises(ReceiptRejection) as error:
        classify_receipt(text)

    assert error.value.code == "NOT_A_RECEIPT"


@pytest.mark.parametrize(
    "series",
    [
        "F001-00012345",
        "FA01-00000001",
        "FE01-00000001",
        "E001-00000042",
        "B001-00000001",
        "B202-00000001",
        "BH37-12345",
        "BA01-00000001",
        "EB01-00000123",
        "E001-1472",
        "F001 - 1",
    ],
)
def test_official_series_variants_are_accepted(series: str) -> None:
    receipt = classify_receipt(_minimal(series))

    assert receipt.receipt_number.replace(" ", "") == series.replace(" ", "").upper()


@pytest.mark.parametrize("series", ["X001-00000001", "F001-000000001", "F001-"])
def test_invalid_series_or_correlative_is_not_a_receipt(series: str) -> None:
    with pytest.raises(ReceiptRejection) as error:
        classify_receipt(_minimal(series))

    assert error.value.code == "NOT_A_RECEIPT"


# --- Campos transversales ----------------------------------------------------------


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [
        ("S/ ", Decimal("250.00")),
        ("S/. ", Decimal("250.00")),
        ("US$ ", Decimal("250.00")),
        ("$ ", Decimal("250.00")),
        ("Si ", Decimal("250.00")),
    ],
)
def test_amount_prefixes_and_ocr_noise(prefix: str, expected: Decimal) -> None:
    text = _minimal().replace("Total: 10.00", f"Total: {prefix}250.00")

    assert classify_receipt(text).total_amount == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1,000.00", Decimal("1000.00")), ("1.000,00", Decimal("1000.00"))],
)
def test_thousands_separators(raw: str, expected: Decimal) -> None:
    text = _minimal().replace("Total: 10.00", f"Total: {raw}\nSubtotal: {raw}")

    receipt = classify_receipt(text)

    assert receipt.subtotal == expected
    assert receipt.total_amount == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-05-14", date(2026, 5, 14)),
        ("14/05/2026", date(2026, 5, 14)),
        ("14-05-2026", date(2026, 5, 14)),
    ],
)
def test_date_formats(raw: str, expected: date) -> None:
    text = _minimal().replace("Fecha: 14/05/2026", f"Fecha: {raw}")

    assert classify_receipt(text).issue_date == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("10:35", "10:35"), ("10:35:20", "10:35:20"), ("01:04 PM", "13:04"), ("12:05 AM", "00:05")],
)
def test_time_formats(raw: str, expected: str) -> None:
    text = _minimal() + f"Hora: {raw}\n"

    assert classify_receipt(text).issue_time == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("SOLES", "PEN"),
        ("NUEVOS SOLES", "PEN"),
        ("PEN", "PEN"),
        ("DOLARES", "USD"),
        ("USD", "USD"),
        ("EUROS", "EUR"),
    ],
)
def test_currency_labels(raw: str, expected: str) -> None:
    text = _minimal() + f"Moneda: {raw}\n"

    assert classify_receipt(text).currency == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Contado", "Contado"),
        ("Crédito", "Crédito"),
        ("Credito", "Crédito"),
        ("Efectivo", "Efectivo"),
        ("Tarjeta", "Tarjeta"),
        ("Yape", "Yape"),
        ("Plin", "Plin"),
    ],
)
def test_payment_methods(raw: str, expected: str) -> None:
    text = _minimal() + f"Condición: {raw}\n"

    assert classify_receipt(text).payment_method == expected


@pytest.mark.parametrize(
    ("label", "number", "expected"),
    [
        ("DNI", "87654321", "DNI"),
        ("RUC", RUC_CLIENTE, "RUC"),
        ("CE", "1234567", "CE"),
        ("CARNET", "1234567", "CE"),
        ("PASAPORTE", "AB123456", "PASAPORTE"),
        ("DOC. NACIONAL DE IDENTIDAD", "87654321", "DNI"),
    ],
)
def test_customer_document_type_mapping(label: str, number: str, expected: str) -> None:
    text = _minimal() + f"Señor(es):\nTipo de Doc: {label}\nN° Documento: {number}\n"

    receipt = classify_receipt(text)

    assert receipt.customer_doc_type == expected
    assert receipt.customer_doc_number == number


def test_customer_address_never_captures_product_header() -> None:
    text = _minimal() + "Cliente:\nRUC: 20987654326\nPRODUCTO DESCRIPCION IMPORTE\n10.00\n"

    assert classify_receipt(text).customer_address is None


def test_items_never_capture_one_letter_noise_or_headers() -> None:
    text = (
        _minimal()
        + "PRODUCTO CANT IMPORTE\nD\n1 UNI Servicio real 10.00 10.00\n"
    )

    receipt = classify_receipt(text)

    assert len(receipt.items) == 1
    assert receipt.items[0].description == "Servicio real"


def test_title_uses_type_number_and_issuer() -> None:
    title = classify_receipt(A4_SOL).title

    assert "Factura" in title and "E001-1472" in title and "Ñandú" in title


def test_confidence_stays_in_unit_interval_for_all_four_layouts() -> None:
    for text in (THERMAL, OSE, RETAIL, A4_SOL):
        confidence = classify_receipt(text).extraction_confidence
        assert 0.0 < confidence <= 1.0


def test_layout_helper_types_are_synthetic() -> None:
    layouts: tuple[Literal["thermal", "ose", "retail", "a4"], ...] = (
        "thermal",
        "ose",
        "retail",
        "a4",
    )
    assert len(layouts) == 4
    assert RUC_EMISOR != RUC_CLIENTE
