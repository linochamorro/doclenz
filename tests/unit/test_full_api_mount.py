"""F05-T01 — verificación de la integración global de la API v1 en ``app.main``."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app  # noqa: E402

# Operaciones mínimas exigidas por CA-05 (una por router Montado).
REQUIRED_OPERATIONS: frozenset[tuple[str, str]] = frozenset(
    {
        ("/api/v1/health", "get"),
        ("/api/v1/auth/login", "post"),
        ("/api/v1/auth/logout", "post"),
        ("/api/v1/auth/me", "get"),
        ("/api/v1/users", "get"),
        ("/api/v1/users", "post"),
        ("/api/v1/documents", "post"),
        ("/api/v1/documents/import-folder", "post"),
        ("/api/v1/documents/{document_id}", "delete"),
        ("/api/v1/profiles", "get"),
        ("/api/v1/settings/system", "get"),
        ("/api/v1/search", "post"),
        ("/api/v1/query", "post"),
        ("/api/v1/evals/runs", "get"),
    }
)


def _documented_operations() -> set[tuple[str, str]]:
    operations: set[tuple[str, str]] = set()
    for path, path_item in app.openapi()["paths"].items():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.add((path, method.lower()))
    return operations


def test_main_mounts_every_v1_router() -> None:
    missing = REQUIRED_OPERATIONS - _documented_operations()
    assert not missing, f"Operaciones v1 no montadas: {sorted(missing)}"


def test_main_uses_real_f03_composition() -> None:
    # `create_f03_app()` es el único factory que fija estos tres atributos de estado;
    # su presencia demuestra que la app global no es un esqueleto F01 ni un mock.
    assert app.state.search_embedding_adapter is not None
    assert hasattr(app.state, "llm_transport")
    assert hasattr(app.state, "llm_api_key")
    assert "/api/v1/documents/import-folder" in app.openapi()["paths"]
