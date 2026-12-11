"""DTOs de comprobantes. El DTO de edición prohíbe campos de identidad/auditoría."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

ReceiptType = Literal["boleta", "factura"]
CustomerDocType = Literal["RUC", "DNI", "CE", "PASAPORTE", "SIN_DOC"]
Currency = Literal["PEN", "USD", "EUR"]

Money = Annotated[Decimal | None, Field(ge=0, decimal_places=2)]


class ReceiptItemResponse(BaseModel):
    line_number: int
    quantity: Decimal | None = None
    unit: str | None = None
    description: str
    unit_price: Decimal | None = None
    line_total: Decimal | None = None


class ReceiptResponse(BaseModel):
    id: str
    receipt_type: ReceiptType
    series: str | None = None
    correlative: str | None = None
    receipt_number: str | None = None
    issue_date: date | None = None
    issue_time: str | None = None
    due_date: date | None = None
    currency: str = "PEN"
    payment_method: str | None = None
    issuer_ruc: str | None = None
    issuer_name: str | None = None
    issuer_address: str | None = None
    customer_doc_type: str | None = None
    customer_doc_number: str | None = None
    customer_name: str | None = None
    customer_address: str | None = None
    subtotal: Decimal | None = None
    tax_igv: Decimal | None = None
    discount_amount: Decimal | None = None
    other_charges: Decimal | None = None
    total_amount: Decimal | None = None
    extraction_confidence: float | None = None
    validation_warnings_json: list[str] = Field(default_factory=list)
    is_manually_edited: bool = False
    updated_by: str | None = None
    items: list[ReceiptItemResponse] = Field(default_factory=list)


class ReceiptItemInput(BaseModel):
    """Línea editable: sin `id`, `receipt_id` ni otros campos de identidad."""

    model_config = ConfigDict(extra="forbid")

    line_number: int = Field(ge=1, le=10_000)
    quantity: Decimal | None = Field(default=None, ge=0, decimal_places=3)
    unit: str | None = Field(default=None, max_length=32)
    description: str = Field(min_length=1, max_length=2000)
    unit_price: Money = None
    line_total: Money = None


class ReceiptPatchRequest(BaseModel):
    """Solo cabecera + ítems: identidad y auditoría se fijan en servidor (PRE-06)."""

    model_config = ConfigDict(extra="forbid")

    receipt_type: ReceiptType
    series: str | None = Field(default=None, max_length=16)
    correlative: str | None = Field(default=None, max_length=32)
    issue_date: date | None = None
    issue_time: str | None = Field(default=None, max_length=16)
    due_date: date | None = None
    currency: str = Field(default="PEN", max_length=8)
    payment_method: str | None = Field(default=None, max_length=64)
    issuer_ruc: str | None = Field(default=None, max_length=16)
    issuer_name: str | None = Field(default=None, max_length=300)
    issuer_address: str | None = None
    customer_doc_type: CustomerDocType | None = None
    customer_doc_number: str | None = Field(default=None, max_length=32)
    customer_name: str | None = Field(default=None, max_length=300)
    customer_address: str | None = None
    subtotal: Money = None
    tax_igv: Money = None
    discount_amount: Money = None
    other_charges: Money = None
    total_amount: Money = None
    items: list[ReceiptItemInput] = Field(default_factory=list)
    # IMP7-T02 (`CA-04`): solo para borradores del lote. Si es `True`, el PATCH
    # no cambia `review_status`; el documento sigue en `draft` hasta «Guardar
    # lote». Sin el campo se conserva la confirmación histórica.
    keep_draft: bool = False


class BulkUpdateFields(BaseModel):
    """Campos comunes seguros para propagar; nunca montos, ítems ni identidad."""

    model_config = ConfigDict(extra="forbid")

    issuer_ruc: str | None = Field(default=None, max_length=16)
    issuer_name: str | None = Field(default=None, max_length=300)
    issuer_address: str | None = None
    payment_method: str | None = Field(default=None, max_length=64)
    currency: str | None = Field(default=None, max_length=8)
    customer_doc_type: CustomerDocType | None = None
    customer_doc_number: str | None = Field(default=None, max_length=32)
    customer_name: str | None = Field(default=None, max_length=300)
    customer_address: str | None = None

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("fields must include at least one common field")
        return self


class BulkUpdateRequest(BaseModel):
    """Ids 1..1000 y campos explícitos; el servidor aplica RBAC por documento."""

    model_config = ConfigDict(extra="forbid")

    document_ids: list[str] = Field(min_length=1, max_length=1000)
    fields: BulkUpdateFields


class ExportSelectionRequest(BaseModel):
    """Selección explícita para exportar por POST (evita cabeceras gigantes)."""

    model_config = ConfigDict(extra="forbid")

    document_ids: list[str] = Field(min_length=1, max_length=1000)


class BulkUpdateResponse(BaseModel):
    """Resultado ordenado por entrada, separando actualizados, ajenos e inexistentes."""

    updated_ids: list[str] = Field(default_factory=list)
    forbidden_ids: list[str] = Field(default_factory=list)
    not_found_ids: list[str] = Field(default_factory=list)


class RecentReceipt(BaseModel):
    id: str
    document_id: str
    receipt_type: ReceiptType
    receipt_number: str | None = None
    issuer_name: str | None = None
    issuer_ruc: str | None = None
    issue_date: date | None = None
    total_amount: Decimal | None = None
    currency: str = "PEN"


class CurrencyTotal(BaseModel):
    currency: str
    total: Decimal


class ReceiptSummaryResponse(BaseModel):
    total_count: int
    boleta_count: int
    factura_count: int
    totals_by_currency: list[CurrencyTotal] = Field(default_factory=list)
    recent: list[RecentReceipt] = Field(default_factory=list)
    generated_at: datetime | None = None


__all__ = [
    "BulkUpdateFields",
    "BulkUpdateRequest",
    "BulkUpdateResponse",
    "CurrencyTotal",
    "ExportSelectionRequest",
    "ReceiptItemInput",
    "ReceiptItemResponse",
    "ReceiptPatchRequest",
    "ReceiptResponse",
    "ReceiptSummaryResponse",
    "RecentReceipt",
]
