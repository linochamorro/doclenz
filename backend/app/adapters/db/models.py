"""SQLAlchemy 2.0 persistence schema shared by local and CI adapters."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    true,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from app.adapters.db.types import EmbeddingVector, SearchVector


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'user')", name="ck_users_role"),
        CheckConstraint("preferred_language IN ('es', 'en')", name="ck_users_language"),
        CheckConstraint("preferred_theme IN ('light', 'dark')", name="ck_users_theme"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    session_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    preferred_language: Mapped[str] = mapped_column(
        String(2), nullable=False, default="es", server_default="es"
    )
    preferred_theme: Mapped[str] = mapped_column(
        String(8), nullable=False, default="light", server_default="light"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class DocumentProfile(Base):
    __tablename__ = "document_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name_es: Mapped[str] = mapped_column(String(160), nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_system_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fields: Mapped[list[ProfileField]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileField.display_order",
    )


class ProfileField(Base):
    __tablename__ = "profile_fields"
    __table_args__ = (
        UniqueConstraint("profile_id", "key", name="uq_profile_fields_profile_key"),
        CheckConstraint(
            "field_type IN ('text', 'date', 'time', 'number', 'currency', "
            "'identity_doc', 'boolean', 'enum')",
            name="ck_profile_fields_type",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("document_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    label_es: Mapped[str] = mapped_column(String(160), nullable=False)
    label_en: Mapped[str] = mapped_column(String(160), nullable=False)
    field_type: Mapped[str] = mapped_column(String(24), nullable=False)
    required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    general_validator: Mapped[str | None] = mapped_column(String(64))
    profile_rule_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    profile: Mapped[DocumentProfile] = relationship(back_populates="fields")


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("size_bytes >= 0 AND size_bytes <= 52428800", name="ck_documents_size"),
        CheckConstraint(
            "ocr_status IN ('pending', 'processing', 'ready', 'failed')",
            name="ck_documents_ocr_status",
        ),
        CheckConstraint(
            "review_status IN ('draft', 'confirmed')",
            name="ck_documents_review_status",
        ),
        Index("ix_documents_profile_date", "profile_id", "document_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    profile_id: Mapped[str] = mapped_column(ForeignKey("document_profiles.id"), nullable=False)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(160), nullable=False)
    detected_format: Mapped[str] = mapped_column(String(32), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_rel_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    document_date: Mapped[date | None] = mapped_column(Date)
    ocr_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    ocr_engine: Mapped[str | None] = mapped_column(String(80))
    page_count: Mapped[int | None] = mapped_column(Integer)
    review_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="confirmed", server_default="confirmed"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=func.now(),
        server_default=func.now(),
        onupdate=func.now(),
    )
    chunks: Mapped[list[DocumentChunk]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    pages: Mapped[list[DocumentPage]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    receipt: Mapped[Receipt | None] = relationship(
        back_populates="document", cascade="all, delete-orphan", uselist=False
    )


class Receipt(Base):
    """Cabecera SUNAT de un comprobante (1:1 con ``documents``)."""

    __tablename__ = "receipts"
    __table_args__ = (
        CheckConstraint("receipt_type IN ('boleta', 'factura')", name="ck_receipts_type"),
        Index("ix_receipts_type_date", "receipt_type", "issue_date"),
        Index("ix_receipts_issuer_ruc", "issuer_ruc"),
        Index("ix_receipts_number", "receipt_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    receipt_type: Mapped[str] = mapped_column(String(16), nullable=False)
    series: Mapped[str | None] = mapped_column(String(16))
    correlative: Mapped[str | None] = mapped_column(String(32))
    receipt_number: Mapped[str | None] = mapped_column(String(64))
    issue_date: Mapped[date | None] = mapped_column(Date)
    issue_time: Mapped[str | None] = mapped_column(String(16))
    due_date: Mapped[date | None] = mapped_column(Date)
    currency: Mapped[str] = mapped_column(
        String(8), nullable=False, default="PEN", server_default="PEN"
    )
    payment_method: Mapped[str | None] = mapped_column(String(64))
    issuer_ruc: Mapped[str | None] = mapped_column(String(16))
    issuer_name: Mapped[str | None] = mapped_column(String(300))
    issuer_address: Mapped[str | None] = mapped_column(Text)
    customer_doc_type: Mapped[str | None] = mapped_column(String(16))
    customer_doc_number: Mapped[str | None] = mapped_column(String(32))
    customer_name: Mapped[str | None] = mapped_column(String(300))
    customer_address: Mapped[str | None] = mapped_column(Text)
    subtotal: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    tax_igv: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    discount_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    other_charges: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    total_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    extraction_confidence: Mapped[float | None] = mapped_column(Float)
    is_manually_edited: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    validation_warnings_json: Mapped[list[str] | None] = mapped_column(JSON)
    updated_by: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    document: Mapped[Document] = relationship(back_populates="receipt")
    items: Mapped[list[ReceiptItem]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan", order_by="ReceiptItem.line_number"
    )


class ReceiptItem(Base):
    """Línea de compra de un comprobante (1:N con ``receipts``)."""

    __tablename__ = "receipt_items"
    __table_args__ = (
        CheckConstraint("line_number >= 1", name="ck_receipt_items_line_number"),
        CheckConstraint("length(description) > 0", name="ck_receipt_items_description"),
        UniqueConstraint("receipt_id", "line_number", name="uq_receipt_items_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    receipt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("receipts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    unit: Mapped[str | None] = mapped_column(String(32))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    line_total: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    receipt: Mapped[Receipt] = relationship(back_populates="items")


class DocumentPage(Base):
    __tablename__ = "document_pages"
    __table_args__ = (
        UniqueConstraint("document_id", "page_number", name="uq_document_pages_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    image_rel_path: Mapped[str | None] = mapped_column(String(1024))
    document: Mapped[Document] = relationship(back_populates="pages")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint(
            "document_id", "page_number", "chunk_index", name="uq_document_chunks_position"
        ),
        CheckConstraint("page_number >= 1", name="ck_document_chunks_page"),
        CheckConstraint("chunk_index >= 0", name="ck_document_chunks_index"),
        CheckConstraint(
            "char_start >= 0 AND char_end >= char_start", name="ck_document_chunks_offsets"
        ),
        Index("ix_document_chunks_document_page", "document_id", "page_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    char_start: Mapped[int] = mapped_column(Integer, nullable=False)
    char_end: Mapped[int] = mapped_column(Integer, nullable=False)
    bbox_json: Mapped[list[float] | None] = mapped_column(JSON)
    embedding_vector: Mapped[Any | None] = mapped_column(EmbeddingVector())
    search_vector: Mapped[str | None] = mapped_column(SearchVector())
    document: Mapped[Document] = relationship(back_populates="chunks")


class DocumentFieldValue(Base):
    __tablename__ = "document_field_values"
    __table_args__ = (UniqueConstraint("document_id", "field_key", name="uq_document_field_value"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    field_key: Mapped[str] = mapped_column(String(100), nullable=False)
    extracted_value: Mapped[Any | None] = mapped_column(JSON)
    corrected_value: Mapped[Any | None] = mapped_column(JSON)
    is_manually_edited: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    validation_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending", server_default="pending"
    )
    validation_errors_json: Mapped[list[str] | None] = mapped_column(JSON)
    source_chunk_id: Mapped[str | None] = mapped_column(
        ForeignKey("document_chunks.id", ondelete="SET NULL")
    )
    updated_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class EvalRun(Base):
    __tablename__ = "eval_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    dataset_name: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending", server_default="pending"
    )
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EvalCaseResult(Base):
    __tablename__ = "eval_case_results"
    __table_args__ = (UniqueConstraint("eval_run_id", "case_id", name="uq_eval_case_result"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    eval_run_id: Mapped[str] = mapped_column(
        ForeignKey("eval_runs.id", ondelete="CASCADE"), nullable=False
    )
    case_id: Mapped[str] = mapped_column(String(160), nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class SystemSettings(Base):
    __tablename__ = "system_settings"
    __table_args__ = (
        CheckConstraint("quota_bytes >= 536870912", name="ck_system_settings_min_quota"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    storage_path: Mapped[str] = mapped_column(
        String(1024), nullable=False, default="data/documents", server_default="data/documents"
    )
    quota_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=2 * 1024 * 1024 * 1024,
        server_default="2147483648",
    )
    llm_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    llm_provider: Mapped[str] = mapped_column(
        String(24), nullable=False, default="disabled", server_default="disabled"
    )
    semantic_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
