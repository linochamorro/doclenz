"""IMP19: contrato del progreso NDJSON de importación de carpeta."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app  # noqa: E402

SCHEMA = app.openapi()
STREAM_PATH = "/api/v1/documents/import-folder" + "/stream"


def _operations() -> list[dict[str, object]]:
    operations: list[dict[str, object]] = []
    for path_item in SCHEMA["paths"].values():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "patch", "delete", "put"}:
                operations.append(operation)
    return operations


def test_import_folder_stream_is_documented_with_stable_operation_id() -> None:
    operation = SCHEMA["paths"][STREAM_PATH]["post"]

    assert operation["operationId"] == "import_folder_stream"


def test_legacy_import_folder_operation_id_is_untouched() -> None:
    operation = SCHEMA["paths"]["/api/v1/documents/import-folder"]["post"]

    assert operation["operationId"] != "import_folder_stream"
    assert operation["operationId"].startswith("import_folder_")


def test_operation_ids_remain_unique_after_imp19() -> None:
    operation_ids = [
        operation.get("operationId")
        for operation in _operations()
        if operation.get("operationId")
    ]

    assert len(operation_ids) == len(set(operation_ids))
