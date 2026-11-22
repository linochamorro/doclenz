from __future__ import annotations

import codecs
import warnings
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, cast

import pymupdf
from PIL import Image, UnidentifiedImageError

MAX_DOCUMENT_BYTES = 50_000_000
MAX_PDF_PAGES = 100
MAX_PDF_OBJECTS = 100_000
MAX_IMAGE_PIXELS = 40_000_000
MAX_IMAGE_FRAMES = 100
_CHUNK_BYTES = 64 * 1024


class DocumentValidationError(ValueError):
    def __init__(self, code: str, status_code: int = 415) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True)
class DetectedDocument:
    detected_format: str
    media_type: str
    page_count: int


class _PdfPage(Protocol):
    def get_images(self, full: bool = False) -> Sequence[tuple[int, ...]]: ...


class _PdfDocument(Protocol):
    is_pdf: bool
    is_encrypted: bool

    def __len__(self) -> int: ...

    def __enter__(self) -> _PdfDocument: ...

    def __exit__(self, *args: object) -> None: ...

    def xref_length(self) -> int: ...

    def __iter__(self) -> Iterator[_PdfPage]: ...


SUPPORTED_EXTENSIONS = frozenset(
    {
        ".pdf",
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".bmp",
        ".tif",
        ".tiff",
        ".gif",
        ".txt",
        ".md",
    }
)

_EXTENSIONS: dict[str, tuple[str, str]] = {
    ".pdf": ("pdf", "application/pdf"),
    ".png": ("png", "image/png"),
    ".jpg": ("jpeg", "image/jpeg"),
    ".jpeg": ("jpeg", "image/jpeg"),
    ".webp": ("webp", "image/webp"),
    ".bmp": ("bmp", "image/bmp"),
    ".tif": ("tiff", "image/tiff"),
    ".tiff": ("tiff", "image/tiff"),
    ".gif": ("gif", "image/gif"),
    ".txt": ("txt", "text/plain"),
    ".md": ("md", "text/plain"),
}


def _format_from_signature(head: bytes) -> str | None:
    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if head.startswith(b"BM"):
        return "bmp"
    if head.startswith((b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")):
        return "tiff"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def _validate_text(path: Path) -> None:
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    try:
        with path.open("rb") as source:
            while chunk := source.read(_CHUNK_BYTES):
                if b"\x00" in chunk:
                    raise UnicodeDecodeError("utf-8", chunk, 0, 1, "NUL byte")
                decoder.decode(chunk)
            decoder.decode(b"", final=True)
    except (OSError, UnicodeDecodeError) as error:
        raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE") from error


def _validate_image(path: Path, detected_format: str) -> None:
    expected_format = {"jpeg": "JPEG", "tiff": "TIFF"}.get(detected_format, detected_format.upper())
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path) as image:
                if image.format != expected_format:
                    raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE")
                width, height = image.size
                if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
                    raise DocumentValidationError("IMAGE_TOO_LARGE", status_code=413)
                frames = getattr(image, "n_frames", 1)
                if frames > MAX_IMAGE_FRAMES:
                    raise DocumentValidationError("IMAGE_TOO_MANY_FRAMES", status_code=413)
                image.verify()
    except DocumentValidationError:
        raise
    except (
        OSError,
        ValueError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
    ) as error:
        raise DocumentValidationError("INVALID_IMAGE") from error


def _validate_pdf(path: Path) -> int:
    try:
        open_pdf = cast(Callable[[Path], _PdfDocument], pymupdf.open)
        with open_pdf(path) as document:
            if not document.is_pdf or document.is_encrypted or len(document) < 1:
                raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE")
            if len(document) > MAX_PDF_PAGES or document.xref_length() > MAX_PDF_OBJECTS:
                raise DocumentValidationError("PDF_TOO_MANY_PAGES", status_code=413)
            image_count = 0
            for page in document:
                for image in page.get_images(full=True):
                    image_count += 1
                    if image_count > MAX_PDF_PAGES * 20:
                        raise DocumentValidationError("PDF_TOO_MANY_IMAGES", status_code=413)
                    width, height = image[2], image[3]
                    if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
                        raise DocumentValidationError("IMAGE_TOO_LARGE", status_code=413)
            return len(document)
    except DocumentValidationError:
        raise
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, OSError, ValueError) as error:
        raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE") from error


def validate_staged_upload(path: Path, original_filename: str) -> DetectedDocument:
    try:
        size = path.stat().st_size
    except OSError as error:
        raise DocumentValidationError("INVALID_UPLOAD", status_code=422) from error
    if size < 1:
        raise DocumentValidationError("INVALID_UPLOAD", status_code=422)
    if size > MAX_DOCUMENT_BYTES:
        raise DocumentValidationError("FILE_TOO_LARGE", status_code=413)

    extension = Path(original_filename).suffix.casefold()
    expected = _EXTENSIONS.get(extension)
    if expected is None:
        raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE")
    with path.open("rb") as source:
        head = source.read(64)

    if extension in {".txt", ".md"}:
        if _format_from_signature(head) is not None:
            raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE")
        _validate_text(path)
        return DetectedDocument(expected[0], expected[1], 1)

    detected_format = _format_from_signature(head)
    if detected_format is None or detected_format != expected[0]:
        raise DocumentValidationError("UNSUPPORTED_MEDIA_TYPE")
    if detected_format == "pdf":
        return DetectedDocument(detected_format, expected[1], _validate_pdf(path))
    _validate_image(path, detected_format)
    return DetectedDocument(detected_format, expected[1], 1)
