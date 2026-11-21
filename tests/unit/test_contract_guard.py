from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from tools.scripts.contract_integrity import verify_contract_hashes

MANIFEST_PATH = PROJECT_ROOT / "docs" / "architecture" / "contracts-manifest.json"
OPENAPI_PATH = PROJECT_ROOT / "docs" / "architecture" / "openapi-v1.json"
TYPESCRIPT_PATH = PROJECT_ROOT / "frontend" / "src" / "shared" / "api" / "schema.ts"


def _digest_matches(content: bytes, expected_sha256: str) -> bool:
    return hashlib.sha256(content).hexdigest() == expected_sha256


def _manifest_artifact(path: Path) -> tuple[bytes, str]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    relative_path = path.relative_to(PROJECT_ROOT).as_posix()
    expected_sha256 = manifest["artifacts"][relative_path]
    return path.read_bytes(), expected_sha256


def test_current_contract_artifacts_match_manifest() -> None:
    openapi_bytes, openapi_hash = _manifest_artifact(OPENAPI_PATH)
    typescript_bytes, typescript_hash = _manifest_artifact(TYPESCRIPT_PATH)

    manifest_bytes = MANIFEST_PATH.read_bytes()
    verify_contract_hashes(openapi_bytes, typescript_bytes, manifest_bytes)
    assert _digest_matches(openapi_bytes, openapi_hash)
    assert _digest_matches(typescript_bytes, typescript_hash)


def test_guard_rejects_mutated_openapi_bytes() -> None:
    openapi_bytes = OPENAPI_PATH.read_bytes()
    typescript_bytes = TYPESCRIPT_PATH.read_bytes()
    manifest_bytes = MANIFEST_PATH.read_bytes()

    try:
        verify_contract_hashes(openapi_bytes + b"\nmutation", typescript_bytes, manifest_bytes)
    except ValueError:
        return
    raise AssertionError("La guardia aceptó bytes OpenAPI modificados")


def test_guard_rejects_mutated_typescript_bytes() -> None:
    openapi_bytes = OPENAPI_PATH.read_bytes()
    typescript_bytes = TYPESCRIPT_PATH.read_bytes()
    manifest_bytes = MANIFEST_PATH.read_bytes()

    try:
        verify_contract_hashes(openapi_bytes, typescript_bytes + b"\nmutation", manifest_bytes)
    except ValueError:
        return
    raise AssertionError("La guardia aceptó bytes TypeScript modificados")


def test_sha256_is_calculated_from_exact_read_bytes() -> None:
    raw_bytes = OPENAPI_PATH.read_bytes()
    expected_digest = hashlib.sha256(raw_bytes).hexdigest()

    assert _digest_matches(raw_bytes, expected_digest)
