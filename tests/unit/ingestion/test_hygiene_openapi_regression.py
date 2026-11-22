from __future__ import annotations

import importlib.util
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = PROJECT_ROOT / "tools" / "scripts" / "check-hygiene.py"
_SPEC = importlib.util.spec_from_file_location("check_hygiene_f02", _SCRIPT)
assert _SPEC is not None and _SPEC.loader is not None
_HYGIENE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_HYGIENE)
find_content_issues = _HYGIENE.find_content_issues


OPENAPI_PATH = "docs/architecture/openapi-v1.json"
VALID_POINTER = "#" + chr(47) + "components" + chr(47) + "schemas" + chr(47) + "Document"
WINDOWS_PATH = "C:" + chr(92) + "Users" + chr(92) + "sample" + chr(92) + "document.pdf"


def test_openapi_pointer_exception_allows_valid_local_reference() -> None:
    content = '{"$ref": ' + repr(VALID_POINTER) + "}"

    assert find_content_issues(content, OPENAPI_PATH) == []


def test_openapi_pointer_exception_still_detects_host_path_in_same_artifact() -> None:
    content = '{"$ref": ' + repr(VALID_POINTER) + ', "description": ' + repr(WINDOWS_PATH) + "}"

    assert "host path" in find_content_issues(content, OPENAPI_PATH)
