"""CA-03: `POST /api/v1/documents/{id}/reextract` (admin y user), sin huérfanos.

Datos 100 % sintéticos; el OCR se inyecta con `StaticOcrAdapter` del fixture.
"""

from __future__ import annotations

import io

import pymupdf
from PIL import Image

from app.adapters.db.models import Document, DocumentChunk, Receipt, ReceiptItem
from app.modules.receipts.service import _SUMMARY_CHUNK_INDEX
from conftest import F02ApiContext, StaticOcrAdapter

FACTURA = """\
FACTURA ELECTRONICA
RUC: 20123456786
RAZON SOCIAL: Inversiones Ñandú S.A.C.
DIRECCION: Av. Los Alamos 123, Ñuñoa
FECHA DE EMISION: 14/05/2026
HORA: 10:35
SERIE: F001  CORRELATIVO: 00012345
CLIENTE: DNI 87654321 Juan Pérez
SUBTOTAL: 1,000.00
IGV: 180.00
TOTAL: 1,180.00
1 UNI Servicio de consultoría ñ 100.00 100.00
2 UNI Licencia anual 500.00 1,000.00
"""

BOLETA = """\
BOLETA DE VENTA ELECTRONICA
RUC: 20123456786
Comercial La Esquina S.A.C.
Fecha: 15/05/2026
Serie B049-00000123
Subtotal: 50.00
IGV: 9.00
Total: 59.00
1 UNI Cuaderno ágil 25.00 25.00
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


def _upload(api: F02ApiContext, text: str = FACTURA, user: str = "admin-test"):
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=text)
    return api.client.post(
        "/api/v1/documents",
        headers=api.auth(user),
        files={"file": ("factura.pdf", _pdf(), "application/pdf")},
    )


def _reextract(api: F02ApiContext, document_id: str, user: str = "admin-test"):
    return api.client.post(
        f"/api/v1/documents/{document_id}/reextract", headers=api.auth(user)
    )


def test_admin_can_reextract_and_get_document_detail(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)
    assert created.status_code == 201

    response = _reextract(f02_api, created.json()["id"])

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["receipt"]["receipt_number"] == "F001-00012345"
    assert body["receipt"]["issuer_ruc"] == "20123456786"
    assert len(body["receipt"]["items"]) == 2
    assert body["profile_id"] == "factura"


def test_user_can_reextract_shared_receipt(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api, user="admin-test")

    response = _reextract(f02_api, created.json()["id"], user="user-test")

    assert response.status_code == 200, response.text
    assert response.json()["receipt"]["updated_by"] == "user-test"


def test_reextract_restores_manual_edit_and_clears_flag(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    original = created.json()["receipt"]
    patch = f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=f02_api.auth("user-test"),
        json={
            "receipt_type": "factura",
            "series": "F001",
            "correlative": "00099999",
            "issue_date": "2026-06-01",
            "currency": "PEN",
            "issuer_ruc": "20123456780",
            "issuer_name": "Editado a mano",
            "subtotal": "1.00",
            "total_amount": "1.00",
            "items": [{"line_number": 1, "description": "Item editado"}],
        },
    )
    assert patch.status_code == 200
    assert patch.json()["receipt"]["is_manually_edited"] is True

    response = _reextract(f02_api, document_id, user="admin-test")

    assert response.status_code == 200, response.text
    receipt = response.json()["receipt"]
    assert receipt["receipt_number"] == original["receipt_number"]
    assert receipt["issuer_name"] == original["issuer_name"]
    assert receipt["issuer_ruc"] == original["issuer_ruc"]
    assert receipt["total_amount"] == original["total_amount"]
    assert [item["description"] for item in receipt["items"]] == [
        item["description"] for item in original["items"]
    ]
    assert receipt["is_manually_edited"] is False
    assert receipt["updated_by"] == "admin-test"


def test_reextract_refreshes_title_date_and_summary_chunk(f02_api: F02ApiContext) -> None:
    from sqlalchemy import text

    created = _upload(f02_api)
    document_id = created.json()["id"]
    f02_api.client.patch(
        f"/api/v1/documents/{document_id}/receipt",
        headers=f02_api.auth("admin-test"),
        json={
            "receipt_type": "boleta",
            "series": "B002",
            "correlative": "00055555",
            "issue_date": "2026-06-01",
            "currency": "PEN",
            "items": [{"line_number": 1, "description": "Temporal"}],
        },
    )

    response = _reextract(f02_api, document_id)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["profile_id"] == "factura"
    assert body["document_date"] == "2026-05-14"
    assert "F001-00012345" in body["title"]
    with f02_api.sessions() as session:
        document = session.get(Document, document_id)
        assert document is not None
        assert document.profile_id == "factura"
        row = session.execute(
            text(
                "SELECT content, char_start, char_end FROM document_chunks "
                "WHERE document_id = :did AND chunk_index = :idx"
            ),
            {"did": document_id, "idx": _SUMMARY_CHUNK_INDEX},
        ).one()
        assert "F001-00012345" in str(row[0])
        assert "B002-00055555" not in str(row[0])
        assert (int(row[1]), int(row[2])) == (0, len(str(row[0])))


def test_reextract_does_not_leave_orphan_receipt_or_items(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]

    for _ in range(2):
        response = _reextract(f02_api, document_id)
        assert response.status_code == 200, response.text

    with f02_api.sessions() as session:
        receipts = session.query(Receipt).all()
        items = session.query(ReceiptItem).all()
        chunks = (
            session.query(DocumentChunk)
            .filter(DocumentChunk.document_id == document_id)
            .all()
        )
    assert len(receipts) == 1
    assert len(items) == 2
    assert sum(1 for chunk in chunks if chunk.chunk_index == _SUMMARY_CHUNK_INDEX) == 1
    assert all(chunk.document_id == document_id for chunk in chunks)


def test_reextract_missing_document_is_404(f02_api: F02ApiContext) -> None:
    response = _reextract(f02_api, "documento-inexistente")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"


def test_reextract_requires_authentication(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)

    response = f02_api.client.post(
        f"/api/v1/documents/{created.json()['id']}/reextract"
    )

    assert response.status_code == 401


def test_reextract_rejection_keeps_existing_data_untouched(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)
    document_id = created.json()["id"]
    before = created.json()["receipt"]
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(
        text=(
            "PASARELA DE PAGO\nTransaccion aprobada\n"
            "Referencia de pago: 84920123\nTotal pagado: S/ 250.00\n"
        )
    )

    response = _reextract(f02_api, document_id)

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "NOT_A_RECEIPT"
    assert "message" in response.json()["error"]
    after = f02_api.client.get(
        f"/api/v1/documents/{document_id}", headers=f02_api.auth("admin-test")
    ).json()
    assert after["receipt"]["receipt_number"] == before["receipt_number"]
    assert after["receipt"]["issuer_ruc"] == before["issuer_ruc"]
    assert after["receipt"]["total_amount"] == before["total_amount"]
    with f02_api.sessions() as session:
        assert session.query(Receipt).count() == 1
        assert session.query(ReceiptItem).count() == len(before["items"])


def test_reextract_from_image_upload_uses_stored_file(f02_api: F02ApiContext) -> None:
    api = f02_api
    api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=BOLETA)
    created = api.client.post(
        "/api/v1/documents",
        headers=api.auth("user-test"),
        files={"file": ("boleta.png", _png(), "image/png")},
    )
    assert created.status_code == 201

    response = _reextract(api, created.json()["id"], user="user-test")

    assert response.status_code == 200, response.text
    assert response.json()["receipt"]["receipt_number"] == "B049-00000123"
