"""IMP17-T01 Loop 2 (`M01-R`): exportación por POST para selecciones de hasta 1000.

El GET mantiene la exportación global; el POST recibe `document_ids` en el cuerpo
para no superar el límite de cabecera HTTP con 1000 UUID.
"""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import NAMESPACE_URL, uuid5

import openpyxl
from app.adapters.db.models import Document, Receipt

_URL = "/api/v1/receipts/export.xlsx"
_SELECTION = 256
_LIBRARY = 260
_FULL_SELECTION = 1000
_FULL_LIBRARY = 1005
_LIMIT = 1001


def _document_id(index: int) -> str:
    return str(uuid5(NAMESPACE_URL, f"doclenz-imp17-loop2-{index}"))


def _seed_library(api: Any, count: int) -> list[str]:
    document_ids = [_document_id(index) for index in range(count)]
    with api.sessions.begin() as session:
        for index, document_id in enumerate(document_ids):
            session.add(
                Document(
                    id=document_id,
                    profile_id="factura",
                    uploaded_by="admin-test",
                    title=f"Factura {index}",
                    original_filename=f"{document_id}.pdf",
                    mime_type="application/pdf",
                    detected_format="pdf",
                    size_bytes=128,
                    sha256=("synthetic" * 8)[:64],
                    storage_rel_path=f"documents/{document_id}.pdf",
                    document_date=date(2026, 6, 16),
                    review_status="confirmed",
                    ocr_status="ready",
                    page_count=1,
                )
            )
            session.add(
                Receipt(
                    id=f"receipt-{index:05d}",
                    document_id=document_id,
                    receipt_type="factura",
                    series="F001",
                    correlative=f"{index:08d}",
                    receipt_number=f"F001-{index:08d}",
                    issue_date=date(2026, 6, 16),
                    issuer_ruc="20123456786",
                    issuer_name=f"Emisor {index}",
                    total_amount=Decimal("118.00"),
                )
            )
    return document_ids


def _post_export(api: Any, document_ids: list[str], *, headers: Any = None) -> Any:
    return api.client.post(
        _URL,
        headers=api.auth("admin-test") if headers is None else headers,
        json={"document_ids": document_ids},
    )


def _get_export(api: Any, document_ids: list[str]) -> Any:
    return api.client.get(
        _URL,
        headers=api.auth("admin-test"),
        params=[("document_ids", ",".join(document_ids))],
    )


def _exported_numbers(response: Any) -> list[str]:
    workbook = openpyxl.load_workbook(io.BytesIO(response.content))
    sheet = workbook["Comprobantes"]
    return [row[3] for row in sheet.iter_rows(min_row=2, values_only=True)]


def test_post_export_accepts_256_uuid_ids_and_excludes_the_rest(f02_api) -> None:
    document_ids = _seed_library(f02_api, _LIBRARY)
    selected = document_ids[:_SELECTION]

    response = _post_export(f02_api, selected)

    assert response.status_code == 200, response.text
    numbers = _exported_numbers(response)
    assert len(numbers) == _SELECTION
    assert set(numbers) == {f"F001-{index:08d}" for index in range(_SELECTION)}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert ".xlsx" in response.headers["content-disposition"]


def test_post_export_accepts_1000_uuid_ids_and_excludes_the_rest(f02_api) -> None:
    document_ids = _seed_library(f02_api, _FULL_LIBRARY)
    selected = document_ids[:_FULL_SELECTION]

    response = _post_export(f02_api, selected)

    assert response.status_code == 200, response.text
    numbers = _exported_numbers(response)
    assert len(numbers) == _FULL_SELECTION
    assert set(numbers) == {f"F001-{index:08d}" for index in range(_FULL_SELECTION)}


def test_post_export_rejects_more_than_1000_ids(f02_api) -> None:
    response = _post_export(f02_api, [f"missing-{index}" for index in range(_LIMIT)])

    assert response.status_code == 422, response.text


def test_post_export_requires_authentication(f02_api) -> None:
    response = f02_api.client.post(
        _URL, json={"document_ids": [_document_id(0)]}
    )

    assert response.status_code == 401


def test_post_export_requires_csrf_origin_for_cookie_session(f02_api) -> None:
    document_ids = _seed_library(f02_api, 2)
    token = f02_api.auth("admin-test")["Authorization"].split(" ", 1)[1]
    f02_api.client.cookies.set("doclenz_session", token, path="/api/v1")
    try:
        without_origin = f02_api.client.post(_URL, json={"document_ids": document_ids})
        with_origin = f02_api.client.post(
            _URL,
            json={"document_ids": document_ids},
            headers={"Origin": "http://127.0.0.1:5173"},
        )
    finally:
        f02_api.client.cookies.clear()

    assert without_origin.status_code == 403
    assert without_origin.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert with_origin.status_code == 200, with_origin.text


def test_get_export_keeps_working_for_global_and_selected_export(f02_api) -> None:
    document_ids = _seed_library(f02_api, 3)

    selected = _get_export(f02_api, document_ids[:2])
    global_export = f02_api.client.get(_URL, headers=f02_api.auth("admin-test"))

    assert selected.status_code == 200, selected.text
    assert set(_exported_numbers(selected)) == {"F001-00000000", "F001-00000001"}
    assert global_export.status_code == 200, global_export.text
    assert len(_exported_numbers(global_export)) == 3
