"""IMP13-T01 (CA-03): contrato OpenAPI de respaldo y recuperación."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

app = importlib.import_module("app.main").app

SCHEMA = app.openapi()


def _resolve(schema: dict[str, Any]) -> dict[str, Any]:
    reference = schema.get("$ref")
    if not isinstance(reference, str):
        return schema
    name = reference.rsplit("/", 1)[-1]
    return SCHEMA["components"]["schemas"][name]


def _operations() -> list[dict[str, Any]]:
    operations: list[dict[str, Any]] = []
    for path_item in SCHEMA["paths"].values():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.append(operation)
    return operations


def test_backup_list_download_and_restore_routes_are_documented() -> None:
    paths = SCHEMA["paths"]

    assert "/api/v1/settings/backups" in paths
    assert "/api/v1/settings/backups/{filename}/download" in paths
    assert "/api/v1/settings/restore" in paths


def test_backup_list_contract_exposes_filename_created_at_and_size() -> None:
    operation = SCHEMA["paths"]["/api/v1/settings/backups"]["get"]
    response_schema = _resolve(
        operation["responses"]["200"]["content"]["application/json"]["schema"]
    )
    artifact_schema = _resolve(response_schema["properties"]["backups"]["items"])

    assert set(response_schema["properties"]) == {"backups"}
    assert set(artifact_schema["properties"]) == {"filename", "created_at", "size_bytes"}


def test_restore_contract_documents_file_or_backup_name_and_the_summary() -> None:
    operation = SCHEMA["paths"]["/api/v1/settings/restore"]["post"]
    body_schema = _resolve(
        operation["requestBody"]["content"]["multipart/form-data"]["schema"]
    )
    response_schema = _resolve(
        operation["responses"]["200"]["content"]["application/json"]["schema"]
    )

    assert set(body_schema["properties"]) == {"file", "backup_name"}
    assert set(response_schema["properties"]) == {
        "restored_documents",
        "restored_receipts",
        "pre_restore_backup",
    }


def test_imp13_operation_ids_remain_unique() -> None:
    operation_ids = [
        operation.get("operationId")
        for operation in _operations()
        if operation.get("operationId")
    ]

    assert len(operation_ids) == len(set(operation_ids))
