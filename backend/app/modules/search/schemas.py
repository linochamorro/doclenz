"""DTOs Pydantic 1:1 con `v1-planned-types.ts` (F04)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.domain.citations import QueryMode
from app.domain.search import SearchMode
from app.modules.receipts.schemas import ReceiptType


class SearchRequest(BaseModel):
    query: str
    profile_id: str | None = None
    date_eq: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    amount_min: Decimal | None = None
    amount_max: Decimal | None = None
    phrase: str | None = None
    mode: SearchMode = "hybrid"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=1000)


class SearchReceiptItem(BaseModel):
    """Ítem estructurado que coincide con la consulta."""

    line_number: int
    description: str
    quantity: Decimal | None = None
    unit: str | None = None
    unit_price: Decimal | None = None
    line_total: Decimal | None = None


class SearchReceipt(BaseModel):
    """Cabecera estructurada confirmada/editada de un comprobante."""

    receipt_type: ReceiptType
    series: str | None = None
    correlative: str | None = None
    receipt_number: str | None = None
    issue_date: date | None = None
    issuer_ruc: str | None = None
    issuer_name: str | None = None
    customer_doc_type: str | None = None
    customer_doc_number: str | None = None
    customer_name: str | None = None
    currency: str = "PEN"
    subtotal: Decimal | None = None
    tax_igv: Decimal | None = None
    total_amount: Decimal | None = None
    matched_items: list[SearchReceiptItem] = Field(default_factory=list)


class SearchResult(BaseModel):
    document_id: str
    title: str
    page: int
    chunk_index: int
    snippet: str
    score: float
    citation: str
    receipt: SearchReceipt | None = None
    can_delete: bool = True


class SearchResponse(BaseModel):
    items: list[SearchResult]
    total: int
    page: int
    page_size: int


class QueryFilters(BaseModel):
    profile_id: str | None = None
    date_eq: str | None = None
    date_from: str | None = None
    date_to: str | None = None


class QueryRequest(BaseModel):
    question: str
    filters: QueryFilters | None = None
    mode: QueryMode = "local_extractive"
    external_llm_consent: bool = False


class Citation(BaseModel):
    document_id: str
    title: str
    page: int
    chunk_index: int
    snippet: str
    citation: str


class QueryResponse(BaseModel):
    answer: str
    mode_used: QueryMode
    provider: str | None
    citations: list[Citation]
