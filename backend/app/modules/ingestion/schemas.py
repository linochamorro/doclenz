from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class DocumentPageResponse(BaseModel):
    page_number: int
    extracted_text: str | None = None


class DocumentChunkResponse(BaseModel):
    page_number: int
    chunk_index: int
    content: str
    char_start: int
    char_end: int


class DocumentFieldResponse(BaseModel):
    key: str
    extracted_value: Any = None
    corrected_value: Any = None
    is_manually_edited: bool = False
    validation_status: str = "pending"
    validation_errors: list[str] = Field(default_factory=list)


class DocumentDetailResponse(BaseModel):
    id: str
    profile_id: str
    uploaded_by: str
    can_delete: bool
    title: str
    original_filename: str
    mime_type: str
    detected_format: str
    size_bytes: int
    document_date: date | None = None
    ocr_status: str
    ocr_engine: str | None = None
    page_count: int | None = None
    pages: list[DocumentPageResponse]
    chunks: list[DocumentChunkResponse]
    fields: list[DocumentFieldResponse]
    created_at: datetime | None = None
    updated_at: datetime | None = None
