"""IMP7/CA-03: `check-duplicates` detecta coincidencias confirmadas e intra-lote."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pymupdf
from conftest import StaticOcrAdapter

from app.adapters.db.models import Document, Receipt

ISSUER = "Duplicados Sinteticos S.A.C."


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
1 UNI Servicio de duplicados 100.00 100.00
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


def _insert_receipt_document(
    api,
    *,
    document_id: str,
    user: str,
    review_status: str,
    series: str | None,
    correlative: str | None,
    receipt_type: str = "factura",
) -> str:
    with api.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id=receipt_type,
                uploaded_by=user,
                title=f"Sintetico {document_id}",
                original_filename=f"{document_id}.pdf",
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
        session.flush()
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type=receipt_type,
                series=series,
                correlative=correlative,
                receipt_number=(
                    f"{series}-{correlative}"
                    if series is not None and correlative is not None
                    else None
                ),
                issuer_name=ISSUER,
                issue_date=date(2026, 5, 14),
                total_amount=Decimal("118.00"),
            )
        )
    return document_id


def _check(
    api,
    document_ids: list[str],
    user: str = "admin-test",
    candidates: list[dict[str, Any]] | None = None,
):
    payload: dict[str, Any] = {"document_ids": document_ids}
    if candidates is not None:
        payload["candidates"] = candidates
    return api.client.post(
        "/api/v1/documents/check-duplicates",
        headers=api.auth(user),
        json=payload,
    )


def _items(response) -> list[dict[str, Any]]:
    assert response.status_code == 200, response.text
    return response.json()["items"]


ITEM_FIELDS = {
    "document_id",
    "receipt_type",
    "series",
    "correlative",
    "matches",
    "batch_duplicate_ids",
}
MATCH_FIELDS = {
    "document_id",
    "receipt_number",
    "issuer_name",
    "issue_date",
    "total_amount",
    "can_replace",
}


def test_reports_confirmed_match_with_replace_metadata(f02_api) -> None:
    existing = _upload(f02_api, review_status="confirmed", name="existing.pdf")
    draft = _upload(f02_api, review_status="draft", name="draft.pdf")

    items = _items(_check(f02_api, [draft["id"]]))

    assert len(items) == 1
    item = items[0]
    assert set(item) == ITEM_FIELDS
    assert item["document_id"] == draft["id"]
    assert item["receipt_type"] == "factura"
    assert item["series"] == "F001"
    assert item["correlative"] == "00012345"
    assert item["batch_duplicate_ids"] == []
    assert len(item["matches"]) == 1
    match = item["matches"][0]
    assert set(match) == MATCH_FIELDS
    assert match["document_id"] == existing["id"]
    assert match["receipt_number"] == "F001-00012345"
    assert match["issuer_name"] == ISSUER
    assert match["issue_date"] == "2026-05-14"
    assert match["total_amount"] == "118.00"
    assert match["can_replace"] is True


def test_reports_no_match_for_different_receipt_tuple(f02_api) -> None:
    _upload(
        f02_api,
        review_status="confirmed",
        name="other-series.pdf",
        series="F002",
        correlative="00099999",
    )
    draft = _upload(f02_api, review_status="draft", name="draft.pdf")

    items = _items(_check(f02_api, [draft["id"]]))

    assert items[0]["matches"] == []
    assert items[0]["batch_duplicate_ids"] == []


def test_incomplete_tuple_never_marks_a_duplicate(f02_api) -> None:
    _insert_receipt_document(
        f02_api,
        document_id="confirmed-without-series",
        user="admin-test",
        review_status="confirmed",
        series=None,
        correlative="00012345",
    )
    incomplete_draft = _insert_receipt_document(
        f02_api,
        document_id="draft-without-series",
        user="admin-test",
        review_status="draft",
        series=None,
        correlative="00012345",
    )
    complete_draft = _upload(f02_api, review_status="draft", name="complete.pdf")

    items = _items(_check(f02_api, [incomplete_draft, complete_draft["id"]]))

    by_id = {item["document_id"]: item for item in items}
    assert by_id[incomplete_draft]["series"] is None
    assert by_id[incomplete_draft]["matches"] == []
    assert by_id[incomplete_draft]["batch_duplicate_ids"] == []
    assert by_id[complete_draft["id"]]["matches"] == []


def test_detects_duplicates_inside_the_same_batch(f02_api) -> None:
    first = _upload(f02_api, review_status="draft", name="first.pdf", user="user-test")
    second = _upload(f02_api, review_status="draft", name="second.pdf", user="user-test")
    other = _upload(
        f02_api,
        review_status="draft",
        name="other.pdf",
        user="user-test",
        series="B001",
        correlative="00000007",
    )

    items = _items(
        _check(f02_api, [first["id"], second["id"], other["id"], first["id"]], user="user-test")
    )

    assert [item["document_id"] for item in items] == [
        first["id"],
        second["id"],
        other["id"],
    ]
    assert items[0]["batch_duplicate_ids"] == [second["id"]]
    assert items[1]["batch_duplicate_ids"] == [first["id"]]
    assert items[2]["batch_duplicate_ids"] == []
    assert all(item["matches"] == [] for item in items)


def test_can_replace_respects_admin_owner_and_foreign_capability(f02_api) -> None:
    owned_existing = _upload(
        f02_api, review_status="confirmed", name="owned.pdf", user="user-test"
    )
    foreign_existing = _upload(
        f02_api,
        review_status="confirmed",
        name="foreign.pdf",
        user="admin-test",
        series="F002",
        correlative="00022222",
    )
    owner_draft = _upload(f02_api, review_status="draft", name="owner.pdf", user="user-test")
    foreign_draft = _upload(
        f02_api,
        review_status="draft",
        name="foreign-draft.pdf",
        user="user-test",
        series="F002",
        correlative="00022222",
    )

    owner_items = _items(_check(f02_api, [owner_draft["id"]], user="user-test"))
    assert [match["document_id"] for match in owner_items[0]["matches"]] == [
        owned_existing["id"]
    ]
    assert owner_items[0]["matches"][0]["can_replace"] is True

    foreign_items = _items(_check(f02_api, [foreign_draft["id"]], user="user-test"))
    assert [match["document_id"] for match in foreign_items[0]["matches"]] == [
        foreign_existing["id"]
    ]
    assert foreign_items[0]["matches"][0]["can_replace"] is False

    admin_items = _items(_check(f02_api, [foreign_draft["id"]], user="admin-test"))
    assert admin_items[0]["matches"][0]["can_replace"] is True


def test_omits_foreign_confirmed_missing_and_receiptless_ids(f02_api) -> None:
    foreign_draft = _upload(
        f02_api, review_status="draft", name="foreign.pdf", user="admin-test"
    )
    own_draft = _upload(f02_api, review_status="draft", name="own.pdf", user="user-test")
    own_confirmed = _upload(
        f02_api,
        review_status="confirmed",
        name="own-confirmed.pdf",
        user="user-test",
        series="F005",
        correlative="00055555",
    )
    without_receipt = f"draft-without-receipt-{uuid4().hex}"
    with f02_api.sessions.begin() as session:
        session.add(
            Document(
                id=without_receipt,
                profile_id="boleta",
                uploaded_by="user-test",
                title="Sin comprobante",
                original_filename="sin-recibo.pdf",
                mime_type="application/pdf",
                detected_format="pdf",
                size_bytes=42,
                sha256="0" * 64,
                storage_rel_path="sin-recibo.pdf",
                review_status="draft",
                ocr_status="ready",
                page_count=1,
            )
        )

    response = _check(
        f02_api,
        [foreign_draft["id"], own_draft["id"], own_confirmed["id"], without_receipt, "missing-id"],
        user="user-test",
    )
    items = _items(response)

    assert [item["document_id"] for item in items] == [own_draft["id"]]
    payload = json.dumps(response.json())
    for hidden_id in (foreign_draft["id"], own_confirmed["id"], without_receipt, "missing-id"):
        assert hidden_id not in payload


def test_candidate_tuple_detects_confirmed_duplicate_of_an_unsaved_edit(f02_api) -> None:
    """`IMP16-T01/M01`: editar tipo/serie/correlativo sin guardar debe detectarse."""

    existing = _upload(f02_api, review_status="confirmed", name="existing.pdf")
    draft = _upload(
        f02_api,
        review_status="draft",
        name="draft-edited.pdf",
        series="F009",
        correlative="00099999",
    )

    items = _items(
        _check(
            f02_api,
            [draft["id"]],
            candidates=[
                {
                    "document_id": draft["id"],
                    "receipt_type": "factura",
                    "series": " f001 ",
                    "correlative": " 00012345 ",
                }
            ],
        )
    )

    assert len(items) == 1
    item = items[0]
    assert item["document_id"] == draft["id"]
    assert item["series"] == "F001"
    assert item["correlative"] == "00012345"
    assert [match["document_id"] for match in item["matches"]] == [existing["id"]]


def test_candidate_with_a_different_tuple_reports_no_duplicate(f02_api) -> None:
    _upload(f02_api, review_status="confirmed", name="existing.pdf")
    draft = _upload(f02_api, review_status="draft", name="draft.pdf")

    items = _items(
        _check(
            f02_api,
            [draft["id"]],
            candidates=[
                {
                    "document_id": draft["id"],
                    "receipt_type": "factura",
                    "series": "B001",
                    "correlative": "00000001",
                }
            ],
        )
    )

    assert items[0]["matches"] == []
    assert items[0]["batch_duplicate_ids"] == []


def test_without_candidates_the_persisted_tuple_is_used(f02_api) -> None:
    _upload(f02_api, review_status="confirmed", name="existing.pdf")
    draft = _upload(f02_api, review_status="draft", name="draft.pdf")

    persisted = _items(_check(f02_api, [draft["id"]]))
    explicit_empty = _items(_check(f02_api, [draft["id"]], candidates=[]))

    assert len(persisted) == 1
    assert persisted[0]["matches"]
    assert explicit_empty == persisted


def test_candidates_only_apply_to_requested_and_accessible_ids(f02_api) -> None:
    _upload(f02_api, review_status="confirmed", name="existing.pdf", user="user-test")
    requested = _upload(
        f02_api,
        review_status="draft",
        name="requested.pdf",
        user="user-test",
        series="B001",
        correlative="00000005",
    )
    unrequested = _upload(
        f02_api,
        review_status="draft",
        name="unrequested.pdf",
        user="user-test",
        series="B002",
        correlative="00000006",
    )
    foreign = _upload(
        f02_api, review_status="draft", name="foreign.pdf", user="admin-test"
    )
    hijacked = {
        "receipt_type": "factura",
        "series": "F001",
        "correlative": "00012345",
    }

    # Un candidato de otro id (o inexistente) no altera al documento solicitado.
    response = _check(
        f02_api,
        [requested["id"]],
        user="user-test",
        candidates=[
            {"document_id": unrequested["id"], **hijacked},
            {"document_id": "missing-id", **hijacked},
        ],
    )
    items = _items(response)
    assert [item["document_id"] for item in items] == [requested["id"]]
    assert items[0]["matches"] == []
    payload = json.dumps(response.json())
    assert unrequested["id"] not in payload
    assert "missing-id" not in payload

    # Un candidato para un id solicitado pero ajeno no se procesa ni se filtra.
    foreign_items = _items(
        _check(
            f02_api,
            [foreign["id"]],
            user="user-test",
            candidates=[{"document_id": foreign["id"], **hijacked}],
        )
    )
    assert foreign_items == []


def test_rejects_unknown_candidate_fields_and_invalid_receipt_type(f02_api) -> None:
    draft = _upload(f02_api, review_status="draft", name="draft.pdf")

    unknown_field = _check(
        f02_api,
        [draft["id"]],
        candidates=[{"document_id": draft["id"], "receipt_type": "factura", "extra": "x"}],
    )
    invalid_type = _check(
        f02_api,
        [draft["id"]],
        candidates=[{"document_id": draft["id"], "receipt_type": "nota_venta"}],
    )
    too_many = _check(
        f02_api,
        [draft["id"]],
        candidates=[{"document_id": draft["id"]} for _ in range(201)],
    )

    assert unknown_field.status_code == 422
    assert invalid_type.status_code == 422
    assert too_many.status_code == 422


def test_validates_input_size_and_requires_authentication(f02_api) -> None:
    empty = _check(f02_api, [])
    oversized = _check(f02_api, [f"id-{index}" for index in range(201)])
    unauthenticated = f02_api.client.post(
        "/api/v1/documents/check-duplicates", json={"document_ids": ["any-id"]}
    )

    assert empty.status_code == 422
    assert oversized.status_code == 422
    assert unauthenticated.status_code == 401
