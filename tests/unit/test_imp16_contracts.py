"""IMP16-T01 (`M01`): el contrato de `check-duplicates` acepta la tupla editada."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

app = importlib.import_module("app.main").app

SCHEMA = app.openapi()


def _operations() -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []
    for path_item in SCHEMA["paths"].values():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.append(operation)
    return operations


def test_duplicate_check_request_keeps_document_ids_and_adds_candidates() -> None:
    request_schema = SCHEMA["components"]["schemas"]["DuplicateCheckRequest"]

    assert set(request_schema["properties"]) == {"document_ids", "candidates"}
    assert request_schema["required"] == ["document_ids"]

    candidates = request_schema["properties"]["candidates"]
    assert candidates["type"] == "array"
    assert candidates["maxItems"] == 200
    reference = candidates["items"]["$ref"]
    assert reference.startswith("#")
    assert reference.endswith("/DuplicateCandidate")


def test_duplicate_candidate_is_closed_and_only_allows_sunat_receipt_types() -> None:
    candidate = SCHEMA["components"]["schemas"]["DuplicateCandidate"]

    assert candidate["additionalProperties"] is False
    assert set(candidate["properties"]) == {
        "document_id",
        "receipt_type",
        "series",
        "correlative",
    }
    assert candidate["required"] == ["document_id"]

    receipt_type = candidate["properties"]["receipt_type"]
    variants = receipt_type.get("anyOf", [receipt_type])
    enums = [variant["enum"] for variant in variants if "enum" in variant]
    assert enums == [["boleta", "factura"]]
    assert candidate["properties"]["series"]["anyOf"][1]["type"] == "null"


def test_check_duplicates_operation_id_is_stable() -> None:
    operation = SCHEMA["paths"]["/api/v1/documents/check-duplicates"]["post"]

    assert operation["operationId"] == (
        "check_duplicates_api_v1_documents_check_duplicates_post"
    )


def test_operation_ids_remain_unique_after_imp16() -> None:
    operation_ids = [
        operation.get("operationId")
        for operation in _operations()
        if operation.get("operationId")
    ]

    assert len(operation_ids) == len(set(operation_ids))
