"""M10: una sola ruta DELETE canónica y `operation_id` sin duplicados."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app  # noqa: E402


def _operations() -> list[tuple[str, str, dict[str, object]]]:
    schema = app.openapi()
    operations: list[tuple[str, str, dict[str, object]]] = []
    for path, path_item in schema["paths"].items():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.append((path, method.lower(), operation))
    return operations


def test_exactly_one_delete_document_route_is_registered() -> None:
    deletes = [
        (path, operation)
        for path, method, operation in _operations()
        if method == "delete" and path == "/api/v1/documents/{document_id}"
    ]

    assert len(deletes) == 1


def test_operation_ids_are_unique_across_the_v1_api() -> None:
    operation_ids = [
        operation.get("operationId")
        for _, _, operation in _operations()
        if operation.get("operationId")
    ]

    assert len(operation_ids) == len(set(operation_ids))


def test_contracts_duplicate_router_is_removed() -> None:
    assert importlib.util.find_spec("app.modules.contracts.routes") is None


def test_openapi_documents_the_canonical_delete_once() -> None:
    schema = app.openapi()
    path_item = schema["paths"]["/api/v1/documents/{document_id}"]

    assert "delete" in path_item
    assert path_item["delete"]["operationId"].startswith("delete_document")
