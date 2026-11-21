"""Puertos neutrales para adaptadores de infraestructura de DocLenz."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    profile_id: str
    title: str
    created_at: datetime


@dataclass(frozen=True)
class SearchHit:
    document_id: str
    page_number: int
    chunk_index: int
    snippet: str
    score: float


@dataclass(frozen=True)
class OcrPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class StoredObject:
    object_key: str
    size_bytes: int
    media_type: str


@dataclass(frozen=True)
class RetrievedPassage:
    document_id: str
    page_number: int
    text: str


@dataclass(frozen=True)
class LlmResponse:
    text: str
    provider: str
    citations: Sequence[SearchHit]


class DocumentRepositoryPort(Protocol):
    def get(self, document_id: str) -> DocumentRecord | None: ...

    def list_by_profile(
        self, profile_id: str, created_from: date | None = None, created_to: date | None = None
    ) -> Sequence[DocumentRecord]: ...

    def save(self, document: DocumentRecord) -> None: ...

    def delete(self, document_id: str) -> bool: ...


class HybridSearchPort(Protocol):
    def search(self, query: str, limit: int = 20) -> Sequence[SearchHit]: ...


class OcrPort(Protocol):
    def extract_text(self, content: bytes, media_type: str) -> Sequence[OcrPage]: ...


class EmbeddingPort(Protocol):
    def embed(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...


class StoragePort(Protocol):
    def store(self, content: bytes, media_type: str, object_key: str) -> StoredObject: ...

    def read(self, object_key: str) -> bytes: ...

    def delete(self, object_key: str) -> bool: ...


class LlmProviderPort(Protocol):
    def generate(
        self,
        prompt: str,
        passages: Sequence[RetrievedPassage],
        external_llm_consent: bool,
    ) -> LlmResponse: ...


__all__ = [
    "DocumentRecord",
    "DocumentRepositoryPort",
    "EmbeddingPort",
    "HybridSearchPort",
    "LlmProviderPort",
    "LlmResponse",
    "OcrPage",
    "OcrPort",
    "RetrievedPassage",
    "SearchHit",
    "StoragePort",
    "StoredObject",
]
