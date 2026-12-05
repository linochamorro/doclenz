"""IMP12-T01: contratos OpenAPI de pick-folder, preview, export y bulk-update."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app  # noqa: E402

SCHEMA = app.openapi()


def _operations() -> list[dict[str, object]]:
    operations: list[dict[str, object]] = []
    for path_item in SCHEMA["paths"].values():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.append(operation)
    return operations


def test_imp12_routes_are_mounted_and_documented() -> None:
    paths = SCHEMA["paths"]

    assert "/api/v1/system/pick-folder" in paths
    assert "/api/v1/documents/import-folder/preview" in paths
    assert "/api/v1/receipts/bulk-update" in paths
    assert "/api/v1/receipts/export.xlsx" in paths


def test_pick_folder_contract_exposes_supported_cancelled_and_path() -> None:
    operation = SCHEMA["paths"]["/api/v1/system/pick-folder"]["post"]
    reference = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    name = reference.rsplit("/", 1)[-1]
    properties = SCHEMA["components"]["schemas"][name]["properties"]

    assert set(properties) == {"supported", "cancelled", "folder_path"}


def test_preview_contract_has_no_server_paths_in_its_response() -> None:
    operation = SCHEMA["paths"]["/api/v1/documents/import-folder/preview"]["post"]
    reference = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    name = reference.rsplit("/", 1)[-1]
    properties = SCHEMA["components"]["schemas"][name]["properties"]

    assert set(properties) == {
        "folder_name",
        "supported_count",
        "ignored_count",
        "files",
        "issues",
    }


def test_export_contract_documents_the_optional_document_ids_parameter() -> None:
    operation = SCHEMA["paths"]["/api/v1/receipts/export.xlsx"]["get"]
    parameters = {item["name"]: item for item in operation.get("parameters", [])}

    assert "document_ids" in parameters
    assert parameters["document_ids"]["in"] == "query"
    assert parameters["document_ids"]["required"] is False


def test_bulk_update_contract_requires_ids_and_common_fields() -> None:
    schemas = SCHEMA["components"]["schemas"]
    request = schemas["BulkUpdateRequest"]
    fields = schemas["BulkUpdateFields"]

    assert set(request["required"]) == {"document_ids", "fields"}
    assert set(fields["properties"]) == {
        "issuer_ruc",
        "issuer_name",
        "issuer_address",
        "payment_method",
        "currency",
        "customer_doc_type",
        "customer_doc_number",
        "customer_name",
        "customer_address",
    }
    assert schemas["BulkUpdateResponse"]["properties"].keys() == {
        "updated_ids",
        "forbidden_ids",
        "not_found_ids",
    }


def test_operation_ids_remain_unique_after_imp12() -> None:
    operation_ids = [
        operation.get("operationId")
        for operation in _operations()
        if operation.get("operationId")
    ]

    assert len(operation_ids) == len(set(operation_ids))
