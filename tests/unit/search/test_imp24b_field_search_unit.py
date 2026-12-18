"""IMP24b-T01 (CA-01): búsqueda por campo estructurado y exclusión de `document_title`."""

from __future__ import annotations

import shutil
from collections.abc import Iterator, Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from app.adapters.db.engine import make_engine, make_session_factory
from app.adapters.db.models import (
    Base,
    Document,
    DocumentChunk,
    DocumentProfile,
    Receipt,
    ReceiptItem,
    SystemSettings,
    User,
)
from app.domain.search import SearchFilters, SearchQuery
from app.modules.search.service import (
    exact_match_needle,
    receipt_field_values,
    receipt_matches_needle,
    run_search,
)
from app.modules.search.structured import receipt_display_title
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SEARCH_FIELDS = (
    "issuer_name",
    "issuer_ruc",
    "customer_name",
    "customer_doc_number",
    "receipt_number",
    "items",
)


def _create_fts5(engine: object) -> None:
    from sqlalchemy.engine import Engine

    assert isinstance(engine, Engine)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE VIRTUAL TABLE document_chunks_fts USING "
            "fts5(document_chunk_id UNINDEXED, content)"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_insert AFTER INSERT ON document_chunks "
            "BEGIN INSERT INTO document_chunks_fts(document_chunk_id, content) "
            "VALUES (new.id, new.content); END"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_update AFTER UPDATE OF content "
            "ON document_chunks BEGIN DELETE FROM document_chunks_fts "
            "WHERE document_chunk_id=old.id; INSERT INTO document_chunks_fts "
            "(document_chunk_id, content) VALUES (new.id, new.content); END"
        )
        connection.exec_driver_sql(
            "CREATE TRIGGER document_chunks_fts_delete AFTER DELETE ON document_chunks "
            "BEGIN DELETE FROM document_chunks_fts WHERE document_chunk_id=old.id; END"
        )


def _seed_reference_rows(session: Session) -> None:
    session.add_all(
        [
            DocumentProfile(
                id="factura",
                slug="factura",
                name_es="Factura",
                name_en="Invoice",
                is_system_default=True,
            ),
            DocumentProfile(
                id="boleta",
                slug="boleta",
                name_es="Boleta",
                name_en="Receipt",
                is_system_default=True,
            ),
            User(
                id="admin-test",
                username="admin-test",
                display_name="Admin Test",
                password_hash="not-used-by-request",
                role="admin",
                is_active=True,
                session_version=0,
            ),
            SystemSettings(
                id="default",
                storage_path="data/documents",
                quota_bytes=2048 * 1024**2,
                llm_enabled=False,
                llm_provider="disabled",
                semantic_enabled=True,
            ),
        ]
    )
    session.flush()


@pytest.fixture
def session() -> Iterator[Session]:
    root = PROJECT_ROOT / "tests" / ".tmp" / f"imp24b-unit-{uuid4().hex}"
    root.mkdir(parents=True)
    engine = make_engine(f"sqlite:///{(root / 'unit.sqlite3').as_posix()}")
    try:
        Base.metadata.create_all(engine)
        _create_fts5(engine)
        sessions = make_session_factory(engine)
        with sessions.begin() as setup:
            _seed_reference_rows(setup)
        with sessions() as active:
            yield active
    finally:
        engine.dispose(close=True)
        shutil.rmtree(root, ignore_errors=True)
        try:
            (PROJECT_ROOT / "tests" / ".tmp").rmdir()
        except OSError:
            pass
    assert not root.exists()


def _seed_receipt(
    session: Session,
    document_id: str,
    *,
    profile_id: str = "factura",
    receipt_type: str = "factura",
    title: str = "Comprobante sintetico",
    issuer_name: str | None = "EMISOR GENERICO",
    issue_date: date | None = date(2026, 1, 10),
    document_date: date | None = None,
    total_amount: Decimal | None = Decimal("10.00"),
    created_at: datetime | None = None,
    review_status: str = "confirmed",
    fields: dict[str, Any] | None = None,
    items: Sequence[str] = (),
    chunks: Sequence[tuple[int, int, str]] = ((1, 0, "contenido sintetico"),),
) -> tuple[Document, Receipt]:
    document = Document(
        id=document_id,
        profile_id=profile_id,
        uploaded_by="admin-test",
        title=title,
        original_filename=f"{document_id}.txt",
        mime_type="text/plain",
        detected_format="txt",
        size_bytes=1,
        sha256="s" * 64,
        storage_rel_path=f"documents/{document_id}.txt",
        document_date=document_date,
        ocr_status="ready",
        page_count=1,
        review_status=review_status,
        **({"created_at": created_at} if created_at is not None else {}),
    )
    session.add(document)
    session.flush()
    receipt = Receipt(
        id=f"receipt-{document_id}",
        document_id=document_id,
        receipt_type=receipt_type,
        issue_date=issue_date,
        total_amount=total_amount,
        issuer_name=issuer_name,
        **(fields or {}),
    )
    session.add(receipt)
    session.flush()
    for page_number, chunk_index, content in chunks:
        session.add(
            DocumentChunk(
                id=f"{document_id}-chunk-{page_number}-{chunk_index}",
                document_id=document_id,
                page_number=page_number,
                chunk_index=chunk_index,
                content=content,
                char_start=0,
                char_end=len(content),
            )
        )
    for line_number, description in enumerate(items, start=1):
        session.add(
            ReceiptItem(
                id=f"{document_id}-item-{line_number}",
                receipt_id=receipt.id,
                line_number=line_number,
                description=description,
            )
        )
    session.flush()
    return document, receipt


class _ExplodingEmbeddingAdapter:
    """Adaptador espía: cualquier llamada a embeddings hace fallar la prueba."""

    def __init__(self) -> None:
        self.calls = 0

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        raise AssertionError(f"structured search must not call embeddings: {texts!r}")

    def available(self) -> bool:
        return True

    @property
    def dimension(self) -> int:
        return 384


def _query(
    query: str,
    *,
    field: str = "all",
    mode: str = "hybrid",
    page: int = 1,
    page_size: int = 20,
    **filters: Any,
) -> SearchQuery:
    return SearchQuery(
        query=query,
        mode=mode,  # type: ignore[arg-type]
        filters=SearchFilters(review_status="confirmed", **filters),
        page=page,
        page_size=page_size,
        field=field,  # type: ignore[arg-type]
    )


def _isolated_receipt(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-isolated",
        issuer_name="EMISOR ALFA UNICO S.A.C.",
        fields={
            "issuer_ruc": "20999888777",
            "customer_name": "CLIENTE BETA UNICO",
            "customer_doc_number": "77889900",
            "series": "Z999",
            "correlative": "000321",
            "receipt_number": "Z999-000321",
        },
        items=("PRODUCTO GAMMA UNICO",),
    )
    _seed_receipt(
        session,
        "doc-other",
        issuer_name="OTRO EMISOR",
        fields={
            "issuer_ruc": "20111000111",
            "customer_name": "OTRO CLIENTE",
            "customer_doc_number": "11223344",
            "series": "F001",
            "correlative": "000001",
            "receipt_number": "F001-000001",
        },
        items=("OTRO PRODUCTO",),
    )


def test_exact_all_excludes_obsolete_document_title(session: Session) -> None:
    _seed_receipt(
        session,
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
        session,
        "doc-accented",
        profile_id="boleta",
        receipt_type="boleta",
        title="Comprobante sintetico",
        issuer_name="BOTICA PRÓCERES FARMA",
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    by_all = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", field="all"),
        exact=True,
    )
    by_issuer = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA PRÓCERES FARMA", field="issuer_name"),
        exact=True,
    )

    assert [hit.document_id for hit in by_all.items] == ["doc-accented"]
    assert [hit.document_id for hit in by_issuer.items] == ["doc-accented"]
    assert adapter.calls == 0


def test_exact_all_excludes_addresses_title_and_inactive_fields(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-addresses",
        issuer_name="EMISOR NEUTRO",
        title="TITULO PRÓCERES FARMA",
        fields={
            "issuer_address": "AV. PRÓCERES FARMA 123",
            "customer_address": "CALLE PRÓCERES FARMA 456",
        },
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    for field in ("all", "issuer_name", "issuer_ruc", "customer_name", "customer_doc_number"):
        page = run_search(
            session=session,
            adapter=adapter,
            query=_query("PRÓCERES FARMA", field=field),
            exact=True,
        )
        assert page.total == 0, field
    assert adapter.calls == 0


@pytest.mark.parametrize("exact", [True, False])
@pytest.mark.parametrize(
    ("field", "token"),
    [
        ("issuer_name", "ALFA"),
        ("issuer_ruc", "20999888777"),
        ("customer_name", "BETA"),
        ("customer_doc_number", "77889900"),
        ("receipt_number", "Z999-000321"),
        ("items", "GAMMA"),
    ],
)
def test_field_isolation_returns_only_chosen_field(
    session: Session, field: str, token: str, exact: bool
) -> None:
    _isolated_receipt(session)
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    matched = run_search(
        session=session,
        adapter=adapter,
        query=_query(token, field=field),
        exact=exact,
    )
    assert [hit.document_id for hit in matched.items] == ["doc-isolated"], field

    for other_field in SEARCH_FIELDS:
        if other_field == field:
            continue
        other = run_search(
            session=session,
            adapter=adapter,
            query=_query(token, field=other_field),
            exact=exact,
        )
        assert other.total == 0, (field, other_field, exact)
    assert adapter.calls == 0


def test_field_items_returns_only_receipts_with_item_description(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-item-accented",
        items=("SERVICIO PRÓXIMOS MANTENIMIENTO",),
    )
    _seed_receipt(
        session,
        "doc-item-plain",
        items=("SERVICIO PROXIMOS MANTENIMIENTO",),
    )
    _seed_receipt(
        session,
        "doc-issuer-only",
        issuer_name="SERVICIO PRÓXIMOS MANTENIMIENTO",
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    exact_items = run_search(
        session=session,
        adapter=adapter,
        query=_query("servicio próximos", field="items"),
        exact=True,
    )
    normalized_items = run_search(
        session=session,
        adapter=adapter,
        query=_query("servicio proximos", field="items"),
        exact=False,
    )

    assert [hit.document_id for hit in exact_items.items] == ["doc-item-accented"]
    assert {hit.document_id for hit in normalized_items.items} == {
        "doc-item-accented",
        "doc-item-plain",
    }
    assert adapter.calls == 0


def test_field_receipt_number_matches_number_series_correlative_and_combined(
    session: Session,
) -> None:
    _seed_receipt(
        session,
        "doc-number",
        fields={
            "series": "B001",
            "correlative": "00025891",
            "receipt_number": "B001-00025891",
        },
    )
    _seed_receipt(
        session,
        "doc-combined-only",
        issuer_name="EMISOR COMBINADO",
        fields={
            "series": "F123",
            "correlative": "000999",
            "receipt_number": None,
        },
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    for token in ("B001-00025891", "B001", "00025891"):
        page = run_search(
            session=session,
            adapter=adapter,
            query=_query(token, field="receipt_number"),
            exact=True,
        )
        assert [hit.document_id for hit in page.items] == ["doc-number"], token

    combined = run_search(
        session=session,
        adapter=adapter,
        query=_query("F123-000999", field="receipt_number"),
        exact=True,
    )
    wrong_field = run_search(
        session=session,
        adapter=adapter,
        query=_query("00025891", field="issuer_name"),
        exact=True,
    )

    assert [hit.document_id for hit in combined.items] == ["doc-combined-only"]
    assert wrong_field.total == 0
    assert adapter.calls == 0


def test_non_exact_field_normalizes_accents_and_exact_distinguishes_them(
    session: Session,
) -> None:
    _seed_receipt(session, "doc-accented", issuer_name="BOTICA PRÓCERES FARMA")
    _seed_receipt(session, "doc-plain", issuer_name="BOTICA PROCERES FARMA")
    _seed_receipt(
        session,
        "doc-customer-only",
        issuer_name="EMISOR NEUTRO",
        fields={"customer_name": "BOTICA PRÓCERES FARMA"},
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    normalized = run_search(
        session=session,
        adapter=adapter,
        query=_query("PROCERES", field="issuer_name"),
        exact=False,
    )
    exact_plain = run_search(
        session=session,
        adapter=adapter,
        query=_query("PROCERES", field="issuer_name"),
        exact=True,
    )
    exact_accented = run_search(
        session=session,
        adapter=adapter,
        query=_query("PRÓCERES", field="issuer_name"),
        exact=True,
    )

    assert {hit.document_id for hit in normalized.items} == {"doc-accented", "doc-plain"}
    assert [hit.document_id for hit in exact_plain.items] == ["doc-plain"]
    assert [hit.document_id for hit in exact_accented.items] == ["doc-accented"]
    assert adapter.calls == 0


def test_field_search_combines_filters_phrase_and_confirmed_scope(session: Session) -> None:
    common = {
        "profile_id": "factura",
        "receipt_type": "factura",
        "issuer_name": "BOTICA PRÓCERES FARMA",
        "issue_date": date(2026, 6, 15),
        "total_amount": Decimal("55.50"),
    }
    _seed_receipt(session, "doc-target", **common)
    _seed_receipt(
        session,
        "doc-document-date",
        **{**common, "issue_date": None, "document_date": date(2026, 6, 15)},
    )
    _seed_receipt(
        session,
        "doc-wrong-type",
        **{**common, "profile_id": "boleta", "receipt_type": "boleta"},
    )
    _seed_receipt(session, "doc-wrong-date", **{**common, "issue_date": date(2026, 7, 1)})
    _seed_receipt(
        session, "doc-wrong-amount", **{**common, "total_amount": Decimal("90.00")}
    )
    _seed_receipt(session, "doc-draft", **common, review_status="draft")
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    page = run_search(
        session=session,
        adapter=adapter,
        query=_query(
            "botica",
            field="issuer_name",
            profile_id="factura",
            date_from=date(2026, 6, 1),
            date_to=date(2026, 6, 30),
            amount_min=Decimal("50.00"),
            amount_max=Decimal("60.00"),
            phrase="PRÓCERES FARMA",
        ),
        exact=True,
    )

    assert page.total == 2
    assert {hit.document_id for hit in page.items} == {"doc-target", "doc-document-date"}
    assert adapter.calls == 0


def test_field_phrase_uses_same_normalization_as_query(session: Session) -> None:
    _seed_receipt(session, "doc-accented", issuer_name="BOTICA PRÓCERES FARMA")
    _seed_receipt(session, "doc-plain", issuer_name="BOTICA PROCERES FARMA")
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    normalized = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", phrase="PROCERES"),
        exact=False,
    )
    exact_accented = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", phrase="PRÓCERES"),
        exact=True,
    )
    exact_plain = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", phrase="PROCERES"),
        exact=True,
    )

    assert {hit.document_id for hit in normalized.items} == {"doc-accented", "doc-plain"}
    assert [hit.document_id for hit in exact_accented.items] == ["doc-accented"]
    assert [hit.document_id for hit in exact_plain.items] == ["doc-plain"]
    assert adapter.calls == 0


def test_field_search_orders_deterministically_and_paginates(session: Session) -> None:
    same_created = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)
    _seed_receipt(
        session,
        "doc-old",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 1, 10),
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-null-2",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=None,
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-null-1",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=None,
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-recent-b",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 3, 1),
        created_at=same_created,
    )
    _seed_receipt(
        session,
        "doc-recent-a",
        issuer_name="BOTICA PRÓCERES FARMA",
        issue_date=date(2026, 3, 1),
        created_at=datetime(2026, 1, 1, 12, 0, tzinfo=UTC),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    ordered = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", page_size=1000),
        exact=False,
    )
    assert ordered.total == 5
    assert [hit.document_id for hit in ordered.items] == [
        "doc-recent-b",
        "doc-recent-a",
        "doc-old",
        "doc-null-2",
        "doc-null-1",
    ]

    first = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", page=1, page_size=2),
        exact=False,
    )
    second = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", page=2, page_size=2),
        exact=False,
    )
    last = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name", page=3, page_size=2),
        exact=False,
    )

    assert (first.total, first.page, first.page_size) == (5, 1, 2)
    assert [hit.document_id for hit in first.items] == ["doc-recent-b", "doc-recent-a"]
    assert (second.total, second.page, second.page_size) == (5, 2, 2)
    assert [hit.document_id for hit in second.items] == ["doc-old", "doc-null-2"]
    assert [hit.document_id for hit in last.items] == ["doc-null-1"]
    assert adapter.calls == 0


def test_field_search_skips_receipt_without_real_chunks(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-with-chunk",
        issuer_name="BOTICA PRÓCERES FARMA",
        chunks=((1, 0, "chunk real"),),
    )
    _seed_receipt(
        session,
        "doc-without-chunk",
        issuer_name="BOTICA PRÓCERES FARMA",
        chunks=(),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    page = run_search(
        session=session,
        adapter=adapter,
        query=_query("BOTICA", field="issuer_name"),
        exact=False,
    )

    assert page.total == 1
    assert [hit.document_id for hit in page.items] == ["doc-with-chunk"]
    assert adapter.calls == 0


def test_field_search_blank_query_keeps_filter_only_behavior(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-filtered",
        issuer_name="EMISOR UNO",
        issue_date=date(2026, 4, 5),
        total_amount=Decimal("42.00"),
    )
    session.commit()
    adapter = _ExplodingEmbeddingAdapter()

    filtered = run_search(
        session=session,
        adapter=adapter,
        query=_query(
            "   ",
            field="issuer_name",
            date_eq=date(2026, 4, 5),
            amount_min=Decimal(40),
            amount_max=Decimal(45),
        ),
        exact=False,
    )
    exact_filtered = run_search(
        session=session,
        adapter=adapter,
        query=_query(
            "   ",
            field="issuer_name",
            date_eq=date(2026, 4, 5),
            amount_min=Decimal(40),
            amount_max=Decimal(45),
        ),
        exact=True,
    )
    unfiltered = run_search(
        session=session,
        adapter=adapter,
        query=_query("   ", field="issuer_name"),
        exact=False,
    )

    assert [hit.document_id for hit in filtered.items] == ["doc-filtered"]
    assert [hit.document_id for hit in exact_filtered.items] == ["doc-filtered"]
    assert unfiltered.total == 0
    assert adapter.calls == 0


def test_exact_false_all_keeps_hybrid_lexical_behavior(session: Session) -> None:
    _seed_receipt(
        session,
        "doc-ocr-only",
        issuer_name="EMISOR SIN TEXTO",
        chunks=((1, 0, "La factura de Suiza Labs corresponde a enero."),),
    )
    session.commit()

    class _CountingAdapter(_ExplodingEmbeddingAdapter):
        pass

    adapter = _CountingAdapter()
    legacy = run_search(
        session=session,
        adapter=adapter,
        query=_query("Suiza", field="all", mode="lexical"),
        exact=False,
    )
    field_issuer = run_search(
        session=session,
        adapter=adapter,
        query=_query("Suiza", field="issuer_name", mode="lexical"),
        exact=False,
    )

    assert [hit.document_id for hit in legacy.items] == ["doc-ocr-only"]
    assert field_issuer.total == 0
    assert adapter.calls == 0


def test_receipt_matches_needle_excludes_title_and_addresses_by_default() -> None:
    receipt = Receipt(id="r1", document_id="d", receipt_type="boleta")
    receipt.issuer_name = "BOTICA PROCERES FARMA"
    receipt.issuer_address = "AV. PRÓCERES FARMA 123"
    receipt.customer_address = "CALLE PRÓCERES FARMA 456"
    receipt.series = "B001"
    receipt.correlative = "00025891"
    receipt.receipt_number = "B001-00025891"
    receipt.items = [
        ReceiptItem(id="i1", receipt_id="r1", line_number=1, description="ÍTEM PRÓCERES")
    ]

    values = receipt_field_values(receipt, "all")
    assert "AV. PRÓCERES FARMA 123" not in values
    assert "CALLE PRÓCERES FARMA 456" not in values
    assert "B001-00025891" in values
    assert "ÍTEM PRÓCERES" in values
    assert not receipt_matches_needle(receipt, exact_match_needle("BOTICA PRÓCERES FARMA"))
    assert not receipt_matches_needle(receipt, exact_match_needle("CALLE PRÓCERES"))
    assert receipt_matches_needle(receipt, exact_match_needle("BOTICA PROCERES FARMA"))
    assert not receipt_matches_needle(
        receipt,
        exact_match_needle("BOTICA PROCERES FARMA"),
        field="items",
    )
    assert receipt_matches_needle(
        receipt,
        exact_match_needle("item"),
        field="items",
        normalize=True,
    )
    assert receipt_matches_needle(
        receipt,
        "b001-00025891",
        field="receipt_number",
    )


def test_receipt_display_title_uses_current_receipt_fields() -> None:
    boleta = Receipt(
        id="r1",
        document_id="d",
        receipt_type="boleta",
        series="B001",
        correlative="00025891",
        receipt_number="B001-00025891",
        issuer_name="BOTICA PROCERES FARMA",
    )
    factura_fallback = Receipt(
        id="r2",
        document_id="d",
        receipt_type="factura",
        series="F123",
        correlative="000999",
        receipt_number=None,
        issuer_name=None,
    )

    assert (
        receipt_display_title(boleta) == "Boleta B001-00025891 — BOTICA PROCERES FARMA"
    )
    assert (
        receipt_display_title(factura_fallback)
        == "Factura F123-000999 — Emisor no identificado"
    )
    assert (
        receipt_display_title(boleta)
        != "Boleta B001-00025891 — BOTICA PRÓCERES FARMA"
    )


def test_openapi_search_exposes_field_enum_query_parameter() -> None:
    from app.main import app

    schema = app.openapi()
    operation = schema["paths"]["/api/v1/search"]["post"]
    parameters = {param["name"]: param for param in operation.get("parameters", [])}
    assert "field" in parameters
    field = parameters["field"]
    assert field["in"] == "query"
    assert field["required"] is False
    assert field["schema"]["default"] == "all"
    assert field["schema"]["enum"] == [
        "all",
        "issuer_name",
        "issuer_ruc",
        "customer_name",
        "customer_doc_number",
        "receipt_number",
        "items",
    ]
    assert operation["operationId"] == "search_api_v1_search_post"
    search_request = schema["components"]["schemas"]["SearchRequest"]
    assert "field" not in search_request.get("properties", {})
