"""IMP7/CA-03: `confirm-batch` reemplaza comprobantes previos con RBAC atómico."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

import pymupdf
from sqlalchemy import select

from app.adapters.db.models import Document, Receipt
from conftest import StaticOcrAdapter

ISSUER = "Reemplazos Sinteticos S.A.C."


def _receipt_text(series: str = "F001", correlative: str = "00012345") -> str:
    return f"""\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: {ISSUER}
Fecha de emisión: 2026-05-14
Serie {series}-{correlative}
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de reemplazo 100.00 100.00
"""


def _pdf_bytes() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _upload(
    api,
    *,
    review_status: str,
    name: str,
    user: str = "admin-test",
    series: str = "F001",
    correlative: str = "00012345",
) -> dict[str, Any]:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text=_receipt_text(series, correlative)
    )
    response = api.client.post(
        "/api/v1/documents",
        headers=api.auth(user),
        data={"review_status": review_status},
        files={"file": (name, _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _insert_document_without_receipt(api, *, user: str, review_status: str = "draft") -> str:
    document_id = f"draft-without-receipt-{uuid4().hex}"
    with api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id="boleta",
                uploaded_by=user,
                title="Borrador sin comprobante",
                original_filename="sin-recibo.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=42,
                sha256="0" * 64,
                storage_rel_path=f"{document_id}.pdf",
                review_status=review_status,
                ocr_status="ready",
                page_count=1,
            )
        )
    return document_id


def _confirm_batch(
    api,
    document_ids: list[str],
    *,
    replace_pairs: list[dict[str, str]] | None = None,
    user: str = "admin-test",
):
    payload: dict[str, Any] = {"document_ids": document_ids}
    if replace_pairs is not None:
        payload["replace_pairs"] = replace_pairs
    return api.client.post(
        "/api/v1/documents/confirm-batch",
        headers=api.auth(user),
        json=payload,
    )


def _stored_file(api, document_id: str) -> Path:
    with api.sessions() as session:
        document = session.get(Document, document_id)
        assert document is not None
        return api.storage_root / document.storage_rel_path


def _status(api, document_id: str) -> str | None:
    with api.sessions() as session:
        document = session.get(Document, document_id)
    return None if document is None else str(document.review_status)


def _receipt_count(api, document_id: str) -> int:
    with api.sessions() as session:
        return len(
            session.scalars(select(Receipt).where(Receipt.document_id == document_id)).all()
        )


def _replace(api, *, new_id: str, old_id: str, user: str):
    return _confirm_batch(
        api,
        [new_id],
        replace_pairs=[{"document_id": new_id, "replace_document_id": old_id}],
        user=user,
    )


def test_owner_replaces_own_confirmed_receipt_and_deletes_previous_file(f02_api) -> None:
    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="user-test"
    )
    previous_file = _stored_file(f02_api, previous["id"])
    replacement = _upload(f02_api, review_status="draft", name="replacement.pdf", user="user-test")
    replacement_file = _stored_file(f02_api, replacement["id"])
    assert previous_file.exists() and replacement_file.exists()

    response = _replace(
        f02_api,
        new_id=replacement["id"],
        old_id=previous["id"],
        user="user-test",
    )

    assert response.status_code == 200, response.text
    assert response.json() == {
        "confirmed": 1,
        "document_ids": [replacement["id"]],
        "ignored_ids": [],
    }
    assert _status(f02_api, previous["id"]) is None
    assert _receipt_count(f02_api, previous["id"]) == 0
    assert _status(f02_api, replacement["id"]) == "confirmed"
    assert _receipt_count(f02_api, replacement["id"]) == 1
    assert not previous_file.exists()
    assert replacement_file.exists()


def test_admin_replaces_another_users_confirmed_receipt(f02_api) -> None:
    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="user-test"
    )
    replacement = _upload(
        f02_api, review_status="draft", name="replacement.pdf", user="admin-test"
    )

    response = _replace(
        f02_api,
        new_id=replacement["id"],
        old_id=previous["id"],
        user="admin-test",
    )

    assert response.status_code == 200, response.text
    assert response.json()["document_ids"] == [replacement["id"]]
    assert _status(f02_api, previous["id"]) is None
    assert _status(f02_api, replacement["id"]) == "confirmed"


def test_user_cannot_replace_another_users_receipt_and_nothing_changes(f02_api) -> None:
    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="admin-test"
    )
    previous_file = _stored_file(f02_api, previous["id"])
    replacement = _upload(f02_api, review_status="draft", name="replacement.pdf", user="user-test")
    untouched = _upload(
        f02_api,
        review_status="draft",
        name="untouched.pdf",
        user="user-test",
        series="B001",
        correlative="00000009",
    )

    response = _confirm_batch(
        f02_api,
        [replacement["id"], untouched["id"]],
        replace_pairs=[
            {"document_id": replacement["id"], "replace_document_id": previous["id"]}
        ],
        user="user-test",
    )

    assert response.status_code == 403, response.text
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert _status(f02_api, previous["id"]) == "confirmed"
    assert _receipt_count(f02_api, previous["id"]) == 1
    assert _status(f02_api, replacement["id"]) == "draft"
    assert _status(f02_api, untouched["id"]) == "draft"
    assert previous_file.exists()


def test_keep_both_without_replace_pairs_leaves_previous_receipt_intact(f02_api) -> None:
    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="admin-test"
    )
    replacement = _upload(f02_api, review_status="draft", name="duplicate.pdf", user="user-test")

    response = _confirm_batch(f02_api, [replacement["id"]], user="user-test")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "confirmed": 1,
        "document_ids": [replacement["id"]],
        "ignored_ids": [],
    }
    assert _status(f02_api, previous["id"]) == "confirmed"
    assert _status(f02_api, replacement["id"]) == "confirmed"
    assert _receipt_count(f02_api, previous["id"]) == 1


def test_missing_previous_file_does_not_revert_confirmation(f02_api) -> None:
    previous = _upload(f02_api, review_status="confirmed", name="previous.pdf")
    previous_file = _stored_file(f02_api, previous["id"])
    previous_file.unlink()
    replacement = _upload(f02_api, review_status="draft", name="replacement.pdf")

    response = _replace(
        f02_api,
        new_id=replacement["id"],
        old_id=previous["id"],
        user="admin-test",
    )

    assert response.status_code == 200, response.text
    assert response.json()["confirmed"] == 1
    assert _status(f02_api, previous["id"]) is None
    assert _status(f02_api, replacement["id"]) == "confirmed"


def test_invalid_replace_pairs_return_422_without_side_effects(f02_api) -> None:
    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="user-test"
    )
    draft = _upload(f02_api, review_status="draft", name="draft.pdf", user="user-test")
    other_draft = _upload(
        f02_api,
        review_status="draft",
        name="other.pdf",
        user="user-test",
        series="B001",
        correlative="00000009",
    )
    admin_draft = _upload(
        f02_api,
        review_status="draft",
        name="admin-draft.pdf",
        user="admin-test",
        series="F003",
        correlative="00000033",
    )
    without_receipt = _insert_document_without_receipt(f02_api, user="user-test")

    scenarios = [
        # El nuevo no está dentro de document_ids.
        (
            [other_draft["id"]],
            [{"document_id": draft["id"], "replace_document_id": previous["id"]}],
        ),
        # document_id y replace_document_id coinciden.
        (
            [draft["id"]],
            [{"document_id": draft["id"], "replace_document_id": draft["id"]}],
        ),
        # El existente no está confirmado.
        (
            [draft["id"]],
            [{"document_id": draft["id"], "replace_document_id": other_draft["id"]}],
        ),
        # El nuevo no tiene Receipt.
        (
            [without_receipt],
            [{"document_id": without_receipt, "replace_document_id": previous["id"]}],
        ),
        # El nuevo pertenece a otro usuario (user no admin).
        (
            [admin_draft["id"]],
            [{"document_id": admin_draft["id"], "replace_document_id": previous["id"]}],
        ),
        # El mismo documento existente no puede reemplazarse dos veces.
        (
            [draft["id"], other_draft["id"]],
            [
                {"document_id": draft["id"], "replace_document_id": previous["id"]},
                {"document_id": other_draft["id"], "replace_document_id": previous["id"]},
            ],
        ),
    ]

    for document_ids, replace_pairs in scenarios:
        response = _confirm_batch(
            f02_api,
            document_ids,
            replace_pairs=replace_pairs,
            user="user-test",
        )
        assert response.status_code == 422, (replace_pairs, response.text)
        assert response.json()["error"]["code"] == "INVALID_REPLACE_PAIR"

    assert _status(f02_api, previous["id"]) == "confirmed"
    assert _status(f02_api, draft["id"]) == "draft"
    assert _status(f02_api, other_draft["id"]) == "draft"
    assert _status(f02_api, admin_draft["id"]) == "draft"
    assert _status(f02_api, without_receipt) == "draft"
    assert _receipt_count(f02_api, previous["id"]) == 1


def test_cross_pair_with_different_receipt_tuple_returns_422_without_side_effects(
    f02_api,
) -> None:
    """`A01`: el par debe ser un duplicado real (misma tupla normalizada)."""

    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="user-test"
    )
    previous_file = _stored_file(f02_api, previous["id"])
    unrelated = _upload(
        f02_api,
        review_status="draft",
        name="unrelated.pdf",
        user="user-test",
        series="F002",
        correlative="00000077",
    )

    response = _replace(
        f02_api,
        new_id=unrelated["id"],
        old_id=previous["id"],
        user="user-test",
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "INVALID_REPLACE_PAIR"
    assert _status(f02_api, previous["id"]) == "confirmed"
    assert _receipt_count(f02_api, previous["id"]) == 1
    assert previous_file.exists()
    assert _status(f02_api, unrelated["id"]) == "draft"
    assert _receipt_count(f02_api, unrelated["id"]) == 1


def test_replacement_after_target_tuple_changed_returns_422(f02_api) -> None:
    """`A01` (TOCTOU): si la tupla del confirmado cambió, no se borra nada."""

    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="user-test"
    )
    replacement = _upload(
        f02_api, review_status="draft", name="replacement.pdf", user="user-test"
    )
    with f02_api.sessions.begin() as session:
        receipt = session.scalars(
            select(Receipt).where(Receipt.document_id == previous["id"])
        ).one()
        receipt.series = "B999"

    response = _replace(
        f02_api,
        new_id=replacement["id"],
        old_id=previous["id"],
        user="user-test",
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "INVALID_REPLACE_PAIR"
    assert _status(f02_api, previous["id"]) == "confirmed"
    assert _receipt_count(f02_api, previous["id"]) == 1
    assert _status(f02_api, replacement["id"]) == "draft"


def test_replace_target_included_in_document_ids_returns_422(f02_api) -> None:
    """`A11`: el confirmado a borrar no puede viajar también en `document_ids`."""

    previous = _upload(
        f02_api, review_status="confirmed", name="previous.pdf", user="user-test"
    )
    replacement = _upload(
        f02_api, review_status="draft", name="replacement.pdf", user="user-test"
    )

    response = _confirm_batch(
        f02_api,
        [replacement["id"], previous["id"]],
        replace_pairs=[
            {"document_id": replacement["id"], "replace_document_id": previous["id"]}
        ],
        user="user-test",
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "INVALID_REPLACE_PAIR"
    assert _status(f02_api, previous["id"]) == "confirmed"
    assert _receipt_count(f02_api, previous["id"]) == 1
    assert _status(f02_api, replacement["id"]) == "draft"


def test_replacement_ignores_unknown_and_foreign_existing_ids(f02_api) -> None:
    replacement = _upload(f02_api, review_status="draft", name="replacement.pdf")

    missing = _confirm_batch(
        f02_api,
        [replacement["id"]],
        replace_pairs=[
            {
                "document_id": replacement["id"],
                "replace_document_id": "missing-existing-id",
            }
        ],
    )

    assert missing.status_code == 422
    assert missing.json()["error"]["code"] == "INVALID_REPLACE_PAIR"
    assert _status(f02_api, replacement["id"]) == "draft"
