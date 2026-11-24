"""Paso compartido de OCR + clasificación antes de publicar (RF-04/PRE-04)."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.receipts import ReceiptData, classify_receipt
from app.ports import OcrPage, OcrPort


def extract_and_classify(
    adapter: OcrPort,
    content: bytes,
    media_type: str,
) -> tuple[Sequence[OcrPage], ReceiptData]:
    """Extrae texto y clasifica; nunca escribe en almacenamiento ni BD."""

    pages: Sequence[OcrPage] = adapter.extract_text(content, media_type)
    text = "\n".join(page.text for page in pages)
    return pages, classify_receipt(text)


__all__ = ["extract_and_classify"]
