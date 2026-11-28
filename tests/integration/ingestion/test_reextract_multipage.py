"""A05b: la reextracción conserva `page_number` por página OCR (CA-03)."""

from __future__ import annotations

import pymupdf

from app.adapters.db.models import DocumentChunk
from app.ports import OcrPage
from conftest import StaticOcrAdapter

RECEIPT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Multipagina Sintetica S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio multipagina 100.00 100.00
"""


class _PerPageOcr:
    def __init__(self, pages: int) -> None:
        self.pages = pages
        self.ocr_used = False

    def extract_text(self, content: bytes, media_type: str) -> list[OcrPage]:
        del content, media_type
        return [
            OcrPage(
                page_number=number,
                text=f"{RECEIPT_TEXT}\nPAGINA UNICA {number}\n",
            )
            for number in range(1, self.pages + 1)
        ]


def _pdf_bytes(pages: int = 1) -> bytes:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _upload(api, *, pages: int) -> dict:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=api.auth("admin-test"),
        files={"file": ("multipagina.pdf", _pdf_bytes(pages), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_reextract_assigns_each_chunk_to_its_own_ocr_page(f02_api) -> None:
    created = _upload(f02_api, pages=3)
    document_id = created["id"]
    f02_api.client.app.state.receipt_ocr_adapter = _PerPageOcr(pages=3)

    response = f02_api.client.post(
        f"/api/v1/documents/{document_id}/reextract",
        headers=f02_api.auth("admin-test"),
    )

    assert response.status_code == 200, response.text
    with f02_api.sessions() as session:
        chunks = (
            session.query(DocumentChunk)
            .filter(
                DocumentChunk.document_id == document_id,
                DocumentChunk.chunk_index != 1_000_000,
            )
            .order_by(DocumentChunk.page_number, DocumentChunk.chunk_index)
            .all()
        )
    pages = {chunk.page_number for chunk in chunks}
    assert pages == {1, 2, 3}
    for page_number in (1, 2, 3):
        content = " ".join(
            chunk.content for chunk in chunks if chunk.page_number == page_number
        )
        assert f"PAGINA UNICA {page_number}" in content
        assert all(
            f"PAGINA UNICA {other}" not in content
            for other in (1, 2, 3)
            if other != page_number
        )


def test_reextract_multipage_matches_persisted_pages(f02_api) -> None:
    created = _upload(f02_api, pages=2)
    document_id = created["id"]
    f02_api.client.app.state.receipt_ocr_adapter = _PerPageOcr(pages=2)

    response = f02_api.client.post(
        f"/api/v1/documents/{document_id}/reextract",
        headers=f02_api.auth("admin-test"),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert [page["page_number"] for page in body["pages"]] == [1, 2]
    assert body["page_count"] == 2
