"""Local CPU OCR and text extraction adapter."""

from __future__ import annotations

import io
import math
import threading
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, cast

import pymupdf
from PIL import Image, ImageOps

from app.ports import OcrPage

from .model_assets import ensure_ppocrv6_dictionary, ensure_ppocrv6_model

_MAX_PAGES = 100
_MAX_RENDER_PIXELS = 40_000_000
_RENDER_SCALE = 2.0
_CHUNK_SIZE = 1200
_CHUNK_OVERLAP = 120
_LINE_TOLERANCE_FACTOR = 0.6


@dataclass(frozen=True, slots=True)
class _VisualToken:
    """Token con posición visual: centro vertical, altura y borde izquierdo."""

    y_mid: float
    height: float
    x_min: float
    text: str


def _render_visual_tokens(tokens: Sequence[_VisualToken]) -> str:
    """Agrupa tokens en líneas por tolerancia vertical y ordena por ``x_min``.

    La tolerancia es proporcional a la altura de caja (IMP2-T01/CA-01) y ahora
    considera también la altura del propio token y de la línea en curso: una
    caja OCR más alta (valor A4 junto a una etiqueta baja) sigue perteneciendo a
    la misma fila lógica en lugar de partir el par ``Etiqueta: Valor``
    (IMP15-T01/CA-03). Las filas realmente separadas no se fusionan.
    """

    if not tokens:
        return ""
    heights = sorted(token.height for token in tokens)
    middle = len(heights) // 2
    median_height = (
        heights[middle]
        if len(heights) % 2
        else (heights[middle - 1] + heights[middle]) / 2
    )
    base_tolerance = max(1.0, _LINE_TOLERANCE_FACTOR * median_height)

    ordered = sorted(tokens, key=lambda token: (token.y_mid, token.x_min))
    lines: list[list[_VisualToken]] = []
    anchors: list[float] = []
    line_heights: list[float] = []
    for token in ordered:
        if lines:
            tolerance = max(
                base_tolerance,
                _LINE_TOLERANCE_FACTOR * max(token.height, line_heights[-1]),
            )
            if abs(token.y_mid - anchors[-1]) <= tolerance:
                lines[-1].append(token)
                group = lines[-1]
                anchors[-1] = sum(item.y_mid for item in group) / len(group)
                line_heights[-1] = max(line_heights[-1], token.height)
                continue
        lines.append([token])
        anchors.append(token.y_mid)
        line_heights.append(token.height)

    rendered: list[str] = []
    for group in lines:
        group.sort(key=lambda token: token.x_min)
        rendered.append(" ".join(token.text for token in group))
    return "\n".join(rendered)


def _token_from_ocr_item(item: Any) -> _VisualToken | None:
    """Convierte un ``[bbox, text, score]`` de RapidOCR en token visual."""

    if not isinstance(item, (list, tuple)) or len(item) < 2:
        return None
    bbox, text = item[0], item[1]
    if not isinstance(text, str) or not text.strip():
        return None
    if not isinstance(bbox, (list, tuple)) or len(bbox) < 4:
        return None
    xs: list[float] = []
    ys: list[float] = []
    for point in bbox:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            continue
        try:
            xs.append(float(point[0]))
            ys.append(float(point[1]))
        except (TypeError, ValueError):
            continue
    if not xs or not ys:
        return None
    top, bottom = min(ys), max(ys)
    return _VisualToken(
        y_mid=(top + bottom) / 2,
        height=max(0.0, bottom - top),
        x_min=min(xs),
        text=text.strip(),
    )


def reconstruct_ocr_lines(items: Sequence[Any]) -> str:
    """Reconstruye líneas de lectura reales desde cajas OCR ``(y, x)``."""

    tokens = [token for item in items if (token := _token_from_ocr_item(item)) is not None]
    return _render_visual_tokens(tokens)


def _visual_words_text(page: Any) -> str:
    """Ordena las palabras de una página PDF por coordenadas visuales."""

    words = page.get_text("words")
    tokens: list[_VisualToken] = []
    for word in cast(Iterable[Any], words):
        if not isinstance(word, (list, tuple)) or len(word) < 5:
            continue
        text = word[4]
        if not isinstance(text, str) or not text.strip():
            continue
        try:
            x0, y0 = float(word[0]), float(word[1])
            y1 = float(word[3])
        except (TypeError, ValueError):
            continue
        tokens.append(
            _VisualToken(
                y_mid=(y0 + y1) / 2,
                height=max(1.0, y1 - y0),
                x_min=x0,
                text=text.strip(),
            )
        )
    return _render_visual_tokens(tokens)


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
        # IMP2-T01/CA-01: RapidOCR devuelve cajas; reconstruir el orden visual
        # en lugar de concatenar solo `item[1]` en orden de inferencia.
        return reconstruct_ocr_lines(result)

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
                    # IMP15-T01/CA-03: las fotos con rotación EXIF (90/180/270)
                    # deben enderezar la orientación antes del OCR y del recorte.
                    upright = ImageOps.exif_transpose(image)
                    _validate_pixel_dimensions(upright.width, upright.height)
                    text = self._recognize(upright)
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
                # IMP2-T01/CA-01: orden de lectura visual real (agrupado por y,
                # ordenado por x) para que tablas y columnas no se mezclen.
                text = _visual_words_text(page).strip()
                if not text and page.get_images():
                    rect = page.rect
                    pixel_width = math.ceil(rect.width * _RENDER_SCALE)
                    pixel_height = math.ceil(rect.height * _RENDER_SCALE)
                    _validate_pixel_dimensions(pixel_width, pixel_height)
                    pixmap = page.get_pixmap(matrix=_render_matrix(), alpha=False)
                    with Image.open(io.BytesIO(pixmap.tobytes("png"))) as image:
                        text = self._recognize(ImageOps.exif_transpose(image))
                pages.append(OcrPage(page_number=index, text=text))
        finally:
            document.close()
        return pages
