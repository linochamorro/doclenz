"""Pruebas TDD sintéticas para IMP3-T01: `IGV(18.00)`, `OBS-01` y `recompute_warnings`.

Datos 100 % sintéticos. El RUC `20123456786` es válido por módulo 11.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from app.domain.receipts import classify_receipt, recompute_warnings

RUC_VALIDO = "20123456786"


def _comprobante(total_secciones: str) -> str:
    """Factura electrónica sintética con señales válidas (PRE-03)."""

    return (
        "FACTURA ELECTRÓNICA\n"
        f"RUC: {RUC_VALIDO}\n"
        "RAZÓN SOCIAL: Empresa Sintética S.A.C.\n"
        "FECHA DE EMISIÓN: 14/05/2026\n"
        "SERIE F001 CORRELATIVO: 00012345\n"
        f"{total_secciones}"
    )


def test_igv_tasa_entre_parentesis_sin_simbolo_porcentaje() -> None:
    receipt = classify_receipt(
        _comprobante("Gravada: S/ 233.73\nIGV(18.00): S/ 42.07\nTOTAL A PAGAR: S/ 275.80\n")
    )

    assert receipt.subtotal == Decimal("233.73")
    assert receipt.tax_igv == Decimal("42.07")
    assert receipt.total_amount == Decimal("275.80")
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json


def test_igv_con_espacio_y_tasa_parentesis_sin_porcentaje() -> None:
    receipt = classify_receipt(
        _comprobante("Gravada: S/ 233.73\nIGV (18.00): 42.07\nTOTAL A PAGAR: S/ 275.80\n")
    )

    assert receipt.tax_igv == Decimal("42.07")
    assert receipt.total_amount == Decimal("275.80")
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json


def test_igv_con_tasa_porcentaje_sigue_funcionando() -> None:
    receipt = classify_receipt(
        _comprobante("Gravada: S/ 233.73\nIGV(18%): S/ 42.07\nTOTAL A PAGAR: S/ 275.80\n")
    )

    assert receipt.tax_igv == Decimal("42.07")
    assert receipt.total_amount == Decimal("275.80")
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json


def test_total_descuentos_se_extrae_como_descuento_obs_01() -> None:
    receipt = classify_receipt(
        _comprobante(
            "Gravada: S/ 100.00\nTOTAL DESCUENTOS: S/ 10.00\nTOTAL A PAGAR: S/ 90.00\n"
        )
    )

    assert receipt.discount_amount == Decimal("10.00")
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json


def test_recompute_warnings_sin_falso_total_mismatch_caso_exacto() -> None:
    receipt = classify_receipt(
        _comprobante("Gravada: S/ 233.73\nIGV(18.00): S/ 42.07\nTOTAL A PAGAR: S/ 275.80\n")
    )

    warnings = recompute_warnings(receipt)

    assert "TOTAL_MISMATCH" not in warnings
    assert "MISSING_ISSUER_RUC" not in warnings
    assert "MISSING_ISSUE_DATE" not in warnings


def test_total_mismatch_sigue_detectandose_quando_es_real() -> None:
    receipt = classify_receipt(
        _comprobante("Gravada: S/ 233.73\nIGV(18.00): S/ 42.07\nTOTAL A PAGAR: S/ 999.00\n")
    )

    assert "TOTAL_MISMATCH" in receipt.validation_warnings_json
    assert receipt.tax_igv == Decimal("42.07")


def test_ruc_sintetico_es_valido_modulo_11() -> None:
    from app.domain.receipts import valid_ruc_check_digit

    assert valid_ruc_check_digit(RUC_VALIDO) is True


@pytest.mark.parametrize(
    "igv_linea,esperado",
    [
        ("IGV(18.00): S/ 42.07", Decimal("42.07")),
        ("IGV (18.00): 42.07", Decimal("42.07")),
        ("IGV(18%): S/ 42.07", Decimal("42.07")),
    ],
)
def test_igv_variantes_extraen_42_07(igv_linea: str, esperado: Decimal) -> None:
    receipt = classify_receipt(
        _comprobante(f"Gravada: S/ 233.73\n{igv_linea}\nTOTAL A PAGAR: S/ 275.80\n")
    )

    assert receipt.tax_igv == esperado
    assert receipt.total_amount == Decimal("275.80")
    assert "TOTAL_MISMATCH" not in receipt.validation_warnings_json
