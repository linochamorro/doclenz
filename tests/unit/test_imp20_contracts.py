"""IMP20-T01: contratos OpenAPI estables de respaldos y actualización."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app

BACKUP_DELETE_PATH = "/api/v1/settings/backups/{filename}"
UPDATE_STATUS_PATH = "/api/v1/settings/update/status"
UPDATE_INSPECT_PATH = "/api/v1/settings/update/inspect"
UPDATE_APPLY_PATH = "/api/v1/settings/update/apply"


def _operations() -> list[tuple[str, str, dict[str, object]]]:
    schema = app.openapi()
    operations: list[tuple[str, str, dict[str, object]]] = []
    for path, path_item in schema["paths"].items():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.append((path, method.lower(), operation))
    return operations


def test_imp20_operations_have_stable_operation_ids() -> None:
    schema = app.openapi()
    expected = {
        (BACKUP_DELETE_PATH, "delete"): "delete_backup",
        (UPDATE_STATUS_PATH, "get"): "get_update_status",
        (UPDATE_INSPECT_PATH, "post"): "inspect_update",
        (UPDATE_APPLY_PATH, "post"): "apply_update",
    }
    for (path, method), operation_id in expected.items():
        assert path in schema["paths"], path
        assert method in schema["paths"][path], (path, method)
        assert schema["paths"][path][method]["operationId"] == operation_id


def test_fully_qualified_operation_ids_match_expected_new_ids() -> None:
    schema = app.openapi()
    for path, method, expected in (
        (BACKUP_DELETE_PATH, "delete", "delete_backup"),
        (UPDATE_STATUS_PATH, "get", "get_update_status"),
        (UPDATE_INSPECT_PATH, "post", "inspect_update"),
        (UPDATE_APPLY_PATH, "post", "apply_update"),
    ):
        assert path in schema["paths"], path
        assert method in schema["paths"][path], (path, method)
        assert schema["paths"][path][method]["operationId"] == expected


def test_operation_ids_remain_unique_and_count_is_49_after_imp21() -> None:
    operation_ids = [
        operation.get("operationId")
        for _, _, operation in _operations()
        if operation.get("operationId")
    ]
    assert len(operation_ids) == len(set(operation_ids))
    assert len(operation_ids) == 49


def test_delete_backup_documents_no_content_and_error_responses() -> None:
    operation = app.openapi()["paths"][BACKUP_DELETE_PATH]["delete"]
    responses = operation["responses"]
    assert "204" in responses
    assert "422" in responses
    assert "401" in responses and "403" in responses


def test_update_inspection_and_status_schemas_are_exported() -> None:
    schemas = app.openapi()["components"]["schemas"]
    expected = {
        "UpdateStatusResponse": {
            "current_version",
            "update_supported",
            "last_update_status",
        },
        "UpdateInspectionResponse": {
            "valid",
            "current_version",
            "target_version",
            "file_count",
            "total_bytes",
            "sha256_verified",
            "is_same_version",
            "is_downgrade",
        },
        "UpdateApplyResponse": {
            "status",
            "previous_version",
            "target_version",
            "backup_created",
            "restart_required",
        },
    }
    for name, required in expected.items():
        assert name in schemas, name
        assert required.issubset(set(schemas[name].get("properties", {})))
        assert required.issubset(set(schemas[name].get("required", [])))
