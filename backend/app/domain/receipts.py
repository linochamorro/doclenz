"""Clasificador y extractor determinista de comprobantes SUNAT (Perú).

Regla documentada de «señal válida» (PRE-03): el texto debe ser legible, tener
una serie-correlativo SUNAT reconocible y al menos una señal estructural
adicional (marcador de tipo, RUC de 11 dígitos o importe con etiqueta). Las
constancias de pasarela de pago sin tipo ni serie SUNAT se rechazan como
``NOT_A_RECEIPT``. El dígito verificador del RUC (módulo 11) es siempre una
señal no bloqueante: se emite como warning y nunca rechaza el documento.

IMP2-T01: series alfanuméricas oficiales, zonas emisor/cliente separadas,
montos multilínea tolerantes a ruido OCR y extractor de ítems de cuatro
layouts (térmico POS, OSE/efact, retail con código y factura A4 SUNAT SOL).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

ReceiptType = Literal["boleta", "factura"]
RejectionCode = Literal["UNREADABLE_RECEIPT", "NOT_A_RECEIPT"]
WarningCode = Literal[
    "TOTAL_MISMATCH",
    "MISSING_ISSUER_RUC",
    "INVALID_RUC_CHECK_DIGIT",
    "MISSING_ISSUE_DATE",
]

RECEIPT_MESSAGES: dict[str, dict[str, str]] = {
    "UNREADABLE_RECEIPT": {
        "es": (
            "No se pudo leer la información del comprobante. "
            "Sube una imagen o PDF con mayor calidad."
        ),
        "en": (
            "The receipt information could not be read. "
            "Upload a higher-quality image or PDF."
        ),
    },
    "NOT_A_RECEIPT": {
        "es": (
            "El archivo no corresponde a una boleta ni a una factura. "
            "DocLenz solo recibe comprobantes de pago o compra."
        ),
        "en": (
            "The file is neither a sales receipt nor an invoice. "
            "DocLenz only accepts payment or purchase receipts."
        ),
    },
}

_WARNINGS: tuple[WarningCode, ...] = (
    "TOTAL_MISMATCH",
    "MISSING_ISSUER_RUC",
    "INVALID_RUC_CHECK_DIGIT",
    "MISSING_ISSUE_DATE",
)
# Pesos oficiales SUNAT Perú para el dígito verificador de RUC.
_FACTOR_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
# Serie alfanumérica de 4 caracteres + separador + correlativo de 1..8 dígitos.
# Se admite además la forma impresa «SERIE F001 CORRELATIVO 00012345».
_SERIES_CORRELATIVE = re.compile(
    r"\b((?:[FB][A-Z0-9]{3}|E[B0-9][0-9]{2}))"
    r"(?:\s*-\s*|\s+CORRELATIVO\s*:?\s*|\s+N[°ºO]?\s*:?\s*)"
    r"(\d{1,8})\b",
    re.IGNORECASE,
)
_FACTURA_MARKER = re.compile(r"\bFACTURA(?:\s+ELECTRONICA)?\b", re.IGNORECASE)
_BOLETA_MARKER = re.compile(r"\bBOLETA(?:\s+DE\s+VENTA(?:\s+ELECTRONICA)?)?\b", re.IGNORECASE)
_RUC = re.compile(r"\b\d{11}\b")
_AMOUNT_LABEL = re.compile(r"\b(?:TOTAL|SUBTOTAL|IMPORTANTE|IGV|MONTO)\b[^\d\n]{0,12}\d", re.I)
_GATEWAY_MARKERS = re.compile(
    r"TRANSACCION\s+APROBADA|REFERENCIA\s+DE\s+PAGO|TOTAL\s+PAGADO|PAGO\s+APROBADO",
    re.I,
)

_LABEL_PREFIX = re.compile(
    r"^(?:RUC|R\.?\s*U\.?\s*C\.?|DNI|CE|CARNET|PASAPORTE|DOC|DOCUMENTO\b|"
    r"TIPO\s+DE\s+DOC|SENOR\(ES\)|SENORES\b|SENOR\b|CLIENTE|ADQUIRENTE|RAZON\s+SOCIAL|"
    r"EMISOR|EMPRESA|PROVEEDOR|DIRECCION|DOM|FISCAL|DOMICILIO|DIR|FECHA|"
    r"HORA|MONEDA|TIPO\s+DE\s+MONEDA|FORMA\s+DE\s+PAGO|CONDICION|"
    r"MEDIO\s+DE\s+PAGO|SERIE|CORRELATIVO|N[°ºO](?:\s*(?:DE\s+)?DOCUMENTO)?\b|SUB\s*TOTAL|SUBTOTAL|"
    r"IGV|I\.?\s?G\.?\s?V\.?|IMPUESTO\s+GENERAL|TOTAL|IMPORTE|MONTO|GRAVADAS?|VALOR\s+VENTA|"
    r"OP\.?\s+GRAVADAS?|OPERACIONES?\s+GRAVADAS?|DESCUENTOS?|DSCTO|ISC|ICBPER|"
    r"PRECIO|OTROS|PRODUCTO|DESCRIPCION|CANT|ITEM|CODIGO|IMP|U\.?M\.?|P\.?UN\.?|SON)\b",
    re.I,
)
_CUSTOMER_START = re.compile(
    r"^\s*(?:SENOR\(ES\)|SENORES\b|SENOR\b|CLIENTE|ADQUIRIENTE|ADQUIRENTE|TIPO\s+DE\s+DOC|"
    r"DOCUMENTO|DNI\s*/\s*RUC|N[°ºO]\s*(?:DE\s+)?DOCUMENTO)\b",
    re.I,
)
_CUSTOMER_NAME_LABEL = re.compile(
    r"^\s*(?:SENOR\(ES\)|SENORES\b|SENOR\b|CLIENTE|ADQUIRIENTE|ADQUIRENTE)\s*:?", re.I
)
_DOC_LABEL = re.compile(
    r"\b(?:TIPO\s+DE\s+DOC(?:UMENTO)?|DOC\s+NACIONAL\s+DE\s+IDENTIDAD|"
    r"DNI\s*/\s*RUC|N[°ºO]\s*(?:DE\s+)?DOCUMENTO|DOCUMENTO|DNI|RUC|CE|CARNET|PASAPORTE)\b",
    re.I,
)
_ADDRESS_LABEL = re.compile(r"^(?:DOM\.?\s*FISCAL|DOMICILIO\s+FISCAL|DIRECCION|DIR)\b\.?", re.I)
_CUSTOMER_ADDRESS_LABEL = re.compile(
    r"^(?:DIRECCION\s+DEL\s+CLIENTE|DIRECCION|DIR)\b\.?", re.I
)
_ISSUER_NAME_LABEL = re.compile(r"^(?:RAZON\s+SOCIAL|EMISOR|EMPRESA|PROVEEDOR)\b", re.I)
_RUC_LABEL = re.compile(r"\bR\.?\s*U\.?\s*C\.?\b", re.I)
_CORPORATE_SUFFIX = re.compile(
    r"\bS\.?\s*A\.?\s*C\.?(?:\s*S\.?)?\b"
    r"|\bS\.?\s*R\.?\s*L\.?\b"
    r"|\bE\.?\s*I\.?\s*R\.?\s*L\.?\b"
    r"|\bS\.?\s*C\.?\s*R\.?\s*L\.?\b"
    r"|\bS\.?\s*A\.?\s*S\.?\b"
    r"|\bS\.?\s*A\.?\b",
    re.I,
)
_STREET_PREFIX = re.compile(
    r"^(?:AV\.?|AVENIDA|JR\.?|JIRON|CALLE|URB\.?|URBANIZACION|PASAJE|PSJE\.?|"
    r"CARRETERA|CTRA\.?|KM\.?|OFICINA|OF\.?|LOCAL|MZ\.?|LT\.?)\b",
    re.I,
)
_TABLE_HEADER = re.compile(
    r"^\s*(?:PRODUCTO|DESCRIPCION|DESCRIPCIÓN|CANTIDAD|CANT|ITEM|CODIGO)\b", re.I
)
_TOTAL_SECTION = re.compile(
    r"^\s*(?:SON|EXONERADAS?|INAFECTAS?|GRAVADAS?|OP\.?\s+GRAVADAS?|"
    r"OPERACIONES?\s+GRAVADAS?|TOTAL|SUB\s*TOTAL|SUBTOTAL|VALOR\s+VENTA|"
    r"PRECIO\s+DE\s+VENTA\s+TOTAL|IGV|I\.?\s?G\.?\s?V\.?|IMPUESTO\s+GENERAL|"
    r"IMPORTE\s+TOTAL|MONTO\s+TOTAL|FORMA\s+DE\s+PAGO|CONDICION|DESCUENTOS?|"
    r"DSCTO|ISC|ICBPER|OTROS(?:\s+CARGOS|\s+TRIBUTOS)?)\b",
    re.I,
)
_TIME = re.compile(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(AM|PM)?\b", re.I)
_ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_NUMERIC_DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")
_SPANISH_DATE = re.compile(
    r"\b(\d{1,2})\s*(?:de\s+|del\s+)?([A-Za-z]{3,12})\.?\s*(?:de\s+|del\s+)?(\d{4})\b"
)
_SPANISH_MONTHS: dict[str, int] = {
    "enero": 1,
    "ene": 1,
    "febrero": 2,
    "feb": 2,
    "marzo": 3,
    "mar": 3,
    "abril": 4,
    "abr": 4,
    "mayo": 5,
    "may": 5,
    "junio": 6,
    "jun": 6,
    "julio": 7,
    "jul": 7,
    "agosto": 8,
    "ago": 8,
    "septiembre": 9,
    "setiembre": 9,
    "set": 9,
    "sept": 9,
    "sep": 9,
    "octubre": 10,
    "oct": 10,
    "noviembre": 11,
    "nov": 11,
    "diciembre": 12,
    "dic": 12,
}
_NUMBER_TOKEN = re.compile(r"\d[\d.,]*")


class ReceiptRejection(ValueError):
    """Rechazo determinista con código estable, sin texto de excepción."""

    def __init__(self, code: RejectionCode) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ReceiptItemData:
    line_number: int
    quantity: Decimal | None = None
    unit: str | None = None
    description: str = ""
    unit_price: Decimal | None = None
    line_total: Decimal | None = None


@dataclass(frozen=True, slots=True)
class ReceiptData:
    receipt_type: ReceiptType
    series: str | None = None
    correlative: str | None = None
    receipt_number: str | None = None
    issue_date: date | None = None
    issue_time: str | None = None
    due_date: date | None = None
    currency: str = "PEN"
    payment_method: str | None = None
    issuer_ruc: str | None = None
    issuer_name: str | None = None
    issuer_address: str | None = None
    customer_doc_type: str | None = None
    customer_doc_number: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    subtotal: Decimal | None = None
    tax_igv: Decimal | None = None
    discount_amount: Decimal | None = None
    other_charges: Decimal | None = None
    total_amount: Decimal | None = None
    items: tuple[ReceiptItemData, ...] = ()
    extraction_confidence: float = 0.0
    validation_warnings_json: tuple[str, ...] = ()
    title: str = ""


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def valid_ruc_check_digit(ruc: str) -> bool:
    """Comprueba el dígito verificador módulo-11 oficial de un RUC peruano."""

    if len(ruc) != 11 or not ruc.isdigit():
        return False
    weighted = sum(
        int(digit) * weight for digit, weight in zip(ruc[:10], _FACTOR_WEIGHTS, strict=True)
    )
    diff = 11 - (weighted % 11)
    expected = 0 if diff == 10 else (1 if diff == 11 else diff)
    return int(ruc[-1]) == expected


def _parse_amount(raw: str) -> Decimal | None:
    cleaned = raw.strip()
    cleaned = re.sub(r"(?i)^(?:S\s*/?\.?|US\$|\$|SI)\s*", "", cleaned)
    cleaned = cleaned.replace("(", "").replace(")", "").replace(" ", "")
    cleaned = cleaned.strip(".,-") if cleaned.count(",") + cleaned.count(".") == 0 else cleaned
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        decimal_separator = "," if cleaned.rfind(",") > cleaned.rfind(".") else "."
        thousands_separator = "." if decimal_separator == "," else ","
        cleaned = cleaned.replace(thousands_separator, "").replace(decimal_separator, ".")
    elif "," in cleaned:
        pieces = cleaned.split(",")
        cleaned = cleaned.replace(",", "." if len(pieces[-1]) <= 2 else "")
    elif "." in cleaned and len(cleaned.split(".")[-1]) > 2:
        cleaned = cleaned.replace(".", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_quantity(raw: str) -> Decimal | None:
    """Cantidades con hasta 4 decimales (`1.0000`, `2.5000`, `1,5`).

    ``_parse_amount`` interpreta tres o más decimales como separador de miles;
    una cantidad SUNAT sí puede tenerlos, así que se parsea aparte.
    """

    cleaned = raw.strip()
    if re.fullmatch(r"\d{1,6}[.,]\d{1,4}", cleaned):
        try:
            return Decimal(cleaned.replace(",", "."))
        except InvalidOperation:
            return None
    return _parse_amount(cleaned)


def _parse_date(raw: str) -> date | None:
    folded = _fold(raw).strip()
    iso = _ISO_DATE.search(folded)
    if iso is not None:
        try:
            return date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
        except ValueError:
            return None
    numeric = _NUMERIC_DATE.search(folded)
    if numeric is not None:
        try:
            return date(int(numeric.group(3)), int(numeric.group(2)), int(numeric.group(1)))
        except ValueError:
            return None
    spanish = _SPANISH_DATE.search(folded)
    if spanish is not None:
        month = _SPANISH_MONTHS.get(spanish.group(2).lower().rstrip("."))
        if month is None:
            return None
        try:
            return date(int(spanish.group(3)), month, int(spanish.group(1)))
        except ValueError:
            return None
    return None


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _clean_value(raw: str) -> str:
    return raw.strip(" \t:-#")


def _is_label_line(line: str) -> bool:
    folded = _fold(line).strip()
    if not folded:
        return True
    if folded.endswith(":"):
        return True
    return _LABEL_PREFIX.match(folded) is not None


def _is_table_header(line: str) -> bool:
    return _TABLE_HEADER.match(_fold(line)) is not None


def _is_total_section(line: str) -> bool:
    return _TOTAL_SECTION.match(_fold(line)) is not None


def _field_from_lines(lines: list[str], pattern: re.Pattern[str]) -> str | None:
    for index, line in enumerate(lines):
        folded = _fold(line)
        match = pattern.search(folded)
        if match is None:
            continue
        tail = _clean_value(line[match.end() :])
        if tail and not _is_label_line(tail):
            return tail
        if index + 1 < len(lines):
            following = _clean_value(lines[index + 1])
            if following and not _is_label_line(following) and not _is_total_section(following):
                return following
    return None


def _amount_from_line(line: str, start: int) -> Decimal | None:
    tail = _fold(line)[start:]
    # `(18.00)`, `(18)` y `(18%)` son tasas de IGV, no importes.
    tail = re.sub(
        r"\(\s*\d{1,3}(?:\.\d+)?\s*%?\s*\)|\b\d{1,3}(?:\.\d+)?\s*%",
        " ",
        tail,
        flags=re.I,
    )
    for token in _NUMBER_TOKEN.findall(tail):
        amount = _parse_amount(token)
        if amount is not None:
            return amount
    return None


def _amounts_for_labels(
    lines: list[str], patterns: tuple[re.Pattern[str], ...]
) -> list[Decimal]:
    """Importes asociados a cada etiqueta, en orden de prioridad del patrón.

    Recorre todas las etiquetas: los cargos adicionales (`ICBPER`, `ISC`,
    `OTROS CARGOS`, `OTROS TRIBUTOS`) se suman entre sí, mientras que los
    llamadores de subtotal/IGV/total toman el primer valor.
    """

    amounts: list[Decimal] = []
    for compiled in patterns:
        for index, line in enumerate(lines):
            match = compiled.search(_fold(line))
            if match is None:
                continue
            amount = _amount_from_line(line, match.end())
            if amount is None and index + 1 < len(lines) and not _is_label_line(lines[index + 1]):
                amount = _amount_from_line(lines[index + 1], 0)
            if amount is not None:
                amounts.append(amount)
                break
    return amounts


def _compile_labels(patterns: tuple[str, ...]) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(pattern, re.I) for pattern in patterns)


_SUBTOTAL_LABELS = _compile_labels(
    (
        r"^TOTAL\s+OP\.?\s+GRAVADAS?\b",
        r"^TOTAL\s+VALOR\s+VENTA\b",
        r"^OPERACIONES\s+GRAVADAS?\b",
        r"^OP\.?\s+GRAVADAS?\b",
        r"^OPERACION\s+GRAVADA\b",
        r"^SUB\s+TOTAL\s+VENTAS\b",
        r"^SUB\s*TOTAL\b",
        r"^GRAVADAS?\b",
        r"^VALOR\s+VENTA\b",
    )
)
_IGV_LABELS = _compile_labels(
    (r"^I\.?\s?G\.?\s?V\.?\b", r"^IMPUESTO\s+GENERAL\b")
)
_DISCOUNT_LABELS = _compile_labels(
    (
        r"^DESCUENTO\s+GLOBAL\b",
        r"^TOTALES\s+DESCUENTOS\b",
        r"^TOTAL\s+DESCUENTOS\b",
        r"^DESCUENTOS?\b",
        r"^DSCTO\b",
    )
)
_OTHER_LABELS = _compile_labels(
    (r"^OTROS\s+CARGOS\b", r"^ISC\b", r"^ICBPER\b", r"^OTROS\s+TRIBUTOS\b")
)
_TOTAL_LABELS = _compile_labels(
    (
        r"^IMPORTE\s+TOTAL\b",
        r"^PRECIO\s+DE\s+VENTA\s+TOTAL\b",
        r"^TOTAL\s+A\s+PAGAR\b",
        r"^MONTO\s+TOTAL\b",
        r"^TOTAL\s+VENTA\b",
        r"^SON\b",
        r"^TOTAL\b",
    )
)
_DATE_ISSUE_LABEL = re.compile(
    r"^(?:"
    r"FECHA\s+DE\s+EMISION|"
    r"FECHA\s+EMISION|"
    r"FEC\.?\s+(?:DE\s+)?EMISION|"
    r"F\.?\s+(?:DE\s+)?EMISION|"
    r"EMITIDO\s+EL|"
    r"FECHA(?!\s+DE\s+VENCIMIENTO)(?!\s+VENC\b)"
    r")\b",
    re.I,
)
_DATE_DUE_LABEL = re.compile(
    r"^(?:"
    r"FECHA\s+DE\s+VENCIMIENTO|"
    r"FECHA\s+VENCIMIENTO|"
    r"FEC\.?\s+VENC(?:IMIENTO)?\.?|"
    r"F\.?\s+(?:DE\s+)?VENC(?:IMIENTO)?\.?|"
    r"VENCIMIENTO"
    r")\b",
    re.I,
)
_DATE_ANY_LABEL = re.compile(
    r"FECHA|EMISION|VENC|EMITIDO", re.I
)
_PAYMENT_LABELS = (
    re.compile(r"^FORMA\s+DE\s+PAGO\b", re.I),
    re.compile(r"^CONDICION(?:\s+DE\s+PAGO)?\b", re.I),
    re.compile(r"^MEDIO\s+DE\s+PAGO\b", re.I),
)
_PAYMENT_METHODS = {
    "AL CONTADO": "Contado",
    "CONTADO": "Contado",
    "TARJETA": "Tarjeta",
    "YAPE": "Yape",
    "PLIN": "Plin",
    "TRANSFERENCIA": "Transferencia",
    "DEPOSITO": "Depósito",
    "EFECTIVO": "Efectivo",
    "CREDITO": "Crédito",
}
_CURRENCY_VALUE = re.compile(
    r"(?:S\s*/\.?|US\$|\$|SOL|SOLES|NUEVOS\s+SOLES|PEN|USD|DOLARES?|EUROS?|EUR)",
    re.I,
)
_MAX_BLOCK_LABELS = 12
_AMOUNT_LABEL_GROUPS: tuple[tuple[re.Pattern[str], ...], ...] = (
    _SUBTOTAL_LABELS,
    _IGV_LABELS,
    _DISCOUNT_LABELS,
    _OTHER_LABELS,
    _TOTAL_LABELS,
)


def _matches_amount_label(line: str) -> bool:
    folded = _fold(line)
    return any(pattern.search(folded) for group in _AMOUNT_LABEL_GROUPS for pattern in group)


def _is_amount_only_line(line: str) -> bool:
    folded = _fold(line).strip()
    folded = re.sub(r"(?i)^(?:S\s*/\.?|US\$|\$)\s*", "", folded)
    return re.fullmatch(r"[-\d.,\s]+", folded) is not None and any(
        character.isdigit() for character in folded
    )


def _label_kind(line: str) -> str | None:
    """Tipo de etiqueta escalar apta para el emparejamiento 2 columnas."""

    folded = _fold(line).strip()
    if not folded:
        return None
    if folded.endswith(":"):
        core = folded.rstrip(":").strip()
        if _DATE_DUE_LABEL.match(core):
            return "due_date"
        if _DATE_ISSUE_LABEL.match(core):
            return "date"
        if re.fullmatch(r"(?:TIPO\s+DE\s+MONEDA|MONEDA)", core, re.I):
            return "currency"
        if re.fullmatch(
            r"(?:FORMA\s+DE\s+PAGO|CONDICION(?:\s+DE\s+PAGO)?|MEDIO\s+DE\s+PAGO)",
            core,
            re.I,
        ):
            return "payment"
        if re.fullmatch(
            r"(?:TIPO\s+DE\s+DOC(?:UMENTO)?|DNI|RUC|CE|CARNET|PASAPORTE|DOC)",
            core,
            re.I,
        ):
            return "doc_type"
        if re.fullmatch(
            r"(?:N[°ºO]\s*(?:DE\s+)?DOCUMENTO|N[°ºO]\s*DOC|DOCUMENTO)",
            core,
            re.I,
        ):
            return "doc_number"
        if re.fullmatch(
            r"(?:SENOR(?:\(ES\)|ES)?|CLIENTE|ADQUIRIENTE|ADQUIRENTE|RAZON\s+SOCIAL|"
            r"EMISOR|EMPRESA|PROVEEDOR)",
            core,
            re.I,
        ):
            return "name"
        if re.fullmatch(
            r"(?:DIRECCION(?:\s+DEL\s+CLIENTE|\s+FISCAL)?|DOMICILIO\s+FISCAL|"
            r"DOM\.?\s*FISCAL|DIR)",
            core,
            re.I,
        ):
            return "address"
        if _matches_amount_label(core):
            return "amount"
        return None
    if _matches_amount_label(folded) and _amount_from_line(line, 0) is None:
        return "amount"
    if _DATE_DUE_LABEL.match(folded):
        return "due_date"
    if _DATE_ISSUE_LABEL.match(folded) and _parse_date(folded) is None:
        return "date"
    return None


def _value_matches_kind(kind: str, value: str) -> bool:
    folded = _fold(value).strip()
    if not folded:
        return False
    if kind in {"date", "due_date"}:
        return _parse_date(value) is not None
    if kind == "currency":
        return _CURRENCY_VALUE.fullmatch(folded) is not None
    if kind == "payment":
        upper = folded.upper()
        return any(key in upper for key in _PAYMENT_METHODS)
    if kind == "doc_type":
        return (
            re.fullmatch(r"(?:DNI|RUC|CE|CARNET|PASAPORTE|DOC)", folded, re.I) is not None
        )
    if kind == "doc_number":
        return (
            re.fullmatch(r"[A-Z0-9]{6,12}", folded) is not None
            and any(character.isdigit() for character in folded)
        )
    if kind == "amount":
        return _is_amount_only_line(value)
    return (
        len(folded.split()) <= 8
        and re.search(r"[A-Za-zÀ-ÿ]{2,}", folded) is not None
        and _parse_date(value) is None
        and not _is_amount_only_line(value)
        and not _is_table_header(value)
        and not _is_total_section(value)
    )


def _merge_scalar_blocks(lines: list[str]) -> list[str]:
    """Une bloques de ``k`` etiquetas seguidas de ``k`` valores en una línea.

    Los A4 peruanos de 2 columnas separan el bloque de etiquetas
    (``Señores:``, ``Fecha de Emisión:``, ``Moneda:``…) del bloque de valores.
    Solo se fusiona cuando hay al menos 2 etiquetas consecutivas y cada valor
    encaja con el tipo de su etiqueta, para no alterar tickets ni tablas.
    """

    merged: list[str] = []
    index = 0
    total = len(lines)
    while index < total:
        kind = _label_kind(lines[index])
        if kind is None:
            merged.append(lines[index])
            index += 1
            continue
        run: list[tuple[int, str]] = [(index, kind)]
        cursor = index + 1
        while cursor < total and len(run) < _MAX_BLOCK_LABELS:
            next_kind = _label_kind(lines[cursor])
            if next_kind is None:
                break
            run.append((cursor, next_kind))
            cursor += 1
        if len(run) < 2:
            merged.append(lines[index])
            index += 1
            continue
        values: list[str] = []
        probe = cursor
        matched = True
        for _, run_kind in run:
            if probe >= total or not _value_matches_kind(run_kind, lines[probe]):
                matched = False
                break
            values.append(lines[probe])
            probe += 1
        if not matched:
            merged.append(lines[index])
            index += 1
            continue
        for (line_index, _), value in zip(run, values, strict=True):
            merged.append(f"{lines[line_index]} {value}")
        index = probe
    return merged


def _extract_labeled_date(
    lines: list[str],
    label: re.Pattern[str],
    excluded: re.Pattern[str] | None = None,
) -> date | None:
    for index, line in enumerate(lines):
        folded = _fold(line)
        if excluded is not None and excluded.search(folded):
            continue
        match = label.search(folded)
        if match is None:
            continue
        parsed = _parse_date(folded[match.end() :])
        if parsed is not None:
            return parsed
        if index + 1 < len(lines) and _DATE_ANY_LABEL.search(_fold(lines[index + 1])) is None:
            parsed = _parse_date(lines[index + 1])
            if parsed is not None:
                return parsed
    return None


def _extract_time(lines: list[str]) -> str | None:
    for line in lines:
        match = _TIME.search(_fold(line))
        if match is None:
            continue
        hour = int(match.group(1))
        minute, second, meridiem = match.group(2), match.group(3), match.group(4)
        if meridiem:
            if meridiem.upper() == "PM" and hour < 12:
                hour += 12
            elif meridiem.upper() == "AM" and hour == 12:
                hour = 0
            return f"{hour:02d}:{minute}"
        if second:
            return f"{hour:02d}:{minute}:{second}"
        return f"{hour:02d}:{minute}"
    return None


def _extract_currency(lines: list[str], text: str) -> str:
    value = _field_from_lines(lines, re.compile(r"^(?:TIPO\s+DE\s+MONEDA|MONEDA)\b", re.I))
    if value:
        folded = _fold(value).upper()
        if re.search(r"\bDOLAR|\bUSD\b|US\$", folded):
            return "USD"
        if re.search(r"\bEUROS?\b|\bEUR\b", folded):
            return "EUR"
        if re.search(r"\bSOLES?\b|\bPEN\b|\bNUEVOS\s+SOLES\b", folded):
            return "PEN"
    whole = _fold(text)
    if re.search(r"US\$|\bUSD\b|\bD[OÓ]LARES?\b|\bDOLAR(?:ES)?\s+AMERICANOS?\b", whole, re.I):
        return "USD"
    if re.search(r"\bEUROS?\b|\bEUR\b", whole, re.I):
        return "EUR"
    if re.search(r"S\s*/\s*\.?|\bSOLES?\b|\bPEN\b|\bSON\s*:", whole, re.I):
        return "PEN"
    return "PEN"


def _extract_payment_method(lines: list[str]) -> str | None:
    for pattern in _PAYMENT_LABELS:
        value = _field_from_lines(lines, pattern)
        if value is None:
            continue
        folded = _fold(value).upper()
        for key, canonical in _PAYMENT_METHODS.items():
            if key in folded:
                return canonical
    return None


def _issuer_ruc(lines: list[str]) -> str | None:
    for line in lines:
        if _RUC_LABEL.search(_fold(line)):
            match = _RUC.search(line)
            if match is not None:
                return match.group(0)
    for line in lines:
        match = _RUC.search(line)
        if match is not None:
            return match.group(0)
    return None


def _is_issuer_name_candidate(line: str) -> bool:
    """Línea apta como razón social (CA-04): descarta etiquetas y ruido."""

    folded = _fold(line).strip()
    if (
        not folded
        or _is_label_line(line)
        or _is_table_header(line)
        or _is_total_section(line)
        or _ADDRESS_LABEL.match(folded) is not None
        or _CUSTOMER_ADDRESS_LABEL.match(folded) is not None
        or _STREET_PREFIX.match(folded) is not None
    ):
        return False
    if re.search(r"\b(?:FACTURA|BOLETA|TICKET|PASARELA)\b", folded, re.I):
        return False
    if re.search(r"\b\d{4,}\b", folded):
        return False
    if len(folded) < 6 or not re.search(r"[A-Za-zÀ-ÿ]", line):
        return False
    has_suffix = _CORPORATE_SUFFIX.search(folded) is not None
    # A01 (IMP10-T03): sin sufijo societario, los dígitos sueltos y las comas
    # delatan direcciones sin prefijo (`Los Olivos 321, Lima`), no razones sociales.
    if not has_suffix and (re.search(r"\d", folded) is not None or "," in folded):
        return False
    return len(folded.split()) >= 2 or has_suffix


def _issuer_name_above_ruc(lines: list[str]) -> str | None:
    """Busca la razón social justo encima de la línea `RUC:` del emisor (CA-04)."""

    ruc_index: int | None = None
    for index, line in enumerate(lines):
        if _RUC_LABEL.search(_fold(line)) and _RUC.search(line) is not None:
            ruc_index = index
            break
    if ruc_index is None:
        return None
    candidates: list[str] = []
    for index in range(ruc_index - 1, -1, -1):
        line = lines[index]
        if _is_issuer_name_candidate(line):
            candidates.append(line.strip()[:300])
    for candidate in candidates:
        if _CORPORATE_SUFFIX.search(_fold(candidate)) is not None:
            return candidate
    return candidates[0] if candidates else None


def _issuer_name(lines: list[str]) -> str | None:
    value = _field_from_lines(lines, _ISSUER_NAME_LABEL)
    if value is not None:
        return value[:300]
    above_ruc = _issuer_name_above_ruc(lines)
    if above_ruc is not None:
        return above_ruc
    for line in lines:
        if not _is_issuer_name_candidate(line):
            continue
        return line.strip()[:300]
    return None


def _joined_address(lines: list[str], start: int, limit: int) -> str | None:
    match = _ADDRESS_LABEL.match(_fold(lines[start]))
    if match is None:
        return None
    first = _clean_value(lines[start][match.end() :])
    if not first or _is_label_line(first) or _is_table_header(first):
        return None
    parts = [first]
    for line in lines[start + 1 : limit]:
        stripped = line.strip()
        if (
            not stripped
            or _is_label_line(stripped)
            or _is_total_section(stripped)
            or _is_table_header(stripped)
            or re.fullmatch(r"[\d.,]+", stripped)
        ):
            break
        parts.append(stripped)
    return " ".join(parts)[:2000]


def _issuer_address(lines: list[str], limit: int) -> str | None:
    for index in range(limit):
        if _ADDRESS_LABEL.match(_fold(lines[index])) is not None:
            return _joined_address(lines, index, limit)
    return None


def _doc_type_from_text(text: str) -> str | None:
    folded = _fold(text).upper()
    if "NACIONAL DE IDENTIDAD" in folded or re.search(r"\bDNI\b", folded):
        return "DNI"
    if re.search(r"\bRUC\b", folded):
        return "RUC"
    if re.search(r"\b(?:CE|CARNET)\b", folded):
        return "CE"
    if re.search(r"\bPASAPORTE\b", folded):
        return "PASAPORTE"
    return None


def _doc_number(raw: str, doc_type: str | None) -> str | None:
    if doc_type == "RUC":
        pattern = r"\b(\d{11})\b"
    elif doc_type == "DNI":
        pattern = r"\b(\d{8})\b"
    elif doc_type in {"CE", "PASAPORTE"}:
        pattern = r"\b((?=[A-Z0-9]*\d)[A-Z0-9]{6,12})\b"
    else:
        pattern = r"\b(\d{8,11})\b"
    match = re.search(pattern, _fold(raw), re.I)
    return match.group(1) if match is not None else None


def _clean_customer_name(raw: str) -> str | None:
    value = re.sub(
        r"(?i)^(?:RUC|DNI|CE|CARNET|PASAPORTE|DOC\.?\s*NACIONAL\s+DE\s+IDENTIDAD|"
        r"TIPO\s+DE\s+DOC(?:UMENTO)?|N[°ºO]\s*(?:DE\s+)?DOCUMENTO)\b[\s:]*",
        "",
        raw.strip(),
    )
    value = re.sub(r"\b\d{7,11}\b", " ", value).strip(" \t:-#,")
    if not value or _is_label_line(value) or not re.search(r"[A-Za-zÀ-ÿ]{2,}", value):
        return None
    return value[:300]


def _customer_name(lines: list[str], start: int) -> str | None:
    zone = lines[start:]
    for index, line in enumerate(zone):
        match = _CUSTOMER_NAME_LABEL.match(_fold(line))
        if match is None:
            continue
        candidate = _clean_customer_name(line[match.end() :])
        if candidate is not None:
            return candidate
        for following in zone[index + 1 : index + 3]:
            if _is_label_line(following) or _is_total_section(following):
                continue
            candidate = _clean_customer_name(following)
            if candidate is not None:
                return candidate
            break
    return None


def _customer_doc(
    lines: list[str], start: int, text: str, receipt_type: ReceiptType
) -> tuple[str | None, str | None]:
    zone = lines[start:]
    pending_type: str | None = None
    for index, line in enumerate(zone):
        folded = _fold(line)
        match = _DOC_LABEL.search(folded)
        if match is None:
            continue
        explicit = _doc_type_from_text(folded)
        effective = explicit or pending_type
        if explicit is not None:
            pending_type = explicit
        tail = line[match.end() :]
        number = _doc_number(tail, effective)
        if number is None and index + 1 < len(zone) and not _is_label_line(zone[index + 1]):
            number = _doc_number(zone[index + 1], effective)
        if number is None:
            continue
        doc_type = effective
        if doc_type == "DNI" and len(number) == 11:
            doc_type = "RUC"
        if doc_type == "RUC" and len(number) == 8:
            doc_type = "DNI"
        if doc_type is None:
            doc_type = "DNI" if len(number) == 8 else "RUC" if len(number) == 11 else "CE"
        return doc_type, number
    rucs = re.findall(r"\b\d{11}\b", _fold(text))
    if receipt_type == "factura" and len(set(rucs)) >= 2:
        return "RUC", rucs[1]
    for line in zone:
        number = _doc_number(line, None)
        if number is not None:
            return ("DNI" if len(number) == 8 else "RUC"), number
    return None, None


def _customer_address(lines: list[str], start: int) -> str | None:
    for index in range(start, len(lines)):
        if _CUSTOMER_ADDRESS_LABEL.match(_fold(lines[index])) is None:
            continue
        match = _CUSTOMER_ADDRESS_LABEL.match(_fold(lines[index]))
        assert match is not None
        first = _clean_value(lines[index][match.end() :])
        if not first or _is_label_line(first) or _is_table_header(first):
            return None
        parts = [first]
        for following in lines[index + 1 :]:
            stripped = following.strip()
            if (
                not stripped
                or _is_label_line(stripped)
                or _is_table_header(stripped)
                or _is_total_section(stripped)
            ):
                break
            parts.append(stripped)
        return " ".join(parts)[:2000]
    return None


def _is_number(token: str) -> bool:
    return re.fullmatch(r"\d[\d.,]*", token) is not None


def _is_unit(token: str) -> bool:
    return re.fullmatch(r"[A-Za-zÀ-ÿ]{1,4}\.?", token) is not None


_KNOWN_UNITS = frozenset(
    {
        "NIU",
        "ZZ",
        "UND",
        "UNI",
        "UN",
        "KGM",
        "KG",
        "CJA",
        "CJ",
        "CAJ",
        "LT",
        "LTS",
        "MTS",
        "M",
        "BOL",
        "PQT",
        "DOC",
        "GLL",
        "SET",
        "PZA",
    }
)


def _is_known_unit(token: str) -> bool:
    return _fold(token).strip().upper().rstrip(".") in _KNOWN_UNITS


def _parse_numeric_tokens(tokens: list[str]) -> list[Decimal | None]:
    return [_parse_amount(token) for token in tokens if _is_number(token)]


def _parse_wide_item(
    tokens: list[str],
) -> tuple[str, str, str | None, list[Decimal | None]] | None:
    """Ítem de tabla ancha con todos los importes al final de la fila.

    Cubre los layouts A4 de SUNAT SOL y PSE/OSE peruanos
    (``[N°] Cant. [Unid.] [Código] Descripción Precio base IGV P. Unit. Subtotal``),
    incluidas cantidades con 4 decimales y unidades ``NIU/ZZ/UND/KGM/CJA``.
    """

    if len(tokens) < 5 or not _is_number(tokens[0]):
        return None
    tail_start = len(tokens)
    while tail_start > 1 and _is_number(tokens[tail_start - 1]):
        tail_start -= 1
    tail = tokens[tail_start:]
    if len(tail) < 2 or tail_start <= 1:
        return None
    head = tokens[:tail_start]
    quantity = head[0]
    unit: str | None = None
    description_start = 1
    for position in range(1, min(4, len(head))):
        if _is_known_unit(head[position]) and _is_number(head[position - 1]):
            unit = head[position]
            quantity = head[position - 1]
            description_start = position + 1
            break
    # El código (numérico) puede seguir a la unidad y nunca es descripción.
    if unit is not None and description_start < len(head) and _is_number(head[description_start]):
        description_start += 1
    description = " ".join(head[description_start:]).strip()
    if not description or not re.search(r"[A-Za-zÀ-ÿ]{2,}", description):
        return None
    amounts = _parse_numeric_tokens(tail)
    if len(amounts) < 2:
        return None
    return description, quantity, unit, amounts[-2:]


def _parse_item_line(
    line: str,
) -> tuple[str, str, str | None, list[Decimal | None]] | None:
    """Devuelve (descripción, cantidad, unidad, importes) para una línea de ítem."""

    tokens = line.split()
    if len(tokens) < 4:
        return None
    # (1) Retail con código inicial de 8..14 dígitos.
    if re.fullmatch(r"\d{8,14}", tokens[0]):
        for index in range(len(tokens) - 2, 0, -1):
            if (
                _is_unit(tokens[index])
                and _is_number(tokens[index - 1])
                and all(_is_number(token) for token in tokens[index + 1 :])
            ):
                description = " ".join(tokens[1 : index - 1])
                return (
                    description,
                    tokens[index - 1],
                    tokens[index],
                    _parse_numeric_tokens(tokens[index + 1 :]),
                )
        return None
    if not _is_number(tokens[0]):
        # (4) Ticket térmico POS: descripción, cantidad, unidad, precio, importe.
        for index in range(len(tokens) - 2, 1, -1):
            if (
                _is_unit(tokens[index])
                and _is_number(tokens[index - 1])
                and all(_is_number(token) for token in tokens[index + 1 :])
            ):
                return (
                    " ".join(tokens[: index - 1]),
                    tokens[index - 1],
                    tokens[index],
                    _parse_numeric_tokens(tokens[index + 1 :]),
                )
        return None
    wide = _parse_wide_item(tokens)
    if wide is not None:
        return wide
    # (3) Factura A4: cantidad, unidad, descripción, precio, importe.
    if len(tokens[0]) <= 4 and _is_unit(tokens[1]):
        if _is_number(tokens[-1]) and _is_number(tokens[-2]):
            return (
                " ".join(tokens[2:-2]),
                tokens[0],
                tokens[1],
                _parse_numeric_tokens(tokens[-2:]),
            )
    # (2) OSE / efact: [orden] cantidad descripción [bruto/dscto] UM importe.
    for index in range(len(tokens) - 2, 1, -1):
        if not _is_unit(tokens[index]) or not all(
            _is_number(token) for token in tokens[index + 1 :]
        ):
            continue
        qty_index = 1 if _is_number(tokens[1]) else 0
        first_number = next(
            (cursor for cursor in range(qty_index + 1, index) if _is_number(tokens[cursor])),
            index,
        )
        amounts = _parse_numeric_tokens(tokens[first_number:index])
        amounts.extend(_parse_numeric_tokens(tokens[index + 1 :]))
        return (
            " ".join(tokens[qty_index + 1 : first_number]),
            tokens[qty_index],
            tokens[index],
            amounts,
        )
    return None


_LABELED_ITEM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("quantity", re.compile(r"\bCANT(?:IDAD)?\s*[:=]\s*(\d{1,4})\b", re.I)),
    ("unit", re.compile(r"\bU\.?\s?M\.?\s*[:=]\s*([A-Za-zÀ-ÿ]{1,4})\b", re.I)),
    ("unit_price", re.compile(r"\bP\.?\s?UN(?:ITARIO)?\s*[:=]\s*(\d[\d.,]*)\b", re.I)),
    ("line_total", re.compile(r"\bIMP(?:ORTE)?\s*[:=]\s*(\d[\d.,]*)\b", re.I)),
)


def _parse_labeled_item(line: str) -> dict[str, str] | None:
    folded = _fold(line)
    values: dict[str, str] = {}
    for key, pattern in _LABELED_ITEM_PATTERNS:
        match = pattern.search(folded)
        if match is not None:
            values[key] = match.group(1)
    return values or None


def _items_bounds(lines: list[str]) -> tuple[int, int]:
    start: int | None = None
    for index, line in enumerate(lines):
        if _is_table_header(line):
            start = index + 1
            break
    if start is None:
        for index, line in enumerate(lines):
            if _parse_item_line(line.strip()) is not None:
                start = index
                break
    if start is None:
        return len(lines), len(lines)
    end = next(
        (index for index in range(start, len(lines)) if _is_total_section(lines[index])),
        len(lines),
    )
    return start, end


def _header_end(lines: list[str]) -> int:
    """Fin de la cabecera: antes de la tabla de ítems (o todo el texto)."""

    for index, line in enumerate(lines):
        if _is_table_header(line):
            return index
    return len(lines)


def _build_item(
    description: str,
    quantity: Decimal | None,
    unit: str | None,
    unit_price: Decimal | None,
    line_total: Decimal | None,
    line_number: int,
) -> ReceiptItemData | None:
    clean = description.strip(" \t:-#,")
    if len(clean) < 2 or not re.search(r"[A-Za-zÀ-ÿ]{2,}", clean):
        return None
    return ReceiptItemData(
        line_number=line_number,
        quantity=quantity,
        unit=unit,
        description=clean[:2000],
        unit_price=unit_price,
        line_total=line_total,
    )


def _extract_items(lines: list[str]) -> tuple[ReceiptItemData, ...]:
    start, end = _items_bounds(lines)
    items: list[ReceiptItemData] = []
    pending_description: str | None = None
    labeled: dict[str, str] = {}
    last_was_item = False
    for line in lines[start:end]:
        stripped = line.strip()
        if not stripped or _is_label_line(stripped) or _is_table_header(stripped):
            continue
        if _is_total_section(stripped):
            continue
        parsed = _parse_item_line(stripped)
        if parsed is not None:
            description, quantity, unit, amounts = parsed
            if pending_description:
                description = f"{pending_description} {description}"
                pending_description = None
            item = _build_item(
                description,
                _parse_quantity(quantity),
                unit,
                amounts[0] if amounts else None,
                amounts[-1] if amounts else None,
                len(items) + 1,
            )
            if item is not None:
                items.append(item)
            last_was_item = True
            continue
        labeled_update = _parse_labeled_item(stripped)
        if labeled_update is not None:
            labeled.update(labeled_update)
            if "line_total" in labeled:
                item = _build_item(
                    pending_description or "",
                    _parse_amount(labeled.get("quantity", "")),
                    labeled.get("unit"),
                    _parse_amount(labeled.get("unit_price", "")),
                    _parse_amount(labeled["line_total"]),
                    len(items) + 1,
                )
                if item is not None:
                    items.append(item)
                pending_description = None
                labeled = {}
            last_was_item = False
            continue
        if re.search(r"[A-Za-zÀ-ÿ]{2,}", stripped):
            if last_was_item and items:
                previous = items[-1]
                items[-1] = replace(
                    previous,
                    description=f"{previous.description} {stripped}"[:2000],
                )
            else:
                pending_description = stripped
            last_was_item = False
    return tuple(items)


def recompute_warnings(receipt: ReceiptData) -> tuple[str, ...]:
    """Recalcula warnings a partir de los valores vigentes (también en edición)."""

    warnings: list[str] = []
    if not receipt.issuer_ruc:
        warnings.append("MISSING_ISSUER_RUC")
    elif not valid_ruc_check_digit(receipt.issuer_ruc):
        warnings.append("INVALID_RUC_CHECK_DIGIT")
    if not receipt.issue_date:
        warnings.append("MISSING_ISSUE_DATE")
    if receipt.total_amount is not None and receipt.subtotal is not None:
        components = receipt.subtotal + (receipt.tax_igv or Decimal(0))
        components -= receipt.discount_amount or Decimal(0)
        components += receipt.other_charges or Decimal(0)
        if abs(components - receipt.total_amount) > Decimal("0.01"):
            warnings.append("TOTAL_MISMATCH")
    return tuple(code for code in _WARNINGS if code in warnings)


def _confidence(receipt: ReceiptData) -> float:
    present = (
        receipt.series,
        receipt.correlative,
        receipt.issue_date,
        receipt.issuer_ruc,
        receipt.issuer_name,
        receipt.customer_doc_number,
        receipt.subtotal,
        receipt.tax_igv,
        receipt.total_amount,
        bool(receipt.items),
    )
    found = sum(1 for value in present if value not in {None, "", False})
    return round(min(1.0, max(0.05, found / len(present))), 3)


def classify_receipt(text: str) -> ReceiptData:
    """Clasifica y extrae un comprobante SUNAT, o rechaza con código estable."""

    alnum = sum(character.isalnum() for character in text)
    letters = sum(character.isalpha() for character in text)
    non_space = sum(not character.isspace() for character in text)
    if (
        not text.strip()
        or alnum < 12
        or letters < 3
        or non_space < 12
        or alnum / max(1, non_space) < 0.45
    ):
        raise ReceiptRejection("UNREADABLE_RECEIPT")

    folded = _fold(text)
    match = _SERIES_CORRELATIVE.search(folded)
    if match is None:
        raise ReceiptRejection("NOT_A_RECEIPT")
    series = re.sub(r"\s+", "", match.group(1)).upper()
    correlative = match.group(2)
    type_marker = bool(_FACTURA_MARKER.search(folded) or _BOLETA_MARKER.search(folded))
    if _GATEWAY_MARKERS.search(folded) and not type_marker:
        # Constancia de pasarela de pago: nunca es boleta ni factura SUNAT.
        raise ReceiptRejection("NOT_A_RECEIPT")
    structural = (type_marker, bool(_RUC.search(folded)), bool(_AMOUNT_LABEL.search(folded)))
    if not any(structural):
        raise ReceiptRejection("NOT_A_RECEIPT")

    if _FACTURA_MARKER.search(folded):
        receipt_type: ReceiptType = "factura"
    elif _BOLETA_MARKER.search(folded):
        receipt_type = "boleta"
    else:
        receipt_type = "factura" if series[0] in {"F", "E"} else "boleta"

    lines = _lines(text)
    # IMP15-T01/CA-03: los A4 de 2 columnas separan etiquetas y valores en
    # bloques consecutivos; se recomponen antes de extraer campos escalares.
    scalar_lines = _merge_scalar_blocks(lines)
    header_end = _header_end(scalar_lines)
    header_lines = scalar_lines[:header_end]
    customer_start = next(
        (index for index, line in enumerate(scalar_lines) if _CUSTOMER_START.match(_fold(line))),
        len(scalar_lines),
    )
    doc_type, customer_number = _customer_doc(
        scalar_lines, customer_start, folded, receipt_type
    )
    other_charges = sum(_amounts_for_labels(scalar_lines, _OTHER_LABELS), Decimal(0))
    receipt = ReceiptData(
        receipt_type=receipt_type,
        series=series,
        correlative=correlative,
        receipt_number=f"{series}-{correlative}",
        issue_date=_extract_labeled_date(header_lines, _DATE_ISSUE_LABEL, _DATE_DUE_LABEL),
        issue_time=_extract_time(header_lines),
        due_date=_extract_labeled_date(header_lines, _DATE_DUE_LABEL),
        currency=_extract_currency(scalar_lines, text),
        payment_method=_extract_payment_method(scalar_lines),
        issuer_ruc=_issuer_ruc(scalar_lines[:customer_start]),
        issuer_name=_issuer_name(scalar_lines[:customer_start]),
        issuer_address=_issuer_address(scalar_lines, customer_start),
        customer_doc_type=doc_type,
        customer_doc_number=customer_number,
        customer_name=_customer_name(scalar_lines, customer_start),
        customer_address=_customer_address(scalar_lines, customer_start),
        subtotal=next(iter(_amounts_for_labels(scalar_lines, _SUBTOTAL_LABELS)), None),
        tax_igv=next(iter(_amounts_for_labels(scalar_lines, _IGV_LABELS)), None),
        discount_amount=next(iter(_amounts_for_labels(scalar_lines, _DISCOUNT_LABELS)), None),
        other_charges=other_charges if other_charges else None,
        total_amount=next(iter(_amounts_for_labels(scalar_lines, _TOTAL_LABELS)), None),
        items=_extract_items(lines),
    )
    receipt = replace(
        receipt,
        extraction_confidence=_confidence(receipt),
        validation_warnings_json=recompute_warnings(receipt),
        title=(
            f"{'Factura' if receipt_type == 'factura' else 'Boleta'} "
            f"{receipt.receipt_number} — {receipt.issuer_name or 'Emisor no identificado'}"
        )[:300],
    )
    return receipt


__all__ = [
    "RECEIPT_MESSAGES",
    "ReceiptData",
    "ReceiptItemData",
    "ReceiptRejection",
    "classify_receipt",
    "recompute_warnings",
    "valid_ruc_check_digit",
]
