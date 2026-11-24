"""Clasificador/extractor SUNAT determinista (CA-03, PRE-03/PRE-04)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from app.domain.receipts import (
    ReceiptRejection,
    RECEIPT_MESSAGES,
    classify_receipt,
    recompute_warnings,
    valid_ruc_check_digit,
)

FACTURA = """\
FACTURA ELECTRÓNICA
RUC: 20123456789
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
DIRECCIÓN: Av. Los Álamos 123, Ñuñoa
FECHA DE EMISIÓN: 14/05/2026
HORA: 10:35
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 1,000.00
IGV: 180.00
TOTAL: 1,180.00
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1,000.00
"""

BOLETA = """\
BOLETA DE VENTA ELECTRÓNICA
RUC: 20123456789
Emisor: Comercial La Esquina S.A.C.
Fecha de emisión: 2026-05-14
Serie B002-00000077
Cliente DNI 12345678: Ana García
Subtotal: 50.00
IGV: 9.00
Total: 59.00
1 UNI Cuaderno ágil 25.00 25.00
1 UNI Lápiz 25.00 25.00
"""

CARTA = """\
Estimado señor:
Le escribo para comentar que la reunión de trabajo quedó confirmada para el
próximo lunes. Adjunto el informe de avances del proyecto y mis saludos.
Atentamente,
María
"""


def test_classifies_factura_with_full_header_and_items() -> None:
    receipt = classify_receipt(FACTURA)

    assert receipt.receipt_type == "factura"
    assert receipt.series == "F001"
    assert receipt.correlative == "00012345"
    assert receipt.receipt_number == "F001-00012345"
    assert receipt.issue_date == date(2026, 5, 14)
    assert receipt.issue_time == "10:35"
    assert receipt.issuer_ruc == "20123456789"
    assert "Ñandú" in (receipt.issuer_name or "")
    assert receipt.customer_doc_type == "DNI"
    assert receipt.customer_doc_number == "87654321"
    assert receipt.subtotal == Decimal("1000.00")
    assert receipt.tax_igv == Decimal("180.00")
    assert receipt.total_amount == Decimal("1180.00")
    assert len(receipt.items) == 2
    assert receipt.items[0].description == "Servicio de consultoría ñ"
    assert receipt.items[1].line_total == Decimal("1000.00")


def test_classifies_boleta_from_marker_and_series() -> None:
    receipt = classify_receipt(BOLETA)

    assert receipt.receipt_type == "boleta"
    assert receipt.series == "B002"
    assert receipt.correlative == "00000077"
    assert receipt.issue_date == date(2026, 5, 14)
    assert receipt.total_amount == Decimal("59.00")
    assert receipt.customer_name == "Ana García"


def test_receipt_number_joins_series_and_correlative() -> None:
    assert classify_receipt(BOLETA).receipt_number == "B002-00000077"


def test_generated_title_uses_type_number_and_issuer() -> None:
    title = classify_receipt(FACTURA).title

    assert "Factura" in title
    assert "F001-00012345" in title
    assert "Ñandú" in title


def test_currency_defaults_to_pen_and_payment_method_is_optional() -> None:
    receipt = classify_receipt(FACTURA)

    assert receipt.currency == "PEN"
    assert receipt.payment_method is None


def test_currency_and_payment_method_are_extracted_when_present() -> None:
    text = FACTURA + "MONEDA: USD\nFORMA DE PAGO: Tarjeta\n"
    receipt = classify_receipt(text)

    assert receipt.currency == "USD"
    assert receipt.payment_method == "Tarjeta"


def test_extraction_confidence_is_between_zero_and_one() -> None:
    confidence = classify_receipt(FACTURA).extraction_confidence

    assert 0.0 < confidence <= 1.0


def test_empty_text_is_unreadable() -> None:
    with pytest.raises(ReceiptRejection) as error:
        classify_receipt("   \n\t  ")

    assert error.value.code == "UNREADABLE_RECEIPT"


def test_noise_without_letters_is_unreadable() -> None:
    with pytest.raises(ReceiptRejection) as error:
        classify_receipt("//// ---- ==== 1111 0000 ////")

    assert error.value.code == "UNREADABLE_RECEIPT"


def test_short_blurry_text_is_unreadable() -> None:
    with pytest.raises(ReceiptRejection) as error:
        classify_receipt("hola")

    assert error.value.code == "UNREADABLE_RECEIPT"


def test_letter_without_receipt_signals_is_not_a_receipt() -> None:
    with pytest.raises(ReceiptRejection) as error:
        classify_receipt(CARTA)

    assert error.value.code == "NOT_A_RECEIPT"


def test_medical_record_mentioning_factura_is_not_a_receipt() -> None:
    text = CARTA + "\nEl paciente pagó la factura del hospital.\n"

    with pytest.raises(ReceiptRejection) as error:
        classify_receipt(text)

    assert error.value.code == "NOT_A_RECEIPT"


def test_engagement_letter_with_digits_is_not_a_receipt() -> None:
    text = CARTA + "\nNuestro documento interno es 20123456789 y el total es 100.00.\n"

    with pytest.raises(ReceiptRejection) as error:
        classify_receipt(text)

    assert error.value.code == "NOT_A_RECEIPT"


def test_valid_ruc_check_digit_is_true() -> None:
    ruc = "20123456789"

    # El dígito verificador de ejemplo se calcula con el mismo algoritmo SUNAT.
    base = ruc[:10]
    factors = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4)
    remainder = sum(int(digit) * factor for digit, factor in zip(base, factors)) % 11
    check = 0 if remainder == 11 else 11 - remainder
    candidate = base + str(check if check < 10 else check - 10)

    assert valid_ruc_check_digit(candidate) is True


def test_invalid_ruc_check_digit_is_only_a_warning() -> None:
    text = FACTURA.replace("20123456789", "20123456780")
    receipt = classify_receipt(text)

    assert receipt.issuer_ruc == "20123456780"
    assert "INVALID_RUC_CHECK_DIGIT" in receipt.validation_warnings_json
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json


def test_missing_issuer_ruc_is_a_warning() -> None:
    text = (
        "FACTURA ELECTRÓNICA\nEmisor: Inversiones Ñandú S.A.C.\n"
        "Serie F001-00012345\nFecha: 14/05/2026\nTotal: 100.00\n"
    )
    receipt = classify_receipt(text)

    assert receipt.issuer_ruc is None
    assert "MISSING_ISSUER_RUC" in receipt.validation_warnings_json


def test_missing_issue_date_is_a_warning() -> None:
    receipt = classify_receipt(FACTURA.replace("FECHA DE EMISIÓN: 14/05/2026", ""))

    assert receipt.issue_date is None
    assert "MISSING_ISSUE_DATE" in receipt.validation_warnings_json


def test_total_mismatch_is_a_warning() -> None:
    receipt = classify_receipt(FACTURA.replace("TOTAL: 1,180.00", "TOTAL: 1,200.00"))

    assert "TOTAL_MISMATCH" in receipt.validation_warnings_json


def test_consistent_totals_produce_no_mismatch_warning() -> None:
    assert "TOTAL_MISMATCH" not in classify_receipt(FACTURA).validation_warnings_json


def test_recompute_warnings_reflects_manual_edits() -> None:
    original = classify_receipt(FACTURA)
    edited = replace(original, total_amount=Decimal("999.00"), issue_date=None)

    warnings = recompute_warnings(edited)

    assert "TOTAL_MISMATCH" in warnings
    assert "MISSING_ISSUE_DATE" in warnings


def test_rejection_messages_are_stable_codes_with_i18n() -> None:
    assert set(RECEIPT_MESSAGES) >= {"UNREADABLE_RECEIPT", "NOT_A_RECEIPT"}
    for message in RECEIPT_MESSAGES.values():
        assert set(message) >= {"es", "en"}
        assert all(value.strip() for value in message.values())


def test_rejection_messages_never_expose_paths_or_exception_text() -> None:
    for message in RECEIPT_MESSAGES.values():
        for value in message.values():
            assert "str(" not in value
            assert "\\" not in value
            assert "://" not in value


def test_rejection_error_carries_only_stable_code() -> None:
    error = ReceiptRejection("NOT_A_RECEIPT")

    assert error.code == "NOT_A_RECEIPT"
    assert str(error) == "NOT_A_RECEIPT"
