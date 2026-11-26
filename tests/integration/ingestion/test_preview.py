"""Pruebas TDD del endpoint ``GET /api/v1/documents/{id}/preview`` (CA-03).

100 % datos sintéticos. Usa la fixture ``f02_api`` (SQLite + OCR estático).
"""

from __future__ import annotations

import io
from typing import Any

import pymupdf
from conftest import StaticOcrAdapter
from PIL import Image

PNG_IMAGE_BYTES = None  # se inicializa abajo


def _png_bytes(size: tuple[int, int] = (100, 100)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, (12, 30, 80)).save(buffer, format="PNG")
    return buffer.getvalue()


PNG_IMAGE_BYTES = _png_bytes()


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _upload_png(api, name: str = "preview.png") -> dict[str, Any]:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text="""\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Preview Sintetico S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de preview 100.00 100.00
"""
    )
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api),
        data={"review_status": "confirmed"},
        files={"file": (name, PNG_IMAGE_BYTES, "image/png")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _upload_pdf(api, pages: int = 3, name: str = "preview.pdf") -> dict[str, Any]:
    document = pymupdf.open()
    for i in range(pages):
        page = document.new_page()
        page.insert_text((72, 72), f"Pagina {i + 1} sintetica")
    payload = document.tobytes()
    document.close()

    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text="""\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Preview Sintetico S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de preview 100.00 100.00
""",
        pages=pages,
    )
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api),
        data={"review_status": "confirmed"},
        files={"file": (name, payload, "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _preview(
    api, document_id: str, page: int = 1, thumbnail: bool = False, auth: bool = True
):
    headers = _headers(api) if auth else {}
    params = {"page": page}
    if thumbnail:
        params["thumbnail"] = "true"
    return api.client.get(
        f"/api/v1/documents/{document_id}/preview",
        headers=headers,
        params=params,
    )


# -- CA-03: preview imagen --------------------------------------------------


def test_preview_image_returns_png(f02_api) -> None:
    created = _upload_png(f02_api)
    response = _preview(f02_api, created["id"])
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "inline" in response.headers["content-disposition"]
    # La imagen devuelta debe ser PNG válida
    Image.open(io.BytesIO(response.content)).verify()


def test_preview_image_thumbnail_resized(f02_api) -> None:
    created = _upload_png(f02_api)
    response = _preview(f02_api, created["id"], thumbnail=True)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(response.content)) as image:
        assert image.width <= 240
        assert image.height <= 240


# -- CA-03: preview PDF -----------------------------------------------------


def test_preview_pdf_returns_page(f02_api) -> None:
    created = _upload_pdf(f02_api, pages=3)
    response = _preview(f02_api, created["id"], page=2)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "inline" in response.headers["content-disposition"]
    Image.open(io.BytesIO(response.content)).verify()


def test_preview_pdf_thumbnail_smaller(f02_api) -> None:
    created = _upload_pdf(f02_api, pages=3)
    response_normal = _preview(f02_api, created["id"], page=1, thumbnail=False)
    response_thumb = _preview(f02_api, created["id"], page=1, thumbnail=True)
    assert response_normal.status_code == 200
    assert response_thumb.status_code == 200
    # La miniatura debe ser igual o menor que la normal
    assert len(response_thumb.content) <= len(response_normal.content)


def test_preview_pdf_invalid_page_returns_404(f02_api) -> None:
    created = _upload_pdf(f02_api, pages=2)
    # Página fuera de rango
    response = _preview(f02_api, created["id"], page=99)
    assert response.status_code == 404, response.text
    # Página 0 (ge=1 ya lo valida FastAPI -> 422)
    response = _preview(f02_api, created["id"], page=0)
    assert response.status_code == 422


def test_preview_requires_authentication(f02_api) -> None:
    created = _upload_png(f02_api)
    response = _preview(f02_api, created["id"], auth=False)
    assert response.status_code == 401
