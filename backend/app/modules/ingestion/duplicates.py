"""Normalización y agrupación de duplicados de comprobantes (IMP7/CA-03).

La clave canónica es ``(receipt_type.lower(), series.strip().upper(),
correlative.strip())`` y solo es válida cuando los tres valores existen y no
quedan vacíos tras normalizar. El módulo es puro: no toca base de datos ni
rutas de almacenamiento.
"""

from __future__ import annotations

from collections.abc import Iterable

ReceiptKey = tuple[str, str, str]


def normalize_receipt_key(
    receipt_type: str | None,
    series: str | None,
    correlative: str | None,
) -> ReceiptKey | None:
    """Devuelve la tupla normalizada o ``None`` si falta algún componente."""

    if receipt_type is None or series is None or correlative is None:
        return None
    normalized_type = receipt_type.strip().lower()
    normalized_series = series.strip().upper()
    normalized_correlative = correlative.strip()
    if not normalized_type or not normalized_series or not normalized_correlative:
        return None
    return (normalized_type, normalized_series, normalized_correlative)


def batch_duplicate_ids(
    entries: Iterable[tuple[str, ReceiptKey | None]],
) -> dict[str, list[str]]:
    """Agrupa ids del mismo lote con la misma clave, preservando su orden.

    Devuelve una entrada por cada id (en orden de primera aparición); los ids
    sin clave completa o sin pareja quedan con una lista vacía. Los ids
    repetidos se deduplican.
    """

    grouped: dict[ReceiptKey, list[str]] = {}
    result: dict[str, list[str]] = {}
    for document_id, key in entries:
        if document_id in result:
            continue
        result[document_id] = []
        if key is not None:
            grouped.setdefault(key, []).append(document_id)
    for ids in grouped.values():
        if len(ids) < 2:
            continue
        for document_id in ids:
            result[document_id] = [other for other in ids if other != document_id]
    return result
