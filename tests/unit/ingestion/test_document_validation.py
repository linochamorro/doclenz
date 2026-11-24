from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest
from PIL import Image

from app.adapters.storage.local_quota import LocalQuotaStorageAdapter
from app.modules.ingestion.validation import (
    MAX_DOCUMENT_BYTES,
    MAX_IMAGE_PIXELS,
    DocumentValidationError,
    validate_staged_upload,
)


def _pdf(path: Path, pages: int = 1) -> None:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page()
    document.save(path)
    document.close()


def _png(path: Path, size: tuple[int, int] = (4, 4)) -> None:
    Image.new("RGB", size, (2, 3, 4)).save(path, format="PNG")


def test_accepts_digital_pdf_and_returns_page_count(tmp_path: Path) -> None:
    source = tmp_path / "contract.pdf"
    _pdf(source, pages=2)
    original = source.read_bytes()

    detected = validate_staged_upload(source, "contract.PDF")

    assert detected.detected_format == "pdf"
    assert detected.media_type == "application/pdf"
    assert detected.page_count == 2
    assert source.read_bytes() == original


def test_rejects_pdf_exceeding_page_limit(tmp_path: Path) -> None:
    source = tmp_path / "long.pdf"
    _pdf(source, pages=101)

    with pytest.raises(DocumentValidationError, match="PDF_TOO_MANY_PAGES"):
        validate_staged_upload(source, "long.pdf")


def test_rejects_invalid_pdf_payload_even_with_pdf_extension(tmp_path: Path) -> None:
    source = tmp_path / "fake.pdf"
    source.write_bytes(b"%PDF-1.7\nthis is not a PDF object")

    with pytest.raises(DocumentValidationError, match="UNSUPPORTED_MEDIA_TYPE"):
        validate_staged_upload(source, "fake.pdf")


def test_accepts_png_with_verified_signature(tmp_path: Path) -> None:
    source = tmp_path / "image.png"
    _png(source)

    detected = validate_staged_upload(source, "image.png")

    assert detected.detected_format == "png"
    assert detected.media_type == "image/png"
    assert detected.page_count == 1


def test_rejects_image_bomb_by_pixel_count_before_decode(tmp_path: Path) -> None:
    source = tmp_path / "large.png"
    _png(source, (MAX_IMAGE_PIXELS + 1, 1))

    with pytest.raises(DocumentValidationError, match="IMAGE_TOO_LARGE"):
        validate_staged_upload(source, "large.png")


def test_rejects_extension_and_magic_byte_mismatch(tmp_path: Path) -> None:
    source = tmp_path / "invoice.pdf"
    _png(source)

    with pytest.raises(DocumentValidationError, match="UNSUPPORTED_MEDIA_TYPE"):
        validate_staged_upload(source, "invoice.pdf")


@pytest.mark.parametrize("extension", ["txt", "md"])
def test_rejects_text_formats_as_unsupported_media_type(tmp_path: Path, extension: str) -> None:
    source = tmp_path / f"note.{extension}"
    source.write_text("Información verificable: Suiza Labs\n", encoding="utf-8")

    with pytest.raises(DocumentValidationError) as error:
        validate_staged_upload(source, source.name)

    assert error.value.code == "UNSUPPORTED_MEDIA_TYPE"
    assert error.value.status_code == 415


def test_rejects_non_utf8_text(tmp_path: Path) -> None:
    source = tmp_path / "note.txt"
    source.write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(DocumentValidationError, match="UNSUPPORTED_MEDIA_TYPE"):
        validate_staged_upload(source, "note.txt")


def test_size_limit_is_decimal_50_megabytes() -> None:
    assert MAX_DOCUMENT_BYTES == 50_000_000


def test_rejects_file_above_size_limit(tmp_path: Path) -> None:
    source = tmp_path / "oversized.txt"
    with source.open("wb") as stream:
        stream.truncate(MAX_DOCUMENT_BYTES + 1)

    with pytest.raises(DocumentValidationError, match="FILE_TOO_LARGE"):
        validate_staged_upload(source, "oversized.txt")


def test_rejects_unsupported_extension_and_content(tmp_path: Path) -> None:
    source = tmp_path / "archive.zip"
    source.write_bytes(b"PK\x03\x04synthetic")

    with pytest.raises(DocumentValidationError, match="UNSUPPORTED_MEDIA_TYPE"):
        validate_staged_upload(source, source.name)


def test_rejects_truncated_image_payload(tmp_path: Path) -> None:
    source = tmp_path / "truncated.png"
    source.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(20))

    with pytest.raises(DocumentValidationError, match="INVALID_IMAGE"):
        validate_staged_upload(source, source.name)


def test_stream_storage_preserves_pdf_bytes_through_read_only_validator(
    tmp_path: Path,
) -> None:
    source = tmp_path / "stream.pdf"
    _pdf(source, pages=2)
    payload = source.read_bytes()
    storage_root = tmp_path / "objects"
    storage = LocalQuotaStorageAdapter(storage_root, quota_bytes=512 * 1024 * 1024)

    storage.store_stream(
        (payload,),
        "application/pdf",
        "document-1",
        max_bytes=MAX_DOCUMENT_BYTES,
        validate_staged=lambda staged: validate_staged_upload(staged, "stream.pdf"),
    )

    assert storage.read("document-1") == payload
