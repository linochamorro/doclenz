"""Clasificador y extractor determinista de comprobantes SUNAT (Perú).

Regla documentada de «señal válida» (PRE-03): el texto debe ser legible, tener
una serie-correlativo reconocible y al menos una señal estructural adicional
(marcador de tipo, RUC de 11 dígitos o importe con etiqueta). Esta combinación
evita que una carta, contrato o historia clínica que mencione «FACTURA» sea
aceptada como comprobante. El dígito verificador del RUC (módulo 11) es siempre
una señal no bloqueante: se emite como warning y nunca rechaza el documento.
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
_FACTOR_WEIGHTS = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4)
_SERIES_CORRELATIVE = re.compile(
    r"\b([FBE]\s?0?\d{2,3})\b[^\d\n]{0,24}\b(\d{6,10})\b", re.IGNORECASE
)
_FACTURA_MARKER = re.compile(r"\bFACTURA(?:\s+ELECTRONICA)?\b", re.IGNORECASE)
_BOLETA_MARKER = re.compile(r"\bBOLETA(?:\s+DE\s+VENTA(?:\s+ELECTRONICA)?)?\b", re.IGNORECASE)
_RUC = re.compile(r"\b\d{11}\b")
_AMOUNT_LABEL = re.compile(r"\b(?:TOTAL|SUBTOTAL|IMPORTANTE|IGV|MONTO)\b[^\d\n]{0,12}\d", re.I)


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
    """Comprueba el dígito verificador módulo-11 de un RUC peruano."""

    if len(ruc) != 11 or not ruc.isdigit():
        return False
    weighted = sum(
        int(digit) * weight for digit, weight in zip(ruc[:10], _FACTOR_WEIGHTS, strict=True)
    )
    remainder = weighted % 11
    expected = 0 if remainder in {0, 1} else 11 - remainder
    return int(ruc[-1]) == expected


def _parse_amount(raw: str) -> Decimal | None:
    cleaned = raw.strip().replace(" ", "").replace("S/", "").replace("US$", "")
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        decimal_separator = "," if cleaned.rfind(",") > cleaned.rfind(".") else "."
        thousands_separator = "." if decimal_separator == "," else ","
        cleaned = cleaned.replace(thousands_separator, "").replace(decimal_separator, ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", "." if len(cleaned.split(",")[-1]) <= 2 else "")
    elif "." in cleaned and len(cleaned.split(".")[-1]) > 2:
        cleaned = cleaned.replace(".", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_date(raw: str) -> date | None:
    raw = raw.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            return date.fromisoformat(raw)
        if re.fullmatch(r"\d{2}[/-]\d{2}[/-]\d{4}", raw):
            day, month, year = (int(part) for part in re.split(r"[/-]", raw))
            return date(year, month, day)
    except ValueError:
        return None
    return None


def _field(text: str, pattern: str, *, group: int = 1) -> str | None:
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match is None:
        return None
    raw = match.group(group) if group <= match.re.groups else match.group(0)
    value = raw.strip(" \t:-#")
    return value or None


def _extract_customer(text: str) -> tuple[str | None, str | None, str | None]:
    line = _field(text, r"^\s*CLIENTE\b[^\n]*")
    if line is None:
        return None, None, None
    doc_type = _field(line, r"\b(RUC|DNI|CE|PASAPORTE)\b")
    number = _field(line, r"\b(\d{8,11})\b")
    name: str | None = None
    if number is not None:
        remainder = line.split(number, 1)[1]
        name = remainder.strip(" \t:-#") or None
    return doc_type.upper() if doc_type else None, number, name


def _extract_items(text: str) -> tuple[ReceiptItemData, ...]:
    pattern = re.compile(
        r"^\s*(\d{1,4})\s+([A-Za-zÀ-ÿ]{2,12})?\s*(.+?)\s+"
        r"(\d[\d.,]*)\s+(\d[\d.,]*)\s*$",
        re.MULTILINE,
    )
    items: list[ReceiptItemData] = []
    for number, unit, description, price, total in pattern.findall(text):
        clean_description = description.strip()
        if not clean_description:
            continue
        items.append(
            ReceiptItemData(
                line_number=int(number),
                quantity=Decimal(number),
                unit=unit or None,
                description=clean_description,
                unit_price=_parse_amount(price),
                line_total=_parse_amount(total),
            )
        )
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
    """Clasifica y extrae un comprobante, o rechaza con código estable."""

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
    structural = (
        bool(_FACTURA_MARKER.search(folded) or _BOLETA_MARKER.search(folded)),
        bool(_RUC.search(folded)),
        bool(_AMOUNT_LABEL.search(folded)),
    )
    if not any(structural):
        raise ReceiptRejection("NOT_A_RECEIPT")

    if _FACTURA_MARKER.search(folded):
        receipt_type: ReceiptType = "factura"
    elif _BOLETA_MARKER.search(folded):
        receipt_type = "boleta"
    else:
        receipt_type = "factura" if series[0] in {"F", "E"} else "boleta"

    doc_type, customer_number, customer_name = _extract_customer(text)
    receipt = ReceiptData(
        receipt_type=receipt_type,
        series=series,
        correlative=correlative,
        receipt_number=f"{series}-{correlative}",
        issue_date=_parse_date(
            _field(
                text,
                r"FECHA(?:\s+DE\s+EMISI[OÓ]N)?\s*:?\s*"
                r"(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})",
            )
            or ""
        ),
        issue_time=_field(text, r"\b(\d{2}:\d{2})\b"),
        due_date=_parse_date(_field(text, r"VENCIMIENTO\s*:?\s*(\d{4}-\d{2}-\d{2})") or ""),
        currency=(_field(text, r"MONEDA\s*:?\s*(PEN|USD|EUR)") or "PEN").upper(),
        payment_method=_field(text, r"FORMA\s+DE\s+PAGO\s*:?\s*([^\n]+)"),
        issuer_ruc=_field(text, r"\b(\d{11})\b"),
        issuer_name=_field(text, r"(?:RAZ[OÓ]N\s+SOCIAL|EMISOR|EMPRESA|PROVEEDOR)\s*:?\s*([^\n]+)"),
        issuer_address=_field(text, r"(?:DIRECCI[OÓ]N|DOMICILIO)\s*:?\s*([^\n]+)"),
        customer_doc_type=doc_type,
        customer_doc_number=customer_number,
        customer_name=customer_name,
        customer_address=None,
        subtotal=_parse_amount(_field(text, r"^\s*SUBTOTAL\s*:?\s*([\d.,]+)") or ""),
        tax_igv=_parse_amount(_field(text, r"^\s*IGV\s*:?\s*([\d.,]+)") or ""),
        discount_amount=_parse_amount(_field(text, r"^\s*DESCUENTO\s*:?\s*([\d.,]+)") or ""),
        other_charges=_parse_amount(_field(text, r"^\s*OTROS\s+CARGOS\s*:?\s*([\d.,]+)") or ""),
        total_amount=_parse_amount(_field(text, r"^\s*TOTAL\s*:?\s*([\d.,]+)") or ""),
        items=_extract_items(text),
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
