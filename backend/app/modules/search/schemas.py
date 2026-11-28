"""DTOs Pydantic 1:1 con `v1-planned-types.ts` (F04)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.citations import QueryMode
from app.domain.search import SearchMode


class SearchRequest(BaseModel):
    query: str
    profile_id: str | None = None
    date_eq: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    phrase: str | None = None
    mode: SearchMode = "hybrid"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=200)


class SearchResult(BaseModel):
    document_id: str
    title: str
    page: int
    chunk_index: int
    snippet: str
    score: float
    citation: str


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
