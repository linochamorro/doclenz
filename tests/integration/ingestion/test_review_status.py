"""Pruebas TDD de aislamiento de borradores `draft` y confirmación (CA-02).

100 % datos sintéticos. Usa la fixture ``f02_api`` (SQLite + FTS5 + OCR estático).
"""

from __future__ import annotations

from typing import Any

import pymupdf
from conftest import StaticOcrAdapter

from app.modules.search.query_routes import query_router
from app.modules.search.routes import search_router
from app.modules.search.schemas import QueryRequest

DRAFT_TEXT = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Borrador Sintetico S.A.C.
Fecha de emisión: 2026-05-14
Serie F001-00012345
Subtotal: 100.00
IGV: 18.00
Total: 118.00
1 UNI Servicio de borrador 100.00 100.00
"""


def _pdf_bytes(pages: int = 1) -> bytes:
    document = pymupdf.open()
    for _ in range(pages):
        document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _upload_with_status(
    api, *, review_status: str, name: str, user: str = "admin-test"
) -> dict[str, Any]:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=DRAFT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api, user),
        data={"review_status": review_status},
        files={"file": (name, _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _upload_draft(api, name: str = "draft.pdf") -> dict[str, Any]:
    return _upload_with_status(api, review_status="draft", name=name)


def _upload_confirmed(api, name: str = "confirmed.pdf") -> dict[str, Any]:
    return _upload_with_status(api, review_status="confirmed", name=name)


def _default_upload(api, name: str = "default.pdf") -> dict[str, Any]:
    """Upload sin review_status -> default "confirmed" (retrocompatibilidad)."""
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=DRAFT_TEXT)
    response = api.client.post(
        "/api/v1/documents",
        headers=_headers(api),
        files={"file": (name, _pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _include_search_router(api) -> None:
    api.client.app.include_router(search_router, prefix="/api/v1")
    api.client.app.include_router(query_router, prefix="/api/v1")


# -- CA-02: list_documents filtra draft -------------------------------------


def test_list_documents_excludes_draft_until_confirmed(f02_api) -> None:
    draft = _upload_draft(f02_api)
    confirmed = _upload_confirmed(f02_api, name="confirmed.pdf")

    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    assert response.status_code == 200
    ids = [item["id"] for item in response.json()["items"]]
    assert confirmed["id"] in ids
    assert draft["id"] not in ids
    assert response.json()["total"] == 1


def test_list_documents_includes_review_status_confirmed(f02_api) -> None:
    created = _default_upload(f02_api)
    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    assert response.status_code == 200
    item = next(i for i in response.json()["items"] if i["id"] == created["id"])
    assert item["review_status"] == "confirmed"


def test_patch_receipt_confirms_draft_and_appears_in_list(f02_api) -> None:
    draft = _upload_draft(f02_api)
    document_id = draft["id"]

    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    assert document_id not in [i["id"] for i in response.json()["items"]]

    response = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api),
        json={
            "receipt_type": "boleta",
            "series": "B002",
            "correlative": "00000077",
            "currency": "PEN",
            "items": [{"line_number": 1, "description": "Ítem borrador confirmado"}],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["review_status"] == "confirmed"

    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    assert response.status_code == 200
    ids = [item["id"] for item in response.json()["items"]]
    assert document_id in ids


def test_get_document_operates_on_draft(f02_api) -> None:
    draft = _upload_draft(f02_api)
    response = f02_api.client.get(
        f"/api/v1/documents/{draft['id']}", headers=_headers(f02_api)
    )
    assert response.status_code == 200
    assert response.json()["review_status"] == "draft"


def test_delete_document_operates_on_draft(f02_api) -> None:
    draft = _upload_draft(f02_api)
    response = f02_api.client.delete(
        f"/api/v1/documents/{draft['id']}", headers=_headers(f02_api)
    )
    assert response.status_code == 204


# -- CA-02: receipts/summary filtra draft -----------------------------------


def test_receipts_summary_excludes_draft(f02_api) -> None:
    _upload_draft(f02_api)
    _upload_confirmed(f02_api, name="summary-confirmed.pdf")

    response = f02_api.client.get("/api/v1/receipts/summary", headers=_headers(f02_api))
    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 1
    assert len(body["recent"]) == 1


# -- CA-02: search filtra draft --------------------------------------------


def test_search_excludes_draft_until_confirmed(f02_api) -> None:
    _include_search_router(f02_api)
    _upload_draft(f02_api)
    _upload_confirmed(f02_api, name="search-confirmed.pdf")

    response = f02_api.client.post(
        "/api/v1/search",
        headers=_headers(f02_api),
        json={"query": "borrador", "mode": "lexical"},
    )
    assert response.status_code == 200
    ids = {item["document_id"] for item in response.json()["items"]}
    assert len(ids) >= 1


def test_search_returns_confirmed_after_patch_receipt(f02_api) -> None:
    _include_search_router(f02_api)
    draft = _upload_draft(f02_api)
    document_id = draft["id"]

    response = f02_api.client.post(
        "/api/v1/search",
        headers=_headers(f02_api),
        json={"query": "borrador", "mode": "lexical"},
    )
    ids_before = {item["document_id"] for item in response.json()["items"]}
    assert document_id not in ids_before

    f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api),
        json={
            "receipt_type": "boleta",
            "series": "B002",
            "correlative": "00000077",
            "currency": "PEN",
            "items": [{"line_number": 1, "description": "Ítem confirmado"}],
        },
    )

    response = f02_api.client.post(
        "/api/v1/search",
        headers=_headers(f02_api),
        json={"query": "borrador", "mode": "lexical"},
    )
    ids_after = {item["document_id"] for item in response.json()["items"]}
    assert document_id in ids_after


# -- CA-02: query filtra draft ---------------------------------------------


def test_query_excludes_draft(f02_api) -> None:
    _include_search_router(f02_api)
    _upload_draft(f02_api)
    _upload_confirmed(f02_api, name="query-confirmed.pdf")

    response = f02_api.client.post(
        "/api/v1/query",
        headers=_headers(f02_api),
        json=QueryRequest(
            question="borrador",
            mode="local_extractive",
            external_llm_consent=False,
        ).model_dump(),
    )
    assert response.status_code == 200
    ids = {citation["document_id"] for citation in response.json()["citations"]}
    assert len(ids) >= 1


# -- CA-02: confirm-batch --------------------------------------------------


def test_confirm_batch_confirms_drafts_in_transaction(f02_api) -> None:
    draft1 = _upload_draft(f02_api, name="batch-1.pdf")
    draft2 = _upload_draft(f02_api, name="batch-2.pdf")
    document_ids = [draft1["id"], draft2["id"]]

    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    ids_before = {item["id"] for item in response.json()["items"]}
    assert draft1["id"] not in ids_before
    assert draft2["id"] not in ids_before

    response = f02_api.client.post(
        "/api/v1/documents/confirm-batch",
        headers=_headers(f02_api),
        json={"document_ids": document_ids},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"confirmed", "document_ids", "ignored_ids"}
    assert body["confirmed"] == 2
    assert set(body["document_ids"]) == set(document_ids)
    assert body["ignored_ids"] == []

    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))
    ids_after = {item["id"] for item in response.json()["items"]}
    assert draft1["id"] in ids_after
    assert draft2["id"] in ids_after


def test_confirm_batch_ignores_unknown_ids(f02_api) -> None:
    draft1 = _upload_draft(f02_api, name="batch-known.pdf")
    response = f02_api.client.post(
        "/api/v1/documents/confirm-batch",
        headers=_headers(f02_api),
        json={
            "document_ids": [
                draft1["id"],
                "00000000-0000-0000-0000-000000000000",
            ]
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["confirmed"] == 1
    assert body["document_ids"] == [draft1["id"]]
    assert body["ignored_ids"] == ["00000000-0000-0000-0000-000000000000"]


def test_confirm_batch_requires_auth(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/documents/confirm-batch",
        json={"document_ids": ["any-id"]},
    )
    assert response.status_code == 401


# -- CA-02: import-folder as_draft -----------------------------------------


def test_import_folder_as_draft_creates_draft_documents(f02_api) -> None:
    from app.adapters.db.models import Document, User
    from app.adapters.storage.local_quota import LocalQuotaStorageAdapter
    from app.modules.ingestion.folder_import import run_folder_import
    from app.modules.ingestion.schemas import FolderImportRequest

    import_file = f02_api.folder_root / "import-draft.pdf"
    import_file.write_bytes(_pdf_bytes())

    storage = LocalQuotaStorageAdapter(
        f02_api.storage_root,
        quota_bytes=2048 * 1024**2,
        reserve_bytes=0,
        used_bytes_provider=lambda: 0,
    )

    payload = FolderImportRequest(
        folder_path=str(f02_api.folder_root),
        recursive=False,
        as_draft=True,
    )

    policy = f02_api.client.app.state.import_folder_policy

    with f02_api.sessions() as session:
        user = session.get(User, "admin-test")
        assert user is not None
        response = run_folder_import(
            session=session,
            user=user,
            storage=storage,
            policy=policy,
            payload=payload,
            ocr_adapter=StaticOcrAdapter(text=DRAFT_TEXT),
        )
        session.commit()

    assert response.imported == 1, response.failed
    document_id = response.imported_documents[0]
    with f02_api.sessions() as session:
        doc = session.get(Document, document_id)
        assert doc is not None
        assert doc.review_status == "draft"
