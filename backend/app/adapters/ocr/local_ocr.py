"""Local CPU OCR and text extraction adapter."""

from __future__ import annotations

import io
import math
import threading
from collections.abc import Iterable, Sequence
from typing import Any, cast

import pymupdf
from PIL import Image

from app.ports import OcrPage

from .model_assets import ensure_ppocrv6_dictionary, ensure_ppocrv6_model

_MAX_PAGES = 100
_MAX_RENDER_PIXELS = 40_000_000
_RENDER_SCALE = 2.0
_CHUNK_SIZE = 1200
_CHUNK_OVERLAP = 120


def _render_matrix() -> Any:
    return pymupdf.Matrix(_RENDER_SCALE, _RENDER_SCALE)  # type: ignore[no-untyped-call]


def _validate_pixel_dimensions(width: int, height: int) -> None:
    if width < 1 or height < 1 or width * height > _MAX_RENDER_PIXELS:
        raise ValueError("image exceeds OCR pixel limit")


def chunk_page_text(
    text: str, *, chunk_size: int = _CHUNK_SIZE, overlap: int = _CHUNK_OVERLAP
) -> list[tuple[str, int, int]]:
    """Split text into overlapping chunks whose offsets address the original page text."""
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("chunk_size must be positive and overlap smaller than chunk_size")
    result: list[tuple[str, int, int]] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        while end < len(text) and not text[end - 1].isspace() and not text[end].isspace():
            end += 1
        result.append((text[start:end], start, end))
        if end == len(text):
            break
        next_start = max(start + 1, end - overlap)
        while next_start < end and not text[next_start - 1].isspace():
            next_start += 1
        start = next_start
    return result


class LocalOcrAdapter:
    """Extract PDF/text locally; instantiate RapidOCR only on first image OCR request."""

    _shared_engine: Any | None = None
    _engine_lock = threading.Lock()
    # La inferencia ONNX se serializa: el motor compartido no es reentrante.
    _inference_lock = threading.RLock()

    def __init__(self) -> None:
        self._used_ocr = False
        # Estado por instancia: un adapter nuevo nunca hereda el motor cargado
        # por otro documento o por otra prueba (aislamiento F02/PRE-08).
        self._engine_loaded = False

    @property
    def engine_loaded(self) -> bool:
        return self._engine_loaded

    @property
    def ocr_used(self) -> bool:
        return self._used_ocr

    def _rapidocr(self) -> Any:
        if self._shared_engine is None:
            with self._engine_lock:
                if self._shared_engine is None:
                    from rapidocr_onnxruntime import RapidOCR  # type: ignore[import-untyped]

                    model = ensure_ppocrv6_model()
                    dictionary = ensure_ppocrv6_dictionary()
                    type(self)._shared_engine = RapidOCR(
                        rec_model_path=str(model), rec_keys_path=str(dictionary)
                    )
        self._engine_loaded = True
        return self._shared_engine

    def _recognize(self, image: Image.Image) -> str:
        self._used_ocr = True
        if image.width < 1 or image.height < 1 or image.width * image.height > _MAX_RENDER_PIXELS:
            raise ValueError("image exceeds OCR pixel limit")
        image = image.convert("RGB")
        with type(self)._inference_lock:
            result, _ = self._rapidocr()(image)
        if not result:
            return ""
        lines: list[str] = []
        for item in result:
            if len(item) >= 2 and isinstance(item[1], str) and item[1].strip():
                lines.append(item[1].strip())
        return "\n".join(lines)

    def extract_text(self, content: bytes, media_type: str) -> Sequence[OcrPage]:
        if not content:
            raise ValueError("document is empty")
        if media_type in {"text/plain", "text/markdown"}:
            try:
                text = content.decode("utf-8", errors="strict")
            except UnicodeDecodeError as error:
                raise ValueError("text document must be UTF-8") from error
            if "\x00" in text:
                raise ValueError("text document contains NUL bytes")
            return [OcrPage(page_number=1, text=text)]
        if media_type == "application/pdf":
            return self._extract_pdf(content)
        if media_type.startswith("image/"):
            try:
                with Image.open(io.BytesIO(content)) as image:
                    if getattr(image, "n_frames", 1) > 100:
                        raise ValueError("image has too many frames")
                    image.seek(0)
                    _validate_pixel_dimensions(image.width, image.height)
                    text = self._recognize(image.copy())
            except (OSError, Image.DecompressionBombError) as error:
                raise ValueError("invalid image document") from error
            return [OcrPage(page_number=1, text=text)]
        raise ValueError(f"unsupported media type: {media_type}")

    def _extract_pdf(self, content: bytes) -> Sequence[OcrPage]:
        try:
            document: Any = pymupdf.open(  # type: ignore[no-untyped-call]
                stream=content, filetype="pdf"
            )
        except (pymupdf.FileDataError, pymupdf.EmptyFileError, ValueError) as error:
            raise ValueError("invalid PDF document") from error
        pages: list[OcrPage] = []
        try:
            if document.is_encrypted or not document.is_pdf or len(document) < 1:
                raise ValueError("PDF must be readable and contain at least one page")
            if len(document) > _MAX_PAGES:
                raise ValueError("PDF exceeds page limit")
            for index, page in enumerate(cast(Iterable[Any], document), start=1):
                text = page.get_text("text").strip()
                if not text and page.get_images():
                    rect = page.rect
                    pixel_width = math.ceil(rect.width * _RENDER_SCALE)
                    pixel_height = math.ceil(rect.height * _RENDER_SCALE)
                    _validate_pixel_dimensions(pixel_width, pixel_height)
                    pixmap = page.get_pixmap(matrix=_render_matrix(), alpha=False)
                    with Image.open(io.BytesIO(pixmap.tobytes("png"))) as image:
                        text = self._recognize(image)
                pages.append(OcrPage(page_number=index, text=text))
        finally:
            document.close()
        return pages
