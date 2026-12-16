# IMP21-T01 — Cierre del Architect — `PATCH api/v1/auth/me`, contratos y versión 1.0.1

- **Bloque:** `P-05-IMP21` · **Tarea:** `IMP21-T01` · **Riesgo:** 3
- **Base:** `db64891` · **Commit:** `ff1105d` · **Fecha:** `2026-12-15` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **`CA-01`:**
  - `ProfileUpdate` (`extra="forbid"`) con `display_name` (strip 1..120; `null` explícito rechazado), `username` (strip 3..64, patrón `^[A-Za-z0-9][A-Za-z0-9._-]*$`, `null` rechazado) y `email` (opcional, máx 254, `""`/espacios normalizado a `None`, `null` permite borrar, formato `^[^@\s]+@[^@\s]+\.[^@\s]+$`).
  - `PATCH /api/v1/auth/me` (`operation_id="update_me"`): `current_user` + `require_cookie_write_origin`; payload vacío `{}` → `422 EMPTY_UPDATE`; campos extra (`role`, `is_active`, `password_hash`, `session_version`, `id`, etc.) → `422` sin mutar; unicidad case-insensitive de `username` y `email` con pre-check + captura de `IntegrityError`/rollback → `409 USERNAME_TAKEN` / `409 EMAIL_TAKEN` sin filtrar datos de terceros ni `str(exc)`; nunca modifica `role`/`is_active`/`password_hash`/`session_version`; devuelve `UserResponse` y **mantiene la sesión JWT vigente** tras cambiar `username` (login posterior con usuario nuevo OK, con el anterior 401).
  - 40 pruebas nuevas en `tests/integration/test_imp21_profile_api.py`: admin y user editando, borrado de correo, validaciones, mass-assignment, duplicados, 401/403 CSRF, `Origin` permitido 5173/8000, sesión intacta y login posterior.
- **Contratos:** `openapi-v1.json`, `contracts-manifest.json` y `schema.ts` regenerados con `ProfileUpdate` y `update_me`: **0 drift**, guardia **4/4**, **49 `operationId`** únicos.
- **`CA-03` base:** `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` OK) y `frontend/package.json` en **1.0.1**; `README.md` con referencias de versión actual actualizadas (25 enlaces relativos, 0 rotos, 0 términos retirados).

## TDD y verificación
- RED real `38 failed, 2 passed` → GREEN focal **40 passed**; suites backend canónica e invertida **1121 passed, 5 skipped**; `ruff` 0; `mypy --strict` 0 (99 archivos); `uv audit` 0; higiene 0.

## Residuales
- INFO: no hay migración de índice funcional para unicidad case-insensitive de username/email; se resuelve con pre-check + `IntegrityError` (deuda futura, sin impacto funcional en este bloque).

- Architect: `architect` (OpenCode Harness) · `2026-12-15`
