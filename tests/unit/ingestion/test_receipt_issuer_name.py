"""CA-04 (IMP10): razón social del emisor buscando hacia atrás desde su RUC.

Todos los textos son 100 % sintéticos y reproducen la cabecera SUNAT con
logotipo multilínea, eslogan y razón social completa justo encima de `RUC:`.
"""

from __future__ import annotations

from app.domain.receipts import classify_receipt

RECEIPT_BODY = """\
FECHA DE EMISIÓN: 14/05/2026
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 1,000.00
IGV: 180.00
TOTAL: 1,180.00
1 UNI Servicio de consultoría 100.00 100.00
"""


def _receipt(header: str) -> str:
    return f"{header}\n{RECEIPT_BODY}"


def test_returns_legal_name_above_ruc_ignoring_logo_and_slogan() -> None:
    header = """\
FACTURA ELECTRÓNICA
GRUPO ANDINO
SOLUCIONES INTEGRALES
Tu socio estratégico
Inversiones Andinas del Perú S.A.C.
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Inversiones Andinas del Perú S.A.C."


def test_prioritizes_corporate_suffix_candidate_above_ruc() -> None:
    header = """\
FACTURA ELECTRÓNICA
PUNTO DE VENTA CENTRAL
Distribuidora Norteña S.A.C.
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Distribuidora Norteña S.A.C."


def test_explicit_issuer_label_still_has_priority() -> None:
    header = """\
FACTURA ELECTRÓNICA
Comercial Falsa S.A.C.
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Inversiones Ñandú S.A.C."


def test_closest_valid_candidate_above_ruc_without_suffix() -> None:
    header = """\
FACTURA ELECTRÓNICA
GRUPO ANDINO
Distribuidora Central
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Distribuidora Central"


def test_skips_address_line_above_ruc() -> None:
    header = """\
FACTURA ELECTRÓNICA
Comercial del Sur S.R.L.
Av. Siempre Viva 123
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Comercial del Sur S.R.L."


def test_rejects_address_without_prefix_above_ruc() -> None:
    header = """\
FACTURA ELECTRÓNICA
Comercial del Sur
Los Olivos 321, Lima
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Comercial del Sur"


def test_skips_address_with_prefix_above_ruc() -> None:
    header = """\
FACTURA ELECTRÓNICA
Comercial del Sur
Av. Los Olivos 321, Lima
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Comercial del Sur"


def test_corporate_suffix_still_outranks_address_without_prefix() -> None:
    header = """\
FACTURA ELECTRÓNICA
Inversiones Andinas S.A.C.
Los Olivos 321, Lima
RUC: 20123456786
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Inversiones Andinas S.A.C."


def test_falls_back_to_descending_scan_when_no_candidate_above_ruc() -> None:
    header = """\
FACTURA ELECTRÓNICA
SERIE: F001  CORRELATIVO: 00012345
RUC: 20123456786
Comercial La Esquina S.A.C.
"""

    receipt = classify_receipt(_receipt(header))

    assert receipt.issuer_name == "Comercial La Esquina S.A.C."


def test_label_after_ruc_is_unchanged_for_existing_fixture() -> None:
    text = """\
BOLETA DE VENTA ELECTRÓNICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Fecha de emisión: 2026-05-14
Serie B002-00000077
Cliente DNI 12345678: Ana García
Subtotal: 50.00
IGV: 9.00
Total: 59.00
1 UNI Cuaderno ágil 25.00 25.00
"""

    receipt = classify_receipt(text)

    assert receipt.issuer_name == "Comercial La Esquina S.A.C."
