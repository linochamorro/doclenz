# IMP21-T01 — Developer: `PATCH api/v1/auth/me`, contratos y versión `1.0.1`

- **Bloque:** `P-05-IMP21` · **Tarea:** `IMP21-T01` · **Riesgo:** 3
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `db64891` · **Fecha:** `2026-12-15` · **P4 = 0 en archivos propios**
- **Estado:** `DONE`

## 1. Archivos modificados (ámbito exclusivo)

- `backend/app/modules/auth/schemas.py`: `ProfileUpdate` (`extra="forbid"`), tipos
  `ProfileDisplayName`, `ProfileUsername` y `ProfileEmail`.
- `backend/app/modules/auth/routes.py`: `PATCH api/v1/auth/me`
  (`operation_id="update_me"`, `response_model=UserResponse`).
- `tests/integration/test_imp21_profile_api.py`: suite nueva (40 casos).
- `tests/unit/test_imp20_production_mode.py`: literal de versión raíz `1.0.1`.
- `tests/unit/test_imp20_contracts.py`: conteo de `operationId` `49` (48 + nuevo).
- `tests/unit/test_imp20_updater.py`: expectativa de fallback `read_app_version`
  alineada a `APP_VERSION` (`1.0.1`).
- `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`
  (solo `"version"`): bump limpio a `1.0.1`.
- `README.md`: solo referencias de versión actual `1.0.0 → 1.0.1` (insignia,
  instalador, comando de empaquetado y nombres de ZIP).
- Contratos regenerados con `tools/scripts/export-contracts.py`:
  `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`,
  `frontend/src/shared/api/schema.ts` (solo generado).
- Este reporte y evidencias `reports/implementation/IMP21/evidence/IMP21-T01-*`.

**Fuera de alcance respetado:** no se tocaron `frontend/src` (salvo `schema.ts`
generado), `tests/frontend`, `tests/e2e`, `docs/architecture/04-api-and-component-contract.md`,
`docs/sdd`, `STATE.md`, `tools`, `dist-releases`, `.agents` ni `temporary/`
(ausente). Durante la ejecución, `IMP21-T02` (Designer) trabajó en paralelo en
`frontend/src`, `tests/frontend` y `docs/architecture/04-api-and-component-contract.md`;
esos cambios ajenos se conservaron intactos. Sin commit ni `git push`.

## 2. `CA-01` — Backend `PATCH api/v1/auth/me`

### `ProfileUpdate` (`backend/app/modules/auth/schemas.py`)

- `model_config = ConfigDict(extra="forbid")` heredado de `StrictSchema`:
  `role`, `is_active`, `password_hash`, `session_version`, `id` y cualquier campo
  desconocido se rechazan con `422` antes de tocar la base.
- `display_name`: normalizado con `.strip()`, longitud 1..120; solo espacios es
  inválido; `null` explícito se rechaza con validador `mode="before"`.
- `username`: normalizado con `.strip()`, longitud 3..64, patrón
  `^[A-Za-z0-9][A-Za-z0-9._-]*$` (sin espacios ni caracteres inválidos); `null`
  explícito se rechaza.
- `email`: opcional; `""` y solo espacios se normalizan a `None` (borra correo);
  `null` explícito también limpia; si tiene valor, `strip` + máximo 254 +
  formato `^[^@\s]+@[^@\s]+\.[^@\s]+$`.

### Ruta `update_me` (`backend/app/modules/auth/routes.py`)

- `@router.patch("/me", response_model=UserResponse, operation_id="update_me")`
  con `current_user`, `database_session`, `request_settings` y
  `require_cookie_write_origin(request, settings)`.
- Payload vacío `{}` → `422 {"error":{"code":"EMPTY_UPDATE"}}`.
- Aplica solo campos presentes (`exclude_unset=True`); `display_name`/`username`
  nunca pasan a `null`.
- Unicidad `username` case-insensitive con pre-check
  `func.lower(User.username) == username.lower()` excluyendo al propio usuario;
  duplicado → `409 {"code":"USERNAME_TAKEN"}`.
- Unicidad `email` no nulo case-insensitive excluyendo al propio usuario;
  duplicado → `409 {"code":"EMAIL_TAKEN"}`. `None`/vacío permitido.
- `IntegrityError` en `commit` (carrera concurrente): `rollback()` y mapeo estable
  por restricción (`USERNAME_TAKEN` / `EMAIL_TAKEN` / `PROFILE_CONFLICT`) sin
  exponer `str(exc)`, rutas ni datos de terceros.
- No modifica `role`, `is_active`, `password_hash` ni `session_version`;
  `commit` + `refresh` y devuelve `UserResponse`. La sesión JWT sigue vigente
  porque `sub` es el `id` del usuario.
- Sin sesión → `401 UNAUTHENTICATED`; con cookie y sin `Origin` permitido →
  `403 ORIGIN_NOT_ALLOWED`; con `Origin` `http://127.0.0.1:5173` o
  `http://127.0.0.1:8000` → `200`.

## 3. `CA-03` — Versión `1.0.1`

- `VERSION` = `1.0.1` (con salto de línea final preservado).
- `backend/pyproject.toml` → `version = "1.0.1"`.
- `backend/uv.lock` sincronizado con `uv lock --project backend --offline`
  (`Updated doclenz-backend v1.0.0 -> v1.0.1`); `uv lock --check` en 0.
- `frontend/package.json` → `"version": "1.0.1"` (sin tocar dependencias ni scripts).
- `README.md`: 6 referencias `1.0.1` (`1.0.0` restantes: 0), 25 enlaces relativos
  verificados con 0 rotos y 0 términos retirados (`consulta`, `perfil`,
  `proveedor`, `LLM`, `Perfiles`).
- No se ejecutó `build-release.py` ni se generó `dist-releases/` (corresponde a
  `IMP21-T03`). No se tocaron `tests/e2e`.

## 4. Contratos (`export-contracts.py`)

- `docs/architecture/openapi-v1.json`: nueva operación
  `PATCH api/v1/auth/me` con `operationId="update_me"` y schema `ProfileUpdate`
  (`additionalProperties: false`, propiedades `display_name`, `username`, `email`).
- `frontend/src/shared/api/schema.ts`: `ProfileUpdate` generado.
- `docs/architecture/contracts-manifest.json`: hashes SHA-256 actualizados.
- `export-contracts.py --check` → 0 drift.
- Guardia de integridad `test_contract_guard.py` → 4/4.
- `operationId` únicos: **49/49** (48 previos + `update_me`).

## 5. TDD RED → GREEN

- **RED real (`IMP21-T01-red.txt`):** ejecución focal de
  `tests/integration/test_imp21_profile_api.py` antes del producto:
  `38 failed, 2 passed` (los 2 casos de CSRF cookie sin Origin/Origin no
  confiable ya fallaban cerrados por el middleware; el resto de comportamiento
  falló por ausencia de `PATCH api/v1/auth/me`/`ProfileUpdate`/contratos).
- **GREEN focal (`IMP21-T01-green.txt`):** `40 passed` en
  `tests/integration/test_imp21_profile_api.py`.
- **REFACTOR:** helpers `_login`, `_auth`, `_me` y `_db_snapshot` para verificar
  respuesta y estado persistido; prueba de carrera `IntegrityError` simulando
  el pre-check ausente con `monkeypatch` sobre `Session.scalar` para comprobar
  `rollback` y mapeo estable.

### Matriz de pruebas nuevas (40 casos)

| Criterio / bloque | Casos | Detalle |
|---|---:|---|
| `admin` y `user` editan perfil propio | 2 | recorte de espacios, respuesta y `GET api/v1/auth/me`, rol/estado/hash intactos |
| Propio username sin cambio, correo válido, `""`/espacios/`null` limpian | 1 | `""`, solo espacios, `null`, correo propio repetido |
| Validaciones `422` | 15 | `display_name` vacío/solo espacios/`>120`/`null`; `username` `<3`/`>64`/espacio/`@`/inicio inválido/`!`/`null`; `email` inválido/`>254` |
| Payload vacío `{}` → `EMPTY_UPDATE` | 1 | cuerpo exacto `{"error":{"code":"EMPTY_UPDATE"}}` y DB intacta |
| Mass-assignment `user` (`role`, `is_active`, `password_hash`, `session_version`, `id`, `preferred_theme`, `email_verified`) | 7 | `422`, sin cambios parciales en respuesta ni DB; sigue `role=user` activo |
| Admin no cambia rol ni `is_active` propios | 3 | `422`, DB intacta |
| `USERNAME_TAKEN` case-insensitive | 1 | `admin`, `ADMIN`, `AdMiN` con espacios; `409` sin fuga de datos de terceros |
| `EMAIL_TAKEN` case-insensitive | 1 | correo de otro usuario en minúsculas/mayúsculas/espacios; `409` sin cambios parciales |
| `IntegrityError` username/email | 2 | `409` estable, rollback y DB intacta |
| Autenticación/CSRF | 5 | 401 sin sesión; 403 cookie sin Origin y Origin no confiable; 200 con Origin `:5173` y `:8000` |
| Sesión intacta al cambiar username | 1 | token previo sigue en `GET api/v1/auth/me` con datos nuevos, `session_version=0`, login viejo 401 y nuevo 200 |
| Contrato exportado | 1 | `update_me`, `ProfileUpdate`, 49 ids únicos y `schema.ts` |

Aritmética: `2 + 1 + 15 + 1 + 7 + 3 + 1 + 1 + 2 + 5 + 1 + 1 = 40`.

## 6. Suites y verificaciones

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **1121 passed, 5 skipped, 0 failed** (`578.80 s`) | `IMP21-T01-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **1121 passed, 5 skipped, 0 failed** (`601.44 s`) | `IMP21-T01-backend.txt` |
| GREEN focal `test_imp21_profile_api.py` | **40 passed** | `IMP21-T01-green.txt` |
| Focal tocados IMP20 + IMP21 | **101 passed** | ejecución previa al cierre (ver §7 D03) |
| `ruff check backend/app tools/scripts` | 0 (`All checks passed!`) | `IMP21-T01-quality.txt` |
| `ruff check` (backend cwd: `app`, test nuevo) | 0 (`All checks passed!`) | `IMP21-T01-quality.txt` |
| `mypy --strict backend/app tools/scripts` | 0 en 99 archivos | `IMP21-T01-quality.txt` |
| `export-contracts.py --check` | 0 drift | `IMP21-T01-quality.txt` |
| Guardia + contratos + rutas + versión + perfil | **66 passed** (guardia 4/4) | `IMP21-T01-quality.txt` |
| `operationId` únicos | **49/49** (`update_me`, `ProfileUpdate`) | `IMP21-T01-quality.txt` |
| `uv lock --check` | OK (76 paquetes) | `IMP21-T01-quality.txt` |
| `uv audit --project backend` | 0 vulnerabilidades (75 paquetes) | `IMP21-T01-quality.txt` |
| README `1.0.1` | 0 refs `1.0.0`, 25 enlaces relativos, 0 rotos, 0 términos retirados | `IMP21-T01-quality.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** | `IMP21-T01-hygiene.txt` |
| `temporary/` y `tests/.tmp/` | ausentes al cierre | `IMP21-T01-hygiene.txt` |

## 7. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `D01` | MEDIA | Tests backend existentes fallaban al subir versión y agregar operación: `test_imp20_production_mode` esperaba raíz `1.0.0`; `test_imp20_contracts` esperaba 48 ids; `test_imp20_updater` esperaba fallback `1.0.0`. | Literales de versión/conteo acoplados a `VERSION`/`APP_VERSION` y al total de `operationId`. | Actualizados a `1.0.1` y `49`; fallback de `read_app_version` alineado a `1.0.1`. | Focal 101 passed y suites completas 1121+1121 passed. | `IMP21-T01-quality.txt`, `IMP21-T01-backend.txt` |
| `D02` | BAJA | El primer intento de suite completa terminó con errores de fixture por desaparición de `tests/.tmp/pytest-imp21-canonical` a mitad de ejecución. | Otro agente paralelo (`IMP21-T02`) eliminó `tests/.tmp` durante la corrida compartida; además `tests/.tmp` debe existir como padre del `--basetemp`. | Se recreó `tests/.tmp` y se repitieron canónica e invertida completas sin interferencia; se elimina `tests/.tmp` al cierre. | Canónica 1121 passed/5 skipped e invertida 1121 passed/5 skipped. | `IMP21-T01-backend.txt` |
| `D03` | BAJA | `ruff` con la configuración por defecto desde la raíz reporta hallazgos preexistentes en archivos ajenos y desacuerda el orden de imports de `alembic` con la configuración de `backend/pyproject.toml`. | Doble configuración de lint según directorio de ejecución; deuda preexistente fuera del ámbito. | Código productivo y test nuevo verificados con 0 hallazgos bajo las invocaciones documentadas; no se modificaron archivos ajenos para corregir deuda preexistente. | `ruff` 0 en `backend/app`, `tools/scripts` y test nuevo con config de backend. | `IMP21-T01-quality.txt` |

Sin bloqueos ni `NEEDS_CONTEXT`. Sin `G-10` (ningún riesgo aceptado). `G-12`
sigue cerrado: sin remoto, sin `git push`, sin commit.

## 8. Riesgos y límites / handoff

- **Riesgo residual:** la unicidad case-insensitive se apoya en pre-check y en
  `IntegrityError` para carreras; PostgreSQL en CI mantiene las mismas
  restricciones `UNIQUE` y el mapeo por mensaje cubre `users_username_key` /
  `users_email_key` (SQLite cubre `users.username` / `users.email`). No se añadió
  índice funcional `lower(username)` por no requerir migración en este paquete.
- **Sin verificación manual de UI:** `IMP21-T02` (Designer/Developer frontend)
  consume `PATCH api/v1/auth/me` y `ProfileUpdate` generados; el contrato está
  disponible en `schema.ts`.
- **Empaquetado pendiente:** `IMP21-T03` debe ejecutar
  `uv run --project backend python tools/scripts/build-release.py --version 1.0.1`
  y adaptar `tests/e2e` si fija `1.0.0` en la prueba de producción/actualización.
- **Higiene:** evidencias normalizadas con `tests/_evidence.py`; sin rutas del
  host ni secretos; `temporary/` ausente; `tests/.tmp/` eliminado al cerrar;
  `dist-releases/` no tocado.

## 9. Evidencias

En `reports/implementation/IMP21/evidence/`:

- `IMP21-T01-red.txt` — RED real focal antes del producto (`38 failed, 2 passed`).
- `IMP21-T01-green.txt` — GREEN focal final (`40 passed`).
- `IMP21-T01-backend.txt` — suites completas canónica e invertida
  (`1121 passed, 5 skipped` en ambos órdenes), normalizadas.
- `IMP21-T01-quality.txt` — `ruff`, `mypy --strict`, `export-contracts.py --check`,
  guardia/contratos/rutas/versión/perfil (`66 passed`), resumen OpenAPI
  (`49/49`, `update_me`, `ProfileUpdate`), `uv lock --check`, `uv audit` y
  verificación de `README.md`.
- `IMP21-T01-hygiene.txt` — `check-hygiene.py = 0`, ausencia de `temporary/`
  y `tests/.tmp/`.
