"""Comprobantes: rechazo sin huérfanos, edición, resumen, búsqueda y citas."""

from __future__ import annotations

import io
from pathlib import Path

import pymupdf
from PIL import Image

from app.adapters.db.models import Document, Receipt, ReceiptItem
from conftest import StaticOcrAdapter

FACTURA = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
DIRECCIÓN: Av. Los Álamos 123, Ñuñoa
FECHA DE EMISIÓN: 14/05/2026
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 1,000.00
IGV: 180.00
TOTAL: 1,180.00
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1,000.00
"""

BOLETA = """\
BOLETA DE VENTA ELECTRÓNICA
RUC: 20123456786
Emisor: Comercial La Esquina S.A.C.
Fecha de emisión: 2026-05-15
Serie B002-00000077
Subtotal: 50.00
IGV: 9.00
Total: 59.00
1 UNI Cuaderno ágil 25.00 25.00
"""


def _headers(api, user_id: str = "admin-test") -> dict[str, str]:
    return api.auth(user_id)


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


def _upload(api, text: str = FACTURA, name: str = "factura.pdf", user: str = "admin-test"):
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=text)
    return api.client.post(
        "/api/v1/documents",
        headers=_headers(api, user),
        files={"file": (name, _pdf(), "application/pdf")},
    )


def _rows(api) -> tuple[list[Document], list[Receipt], list[ReceiptItem]]:
    with api.sessions() as session:
        return (
            list(session.query(Document).all()),
            list(session.query(Receipt).all()),
            list(session.query(ReceiptItem).all()),
        )


def _object_count(api) -> int:
    objects = Path(api.storage_root) / "objects"
    return len(list(objects.rglob("*.*"))) if objects.is_dir() else 0


def test_upload_persists_full_receipt_header_items_and_syncs_document(f02_api) -> None:
    response = _upload(f02_api)

    assert response.status_code == 201, response.text
    body = response.json()
    receipt = body["receipt"]
    assert body["profile_id"] == "factura"
    assert body["document_date"] == "2026-05-14"
    assert "F001-00012345" in body["title"]
    assert receipt["receipt_type"] == "factura"
    assert receipt["series"] == "F001"
    assert receipt["correlative"] == "00012345"
    assert receipt["issuer_ruc"] == "20123456786"
    assert receipt["subtotal"] == "1000.00"
    assert receipt["tax_igv"] == "180.00"
    assert receipt["total_amount"] == "1180.00"
    assert [item["line_number"] for item in receipt["items"]] == [1, 2]
    assert receipt["items"][0]["description"] == "Servicio de consultoría ñ"


def test_upload_auto_assigns_boleta_without_profile_id(f02_api) -> None:
    response = _upload(f02_api, text=BOLETA, name="boleta.pdf", user="user-test")

    assert response.status_code == 201
    assert response.json()["profile_id"] == "boleta"
    assert response.json()["receipt"]["receipt_type"] == "boleta"
    assert response.json()["receipt"]["receipt_number"] == "B002-00000077"


def test_list_documents_includes_receipt_summary(f02_api) -> None:
    created = _upload(f02_api)
    assert created.status_code == 201

    response = f02_api.client.get("/api/v1/documents", headers=_headers(f02_api))

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["receipt"]["receipt_number"] == "F001-00012345"
    assert "items" not in item["receipt"] or item["receipt"]["items"] == []


def test_not_a_receipt_rejects_without_objects_or_rows(f02_api) -> None:
    before = _object_count(f02_api)
    response = _upload(f02_api, text="Estimado señor: confirmamos la reunión de trabajo.")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "NOT_A_RECEIPT"
    assert set(response.json()["error"]["message"]) == {"es", "en"}
    assert _rows(f02_api) == ([], [], [])
    assert _object_count(f02_api) == before


def test_unreadable_receipt_rejects_without_objects_or_rows(f02_api) -> None:
    before = _object_count(f02_api)
    response = _upload(f02_api, text="   ")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNREADABLE_RECEIPT"
    assert set(response.json()["error"]["message"]) == {"es", "en"}
    assert _rows(f02_api) == ([], [], [])
    assert _object_count(f02_api) == before


def test_rejection_messages_never_expose_paths_or_exception_text(f02_api) -> None:
    response = _upload(f02_api, text="No es comprobante")

    assert response.status_code == 422
    text = response.text
    assert str(f02_api.storage_root) not in text
    assert "Traceback" not in text
    assert "str(exc)" not in text
    assert "://" not in text


def test_patch_receipt_as_admin_updates_audit_warnings_and_document(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]

    response = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api),
        json={
            "receipt_type": "factura",
            "series": "F001",
            "correlative": "00099999",
            "issue_date": "2026-06-01",
            "currency": "PEN",
            "issuer_ruc": "20123456786",
            "issuer_name": "Inversiones Ñandú S.A.C.",
            "subtotal": "100.00",
            "tax_igv": "18.00",
            "total_amount": "200.00",
            "items": [
                {
                    "line_number": 1,
                    "quantity": "2",
                    "unit": "UNI",
                    "description": "Servicio corregido",
                    "unit_price": "50.00",
                    "line_total": "100.00",
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["receipt"]["receipt_number"] == "F001-00099999"
    assert body["document_date"] == "2026-06-01"
    assert body["receipt"]["is_manually_edited"] is True
    assert body["receipt"]["updated_by"] == "admin-test"
    assert "TOTAL_MISMATCH" in body["receipt"]["validation_warnings_json"]
    assert [item["description"] for item in body["receipt"]["items"]] == ["Servicio corregido"]
    assert "F001-00099999" in body["title"]


def test_user_can_patch_shared_receipt(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    original = created.json()["receipt"]

    response = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api, "user-test"),
        json={
            "receipt_type": original["receipt_type"],
            "series": original["series"],
            "correlative": original["correlative"],
            "issue_date": original["issue_date"],
            "currency": original["currency"],
            "items": [
                {
                    "line_number": 1,
                    "description": "Ítem editado por usuario",
                }
            ],
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["receipt"]["updated_by"] == "user-test"
    assert response.json()["receipt"]["is_manually_edited"] is True


def test_patch_rejects_identity_fields_and_invalid_values(f02_api) -> None:
    created = _upload(f02_api)
    url = f"/api/v1/documents/{created.json()['id']}/receipt"

    for payload in (
        {
            "receipt_type": "factura",
            "id": "forged",
            "updated_by": "user-test",
            "is_manually_edited": False,
        },
        {
            "receipt_type": "nota",
            "items": [{"id": "forged", "line_number": 1, "description": "x"}],
        },
        {
            "receipt_type": "factura",
            "items": [
                {"line_number": 1, "description": "a"},
                {"line_number": 1, "description": "b"},
            ],
        },
    ):
        response = f02_api.client.patch(url, headers=_headers(f02_api), json=payload)
        assert response.status_code == 422, response.text


def test_summary_is_authenticated_and_acotado(f02_api) -> None:
    assert f02_api.client.get("/api/v1/receipts/summary").status_code == 401

    _upload(f02_api, text=FACTURA)
    _upload(f02_api, text=BOLETA, name="boleta.pdf")
    for user in ("admin-test", "user-test"):
        response = f02_api.client.get(
            "/api/v1/receipts/summary", headers=_headers(f02_api, user)
        )

        assert response.status_code == 200
        body = response.json()
        assert body["total_count"] == 2
        assert body["boleta_count"] == 1
        assert body["factura_count"] == 1
        assert body["totals_by_currency"]
        assert body["totals_by_currency"][0]["currency"] == "PEN"
        assert 1 <= len(body["recent"]) <= 10
        assert {"id", "receipt_type", "receipt_number", "issuer_name", "issue_date"} <= set(
            body["recent"][0]
        )
        assert "content" not in body["recent"][0]
        assert "chunks" not in body["recent"][0]
        assert "items" not in body["recent"][0]


def test_search_by_ruc_serie_and_product_with_revalidable_citations(f02_api) -> None:
    from app.modules.search.routes import search_router

    f02_api.client.app.include_router(search_router, prefix="/api/v1")
    created = _upload(f02_api)
    assert created.status_code == 201

    for query in ("20123456786", "F001-00012345", "consultoría ñ"):
        response = f02_api.client.post(
            "/api/v1/search",
            headers=_headers(f02_api),
            json={"query": query, "mode": "lexical"},
        )
        assert response.status_code == 200, response.text
        items = response.json()["items"]
        assert any(item["document_id"] == created.json()["id"] for item in items), query
        for item in items:
            assert "pág." in item["citation"]

    with f02_api.sessions() as session:
        chunks = session.query(Document).filter(Document.id == created.json()["id"]).all()
        assert chunks
        from sqlalchemy import text

        summary = session.execute(
            text(
                "SELECT content, char_start, char_end FROM document_chunks "
                "WHERE document_id = :did AND chunk_index = 1000000"
            ),
            {"did": created.json()["id"]},
        ).one()
        assert summary[1] == 0
        assert summary[2] == len(summary[0])


def test_patch_refreshes_structured_chunk_without_drift(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    before = _summary_chunk(f02_api, document_id)[0]
    assert "F001-00012345" in before
    assert "factura" in before

    response = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api),
        json={
            "receipt_type": "boleta",
            "series": "B002",
            "correlative": "00055555",
            "issue_date": "2026-05-14",
            "currency": "PEN",
            "items": [{"line_number": 1, "description": "Producto nuevo"}],
        },
    )
    assert response.status_code == 200
    assert response.json()["receipt"]["receipt_type"] == "boleta"
    assert response.json()["profile_id"] == "boleta"

    after, start, end = _summary_chunk(f02_api, document_id)
    assert "B002-00055555" in after
    assert "F001-00012345" not in after
    assert "factura" not in after
    assert "boleta" in after
    assert "Producto nuevo" in after
    assert (start, end) == (0, len(after))

    with f02_api.sessions() as session:
        row = session.get(Document, document_id)
        assert row is not None
        assert row.profile_id == "boleta"
        assert row.title.startswith("Boleta B002-00055555")


def test_patch_changes_type_syncs_profile_id_and_type_filter(f02_api) -> None:
    """POST-01: el tipo editado debe propagarse a `documents.profile_id` y filtros."""

    created = _upload(f02_api)
    document_id = created.json()["id"]
    assert created.json()["profile_id"] == "factura"

    response = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=_headers(f02_api),
        json={
            "receipt_type": "boleta",
            "series": "B002",
            "correlative": "00000077",
            "issue_date": "2026-05-15",
            "currency": "PEN",
            "items": [{"line_number": 1, "description": "Ítem reclasificado"}],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["receipt"]["receipt_type"] == "boleta"

    with f02_api.sessions() as session:
        row = session.get(Document, document_id)
        assert row is not None
        assert row.profile_id == "boleta"

    old_type = f02_api.client.get(
        "/api/v1/documents", headers=_headers(f02_api), params={"profile_id": "factura"}
    )
    new_type = f02_api.client.get(
        "/api/v1/documents", headers=_headers(f02_api), params={"profile_id": "boleta"}
    )
    assert old_type.status_code == 200 and new_type.status_code == 200
    assert document_id not in [item["id"] for item in old_type.json()["items"]]
    assert [item["id"] for item in new_type.json()["items"]] == [document_id]

    summary = f02_api.client.get("/api/v1/receipts/summary", headers=_headers(f02_api))
    assert summary.json()["factura_count"] == 0
    assert summary.json()["boleta_count"] == 1


def test_delete_document_cascades_receipt_and_items(f02_api) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    assert _rows(f02_api)[1:]

    response = f02_api.client.delete(
        f"/api/v1/documents/{document_id}", headers=_headers(f02_api)
    )

    assert response.status_code == 204
    assert _rows(f02_api) == ([], [], [])


def _summary_chunk(api, document_id: str) -> tuple[str, int, int]:
    from sqlalchemy import text

    with api.sessions() as session:
        row = session.execute(
            text(
                "SELECT content, char_start, char_end FROM document_chunks "
                "WHERE document_id = :did AND chunk_index = 1000000"
            ),
            {"did": document_id},
        ).one()
    return str(row[0]), int(row[1]), int(row[2])


def test_receipt_confidence_and_warnings_are_returned(f02_api) -> None:
    response = _upload(f02_api)

    receipt = response.json()["receipt"]
    assert 0.0 < receipt["extraction_confidence"] <= 1.0
    assert isinstance(receipt["validation_warnings_json"], list)
    assert all(
        warning
        in {
            "TOTAL_MISMATCH",
            "MISSING_ISSUER_RUC",
            "INVALID_RUC_CHECK_DIGIT",
            "MISSING_ISSUE_DATE",
        }
        for warning in receipt["validation_warnings_json"]
    )
