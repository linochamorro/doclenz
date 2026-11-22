"""Motor de citas verificables y síntesis extractiva determinista.

Dominio puro: no depende de FastAPI, SQLAlchemy ni de adaptadores. Las citas
se construyen **exclusivamente** a partir de datos autoritativos extraídos de
`DocumentChunk` reales persistidos en BD, que la capa de servicio inyecta como
`AuthoritativeChunk`. El validador compara cada cita contra esa verdad de
grounding para rechazar identificadores, posiciones, rangos o fragmentos
inexistentes o manipulados (cero citas huérfanas).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

QueryMode = Literal["local_extractive", "llm_assisted"]

# Los ocho campos de grounding, en el orden canónico del paquete P-03.
GROUNDING_FIELDS: tuple[str, ...] = (
    "document_id",
    "document_title",
    "page_number",
    "chunk_index",
    "char_start",
    "char_end",
    "snippet",
    "score",
)

EMPTY_ANSWER = "No se encontraron fragmentos relevantes para responder la pregunta."


@dataclass(frozen=True)
class AuthoritativeChunk:
    """Verdad de grounding leída de un `DocumentChunk` real en BD."""

    document_id: str
    document_title: str
    page_number: int
    chunk_index: int
    char_start: int
    char_end: int
    content: str


@dataclass(frozen=True)
class GroundedCitation:
    """Cita rica con los ocho campos de grounding verificables."""

    document_id: str
    document_title: str
    page_number: int
    chunk_index: int
    char_start: int
    char_end: int
    snippet: str
    score: float


@dataclass(frozen=True)
class GroundingIssue:
    """Incidente de grounding detectado por el validador."""

    code: str
    field: str


@dataclass(frozen=True)
class GroundingResult:
    """Resultado del validador: cita aceptada o ninguna, con incidencias."""

    citation: GroundedCitation | None
    issues: tuple[GroundingIssue, ...]

    @property
    def valid(self) -> bool:
        return not self.issues


def build_citation(chunk: AuthoritativeChunk, score: float) -> GroundedCitation:
    """Construye una cita a partir de un chunk autoritativo (válida por construcción)."""

    return GroundedCitation(
        document_id=chunk.document_id,
        document_title=chunk.document_title,
        page_number=chunk.page_number,
        chunk_index=chunk.chunk_index,
        char_start=chunk.char_start,
        char_end=chunk.char_end,
        snippet=chunk.content,
        score=score,
    )


def citation_label(citation: GroundedCitation) -> str:
    """Serializa los ocho campos en la etiqueta legible del DTO `Citation.citation`."""

    return (
        f"[{citation.document_title}, pág. {citation.page_number}, "
        f"chunk {citation.chunk_index}, chars {citation.char_start}-{citation.char_end}, "
        f"{citation.snippet}]"
    )


def synthesize_extractive_answer(citations: Sequence[GroundedCitation]) -> str:
    """Síntesis determinista: mismo conjunto ordenado de citas ⇒ misma respuesta."""

    grounded = tuple(citations)
    if not grounded:
        return EMPTY_ANSWER
    lines = [
        f"{position}. {item.snippet} {citation_label(item)}"
        for position, item in enumerate(grounded, start=1)
    ]
    return "\n".join(lines)


def validate_grounding(
    candidate: GroundedCitation,
    authoritative: dict[tuple[str, int, int], AuthoritativeChunk],
) -> GroundingResult:
    """Rechaza citas cuyo documento, página, chunk, rango o snippet no existan en BD."""

    issues: list[GroundingIssue] = []
    key = (candidate.document_id, candidate.page_number, candidate.chunk_index)
    real = authoritative.get(key)
    if real is None:
        documents = {item[0] for item in authoritative}
        if candidate.document_id not in documents:
            issues.append(GroundingIssue("UNKNOWN_DOCUMENT", "document_id"))
        pages = {item[1] for item in authoritative if item[0] == candidate.document_id}
        if candidate.page_number not in pages:
            issues.append(GroundingIssue("UNKNOWN_PAGE", "page_number"))
        chunks = {
            item[2]
            for item in authoritative
            if item[0] == candidate.document_id and item[1] == candidate.page_number
        }
        if candidate.chunk_index not in chunks:
            issues.append(GroundingIssue("UNKNOWN_CHUNK", "chunk_index"))
        if not issues:
            issues.append(GroundingIssue("UNKNOWN_CHUNK", "chunk_index"))
        return GroundingResult(None, tuple(issues))

    if (
        candidate.char_start != real.char_start
        or candidate.char_end != real.char_end
        or candidate.char_start < 0
        or candidate.char_end > len(real.content)
    ):
        issues.append(GroundingIssue("CHAR_RANGE_MISMATCH", "char_start/char_end"))
    if candidate.snippet != real.content:
        issues.append(GroundingIssue("SNIPPET_MISMATCH", "snippet"))

    if issues:
        return GroundingResult(None, tuple(issues))
    return GroundingResult(candidate, ())


def filter_grounded_citations(
    candidates: Sequence[GroundedCitation],
    authoritative: dict[tuple[str, int, int], AuthoritativeChunk],
) -> list[GroundedCitation]:
    """Conserva solo citas que resolvieron contra un chunk real persistido."""

    accepted: list[GroundedCitation] = []
    for candidate in candidates:
        result = validate_grounding(candidate, authoritative)
        if result.citation is not None:
            accepted.append(result.citation)
    return accepted


__all__ = [
    "EMPTY_ANSWER",
    "GROUNDING_FIELDS",
    "AuthoritativeChunk",
    "GroundedCitation",
    "GroundingIssue",
    "GroundingResult",
    "QueryMode",
    "build_citation",
    "citation_label",
    "filter_grounded_citations",
    "synthesize_extractive_answer",
    "validate_grounding",
]
