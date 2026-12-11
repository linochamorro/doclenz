"""IMP12-T01 (CA-05): edición masiva segura de comprobantes seleccionados."""

from __future__ import annotations

from typing import Any

import pymupdf
from app.adapters.db.models import Document, DocumentChunk, Receipt
from app.domain.chunks import SUMMARY_CHUNK_INDEX
from conftest import DeterministicEmbeddingAdapter, StaticOcrAdapter
from sqlalchemy import event, select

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


class RecordingEmbeddingAdapter:
    def __init__(self) -> None:
        self.texts: list[str] = []
        self._inner = DeterministicEmbeddingAdapter()

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.texts.extend(texts)
        return self._inner.embed(texts)

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return self._inner.dimension


def _pdf() -> bytes:
    document = pymupdf.open()
    document.new_page()
    payload = document.tobytes()
    document.close()
    return payload


def _upload(api, *, user: str = "admin-test") -> str:
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=FACTURA)
    response = api.client.post(
        "/api/v1/documents",
        headers=api.auth(user),
        files={"file": ("factura.pdf", _pdf(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _bulk(api, document_ids: list[str], fields: dict[str, object], *, user: str = "admin-test"):
    return api.client.post(
        "/api/v1/receipts/bulk-update",
        headers=api.auth(user),
        json={"document_ids": document_ids, "fields": fields},
    )


def _count_bulk_update_selects(api, document_ids: list[str]) -> int:
    """Cuenta SELECT emitidos por un bulk-update completo (patrón anti-N+1)."""

    engine = api.sessions.kw["bind"]
    statements: list[str] = []

    def capture(_connection: Any, _cursor: Any, statement: str, *_: Any) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", capture)
    try:
        response = _bulk(
            api,
            document_ids,
            {"issuer_name": "Medición N+1 S.A.C."},
        )
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert response.status_code == 200, response.text
    return len(statements)


def _receipt(api, document_id: str) -> Receipt:
    with api.sessions() as session:
        row = session.scalar(select(Receipt).where(Receipt.document_id == document_id))
        assert row is not None
        return row


def _document(api, document_id: str) -> Document:
    with api.sessions() as session:
        row = session.get(Document, document_id)
        assert row is not None
        return row


def _summary_chunk(api, document_id: str) -> DocumentChunk:
    with api.sessions() as session:
        rows = session.scalars(
            select(DocumentChunk).where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.chunk_index == SUMMARY_CHUNK_INDEX,
            )
        ).all()
    assert len(rows) == 1
    return rows[0]


def test_bulk_update_changes_only_explicit_fields_and_reindexes(f02_api) -> None:
    ids = [_upload(f02_api), _upload(f02_api), _upload(f02_api)]
    original_total = _receipt(f02_api, ids[0]).total_amount
    recorder = RecordingEmbeddingAdapter()
    f02_api.client.app.state.ingestion_embedding_adapter = recorder

    response = _bulk(
        f02_api,
        [ids[1], ids[0]],
        {"issuer_name": "Emisor Unificado S.A.C.", "payment_method": "Transferencia"},
    )

    assert response.status_code == 200, response.text
    assert response.json() == {
        "updated_ids": [ids[1], ids[0]],
        "forbidden_ids": [],
        "not_found_ids": [],
    }
    first = _receipt(f02_api, ids[0])
    second = _receipt(f02_api, ids[1])
    untouched = _receipt(f02_api, ids[2])
    for row in (first, second):
        assert row.issuer_name == "Emisor Unificado S.A.C."
        assert row.payment_method == "Transferencia"
        assert row.is_manually_edited is True
        assert row.updated_by == "admin-test"
        assert row.updated_at is not None
        assert row.issuer_ruc == "20123456786"
        assert row.customer_name == "Juan Pérez"
        assert row.series == "F001"
        assert row.correlative == "00012345"
        assert row.total_amount == original_total
    assert untouched.issuer_name == "Inversiones Ñandú S.A.C."
    assert untouched.is_manually_edited is False
    assert "Emisor Unificado" in _document(f02_api, ids[0]).title
    chunk = _summary_chunk(f02_api, ids[0])
    assert "Emisor Unificado" in chunk.content
    assert chunk.embedding_vector is not None
    assert any("Emisor Unificado" in text for text in recorder.texts)


def test_bulk_update_enforces_owner_rbac_and_reports_ordered_ids(f02_api) -> None:
    own = _upload(f02_api, user="user-test")
    foreign = _upload(f02_api, user="admin-test")
    missing = "missing-document-id"

    response = _bulk(
        f02_api,
        [own, foreign, missing, own],
        {"issuer_name": "Solo Propios S.A.C."},
        user="user-test",
    )

    assert response.status_code == 200, response.text
    assert response.json() == {
        "updated_ids": [own],
        "forbidden_ids": [foreign],
        "not_found_ids": [missing],
    }
    assert _receipt(f02_api, own).issuer_name == "Solo Propios S.A.C."
    assert _receipt(f02_api, own).updated_by == "user-test"
    assert _receipt(f02_api, foreign).issuer_name == "Inversiones Ñandú S.A.C."
    assert _receipt(f02_api, foreign).is_manually_edited is False

    as_admin = _bulk(f02_api, [foreign], {"issuer_name": "Admin Global S.A.C."})

    assert as_admin.status_code == 200, as_admin.text
    assert as_admin.json()["updated_ids"] == [foreign]
    assert _receipt(f02_api, foreign).issuer_name == "Admin Global S.A.C."


def test_bulk_update_requires_csrf_origin_for_cookie_sessions(f02_api) -> None:
    document_id = _upload(f02_api)
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    payload = {
        "document_ids": [document_id],
        "fields": {"issuer_name": "Origen Válido S.A.C."},
    }
    without_origin = f02_api.client.post(
        "/api/v1/receipts/bulk-update",
        json=payload,
        cookies={"doclenz_session": token},
    )
    forged = f02_api.client.post(
        "/api/v1/receipts/bulk-update",
        json=payload,
        cookies={"doclenz_session": token},
        headers={"Origin": "http://attacker.invalid"},
    )
    allowed = f02_api.client.post(
        "/api/v1/receipts/bulk-update",
        json=payload,
        cookies={"doclenz_session": token},
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert without_origin.status_code == 403
    assert forged.status_code == 403
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["updated_ids"] == [document_id]


def test_bulk_update_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        "/api/v1/receipts/bulk-update",
        json={"document_ids": ["any"], "fields": {"issuer_name": "X"}},
    )

    assert response.status_code == 401


def test_bulk_update_validates_payload_limits_and_forbidden_fields(f02_api) -> None:
    empty_ids = _bulk(f02_api, [], {"issuer_name": "X"})
    too_many = _bulk(f02_api, [f"missing-{index}" for index in range(1001)], {"issuer_name": "X"})
    empty_fields = _bulk(f02_api, ["any"], {})
    unknown_field = _bulk(f02_api, ["any"], {"issuer_name": "X", "total_amount": 1})
    extra_top_level = f02_api.client.post(
        "/api/v1/receipts/bulk-update",
        headers=f02_api.auth("admin-test"),
        json={
            "document_ids": ["any"],
            "fields": {"issuer_name": "X"},
            "uploaded_by": "admin-test",
        },
    )
    invalid_doc_type = _bulk(
        f02_api, ["any"], {"customer_doc_type": "NO_VALIDO"}
    )

    for response in (
        empty_ids,
        too_many,
        empty_fields,
        unknown_field,
        extra_top_level,
        invalid_doc_type,
    ):
        assert response.status_code == 422, response.text


def test_bulk_update_commit_failure_rolls_back_and_reports_stable_code(
    f02_api, monkeypatch
) -> None:
    from sqlalchemy.orm import Session

    document_id = _upload(f02_api)

    def fail_commit(session) -> None:
        raise RuntimeError("injected bulk update commit failure")

    monkeypatch.setattr(Session, "commit", fail_commit)
    f02_api.client.raise_server_exceptions = False

    response = _bulk(f02_api, [document_id], {"issuer_name": "No Debe Persistir S.A.C."})

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "BULK_UPDATE_FAILED"
    row = _receipt(f02_api, document_id)
    assert row.issuer_name == "Inversiones Ñandú S.A.C."
    assert row.is_manually_edited is False


def test_bulk_update_select_count_does_not_grow_with_document_count(f02_api) -> None:
    ids = [_upload(f02_api) for _ in range(4)]

    single = _count_bulk_update_selects(f02_api, ids[:1])
    multiple = _count_bulk_update_selects(f02_api, ids)

    assert multiple == single, f"SELECTs 1 doc={single}, 4 docs={multiple}"
