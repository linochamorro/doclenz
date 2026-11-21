"""Exporta el OpenAPI montado y sus tipos TS de forma reproducible."""

# ruff: noqa: N999 -- nombre del script fijado por el contrato de tarea.

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app

from tools.scripts.contract_integrity import verify_contract_hashes

OPENAPI_REL = "docs/architecture/openapi-v1.json"
TYPES_REL = "frontend/src/shared/api/schema.ts"
MANIFEST_REL = "docs/architecture/contracts-manifest.json"


def _schema_type(schema: dict[str, Any]) -> str:
    if "$ref" in schema:
        prefix = "#" + chr(47) + "components" + chr(47) + "schemas" + chr(47)
        reference = schema["$ref"]
        if not isinstance(reference, str) or not reference.startswith(prefix):
            raise ValueError(f"Referencia OpenAPI no soportada: {reference!r}")
        return f'components["schemas"][{json.dumps(reference.removeprefix(prefix))}]'
    if "const" in schema:
        return json.dumps(schema["const"], ensure_ascii=False)
    if "enum" in schema:
        values = schema["enum"]
        if not isinstance(values, list) or not values:
            raise ValueError("Enum OpenAPI vacío o inválido")
        return " | ".join(json.dumps(value, ensure_ascii=False) for value in values)
    for union_key in ("anyOf", "oneOf"):
        if union_key in schema:
            variants = schema[union_key]
            if not isinstance(variants, list):
                raise ValueError(f"{union_key} debe ser una lista")
            return " | ".join(_schema_type(item) for item in variants)
    if "allOf" in schema:
        variants = schema["allOf"]
        if not isinstance(variants, list):
            raise ValueError("allOf debe ser una lista")
        return " & ".join(_schema_type(item) for item in variants)
    kind = schema.get("type")
    if kind == "array":
        item = schema.get("items")
        if not isinstance(item, dict):
            raise ValueError("Array OpenAPI sin items")
        return f"Array<{_schema_type(item)}>"
    if kind == "object" or "properties" in schema:
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if not isinstance(properties, dict) or not isinstance(required, list):
            raise ValueError("Objeto OpenAPI con properties/required inválidos")
        entries = [
            f"  {json.dumps(name, ensure_ascii=False)}{'?' if name not in required else ''}: {_schema_type(value)};"
            for name, value in properties.items()
        ]
        additional = schema.get("additionalProperties")
        if isinstance(additional, dict):
            entries.append(f"  [key: string]: {_schema_type(additional)};")
        elif additional is True:
            raise ValueError("additionalProperties=true no se representa con tipo seguro")
        elif additional not in (None, False):
            raise ValueError("additionalProperties tiene forma no soportada")
        if not entries:
            return "Record<string, never>"
        return "{\n" + "\n".join(entries) + "\n}"
    primitives = {"string": "string", "integer": "number", "number": "number", "boolean": "boolean", "null": "null"}
    if kind in primitives:
        return primitives[kind]
    if kind is None and set(schema).issubset({"title", "description", "default", "examples", "deprecated", "readOnly", "writeOnly"}):
        return "unknown"
    raise ValueError(f"Tipo de schema OpenAPI no soportado: {kind!r}")


def render_typescript(openapi: dict[str, Any]) -> bytes:
    schemas = openapi.get("components", {}).get("schemas", {})
    if not isinstance(schemas, dict):
        raise TypeError("components.schemas no es un objeto")
    lines = ["// Generado por tools/scripts/export-contracts.py; no editar manualmente.", "", "export interface components {", "  schemas: {"]
    for name, schema in sorted(schemas.items()):
        if not isinstance(schema, dict):
            raise TypeError(f"Schema inválido: {name}")
        rendered = _schema_type(schema)
        if rendered.startswith("{\n"):
            indented = "\n".join("    " + line for line in rendered.splitlines())
            lines.append(f"    {json.dumps(name)}: {indented};")
        else:
            lines.append(f"    {json.dumps(name)}: {rendered};")
    lines.extend(["  };", "}", ""])
    return "\n".join(lines).encode("utf-8")


def render_openapi() -> bytes:
    return (json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _manifest(openapi_bytes: bytes, typescript_bytes: bytes) -> bytes:
    content = {
        "algorithm": "sha256",
        "artifacts": {
            OPENAPI_REL: hashlib.sha256(openapi_bytes).hexdigest(),
            TYPES_REL: hashlib.sha256(typescript_bytes).hexdigest(),
        },
        "generator": "tools/scripts/export-contracts.py",
    }
    return (json.dumps(content, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="falla si los artefactos en disco tienen drift")
    args = parser.parse_args()
    openapi_bytes = render_openapi()
    typescript_bytes = render_typescript(json.loads(openapi_bytes))
    manifest_bytes = _manifest(openapi_bytes, typescript_bytes)
    paths = {OPENAPI_REL: openapi_bytes, TYPES_REL: typescript_bytes, MANIFEST_REL: manifest_bytes}
    if args.check:
        for relative_path, expected in paths.items():
            actual = (PROJECT_ROOT / relative_path).read_bytes()
            if actual != expected:
                raise SystemExit(f"Drift detectado: {relative_path}")
        verify_contract_hashes(
            (PROJECT_ROOT / OPENAPI_REL).read_bytes(),
            (PROJECT_ROOT / TYPES_REL).read_bytes(),
            (PROJECT_ROOT / MANIFEST_REL).read_bytes(),
        )
        print("Contratos sincronizados y hashes válidos")
        return 0
    for relative_path, content in paths.items():
        (PROJECT_ROOT / relative_path).write_bytes(content)
    verify_contract_hashes(openapi_bytes, typescript_bytes, manifest_bytes)
    print("Contratos exportados y hashes validados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
