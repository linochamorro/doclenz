"""Construcción del bloque estructurado y del snippet limpio de búsqueda.

El OCR crudo se conserva para el visor y las citas verificables; la tarjeta de
resultados se alimenta de la cabecera y los ítems confirmados/editados.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Literal, cast

from app.adapters.db.models import Receipt
from app.domain.search import normalize_text
from app.modules.search.schemas import SearchReceipt, SearchReceiptItem

_TOKEN = re.compile(r"\w+", re.UNICODE)
_MAX_EXCERPT = 180
_STOPWORDS = frozenset(
    {
        "a",
        "al",
        "and",
        "con",
        "de",
        "del",
        "el",
        "en",
        "es",
        "la",
        "las",
        "los",
        "o",
        "of",
        "para",
        "por",
        "son",
        "the",
        "to",
        "un",
        "una",
        "y",
    }
)


def query_terms(query: str, phrase: str | None) -> list[str]:
    """Términos normalizados para decidir coincidencias de campos e ítems."""

    tokens = {
        token
        for token in _TOKEN.findall(normalize_text(f"{query} {phrase or ''}"))
        if len(token) > 2 and token not in _STOPWORDS
    }
    return sorted(tokens)


def _contains(text: str | None, terms: Sequence[str]) -> bool:
    if not text:
        return False
    normalized = normalize_text(text)
    return any(term in normalized for term in terms)


def matched_items(receipt: Receipt, terms: Sequence[str]) -> list[SearchReceiptItem]:
    """Ítems cuyo texto contiene algún término de la consulta."""

    if not terms:
        return []
    matches = [
        item for item in receipt.items if _contains(item.description, terms)
    ]
    matches.sort(key=lambda item: item.line_number)
    return [
        SearchReceiptItem(
            line_number=item.line_number,
            description=item.description,
            quantity=item.quantity,
            unit=item.unit,
            unit_price=item.unit_price,
            line_total=item.line_total,
        )
        for item in matches
    ]


def build_search_receipt(receipt: Receipt, terms: Sequence[str]) -> SearchReceipt:
    """DTO estructurado con la cabecera editada y los ítems coincidentes."""

    return SearchReceipt(
        receipt_type=cast(Literal["boleta", "factura"], receipt.receipt_type),
        series=receipt.series,
        correlative=receipt.correlative,
        receipt_number=receipt.receipt_number,
        issue_date=receipt.issue_date,
        issuer_ruc=receipt.issuer_ruc,
        issuer_name=receipt.issuer_name,
        customer_doc_type=receipt.customer_doc_type,
        customer_doc_number=receipt.customer_doc_number,
        customer_name=receipt.customer_name,
        currency=receipt.currency or "PEN",
        subtotal=receipt.subtotal,
        tax_igv=receipt.tax_igv,
        total_amount=receipt.total_amount,
        matched_items=matched_items(receipt, terms),
    )


def _money(currency: str, amount: Decimal | None) -> str | None:
    if amount is None:
        return None
    return f"{currency} {amount:,.2f}"


def _kind(receipt: SearchReceipt) -> str:
    return "Factura" if receipt.receipt_type == "factura" else "Boleta"


def receipt_display_title(receipt: Receipt) -> str:
    """Título derivado de los datos actuales del comprobante, no del obsoleto."""

    kind = "Factura" if receipt.receipt_type == "factura" else "Boleta"
    number = receipt.receipt_number or ""
    if not number and receipt.series and receipt.correlative:
        number = f"{receipt.series}-{receipt.correlative}"
    issuer = receipt.issuer_name or "Emisor no identificado"
    return f"{kind} {number} — {issuer}"[:300]


def structured_snippet(receipt: SearchReceipt) -> str:
    """Línea legible construida solo con campos estructurados del comprobante."""

    identity = " ".join(
        part for part in (_kind(receipt), receipt.receipt_number or "") if part
    )
    parts = [
        identity,
        f"Emisor: {receipt.issuer_name}" if receipt.issuer_name else "",
        f"RUC: {receipt.issuer_ruc}" if receipt.issuer_ruc else "",
        f"Fecha: {_format_date(receipt.issue_date)}" if receipt.issue_date else "",
        _money(receipt.currency, receipt.total_amount) or "",
    ]
    if receipt.matched_items:
        parts.append(
            "Ítems: "
            + "; ".join(item.description for item in receipt.matched_items)
        )
    return " · ".join(part for part in parts if part)


def _format_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def _excerpt(content: str, terms: Sequence[str]) -> str | None:
    normalized = re.sub(r"\s+", " ", content).strip()
    if not normalized:
        return None
    haystack = normalize_text(normalized)
    positions = [haystack.find(term) for term in terms]
    found = [position for position in positions if position >= 0]
    start = max(0, min(found) - 40) if found else 0
    excerpt = normalized[start : start + _MAX_EXCERPT].strip()
    return excerpt or None


def clean_snippet(
    receipt: SearchReceipt,
    *,
    chunk_snippet: str,
    query: str,
    phrase: str | None,
) -> str:
    """Snippet estructurado; solo añade un fragmento acotado si el término no
    aparece en los campos del comprobante (p. ej. texto interno del OCR)."""

    terms = query_terms(query, phrase)
    base = structured_snippet(receipt)
    if not terms:
        return base or chunk_snippet
    if all(_contains(base, [term]) for term in terms):
        return base
    excerpt = _excerpt(chunk_snippet, terms)
    if excerpt is None:
        return base or chunk_snippet
    return f"{base} · Texto: {excerpt}" if base else excerpt


__all__ = [
    "build_search_receipt",
    "clean_snippet",
    "matched_items",
    "query_terms",
    "receipt_display_title",
    "structured_snippet",
]
