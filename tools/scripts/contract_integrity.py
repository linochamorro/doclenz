"""Validación compartida de integridad para artefactos del contrato v1."""

from __future__ import annotations

import hashlib
import json
from typing import Any

OPENAPI_PATH = "docs/architecture/openapi-v1.json"
TYPESCRIPT_PATH = "frontend/src/shared/api/schema.ts"


def verify_contract_hashes(
    openapi_bytes: bytes,
    typescript_bytes: bytes,
    manifest_bytes: bytes,
) -> None:
    """Lanza ValueError si el manifiesto no corresponde a los bytes recibidos."""
    manifest: Any = json.loads(manifest_bytes)
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise TypeError("El manifiesto no contiene el mapa de artefactos")

    for path, content in (
        (OPENAPI_PATH, openapi_bytes),
        (TYPESCRIPT_PATH, typescript_bytes),
    ):
        expected = artifacts.get(path)
        actual = hashlib.sha256(content).hexdigest()
        if not isinstance(expected, str) or actual != expected:
            raise ValueError(f"Hash de contrato no coincide: {path}")
