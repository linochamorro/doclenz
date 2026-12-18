"""IMP24b-T01 (CA-01): `POST api/v1/search?field=...&exact=...` por campo estructurado."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from app.adapters.db.models import Document, DocumentChunk, Receipt, ReceiptItem
from conftest import DeterministicEmbeddingAdapter, F03ApiContext


def _seed_receipt(
    context: F03ApiContext,
    document_id: str,
    *,
    profile_id: str = "factura",
    receipt_type: str = "factura",
    title: str = "Comprobante sintetico",
    issuer_name: str | None = "EMISOR GENERICO",
    issue_date: date | None = date(2026, 1, 10),
    document_date: date | None = None,
    total_amount: Decimal | None = Decimal("10.00"),
    review_status: str = "confirmed",
    fields: dict[str, Any] | None = None,
    items: Sequence[str] = (),
    content: str | None = None,
) -> None:
    adapter = DeterministicEmbeddingAdapter()
    chunk_content = content or f"Texto OCR sintetico de {document_id}"
    vector = adapter.embed([chunk_content])[0]
    with context.sessions.begin() as session:
        session.add(
            Document(
                id=document_id,
                profile_id=profile_id,
                uploaded_by="admin-test",
                title=title,
                original_filename=f"{document_id}.txt",
                mime_type="text/plain",
                detected_format="txt",
                size_bytes=128,
                sha256=(f"synthetic-{document_id}" * 8)[:64],
                storage_rel_path=f"documents/{document_id}.txt",
                document_date=document_date,
                ocr_status="ready",
                ocr_engine="PyMuPDF/UTF-8",
                page_count=2,
                review_status=review_status,
            )
        )
        session.flush()
        session.add(
            Receipt(
                id=f"receipt-{document_id}",
                document_id=document_id,
                receipt_type=receipt_type,
                issue_date=issue_date,
                total_amount=total_amount,
                issuer_name=issuer_name,
                **(fields or {}),
            )
        )
        session.flush()
        for line_number, description in enumerate(items, start=1):
            session.add(
                ReceiptItem(
                    id=f"{document_id}-item-{line_number}",
                    receipt_id=f"receipt-{document_id}",
                    line_number=line_number,
                    description=description,
                )
            )
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-1-0",
                document_id=document_id,
                page_number=1,
                chunk_index=0,
                content=chunk_content,
                char_start=0,
                char_end=len(chunk_content),
                embedding_vector=list(vector),
            )
        )


def _post(
    context: F03ApiContext,
    query: str = "",
    *,
    field: str | None = None,
    exact: bool | None = None,
    mode: str = "hybrid",
    headers: dict[str, str] | None = None,
    **extra: Any,
) -> Any:
    params: dict[str, str] = {}
    if exact is not None:
        params["exact"] = "true" if exact else "false"
    if field is not None:
        params["field"] = field
    body: dict[str, Any] = {"query": query, "mode": mode, **extra}
    return context.client.post(
        "/api/v1/search",
        headers=context.auth() if headers is None else headers,
        params=params,
        json=body,
    )


def _ids(response: Any) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["document_id"] for item in response.json()["items"]]


def test_real_case_obsolete_title_excluded_in_all_and_issuer_name(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-old-title",
        profile_id="boleta",
        receipt_type="boleta",
        title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA",
        issuer_name="BOTICA PROCERES FARMA",
        fields={
            "series": "B001",
            "correlative": "00025891",
            "receipt_number": "B001-00025891",
        },
    )
    _seed_receipt(
        f03_api,
        "doc-accented",
        profile_id="boleta",
        receipt_type="boleta",
        title="Comprobante sintetico",
        issuer_name="BOTICA PRÓCERES FARMA",
    )

    by_all = _post(f03_api, "BOTICA PRÓCERES FARMA", field="all", exact=True)
    by_issuer = _post(
        f03_api, "BOTICA PRÓCERES FARMA", field="issuer_name", exact=True
    )

    assert _ids(by_all) == ["doc-accented"]
    assert _ids(by_issuer) == ["doc-accented"]

    coherent = _post(f03_api, "BOTICA PROCERES FARMA", field="all", exact=True)
    assert _ids(coherent) == ["doc-old-title"]
    item = coherent.json()["items"][0]
    expected_title = "Boleta B001-00025891 — BOTICA PROCERES FARMA"
    assert item["title"] == expected_title
    assert "PRÓCERES" not in item["title"]
    assert item["citation"].startswith(f"[{expected_title},")
    assert "BOTICA PROCERES FARMA" in item["citation"]
    assert "BOTICA PRÓCERES FARMA" not in item["citation"]
    assert item["receipt"]["issuer_name"] == "BOTICA PROCERES FARMA"


@pytest.mark.parametrize(
    ("field", "token", "other_field"),
    [
        ("issuer_name", "TOKENALFA", "items"),
        ("issuer_ruc", "20999666111", "issuer_name"),
        ("customer_name", "TOKENBETA", "issuer_name"),
        ("customer_doc_number", "55443322", "customer_name"),
        ("receipt_number", "T777-000777", "items"),
        ("items", "TOKENGAMMA", "issuer_name"),
    ],
)
@pytest.mark.parametrize("exact", [True, False])
def test_field_isolation_each_structured_field_via_api(
    f03_api: F03ApiContext,
    field: str,
    token: str,
    other_field: str,
    exact: bool,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-all-fields",
        issuer_name="EMISOR TOKENALFA",
        fields={
            "issuer_ruc": "20999666111",
            "customer_name": "CLIENTE TOKENBETA",
            "customer_doc_number": "55443322",
            "series": "T777",
            "correlative": "000777",
            "receipt_number": "T777-000777",
        },
        items=("PRODUCTO TOKENGAMMA",),
    )

    matched = _post(f03_api, token, field=field, exact=exact)
    other = _post(f03_api, token, field=other_field, exact=exact)

    assert _ids(matched) == ["doc-all-fields"], (field, exact)
    assert _ids(other) == [], (field, other_field, exact)


def test_field_items_returns_only_receipts_with_product_in_receipt_items(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-item-accented",
        items=("SERVICIO PRÓXIMOS MANTENIMIENTO",),
    )
    _seed_receipt(
        f03_api,
        "doc-item-plain",
        items=("SERVICIO PROXIMOS MANTENIMIENTO",),
    )
    _seed_receipt(
        f03_api,
        "doc-issuer-only",
        issuer_name="SERVICIO PRÓXIMOS MANTENIMIENTO",
    )

    exact_items = _post(
        f03_api, "servicio próximos", field="items", exact=True
    )
    normalized_items = _post(
        f03_api, "servicio proximos", field="items", exact=False
    )
    wrong_field = _post(
        f03_api, "servicio próximos", field="issuer_name", exact=True
    )

    assert _ids(exact_items) == ["doc-item-accented"]
    assert {item["document_id"] for item in normalized_items.json()["items"]} == {
        "doc-item-accented",
        "doc-item-plain",
    }
    matched = exact_items.json()["items"][0]["receipt"]["matched_items"]
    assert [entry["description"] for entry in matched] == [
        "SERVICIO PRÓXIMOS MANTENIMIENTO"
    ]
    assert _ids(wrong_field) == ["doc-issuer-only"]


def test_field_receipt_number_variants_via_api(f03_api: F03ApiContext) -> None:
    _seed_receipt(
        f03_api,
        "doc-number",
        fields={
            "series": "B001",
            "correlative": "00025891",
            "receipt_number": "B001-00025891",
        },
    )
    _seed_receipt(
        f03_api,
        "doc-combined-only",
        issuer_name="EMISOR COMBINADO",
        fields={
            "series": "F123",
            "correlative": "000999",
            "receipt_number": None,
        },
    )

    for token, expected in (
        ("B001-00025891", ["doc-number"]),
        ("B001", ["doc-number"]),
        ("00025891", ["doc-number"]),
        ("F123-000999", ["doc-combined-only"]),
    ):
        response = _post(f03_api, token, field="receipt_number", exact=True)
        assert _ids(response) == expected, token

    assert _ids(_post(f03_api, "00025891", field="issuer_name", exact=True)) == []


def test_field_non_exact_normalizes_accents_and_exact_distinguishes(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(f03_api, "doc-accented", issuer_name="BOTICA PRÓCERES FARMA")
    _seed_receipt(f03_api, "doc-plain", issuer_name="BOTICA PROCERES FARMA")
    _seed_receipt(
        f03_api,
        "doc-customer-only",
        issuer_name="EMISOR NEUTRO",
        fields={"customer_name": "BOTICA PRÓCERES FARMA"},
    )

    normalized = _post(f03_api, "PROCERES", field="issuer_name", exact=False)
    exact_plain = _post(f03_api, "PROCERES", field="issuer_name", exact=True)
    exact_accented = _post(f03_api, "PRÓCERES", field="issuer_name", exact=True)

    assert set(_ids(normalized)) == {"doc-accented", "doc-plain"}
    assert _ids(exact_plain) == ["doc-plain"]
    assert _ids(exact_accented) == ["doc-accented"]


def test_field_combines_filters_phrase_and_confirmed_scope(
    f03_api: F03ApiContext,
) -> None:
    common: dict[str, Any] = {
        "profile_id": "factura",
        "receipt_type": "factura",
        "issuer_name": "BOTICA PRÓCERES FARMA",
        "issue_date": date(2026, 6, 15),
        "total_amount": Decimal("55.50"),
    }
    _seed_receipt(f03_api, "doc-field-target", **common)
    _seed_receipt(
        f03_api,
        "doc-field-document-date",
        **{**common, "issue_date": None, "document_date": date(2026, 6, 15)},
    )
    _seed_receipt(
        f03_api,
        "doc-field-wrong-type",
        **{**common, "profile_id": "boleta", "receipt_type": "boleta"},
    )
    _seed_receipt(
        f03_api, "doc-field-wrong-date", **{**common, "issue_date": date(2026, 7, 1)}
    )
    _seed_receipt(
        f03_api,
        "doc-field-wrong-amount",
        **{**common, "total_amount": Decimal("90.00")},
    )
    _seed_receipt(f03_api, "doc-field-draft", **common, review_status="draft")

    response = _post(
        f03_api,
        "botica",
        field="issuer_name",
        exact=True,
        profile_id="factura",
        date_from="2026-06-01",
        date_to="2026-06-30",
        amount_min="50.00",
        amount_max="60.00",
        phrase="PRÓCERES FARMA",
        page_size=200,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 2
    assert {item["document_id"] for item in payload["items"]} == {
        "doc-field-target",
        "doc-field-document-date",
    }


def test_field_paginates_orders_and_accepts_page_size_1000(
    f03_api: F03ApiContext,
) -> None:
    for index in range(5):
        _seed_receipt(
            f03_api,
            f"doc-field-page-{index}",
            issuer_name="BOTICA PRÓCERES FARMA",
            issue_date=date(2026, 3, index + 1),
            total_amount=Decimal("20.00"),
        )

    first = _post(
        f03_api, "BOTICA", field="issuer_name", exact=False, page=1, page_size=2
    )
    second = _post(
        f03_api, "BOTICA", field="issuer_name", exact=False, page=2, page_size=2
    )
    third = _post(
        f03_api, "BOTICA", field="issuer_name", exact=False, page=3, page_size=2
    )
    large = _post(
        f03_api, "BOTICA", field="issuer_name", exact=False, page=1, page_size=1000
    )
    too_large = _post(
        f03_api, "BOTICA", field="issuer_name", exact=False, page=1, page_size=1001
    )

    assert too_large.status_code == 422
    first_payload = first.json()
    assert first.status_code == 200, first.text
    assert (first_payload["total"], first_payload["page"], first_payload["page_size"]) == (
        5,
        1,
        2,
    )
    assert [item["document_id"] for item in first_payload["items"]] == [
        "doc-field-page-4",
        "doc-field-page-3",
    ]
    assert [item["document_id"] for item in second.json()["items"]] == [
        "doc-field-page-2",
        "doc-field-page-1",
    ]
    assert [item["document_id"] for item in third.json()["items"]] == [
        "doc-field-page-0"
    ]
    assert large.status_code == 200, large.text
    assert large.json()["page_size"] == 1000
    assert large.json()["total"] == 5
    assert len({item["document_id"] for item in large.json()["items"]}) == 5


def test_field_blank_query_keeps_filter_only_behavior(f03_api: F03ApiContext) -> None:
    _seed_receipt(
        f03_api,
        "doc-field-filtered",
        issuer_name="EMISOR UNO",
        issue_date=date(2026, 6, 15),
        total_amount=Decimal("55.50"),
    )

    filtered = _post(
        f03_api,
        "",
        field="issuer_name",
        exact=False,
        profile_id="factura",
        date_eq="2026-06-15",
        amount_min="50",
        amount_max="60",
        page_size=200,
    )
    exact_filtered = _post(
        f03_api,
        "",
        field="issuer_name",
        exact=True,
        profile_id="factura",
        date_eq="2026-06-15",
        amount_min="50",
        amount_max="60",
        page_size=200,
    )
    unfiltered = _post(f03_api, "", field="issuer_name", exact=False)

    assert _ids(filtered) == ["doc-field-filtered"]
    assert _ids(exact_filtered) == ["doc-field-filtered"]
    assert unfiltered.status_code == 200, unfiltered.text
    assert unfiltered.json()["total"] == 0


def test_field_search_requires_auth_user_role_and_rejects_invalid_field(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(f03_api, "doc-field-accented", issuer_name="BOTICA PRÓCERES FARMA")

    unauthenticated = _post(
        f03_api,
        "BOTICA",
        field="issuer_name",
        exact=True,
        headers={},
    )
    assert unauthenticated.status_code == 401

    user_response = f03_api.client.post(
        "/api/v1/search",
        params={"field": "issuer_name", "exact": "true"},
        headers=f03_api.auth("user-test"),
        json={"query": "BOTICA", "mode": "hybrid"},
    )
    assert user_response.status_code == 200, user_response.text
    assert [item["document_id"] for item in user_response.json()["items"]] == [
        "doc-field-accented"
    ]

    invalid_field = _post(f03_api, "BOTICA", field="department", exact=True)
    assert invalid_field.status_code == 422
    invalid_amount = _post(
        f03_api,
        "BOTICA",
        field="issuer_name",
        exact=True,
        amount_min="-0.01",
    )
    assert invalid_amount.status_code == 422
    assert invalid_amount.json()["error"]["code"] == "INVALID_AMOUNT"


def test_field_search_skips_embeddings_and_keeps_exact_false_all_hybrid(
    f03_api: F03ApiContext,
) -> None:
    _seed_receipt(
        f03_api,
        "doc-field-spy",
        issuer_name="BOTICA PRÓCERES FARMA",
        content="BOTICA PRÓCERES FARMA OCR sintetico",
    )

    class _SpyAdapter:
        def __init__(self) -> None:
            self.calls = 0

        def embed(self, texts: Sequence[str]) -> list[list[float]]:
            self.calls += 1
            raise AssertionError("structured field search must not call embeddings")

        def available(self) -> bool:
            return True

        @property
        def dimension(self) -> int:
            return 384

    spy = _SpyAdapter()
    f03_api.client.app.state.search_embedding_adapter = spy

    for mode in ("hybrid", "semantic", "lexical"):
        for exact in (True, False):
            response = _post(
                f03_api,
                "BOTICA",
                field="issuer_name",
                exact=exact,
                mode=mode,
            )
            assert _ids(response) == ["doc-field-spy"], (mode, exact)
    assert spy.calls == 0

    legacy = _post(f03_api, "Suiza Labs", field="all", exact=False, mode="lexical")
    assert legacy.status_code == 200, legacy.text
    assert {"doc-a", "doc-c", "doc-e"} <= {
        item["document_id"] for item in legacy.json()["items"]
    }
    assert spy.calls == 0
