from __future__ import annotations

import io
import os
import socket
import subprocess
import sys
import zlib
from pathlib import Path
from struct import pack

import pymupdf
import pytest
from PIL import Image, ImageDraw

from app.adapters.ocr.local_ocr import LocalOcrAdapter, chunk_page_text


def _image_bytes() -> bytes:
    image = Image.new("RGB", (1200, 240), "white")
    draw = ImageDraw.Draw(image)
    draw.text((30, 60), "Suiza Labs: atenci\u00f3n, ni\u00f1o y factura", fill="black")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def _digital_pdf() -> bytes:
    document = pymupdf.open()
    for text in ("Suiza Labs - pagina uno", "Pagina dos: atencion y nino"):
        page = document.new_page()
        page.insert_text((72, 72), text)
    result = document.tobytes()
    document.close()
    return result


def _scanned_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page(width=1200, height=240)
    page.insert_image(page.rect, stream=_image_bytes())
    result = document.tobytes()
    document.close()
    return result


def _language_fixture_scanned_pdf(text: str) -> bytes:
    source = pymupdf.open()
    page = source.new_page(width=900, height=240)
    page.insert_text((35, 110), text, fontname="helv", fontsize=24)
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
    scanned = pymupdf.open()
    scanned_page = scanned.new_page(width=900, height=240)
    scanned_page.insert_image(scanned_page.rect, stream=pixmap.tobytes("png"))
    result = scanned.tobytes()
    source.close()
    scanned.close()
    return result


def _language_fixture_png(text: str) -> bytes:
    source = pymupdf.open()
    page = source.new_page(width=900, height=240)
    page.insert_text((35, 110), text, fontname="helv", fontsize=24)
    result = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False).tobytes("png")
    source.close()
    return result


def test_ocr_import_does_not_load_rapidocr_model() -> None:
    # Se comprueba en un intérprete limpio: el estado global de un proceso no
    # debe condicionar el resultado según el orden de ejecución de las pruebas.
    code = (
        "import sys; from app.adapters.ocr.local_ocr import LocalOcrAdapter; "
        "assert 'rapidocr_onnxruntime' not in sys.modules; "
        "assert LocalOcrAdapter().engine_loaded is False"
    )
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(Path(__file__).resolve().parents[3] / "backend")
    completed = subprocess.run(
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[3],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr


def test_fresh_adapters_do_not_inherit_ocr_state() -> None:
    first = LocalOcrAdapter()
    second = LocalOcrAdapter()
    assert first.engine_loaded is False and first.ocr_used is False
    second._engine_loaded = True
    second._used_ocr = True
    assert first.engine_loaded is False and first.ocr_used is False
    assert second.engine_loaded is True and second.ocr_used is True


def test_pdf_digital_extracts_multiple_pages_without_ocr() -> None:
    adapter = LocalOcrAdapter()
    pages = adapter.extract_text(_digital_pdf(), "application/pdf")

    assert [page.page_number for page in pages] == [1, 2]
    assert "Suiza Labs" in pages[0].text
    assert "atencion" in pages[1].text
    assert adapter.engine_loaded is False


def test_text_and_markdown_are_extracted_as_utf8_pages() -> None:
    adapter = LocalOcrAdapter()
    assert adapter.extract_text(b"Suiza Labs: nino", "text/plain")[0].text == ("Suiza Labs: nino")
    assert (
        "# Contrato" in adapter.extract_text(b"# Contrato\nVigencia: 2026", "text/markdown")[0].text
    )


def test_chunk_offsets_reconstruct_original_page_text() -> None:
    text = "Suiza Labs " * 210
    chunks = chunk_page_text(text, chunk_size=128, overlap=16)

    assert len(chunks) > 1
    assert all(text[start:end] == content for content, start, end in chunks)
    assert all(start < end for _, start, end in chunks)


def test_image_ocr_loads_rapidocr_lazily_and_reads_text() -> None:
    adapter = LocalOcrAdapter()
    pages = adapter.extract_text(_image_bytes(), "image/png")

    assert len(pages) == 1
    assert pages[0].text.strip()
    assert "Suiza" in pages[0].text
    assert adapter.engine_loaded is True


def test_latin_model_recognizes_english_text() -> None:
    image = Image.new("RGB", (1200, 260), "white")
    ImageDraw.Draw(image).text((30, 70), "Invoice: payment due July 15", fill="black")
    output = io.BytesIO()
    image.save(output, format="PNG")

    pages = LocalOcrAdapter().extract_text(output.getvalue(), "image/png")

    assert "Invoice" in pages[0].text
    assert "payment" in pages[0].text


def test_scanned_pdf_uses_ocr_on_rendered_page() -> None:
    adapter = LocalOcrAdapter()
    pages = adapter.extract_text(_scanned_pdf(), "application/pdf")

    assert len(pages) == 1
    assert pages[0].text.strip()
    assert "Suiza" in pages[0].text


@pytest.mark.parametrize(
    "text",
    [
        "Suiza Labs: atención, niño y factura",
        "Invoice: payment due July 15",
    ],
)
def test_ppocrv6_scanned_fixture_preserves_spanish_and_english(text: str) -> None:
    pages = LocalOcrAdapter().extract_text(_language_fixture_scanned_pdf(text), "application/pdf")

    normalized = " ".join(pages[0].text.split())
    assert text in normalized


@pytest.mark.parametrize(
    "text",
    [
        "Suiza Labs: atención, niño y factura",
        "Invoice: payment due July 15",
    ],
)
def test_ppocrv6_image_fixture_preserves_spanish_and_english(text: str) -> None:
    pages = LocalOcrAdapter().extract_text(_language_fixture_png(text), "image/png")

    normalized = " ".join(pages[0].text.split())
    assert text in normalized


def test_ppocrv6_inference_works_with_network_connections_blocked(monkeypatch) -> None:
    def reject_network(*args, **kwargs):
        raise AssertionError("OCR runtime attempted a network connection")

    monkeypatch.setattr(socket.socket, "connect", reject_network)
    monkeypatch.setattr(socket.socket, "connect_ex", reject_network)
    monkeypatch.setattr(socket, "create_connection", reject_network)
    monkeypatch.setattr(socket, "getaddrinfo", reject_network)
    monkeypatch.setattr("app.adapters.ocr.model_assets.urlopen", reject_network)
    monkeypatch.setattr(LocalOcrAdapter, "_shared_engine", None)

    pages = LocalOcrAdapter().extract_text(
        _language_fixture_png("Suiza Labs: atención, niño y factura"), "image/png"
    )

    assert "Suiza Labs: atención, niño y factura" in " ".join(pages[0].text.split())


@pytest.mark.parametrize(
    ("payload", "media_type"),
    [(b"bad", "image/png"), (b"bad", "application/pdf"), (b"\xff", "text/plain")],
)
def test_invalid_document_bytes_fail_clearly(payload: bytes, media_type: str) -> None:
    with pytest.raises(ValueError):
        LocalOcrAdapter().extract_text(payload, media_type)


def _oversized_png_header() -> bytes:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return pack(">I", len(payload)) + kind + payload + pack(">I", zlib.crc32(kind + payload))

    ihdr = pack(">IIBBBBB", 10_001, 4_000, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(b"\x00\x00\x00\x00"))
        + chunk(b"IEND", b"")
    )


def test_oversized_image_is_rejected_before_pixel_copy() -> None:
    with pytest.raises(ValueError, match="pixel limit"):
        LocalOcrAdapter().extract_text(_oversized_png_header(), "image/png")


def test_oversized_scanned_pdf_is_rejected_before_render(monkeypatch) -> None:
    document = pymupdf.open()
    page = document.new_page(width=10_000, height=10_000)
    page.insert_image(page.rect, stream=_image_bytes())
    payload = document.tobytes()
    document.close()

    def reject_render(*args, **kwargs):
        raise AssertionError("oversized PDF page must be rejected before rendering")

    monkeypatch.setattr(pymupdf.Page, "get_pixmap", reject_render)
    with pytest.raises(ValueError, match="pixel limit"):
        LocalOcrAdapter().extract_text(payload, "application/pdf")
