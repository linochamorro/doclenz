# IMP20-T01 — Cierre del Architect — Backend, contratos, empaquetador e instalador

- **Bloque:** `P-05-IMP20` · **Tarea:** `IMP20-T01` · **Riesgo:** 3
- **Base:** `cae28c4` · **Commits:** `270ee3d` (T01), `152fe5f` (Loop 1 VERSION), `3381cea` (Loop 2 Auditor)
- **Fecha:** `2026-12-14` · **P4 = 0** · **Dictamen:** **`PASSED`**

## Resultado
- **`CA-01`:** `DELETE /api/v1/settings/backups/{filename}` (`operation_id=delete_backup`) con `require_admin`, CSRF, `resolve_backup_artifact` bajo `storage._lock`; `204`; `422 INVALID_BACKUP_NAME` (incluye `.pre-restore-*`, traversal y separadores), `404 BACKUP_NOT_FOUND`, `503 STORAGE_UNAVAILABLE`, `500 BACKUP_DELETE_FAILED`; nunca expone rutas ni `str(exc)`.
- **`CA-02`:** `VERSION` `1.0.0` sincronizado con `backend/pyproject.toml`, `backend/uv.lock` y `backend/app/core/version.py`; CORS y `guard_cookie_mutations` aceptan `http://127.0.0.1:8000` y `http://localhost:8000` (además de 5173; parser de orígenes por comas); `main.py` sirve `frontend/dist` (o `DOCLENZ_FRONTEND_DIST`) con assets confinados (`resolve` + `is_relative_to`, rechazo de `..`, `%2e%2e`, backslash, NUL) y fallback SPA GET/HEAD por middleware sin interceptar `/api`, `/api/*`, `/docs`, `/redoc` ni `/openapi.json`.
- **`CA-03`:** `tools/scripts/build-release.py` genera en `dist-releases/` (ignorado por Git) `doclenz-update-v<VER>.zip` (whitelist exacta, `manifest.json` con SHA-256/tamaño reales, `VERSION` sellado con `--version`, guardia de prohibidos, salida atómica) y `doclenz-installer-v<VER>.zip` (scripts + README + payload idéntico). `tools/dist/` contiene `Instalar-DocLenz.bat`, `install-doclenz.ps1` (selector gráfico, payload verificado SHA-256, uv/Python 3.12 local, `.venv` aislado, `.env` con secreto aleatorio, migraciones, lanzador y accesos directos), `Iniciar-DocLenz.bat` (uvicorn `127.0.0.1:8000` + navegador) y `apply-update.ps1` (espera al servidor, aplica/revierte, `uv sync`, migraciones, limpia staging, relanza).
- **`CA-04`:** `backend/app/modules/settings/updater.py` + `GET settings/update/status`, `POST settings/update/inspect`, `POST settings/update/apply`: `require_admin` + CSRF; límites 150 MB/400 MB; anti zip-slip/zip-bomb; manifiesto exacto; `VERSION` obligatorio y coincidente con el manifiesto; `files` no vacío; SHA-256/tamaño reales; whitelist y bloqueo de rutas protegidas; `confirm=True`; respaldo preventivo `create_local_backup` + copia `.env`; staging confinado; rollback de archivos ante error de copia/migración; `data/`, `.env`, `.backups/`, usuarios y comprobantes intactos; modo gestionado con `Popen(shell=False)` y cierre del servidor.
- **Contratos:** `docs/architecture/openapi-v1.json`, `contracts-manifest.json` y `schema.ts` regenerados: **0 drift**, guardia **4/4**, **48 `operationId`** únicos.

## TDD y loops
- **Base:** RED `81 failed, 1 passed` → GREEN focal; 88 pruebas IMP20 backend (2 skips reales de symlink en Windows).
- **Loop 1 (`152fe5f`):** `--version` no se reflejaba en el `VERSION` empaquetado; ahora se sella y el manifiesto usa su hash real.
- **Loop 2 (`3381cea`, Auditor):** `M01` junctions/reparse en `build-release` (recorrido `os.scandir` + rechazo), `L01` coherencia `VERSION`↔manifiesto y `files` no vacío, `L03` sin `DOCLENZ_JWT_SECRET`, `L04` detección de repo de desarrollo en ancestros, `I02` reverificación SHA-256 del payload en `apply-update.ps1`.
- **Calidad final:** backend **1076 + 1076** (+5 skipped: 3 preexistentes + 2 symlink locales); `ruff`/`mypy --strict` (99) 0; `uv lock --check` OK; `uv audit` 0; higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L02` LOW: descarga de `uv` desde `latest` sin versión fija/checksum (endurecer antes de publicar instalador).
- `I02` INFO: tests de symlink omitidos en Windows sin permisos; se ejecutan en CI Linux.
- Pruebas estáticas de scripts PowerShell (parser + contratos); no se ejecutó el instalador interactivo completo con descarga real de uv/Python.

- Architect: `architect` (OpenCode Harness) · `2026-12-14`
