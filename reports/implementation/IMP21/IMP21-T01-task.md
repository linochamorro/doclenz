# IMP21-T01 — Developer: `PATCH api/v1/auth/me`, contratos y versión 1.0.1

- **Paquete:** `docs/sdd/packages/P-05-IMP21-profile-edit-and-v1-0-1-update.md`
- **Base:** `db64891` · **Riesgo:** 3 · **Fecha:** `2026-12-15`
- **Ámbito exclusivo:** `backend/app/modules/auth/{schemas.py,routes.py}`, `backend/tests` implícito (no existe), `tests/integration/`, `tests/unit/`, `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `README.md` (solo referencias de versión actual), `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (solo generado), `reports/implementation/IMP21/IMP21-T01-*` y `reports/implementation/IMP21/evidence/IMP21-T01-*`.
- **No tocar:** `frontend/src/` (salvo `schema.ts` generado), `tests/frontend/`, `tests/e2e/`, `docs/architecture/04-api-and-component-contract.md`, `docs/sdd/`, `STATE.md`, `temporary/`, `tests/.tmp/`, `dist-releases/`, `.agents/`.

## CA-01 — Backend `PATCH /api/v1/auth/me`
1. **`ProfileUpdate`** en `backend/app/modules/auth/schemas.py` con `extra="forbid"`:
   - `display_name`: texto normalizado (`.strip()`), obligatorio si se envía, 1..120; rechaza solo espacios; explícitamente `null` → error controlado (no romper NOT NULL).
   - `username`: normalizado (`.strip()`), 3..64, sin espacios, caracteres válidos (p. ej. `^[A-Za-z0-9][A-Za-z0-9._-]*$`); mismas reglas en frontend.
   - `email`: opcional; `""`/solo espacios se normaliza a `None` (permite borrar); si tiene valor validar formato básico (`^[^@\s]+@[^@\s]+\.[^@\s]+$`) y máx 254; `None` explícito limpia.
   - Payload vacío `{}` (sin campos) → ruta `422 {"code":"EMPTY_UPDATE"}`. Campos prohibidos (`role`, `is_active`, `password_hash`, `session_version`, `id`, etc.) → `422` por `extra="forbid"` sin mutar nada.
2. **Ruta** `@router.patch("/me", response_model=UserResponse, operation_id=...)` en `backend/app/modules/auth/routes.py`:
   - Dependencias `current_user`, `database_session`, `request_settings`; `require_cookie_write_origin(request, settings)` (CSRF con cookie).
   - Aplicar solo cambios enviados; `display_name`/`username` nunca a `None`.
   - **Unicidad:** si cambia `username`, detectar duplicado **case-insensitive** (`func.lower(User.username) == username.lower()` excluyendo al propio usuario) y capturar también `IntegrityError`; `409 {"code":"USERNAME_TAKEN"}` sin filtrar datos de otros usuarios. Si cambia `email` no nulo, detectar duplicado (case-insensitive) / `IntegrityError` → `409 {"code":"EMAIL_TAKEN"}`; `None`/vacío permitido. Definir `operation_id` único (`update_me` o `update_profile`, no usado).
   - No cambiar `role`, `is_active`, `password_hash`, `session_version`; no invalidar la sesión (`sub` = `user.id`); no incrementar `session_version`. `commit` + `refresh` y devolver `UserResponse`.
   - 401 sin sesión; 403 CSRF si cookie sin Origin permitido; errores estables sin rutas/`str(exc)`.
3. **Pruebas TDD RED→GREEN** en `tests/integration/` (nuevo `test_imp21_profile_api.py` o ampliación de auth) con `client` real de auth:
   - `admin` y `user` editan su propio `display_name`, `username`, `email` (200, respuesta y `GET api/v1/auth/me` actualizados); recorte de espacios; `email=""` y `email=null` → `null`; email válido; username propio sin cambio permitido.
   - Validaciones 422: payload vacío `{}` → `EMPTY_UPDATE`; solo espacios en `display_name`; >120; `username` <3, >64, con espacio o carácter inválido; email inválido; `null` en `display_name`/`username`.
   - Seguridad/escalada: `role:"admin"`, `is_active:false`, `password_hash`, `session_version`, `id` → 422 y usuario/DB intactos (`user` sigue `role=user`, activo).
   - Duplicados: `user` intenta `username:"admin"` o `"ADMIN"` → 409 `USERNAME_TAKEN` sin datos de terceros; mismo `email` de otro → 409 `EMAIL_TAKEN`; sin cambios parciales.
   - CSRF/RBAC: sin sesión 401; con cookie y sin `Origin` → 403; con cookie y `Origin` permitido (`http://127.0.0.1:5173` o `:8000`) → 200.
   - Sesión intacta: token/emitido antes del cambio sigue sirviendo `GET api/v1/auth/me` con datos nuevos y `session_version` igual; login con usuario anterior falla 401 y con el nuevo funciona.
4. **Contratos:** `uv run --project backend python tools/scripts/export-contracts.py`; `--check` 0 drift, guardia 4/4, **49 `operationId`** únicos (48 + nuevo); `ProfileUpdate` presente en `openapi-v1.json` y `schema.ts`.

## CA-03 — Versión 1.0.1
- `VERSION` → `1.0.1`; `backend/pyproject.toml` → `version = "1.0.1"`; `backend/uv.lock` sincronizado (`uv lock --check` = 0); `frontend/package.json` → `"version": "1.0.1"`.
- `README.md`: actualiza solo las referencias a la versión vigente/paquetes actuales (`1.0.0` → `1.0.1`) manteniendo 0 enlaces rotos y 0 términos retirados; no toques contenido funcional.
- No generar `dist-releases/` todavía (lo hace Architect en `IMP21-T03`); no tocar `tests/e2e` (Tester adaptará la prueba de producción a `1.0.1`/`1.0.2` si aplica). Ajusta tests backend si algún literal `1.0.0` dependía de `VERSION` (no `tests/e2e`).

## Verificación exigida
- TDD RED→GREEN real (guarda salida fallando antes del producto); suites backend canónico e invertido completas; `ruff`, `mypy --strict`, `uv lock --check`, `uv audit`, `export-contracts --check`, guardia 4/4; `check-hygiene.py=0`; `Test-Path temporary == False`; sin `tests/.tmp` al terminar; sin commit/push.
- Evidencias normalizadas (sin rutas del host) `reports/implementation/IMP21/evidence/IMP21-T01-*` y reporte `reports/implementation/IMP21/IMP21-T01-developer.md` con RED/GREEN, matrices y resultados.

Responde con: estado, archivos, RED/GREEN, suites/estáticos/contratos (49 operationId), higiene y riesgos.
