"""M09/C-06: `confirm-batch` valida draft, `Receipt` y propiedad (CA-03)."""

from __future__ import annotations

from typing import Any

import pymupdf

from app.adapters.db.models import Document
from conftest import StaticOcrAdapter

RECEIPT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Lote Sintetico S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de lote 100.00 100.00
"""


def _pdf_bytes() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _headers(api, user: str = "admin-test") -> dict[str, str]:
    return api.auth(user)


def _upload(
    api, *, review_status: str, name: str, user: str = "admin-test"
) -> dict[str, Any]:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=RECEIPT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api, user),
        data={"review_status": review_status},
        files={"file": (name, _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _confirm(api, document_ids: list[str], user: str = "admin-test"):
    return api.client.post(
        "/api/v1/documents/confirm-batch",
        headers=_headers(api, user),
        json={"document_ids": document_ids},
    )


def _status(api, document_id: str) -> str | None:
    with api.sessions() as session:
        document = session.get(Document, document_id)
    return None if document is None else str(document.review_status)


def _insert_draft_without_receipt(api) -> str:
    document_id = "draft-without-receipt"
    with api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id="boleta",
                uploaded_by="user-test",
                title="Borrador sin comprobante",
                original_filename="sin-recibo.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=42,
                sha256="0" * 64,
                storage_rel_path="draft-without-receipt.pdf",
                review_status="draft",
                ocr_status="ready",
                page_count=1,
            )
        )
    return document_id


def test_confirm_batch_confirms_only_valid_drafts_and_reports_ignored(
    f02_api,
) -> None:
    draft1 = _upload(f02_api, review_status="draft", name="draft-1.pdf")
    draft2 = _upload(f02_api, review_status="draft", name="draft-2.pdf")
    confirmed = _upload(f02_api, review_status="confirmed", name="already.pdf")
    without_receipt = _insert_draft_without_receipt(f02_api)

    response = _confirm(
        f02_api,
        [
            draft1["id"],
            draft2["id"],
            confirmed["id"],
            without_receipt,
            "missing-id",
            draft1["id"],
        ],
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"confirmed", "document_ids", "ignored_ids"}
    assert body["confirmed"] == 2
    assert body["document_ids"] == [draft1["id"], draft2["id"]]
    assert body["ignored_ids"] == [
        confirmed["id"],
        without_receipt,
        "missing-id",
    ]
    assert _status(f02_api, draft1["id"]) == "confirmed"
    assert _status(f02_api, draft2["id"]) == "confirmed"
    assert _status(f02_api, confirmed["id"]) == "confirmed"
    assert _status(f02_api, without_receipt) == "draft"


def test_user_cannot_confirm_another_users_draft_but_admin_can(f02_api) -> None:
    admin_draft = _upload(f02_api, review_status="draft", name="admin-draft.pdf")

    user_response = _confirm(f02_api, [admin_draft["id"]], user="user-test")
    assert user_response.status_code == 200
    assert user_response.json()["confirmed"] == 0
    assert user_response.json()["ignored_ids"] == [admin_draft["id"]]
    assert _status(f02_api, admin_draft["id"]) == "draft"

    admin_response = _confirm(f02_api, [admin_draft["id"]], user="admin-test")
    assert admin_response.json()["confirmed"] == 1
    assert _status(f02_api, admin_draft["id"]) == "confirmed"


def test_user_confirms_own_draft(f02_api) -> None:
    own = _upload(
        f02_api, review_status="draft", name="user-own.pdf", user="user-test"
    )

    response = _confirm(f02_api, [own["id"]], user="user-test")

    assert response.status_code == 200
    assert response.json() == {
        "confirmed": 1,
        "document_ids": [own["id"]],
        "ignored_ids": [],
    }
    assert _status(f02_api, own["id"]) == "confirmed"


def test_confirm_batch_rejects_empty_and_oversized_lists(f02_api) -> None:
    empty = _confirm(f02_api, [])
    oversized = _confirm(f02_api, [f"id-{index}" for index in range(201)])

    assert empty.status_code == 422
    assert oversized.status_code == 422


def test_confirm_batch_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents/confirm-batch", json={"document_ids": ["any-id"]}
    )

    assert response.status_code == 401
