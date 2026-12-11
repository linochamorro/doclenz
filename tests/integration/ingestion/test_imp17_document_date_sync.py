"""IMP17/CA-07: `document.document_date` se sincroniza con `receipt.issue_date`.

Cubre los tres caminos de persistencia: ingesta, edición (`PATCH`) y
re-extracción. Las fechas de documento nunca deben quedar desfasadas tras
editar la fecha de emisión.
"""

from __future__ import annotations

from datetime import date

import pymupdf

from app.adapters.db.models import Document, Receipt
from conftest import F02ApiContext, StaticOcrAdapter

FACTURA_MAYO = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
FECHA DE EMISIÓN: 14/05/2026
SERIE: F001  CORRELATIVO: 00012345
SUBTOTAL: 100.00
IGV: 18.00
TOTAL: 118.00
1 UNI Servicio de consultoría 100.00 100.00
"""

FACTURA_JUNIO = """\
FACTURA ELECTRÓNICA
RUC: 20123456786
RAZÓN SOCIAL: Inversiones Ñandú S.A.C.
FECHA DE EMISIÓN: 2026-06-16
SERIE: F001  CORRELATIVO: 00012345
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


def _upload(context: F02ApiContext, text: str = FACTURA_MAYO) -> dict:
    context.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=text)
    response = context.client.post(
        "/api/v1/documents",
        headers=context.auth("admin-test"),
        files={"file": ("factura.pdf", _pdf(), "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _stored_dates(context: F02ApiContext, document_id: str) -> tuple[date | None, date | None]:
    with context.sessions() as session:
        document = session.get(Document, document_id)
        receipt = session.query(Receipt).filter_by(document_id=document_id).one()
        assert document is not None
        return document.document_date, receipt.issue_date


def test_ingestion_syncs_document_date_with_issue_date(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)

    document_date, issue_date = _stored_dates(f02_api, created["id"])

    assert issue_date == date(2026, 5, 14)
    assert document_date == issue_date == date(2026, 5, 14)


def test_patch_issue_date_syncs_document_date(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)

    response = f02_api.client.patch(
        f"/api/v1/documents/{created['id']}/receipt",
        headers=f02_api.auth("admin-test"),
        json={
            "receipt_type": "factura",
            "series": "F001",
            "correlative": "00012345",
            "issue_date": "2026-06-16",
            "currency": "PEN",
            "items": [{"line_number": 1, "description": "Servicio"}],
        },
    )

    assert response.status_code == 200, response.text
    assert response.json()["document_date"] == "2026-06-16"
    document_date, issue_date = _stored_dates(f02_api, created["id"])
    assert document_date == issue_date == date(2026, 6, 16)


def test_reextract_syncs_document_date_with_issue_date(f02_api: F02ApiContext) -> None:
    created = _upload(f02_api)
    f02_api.client.app.state.receipt_ocr_adapter = StaticOcrAdapter(text=FACTURA_JUNIO)

    response = f02_api.client.post(
        f"/api/v1/documents/{created['id']}/reextract",
        headers=f02_api.auth("admin-test"),
    )

    assert response.status_code == 200, response.text
    assert response.json()["document_date"] == "2026-06-16"
    document_date, issue_date = _stored_dates(f02_api, created["id"])
    assert document_date == issue_date == date(2026, 6, 16)
