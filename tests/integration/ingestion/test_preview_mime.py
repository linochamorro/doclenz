"""B08/C-12: MIME real en `/preview` y `Content-Disposition` saneado."""

from __future__ import annotations

import io

import pymupdf
from PIL import Image

from app.adapters.db.models import Document
from conftest import StaticOcrAdapter

RECEIPT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Mime Sintetico S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio mime 100.00 100.00
"""


def _image_bytes(fmt: str) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (32, 32), (10, 60, 120)).save(buffer, format=fmt)
    return buffer.getvalue()


def _pdf_bytes(pages: int = 1) -> bytes:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _upload(api, *, name: str, payload: bytes, mime: str) -> dict:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=api.auth("admin-test"),
        files={"file": (name, payload, mime)},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _disposition_fallback(header: str) -> str:
    start = header.index('filename="') + len('filename="')
    end = header.index('"', start)
    return header[start:end]


def test_preview_jpeg_uses_real_image_mime(f02_api) -> None:
    created = _upload(
        f02_api,
        name="foto.jpg",
        payload=_image_bytes("JPEG"),
        mime="image/jpeg",
    )

    response = f02_api.client.get(
        f"/api/v1/documents/{created['id']}/preview", headers=f02_api.auth("admin-test")
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_preview_png_thumbnail_and_pdf_render_are_png(f02_api) -> None:
    png = _upload(
        f02_api,
        name="imagen.png",
        payload=_image_bytes("PNG"),
        mime="image/png",
    )
    pdf = _upload(
        f02_api,
        name="documento.pdf",
        payload=_pdf_bytes(2),
        mime="application/pdf",
    )

    normal = f02_api.client.get(
        f"/api/v1/documents/{png['id']}/preview", headers=f02_api.auth("admin-test")
    )
    thumbnail = f02_api.client.get(
        f"/api/v1/documents/{png['id']}/preview",
        headers=f02_api.auth("admin-test"),
        params={"thumbnail": "true"},
    )
    rendered = f02_api.client.get(
        f"/api/v1/documents/{pdf['id']}/preview",
        headers=f02_api.auth("admin-test"),
        params={"page": 2},
    )

    assert normal.headers["content-type"] == "image/png"
    assert thumbnail.headers["content-type"] == "image/png"
    assert rendered.headers["content-type"] == "image/png"


def test_preview_disposition_sanitizes_quotes_and_semicolons(f02_api) -> None:
    created = _upload(
        f02_api,
        name='comprobante "raro"; sintetico.png',
        payload=_image_bytes("PNG"),
        mime="image/png",
    )

    response = f02_api.client.get(
        f"/api/v1/documents/{created['id']}/preview", headers=f02_api.auth("admin-test")
    )

    header = response.headers["content-disposition"]
    assert header.startswith("inline; filename=")
    fallback = _disposition_fallback(header)
    assert '"' not in fallback
    assert ";" not in fallback
    assert "\r" not in header and "\n" not in header
    assert "filename*=UTF-8''" in header
    encoded = header.split("filename*=UTF-8''", 1)[1]
    assert '"' not in encoded and "\r" not in encoded and "\n" not in encoded
    assert "%3B" in encoded


def test_download_disposition_sanitizes_quotes_and_semicolons(f02_api) -> None:
    created = _upload(
        f02_api,
        name='factura "quoted";.png',
        payload=_image_bytes("PNG"),
        mime="image/png",
    )

    response = f02_api.client.get(
        f"/api/v1/documents/{created['id']}/download", headers=f02_api.auth("admin-test")
    )

    assert response.status_code == 200
    header = response.headers["content-disposition"]
    assert header.startswith("attachment; filename=")
    fallback = _disposition_fallback(header)
    assert '"' not in fallback
    assert ";" not in fallback
    assert "filename*=UTF-8''" in header
    encoded = header.split("filename*=UTF-8''", 1)[1]
    assert '"' not in encoded and "\r" not in encoded and "\n" not in encoded
    assert "%3B" in encoded


def test_pdf_preview_disposition_appends_png_safely(f02_api) -> None:
    created = _upload(
        f02_api,
        name='informe "final";.pdf',
        payload=_pdf_bytes(1),
        mime="application/pdf",
    )

    response = f02_api.client.get(
        f"/api/v1/documents/{created['id']}/preview", headers=f02_api.auth("admin-test")
    )

    header = response.headers["content-disposition"]
    fallback = _disposition_fallback(header)
    assert fallback.endswith(".png")
    assert '"' not in fallback and ";" not in fallback
    assert str(f02_api.storage_root) not in response.text
    with f02_api.sessions() as session:
        assert session.get(Document, created["id"]) is not None
