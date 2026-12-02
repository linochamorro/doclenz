"""IMP7-T02 Loop 1 — `keep_draft` en el PATCH de comprobantes (`CA-04`).

Un borrador abierto desde `/import-review` debe poder editarse sin confirmarse
anticipadamente; el lote se confirma recién con «Guardar lote». 100 % datos
sintéticos con la fixture ``f02_api`` (SQLite + FTS5 + OCR estático).
"""

from __future__ import annotations

from typing import Any

import pymupdf
from conftest import StaticOcrAdapter

DRAFT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Borrador Loop Uno S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de borrador 100.00 100.00
"""


def _pdf_bytes() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _headers(api) -> dict[str, str]:
    return api.auth("admin-test")


def _upload(api, *, review_status: str, name: str) -> dict[str, Any]:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=DRAFT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api),
        data={"review_status": review_status},
        files={"file": (name, _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _patch(api, document_id: str, *, keep_draft: bool | None) -> Any:
    body: dict[str, Any] = {
        "receipt_type": "boleta",
        "series": "B002",
        "correlative": "00000077",
        "currency": "PEN",
        "items": [{"line_number": 1, "description": "Ítem editado en el lote"}],
    }
    if keep_draft is not None:
        body["keep_draft"] = keep_draft
    return api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(api),
        json=body,
    )


def _review_status(api, document_id: str) -> str:
    response = api.client.get(
        f"/api/v1/documents/{document_id}", headers=_headers(api)
    )
    assert response.status_code == 200, response.text
    return str(response.json()["review_status"])


def test_keep_draft_true_keeps_draft_after_patch(f02_api) -> None:
    draft = _upload(f02_api, review_status="draft", name="loop1-draft.pdf")

    response = _patch(f02_api, draft["id"], keep_draft=True)

    assert response.status_code == 200, response.text
    assert response.json()["review_status"] == "draft"
    assert _review_status(f02_api, draft["id"]) == "draft"


def test_patch_without_keep_draft_still_confirms(f02_api) -> None:
    draft = _upload(f02_api, review_status="draft", name="loop1-compat.pdf")

    response = _patch(f02_api, draft["id"], keep_draft=None)

    assert response.status_code == 200, response.text
    assert response.json()["review_status"] == "confirmed"
    assert _review_status(f02_api, draft["id"]) == "confirmed"


def test_keep_draft_true_does_not_unconfirm_confirmed_document(f02_api) -> None:
    confirmed = _upload(f02_api, review_status="confirmed", name="loop1-confirmed.pdf")

    response = _patch(f02_api, confirmed["id"], keep_draft=True)

    assert response.status_code == 200, response.text
    assert response.json()["review_status"] == "confirmed"
    assert _review_status(f02_api, confirmed["id"]) == "confirmed"
