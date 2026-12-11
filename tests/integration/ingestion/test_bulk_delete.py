"""CA-05 backend (IMP10): borrado masivo con RBAC por documento.

Cubre `POST /api/v1/documents/bulk-delete`: deduplicación ordenada, RBAC
admin/propietario, tolerancia a archivos ausentes, protección CSRF/Origin,
límites 1..1000 y rollback ante fallo de commit.
"""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from app.adapters.db.models import Document, Receipt
from conftest import StaticOcrAdapter
from PIL import Image

FACTURA = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
FECHA DE EMISIÓN: 14/05/2026
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 100.00
IGV: 18.00
TOTAL: 118.00
1 UNI Servicio de consultoría 100.00 100.00
"""


def _pdf() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (20, 40, 90)).save(buffer, format="PNG")
    return buffer.getvalue()


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


def _upload(api, *, user: str = "admin-test"):
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=FACTURA)
    return api.client.post(
        "/api/v1/documents",
        headers=_headers(api, user),
        files={"file": ("factura.pdf", _pdf(), "application/pdf")},
    )


def _bulk(api, document_ids: list[str], *, user: str = "admin-test"):
    return api.client.post(
        "/api/v1/documents/bulk-delete",
        headers=_headers(api, user),
        json={"document_ids": document_ids},
    )


def _document_row(api, document_id: str) -> Document | None:
    with api.sessions() as session:
        return session.get(Document, document_id)


def _receipt_count(api, document_id: str) -> int:
    with api.sessions() as session:
        return (
            session.query(Receipt).filter(Receipt.document_id == document_id).count()
        )


def _storage_path(api, document_id: str) -> Path:
    row = _document_row(api, document_id)
    assert row is not None
    return api.storage_root / row.storage_rel_path


def test_admin_deletes_several_documents_and_files(f02_api) -> None:
    created = [_upload(f02_api, user=user) for user in ("admin-test", "user-test")]
    assert all(response.status_code == 201 for response in created)
    ids = [response.json()["id"] for response in created]
    paths = [_storage_path(f02_api, document_id) for document_id in ids]
    assert all(path.is_file() for path in paths)

    response = _bulk(f02_api, ids)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body == {"deleted_ids": ids, "forbidden_ids": [], "not_found_ids": []}
    for document_id, path in zip(ids, paths, strict=True):
        assert _document_row(f02_api, document_id) is None
        assert _receipt_count(f02_api, document_id) == 0
        assert not path.exists()


def test_user_only_deletes_own_and_reports_foreign_and_missing(f02_api) -> None:
    own = _upload(f02_api, user="user-test")
    foreign = _upload(f02_api, user="admin-test")
    assert own.status_code == 201 and foreign.status_code == 201
    own_id = own.json()["id"]
    foreign_id = foreign.json()["id"]
    foreign_path = _storage_path(f02_api, foreign_id)
    missing_id = "missing-document-id"

    response = _bulk(
        f02_api,
        [own_id, foreign_id, missing_id, own_id],
        user="user-test",
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["deleted_ids"] == [own_id]
    assert body["forbidden_ids"] == [foreign_id]
    assert body["not_found_ids"] == [missing_id]
    assert _document_row(f02_api, own_id) is None
    assert _document_row(f02_api, foreign_id) is not None
    assert foreign_path.is_file()


def test_bulk_delete_deduplicates_preserving_input_order(f02_api) -> None:
    created = [_upload(f02_api) for _ in range(3)]
    ids = [response.json()["id"] for response in created]

    response = _bulk(f02_api, [ids[2], ids[0], ids[2]])

    assert response.status_code == 200, response.text
    assert response.json()["deleted_ids"] == [ids[2], ids[0]]
    assert _document_row(f02_api, ids[1]) is not None


def test_bulk_delete_tolerates_missing_physical_file(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    path = _storage_path(f02_api, document_id)
    path.unlink()
    assert not path.exists()

    response = _bulk(f02_api, [document_id])

    assert response.status_code == 200, response.text
    assert response.json()["deleted_ids"] == [document_id]
    assert _document_row(f02_api, document_id) is None


def test_bulk_delete_tolerates_file_errors_without_reverting_database(
    f02_api, monkeypatch
) -> None:
    from app.adapters.storage.local_quota import LocalQuotaStorageAdapter

    created = [_upload(f02_api) for _ in range(2)]
    ids = [response.json()["id"] for response in created]
    paths = [_storage_path(f02_api, document_id) for document_id in ids]
    calls = {"count": 0}

    def failing_delete(adapter, object_key: str) -> bool:
        calls["count"] += 1
        if calls["count"] == 1:
            raise FileNotFoundError(object_key)
        raise RuntimeError("injected unexpected storage failure")

    monkeypatch.setattr(LocalQuotaStorageAdapter, "delete", failing_delete)

    response = _bulk(f02_api, ids)

    assert response.status_code == 200, response.text
    assert response.json()["deleted_ids"] == ids
    for document_id, path in zip(ids, paths, strict=True):
        assert _document_row(f02_api, document_id) is None
        assert path.is_file()


def test_bulk_delete_continues_file_cleanup_after_unexpected_error(
    f02_api, monkeypatch
) -> None:
    from app.adapters.storage.local_quota import LocalQuotaStorageAdapter

    created = [_upload(f02_api) for _ in range(2)]
    ids = [response.json()["id"] for response in created]
    keys = []
    for document_id in ids:
        row = _document_row(f02_api, document_id)
        assert row is not None
        keys.append(row.storage_rel_path)
    paths = [f02_api.storage_root / key for key in keys]
    original_delete = LocalQuotaStorageAdapter.delete
    attempted: list[str] = []

    def failing_first_delete(adapter, object_key: str) -> bool:
        attempted.append(object_key)
        if len(attempted) == 1:
            raise RuntimeError("injected unexpected storage failure")
        return original_delete(adapter, object_key)

    monkeypatch.setattr(LocalQuotaStorageAdapter, "delete", failing_first_delete)

    response = _bulk(f02_api, ids)

    assert response.status_code == 200, response.text
    assert response.json()["deleted_ids"] == ids
    assert attempted == keys
    for document_id in ids:
        assert _document_row(f02_api, document_id) is None
    assert paths[1].exists() is False


def test_bulk_delete_requires_allowed_origin_for_cookie_session(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    f02_api.client.cookies.set("doclenz_session", token, path="/api/v1")
    try:
        without_origin = f02_api.client.post(
            "/api/v1/documents/bulk-delete",
            json={"document_ids": [document_id]},
        )
        forged_origin = f02_api.client.post(
            "/api/v1/documents/bulk-delete",
            json={"document_ids": [document_id]},
            headers={"Origin": "http://attacker.invalid"},
        )
        allowed = f02_api.client.post(
            "/api/v1/documents/bulk-delete",
            json={"document_ids": [document_id]},
            headers={"Origin": "http://127.0.0.1:5173"},
        )
    finally:
        f02_api.client.cookies.clear()

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert forged_origin.status_code == 403
    assert forged_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["deleted_ids"] == [document_id]


def test_bulk_delete_enforces_list_limits(f02_api) -> None:
    maximum = [f"missing-{index}" for index in range(1000)]
    over_limit = [*maximum, "missing-1000"]

    accepted = _bulk(f02_api, maximum)
    rejected_empty = _bulk(f02_api, [])
    rejected_over = _bulk(f02_api, over_limit)

    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["not_found_ids"] == maximum
    assert rejected_empty.status_code == 422
    assert rejected_over.status_code == 422


def test_bulk_delete_commit_failure_rolls_back_and_reports_code(
    f02_api, monkeypatch
) -> None:
    from sqlalchemy.orm import Session

    created = _upload(f02_api)
    document_id = created.json()["id"]
    path = _storage_path(f02_api, document_id)

    def fail_commit(session) -> None:
        raise RuntimeError("injected bulk delete commit failure")

    monkeypatch.setattr(Session, "commit", fail_commit)
    f02_api.client.raise_server_exceptions = False

    response = _bulk(f02_api, [document_id])

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "BULK_DELETE_FAILED"
    assert _document_row(f02_api, document_id) is not None
    assert path.is_file()


def test_bulk_delete_route_does_not_shadow_document_detail(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]

    detail = f02_api.client.get(
        f"/api/v1/documents/{document_id}", headers=_headers(f02_api)
    )

    assert detail.status_code == 200
    assert detail.json()["id"] == document_id
