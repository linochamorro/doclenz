"""IMP6/CA-02..05: contratos OpenAPI de import-batch, búsqueda y exportación."""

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


def test_import_batch_path_and_response_contract() -> None:
    operation = SCHEMA["paths"]["/api/v1/documents/import-batch"]["post"]
    reference = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    name = reference.rsplit("/", 1)[-1]
    properties = SCHEMA["components"]["schemas"][name]["properties"]

    assert operation["operationId"] == "import_batch_api_v1_documents_import_batch_post"
    assert {
        "imported",
        "total_found",
        "imported_documents",
        "skipped",
        "failed",
        "imported_items",
        "batch_id",
        "document_ids",
    } <= set(properties)


def test_import_folder_route_remains_available() -> None:
    assert "/api/v1/documents/import-folder" in SCHEMA["paths"]


def test_search_request_and_result_contracts() -> None:
    schemas = SCHEMA["components"]["schemas"]
    request_properties = schemas["SearchRequest"]["properties"]
    result_properties = schemas["SearchResult"]["properties"]

    assert "amount_min" in request_properties
    assert "amount_max" in request_properties
    assert "date_eq" in request_properties
    assert "receipt" in result_properties


def test_export_xlsx_contract() -> None:
    operation = SCHEMA["paths"]["/api/v1/receipts/export.xlsx"]["get"]

    assert operation["operationId"] == "export_receipts_xlsx_api_v1_receipts_export_xlsx_get"
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in (
        operation["responses"]["200"]["content"]
    )
    parameters = {item["name"] for item in operation.get("parameters", [])}
    assert {"receipt_type", "date_from", "date_to", "amount_min", "amount_max", "q"} <= (
        parameters
    )


def test_operation_ids_remain_unique() -> None:
    operation_ids = [
        operation.get("operationId")
        for operation in _operations()
        if operation.get("operationId")
    ]

    assert len(operation_ids) == len(set(operation_ids))
