# `P-05-IMP20` — Auditoría independiente (estática + reproducción)

- **Bloque:** `P-05-IMP20` · **Tarea:** `IMP20-T03` (auditoría) · **Auditor:** independiente.
- **Base:** `cae28c4` · **HEAD auditado:** `152fe5f` (`270ee3d` T01, `163fd3b` T02, `152fe5f` loop `VERSION`).
- **Fecha:** `2026-12-14` · **Modo:** solo lectura + reporte/evidencias en `reports/audits/IMP20/`.
- **Sin cambios** en producto, tests, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/`, `IMP2/` ni `docs/images/`. Sin commit ni `git push`. **`G-11` respetado:** `temporary/` intacto (50 entradas recursivas; solo conteo de solo lectura).
- **Alcance del diff:** 85 archivos (`cae28c4..152fe5f`); producto backend/frontend, `tools/scripts/build-release.py`, `tools/dist/*`, contratos, docs §22, tests y reportes. Sin dependencias nuevas (`pyproject.toml`/`uv.lock` solo cambian la versión del proyecto; `package.json`/`pnpm-lock.yaml` intactos).
- **Nota de árbol compartido:** existen archivos no versionados ajenos al HEAD (`?? .pi/` preexistente y artefactos de `IMP20-T03` del Tester en `tests/e2e/` y `reports/implementation/IMP20/evidence/`, con `tests/e2e/battery.py` modificado); no se tocaron ni se auditan como parte de `152fe5f`.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad |
|---|---|
| `CRITICAL` | **0** |
| `HIGH` | **0** |
| `MEDIUM` | **1** (`M01`) |
| `LOW` | **5** (`L01`–`L05`) |
| `INFO` | **2** (`I01`–`I02`) |

**Dictamen final: `READY_WITH_CONCERNS`.** Cero `CRITICAL`/`HIGH`; `CA-01`, `CA-02`, `CA-04` y Frontend/Contratos quedan **conformes** con residuales `LOW`. `CA-03` queda **conforme con reserva**: `M01` (`build-release.py` sigue *junctions* de directorio dentro de prefijos permitidos y puede empaquetar archivos externos a la lista blanca) es un `MEDIUM` **no justificado ni aceptado** (no se cita `G-10`); debe corregirse antes de usar `build-release.py` para un release real o cerrar el bloque. En el repositorio actual no existen *junctions*/symlinks en los directorios de la lista blanca (`reparse_in_whitelisted_dirs []`), por lo que no hay fuga presente en `152fe5f`; el defecto es de la guardia de empaquetado y se reprodujo en un árbol sintético.

---

## 2. Método y verificaciones ejecutadas

1. Lectura de `AGENTS.md`, `STATE.md`, paquete `docs/sdd/packages/P-05-IMP20-backup-delete-installer-ui-updater.md`, `.agents/roles/auditor.md` y `docs/architecture/04-api-and-component-contract.md` (§22).
2. Revisión del diff completo `cae28c4..152fe5f` y del código en contexto (`config.py`, `version.py`, `main.py`, `routes.py`, `schemas.py`, `updater.py`, `backup.py`, `build-release.py`, scripts `tools/dist/*`, `SystemTab.tsx`, hooks/endpoints/tipos/i18n/CSS, tests IMP20).
3. Reproducciones aisladas con datos sintéticos (temporales bajo `reports/audits/IMP20/evidence/.tmp-*`, eliminados al terminar):
   - *Junction* de directorio en árbol sintético de `build_release` (`M01`).
   - ZIPs sintéticos con `manifest.version` incoherente y `files=[]` contra `updater.inspect_update_archive` (`L01`).
4. Ejecuciones independientes:
   - Backend focal IMP20 (6 archivos): **83 passed, 0 failed**.
   - Frontend focal IMP20-T02 (3 archivos): **33 passed**; `tsc --noEmit` 0; `eslint src` 0; `vite build` OK (warning preexistente de chunk > 500 kB).
   - `ruff check --no-cache` 0; `mypy --strict --no-incremental` 0 en 99 archivos.
   - `export-contracts.py --check` sincronizado; guardia **4/4** (`test_contract_guard.py`); **48/48 `operationId` únicos**; `uv lock --check` OK (75 paquetes).
   - `uv audit --project backend`: 0 vulnerabilidades (74 paquetes); `pnpm --dir frontend audit`: 1 `LOW` dev (`minimatch`, cadena `eslint`, heredado y diferido a `P-05b`).
   - `check-hygiene.py`: **0 findings en el HEAD `152fe5f` y en los archivos de auditoría**; el árbol compartido presenta **2 findings transitorios** en artefactos concurrentes del Tester (`tests/e2e/test_imp20_production.py` y `reports/implementation/IMP20/evidence/IMP20-T03-tester-ca02-production.json`), fuera del alcance/HEAD y no modificados por el Auditor; deben normalizarse antes del commit de cierre.
   - `temporary/` intacto (50 entradas recursivas); `dist-releases/` no versionado (`git ls-files` vacío).

Evidencias: `reports/audits/IMP20/evidence/IMP20-audit-{scope,static,contracts,tests,findings-repro,hygiene}.txt`.

> Cobertura: el Auditor no re-ejecutó las suites completas (1070 backend / 742 frontend) ni el Gate E2E; ejecutó las pruebas focales IMP20 y la guardia de contratos. El Gate E2E y las suites completas corresponden a Tester/Architect.

---

## 3. `CA-01` — `DELETE /api/v1/settings/backups/{filename}`

**Veredicto: CONFORME.**

| Control exigido | Código / prueba | Resultado |
|---|---|---|
| RBAC `require_admin` | `backend/app/modules/settings/routes.py:306-334`; `test_delete_requires_admin` | OK: `user` → `403 FORBIDDEN`; el archivo permanece. |
| CSRF cookie | `routes.py:315` (`require_cookie_write_origin`) + middleware global `backend/app/main.py:160-183`; `test_delete_cookie_write_checks_origin_and_accepts_port_8000` | OK: cookie sin `Origin` → `403 ORIGIN_NOT_ALLOWED`; `Origin: http://127.0.0.1:8000` → `204`. |
| Resolución segura | `routes.py:319-321` bajo `adapter._lock`; `resolve_backup_artifact` en `backend/app/modules/settings/backup.py:458-468` con `BACKUP_NAME_PATTERN` (`doclenz-backup-AAAAMMDD-NN.zip`/UUID hex), bloqueo de `.pre-restore-*`, `..`, separadores, symlinks/junctions (`_is_reparse_point`) y `resolved.parent == backup_dir` | OK: solo borra dentro de `<storage>/.backups/`; patrón estricto rechaza nombres internos/traversal; reparse → `FileNotFoundError` → `404` sin tocar el destino. |
| Códigos y no fuga | `routes.py:322-334`; `test_delete_maps_storage_and_unlink_errors_without_leaking_details` | OK: `204` vacío; `404 BACKUP_NOT_FOUND`; `422 INVALID_BACKUP_NAME`; `503 STORAGE_UNAVAILABLE`; `500 BACKUP_DELETE_FAILED`; sin `str(exc)` ni rutas. |
| Frontend | `endpoints.ts` (`route` + `encodeURIComponent`), `useDeleteBackup` (invalida `backups` y `quota`), `SystemTab.tsx:588-618,979-999,1046-1092` | OK: botón solo `admin`, diálogo accesible con `useFocusTrap`, limpieza de `selectedBackup` solo si coincide, refresco y mensajes `role="status"`/`role="alert"`; 33 pruebas frontend focales en verde. |

Pruebas backend CA-01: 6/6 (`tests/integration/ingestion/test_imp20_backup_delete.py`) cubren listado/descarga posterior, inexistente, nombres inválidos/internos/traversal, RBAC, CSRF con `:8000` y errores de almacenamiento/unlink sin fugas.

---

## 4. `CA-02` — Modo producción local (`127.0.0.1:8000`) y versión canónica

**Veredicto: CONFORME.**

- **Versión sin drift:** `VERSION=1.0.0`, `backend/pyproject.toml=1.0.0`, `backend/uv.lock=1.0.0`, `backend/app/core/version.py` (`read_version` + fallback `1.0.0`). Test `test_canonical_version_is_synced_across_artifacts` en verde. (INFO `I01`: `frontend/package.json` sigue en `0.1.0`, fuera de la lista canónica del CA-02.)
- **CORS/CSRF `:8000`:** `backend/app/core/config.py:30-35` incluye `http://127.0.0.1:5173`, `http://localhost:5173`, `http://127.0.0.1:8000`, `http://localhost:8000`; `NoDecode` + validador `_parse_cors_origins` (`config.py:46-61`) aceptan lista JSON o valores separados por coma (formato del `.env` del instalador). `test_cors_and_csrf_accept_local_production_origin` confirma `POST` con cookie y `Origin` `:8000` (ambos hosts) → `200` con `Access-Control-Allow-Origin`; sin `Origin` o con origen ajeno → `403 ORIGIN_NOT_ALLOWED`.
- **SPA en `main.py`:** `_resolve_frontend_dist` (`backend/app/main.py:37-49`) solo activa el middleware si existe `index.html` en `DOCLENZ_FRONTEND_DIST` o `frontend/dist`; sin `dist` no rompe tests (`test_without_dist_root_keeps_json_404`).
  - Orden de middlewares: `serve_frontend_spa` se registra al final (más externo) y solo responde `GET`/`HEAD` no-API; `POST`/`OPTIONS`/`PUT`/`PATCH`/`DELETE` siguen su curso por `guard_cookie_mutations` y `CORSMiddleware` (verificado también por `test_cors_and_csrf_accept_local_production_origin` y por la ruta tardía `POST` en `test_production_dist_serves_spa_assets_and_does_not_shadow_api`).
  - Exclusión de backend: `_is_backend_owned_path` (`main.py:52-59`) cubre `/api`, `/api/*`, `/docs`, `/docs/*`, `/redoc`, `/redoc/*`, `/openapi.json`; `test_production_dist_serves_spa_assets_and_does_not_shadow_api` confirma health, ruta API añadida después por factory, `404` JSON de API, `/docs`, `/redoc` y `/openapi.json` no interceptados.
  - Confinamiento: `_frontend_response` (`main.py:79-108`) decodifica `unquote`, rechaza ruta no absoluta, `//` inicial, NUL, backslash, segmentos `.`/`..`; resuelve con `resolve(strict=True)` y exige `is_relative_to(dist_root)`; `assets` inexistente → `404` JSON. `HEAD` devuelve sin cuerpo y con `Content-Length` (`main.py:70-76`). Pruebas de traversal (`..`, `%2e%2e`, `%2e%2e%2f`, `..%5c`, `%2f...`, archivo fuera de `dist`) en verde; no se sirve `secret.txt` externo.
- **Configuración:** `DOCLENZ_FRONTEND_DIST` (`frontend_dist`), `DOCLENZ_APP_ROOT` (`app_root`) y `DOCLENZ_MANAGED_RESTART` (`managed_restart`) en `config.py:36-38`; test de parseo desde entorno en verde. `Settings` conserva extracción de orígenes separados por coma (necesario para el `.env` del instalador).
- **Producción real:** `tools/dist/Iniciar-DocLenz.bat` fija `DOCLENZ_MANAGED_RESTART=1`/`DOCLENZ_APP_ROOT`, arranca `uvicorn app.main:app --host 127.0.0.1 --port 8000` con el `.venv` local, espera `/api/v1/health` y abre `http://127.0.0.1:8000`; smoke del Developer (Uvicorn real + `frontend/dist`, raíz aislada) confirma SPA, asset JS, API JSON, docs/openapi y `401` sin sesión.

---

## 5. `CA-03` — Generador de paquetes e instalador Windows

**Veredicto: CONFORME CON RESERVA (`M01` debe corregirse antes de un release real; `L02`–`L04` LOW).**

### 5.1 `tools/scripts/build-release.py`

- **Lista blanca exacta:** `_UPDATE_EXACT`/`_UPDATE_PREFIXES` (`tools/scripts/build-release.py:27-40`) coinciden con el paquete: `VERSION`, `backend/alembic.ini`, `backend/pyproject.toml`, `backend/uv.lock`, `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/apply-update.ps1`, `.env.example`, `backend/app/**`, `backend/alembic/**`, `frontend/dist/**`. Se omiten `__pycache__`/`*.pyc`/`*.pyo` (`build-release.py:118-119`).
- **`manifest.json` y `VERSION` sellado:** `_manifest_bytes` (`:138-148`) emite `format_version: 1`, `app: "doclenz"`, `version`, `built_at` UTC ISO `Z` y `files` con `sha256`/`size`; `_write_update_zip` (`:192-227`) genera `VERSION` como `f"{version}\n"` incluso con `--version` distinto (loop `152fe5f`), calcula hash/tamaño reales sobre esos bytes y `_verify_update_zip` (`:151-177`) reabre el ZIP y exige coincidencia exacta manifiesto ↔ entradas, tamaño y SHA-256. Prueba `test_build_release_with_explicit_version_rewrites_packaged_version` en verde.
- **Guardia de prohibidos:** `validate_release_entries` (`:82-94`) + `_is_prohibited` (`:65-79`) rechazan `data/`, `.env`/`.env.*` (cualquier segmento, salvo `.env.example`), `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`, `*.sqlite*`, rutas absolutas y traversal. Test parametrizado cubre todas las categorías y el caso de archivo prohibido dentro de un árbol whitelisted.
- **Salida atómica:** cada ZIP se escribe en temporal `.tmp` en el destino, se verifica y se publica con `os.replace` (`:207-227`, `:245-268`); nombres exactos `doclenz-update-v<VER>.zip` y `doclenz-installer-v<VER>.zip`. `.gitignore` añade `dist-releases/`, `.update-staging/` y `.update-status.json`; `git ls-files` no contiene `dist-releases/`.
- **Installer ZIP exacto y payload verificado:** `_write_installer_zip` (`:230-268`) escribe exactamente `Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y `doclenz-update-v<VER>.zip`; reabre el ZIP, compara el conjunto exacto de entradas y compara el payload byte a byte con el update ZIP.
- **`M01` (MEDIUM):** `_collect_update_files` (`:103-125`) usa `Path.rglob` y solo comprueba `candidate.is_symlink()`; en Windows una *junction* de directorio reporta `is_symlink() == False` (`is_junction() == True`) y `rglob` desciende a sus hijos. Una *junction* genérica dentro de `backend/app`, `backend/alembic` o `frontend/dist` (o una raíz de prefijo que sea *junction*) hace que archivos externos se empaqueten con una ruta whitelisted y evaden la guardia de prohibidos y la exclusión de symlinks. Reproducido: `frontend/dist/link/private_note.txt` con marcador externo quedó dentro del update ZIP. En el repo actual `reparse_in_whitelisted_dirs []` (no hay fuga actual). Fix: rechazar (o no seguir) cualquier entrada de directorio que sea symlink/*junction*/reparse point, incluidas las raíces de prefijo y los archivos exactos; usar recorrido explícito con `os.scandir` y `ReleaseError` al detectar un reparse point (no `rglob` a ciegas).

### 5.2 Scripts `tools/dist/*`

- **Sin `Invoke-Expression`/`iex`; `Set-StrictMode -Version Latest`** en `install-doclenz.ps1:1` y `apply-update.ps1:7`; contratos estáticos de seguridad y parseo sintáctico PowerShell en `test_imp20_build_release.py:317-377` en verde. `Instalar-DocLenz.bat` usa `-NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0scripts\install-doclenz.ps1"` (ruta entrecomillada, sin interpolación de comandos); `Iniciar-DocLenz.bat` arranca uvicorn con argumentos fijos y variable de entorno `$env:PYTHON_EXE`, sin `Start-Process` con cadena de argumentos controlada por el usuario (sin inyección de argumentos). `apply-update.ps1` recibe `-AppRoot`/`-JobDir`/`-ServerPid` por lista `argv` con `shell=False` desde `updater.launch_managed_update` (`updater.py:667-703`), no desde shell.
- **`install-doclenz.ps1`:** selector gráfico `FolderBrowserDialog` con formulario topmost (`:85-105`), default `%LOCALAPPDATA%\DocLenz`; valida raíz de unidad y carpetas de sistema/programas/datos del perfil (`:111-131`); rechaza carpeta de desarrollo que contenga `.git`/`frontend\src` e instalación existente (`.env`, `VERSION`, `backend`, `data`, `.backups`) antes de copiar (`:132-141`); extrae el payload a un directorio temporal propio con GUID, pre-valida entradas del ZIP contra absolutas/drive/traversal, valida `manifest.json` (`app`, `format_version`), rutas relativas, duplicados, conjunto exacto de archivos reales y **SHA-256 + tamaño reales antes de copiar** (`:148-213`); verifica la ruta destino no sobrescribe una instalación existente; genera `.env` solo si no existe con secretos aleatorios criptográficos de 32 bytes hex (`New-RandomHex` con `RandomNumberGenerator`, `:7-17,254-276`), URL SQLite y rutas con barras normales (`/`), CORS `:8000`, `DOCLENZ_MANAGED_RESTART=1`; crea `data/documents`, carga `.env` al proceso y ejecuta `uv python install 3.12`, `uv sync --project <destino>/backend --no-dev` y `alembic upgrade head` con el `.venv` local; crea `Iniciar-DocLenz.bat` raíz y accesos directos «DocLenz» en Escritorio/Menú Inicio. `-LiteralPath` usado en lectura/copia/hash; las llamadas `New-Item -Path` para directorios se sondearon con una ruta con corchetes (`DocLenz[Prod]`) y crean la ruta literal correctamente (sin hallazgo). Riesgos residuales `L02`–`L04` abajo.
- **`apply-update.ps1`:** espera al `ServerPid` hasta 180 s (`:67-73`), valida rutas whitelisted/protegidas (`:32-60`), guarda previos en `previous/` y aplica archivos; si cambia `backend/uv.lock` ejecuta `uv sync --no-dev` (`:116-127`); tras `Import-DotEnvToProcess` ejecuta `alembic upgrade head` con el `.venv`; escribe `.update-status.json` (`applied`/`failed`), en error restaura previos y elimina nuevos (`:143-170`), registra solo el tipo de excepción en `update-error.log` sin secretos y elimina `env.copy`/`archive.zip`; en éxito limpia staging y relanza `Iniciar-DocLenz.bat` (`:172-188`). No escribe `data/`, `.env` ni `.backups/` (solo lee `.env`). Smoke real del Developer (éxito y rollback inducido, root aislado) en `IMP20-T01-smoke.txt`; el Auditor verificó además el flujo de rollback en pruebas unitarias/integración (`83 passed`) y el cierre gestionado con SIGINT bajo Uvicorn.
- **`Iniciar-DocLenz.bat`:** calcula `APP_ROOT=%~dp0..\..`, exige `.venv` local, comprueba `/api/v1/health`, si ya responde abre navegador, si no lanza uvicorn local, espera hasta 90 s y abre `http://127.0.0.1:8000`.

### 5.3 Hallazgos LOW de CA-03

- **`L02`:** descarga de `uv` desde URL `latest` sin versión fijada ni verificación SHA-256 (`tools/dist/install-doclenz.ps1:224-231`).
- **`L03`:** el `.env` del instalador escribe `DOCLENZ_JWT_SECRET` (`install-doclenz.ps1:257,265`) que ningún módulo consume; solo se usa `auth_secret`/`DOCLENZ_AUTH_SECRET` (`backend/app/core/config.py:29`, `backend/app/core/dependencies.py:33-40`).
- **`L04`:** la comprobación de carpeta de desarrollo solo mira marcadores en la carpeta destino (`install-doclenz.ps1:132-141`), no en ancestros; elegir una subcarpeta de un repo de desarrollo o su carpeta padre no se detecta.

---

## 6. `CA-04` — Actualizador ZIP y endpoints

**Veredicto: CONFORME** (residuales `L01`/`L05` LOW).

| Control exigido | Código / prueba | Resultado |
|---|---|---|
| RBAC + CSRF | `routes.py:497-515` (`GET status`, `require_admin`), `:527-567` (`inspect`, `require_admin` + `require_cookie_write_origin`), `:579-658` (`apply`, `require_admin` + `require_cookie_write_origin`); `test_update_endpoints_enforce_admin_and_csrf`, `test_inspect_valid_same_downgrade_and_csrf` | OK: `user` → `403`; cookie sin `Origin` → `403 ORIGIN_NOT_ALLOWED`; cookie con `http://127.0.0.1:8000`/`http://localhost:8000` → `200`; `401` sin sesión. |
| Multipart y límites | `routes.py:527-532,579-587` (`file: UploadFile`, `confirm: bool = Form(False)`), `_stage_update_upload` (`:459-494`) con `MAX_UPDATE_ARCHIVE_BYTES=150 MiB`; `updater.py:44-50` (`MAX_UPDATE_UNCOMPRESSED_BYTES=400 MiB`, `MAX_UPDATE_ENTRIES=10_000`, `MAX_UPDATE_ENTRY_BYTES=100 MiB`, ratio 100, manifiesto ≤ 4 MiB) | OK: archivo > 150 MB → `422 UPDATE_TOO_LARGE`; ZIP no vacío; `confirm` obligatorio (`false`/ausente → `422 UPDATE_CONFIRMATION_REQUIRED`) antes de crear staging/backup. |
| Anti zip-slip / duplicados / symlinks | `updater.py:192-206` (`_validate_safe_path`: NUL, `\`, absolutas/drive, segmentos vacíos/`.`/`..`, sufijos `.`/espacio, caracteres inválidos Windows/controles), `:208-270` (duplicados, directorios seguros, symlinks `S_ISLNK`, compresión solo stored/deflate) | OK: pruebas de `../`, `frontend/../../`, `/abs`, `unidad:/abs`, `frontend\dist\...`, `./`, symlinks y duplicados → `422`/`INVALID_UPDATE_ARCHIVE`/`UPDATE_MANIFEST_INVALID`; manifiesto con rutas seguras/únicas. |
| Anti zip-bomb | `updater.py:213-270,334-409` verifica tamaño declarado por entrada/total y ratio, y luego tamaño real por entrada/total y `spec.size` durante la extracción | OK: `test_inspect_rejects_zip_bombs_by_ratio_and_total_size` en verde. |
| Manifiesto raíz + SHA-256/tamaño reales | `updater.py:273-331` (`format_version == 1` no booleano, `app == "doclenz"`, `version` regex, `built_at`, `files` lista con `path`/`sha256` hex64/`size` entero no booleano, sin duplicados), `validate_update_archive` (`:412-446`) exige `set(specs) == set(file_entries)` y `_extract_verified_files` (`:334-409`) calcula SHA-256/tamaño real y compara con manifiesto | OK para integridad de archivos; `L01` sobre coherencia `manifest.version` ↔ `VERSION` y lista vacía. |
| Rutas protegidas | `updater.py:162-189` + whitelist `:57-72`: bloquea `.env`/`.env.*` (por segmento, salvo `.env.example`), `data/`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`, `*.sqlite*`; test parametrizado de 21 rutas | OK: `UPDATE_PROTECTED_PATH` (o `INVALID_UPDATE_ARCHIVE` si fuera de whitelist). |
| Códigos estables sin fugas | `routes.py:547-550,614-640`; `test_inspect_rejects_stable_errors_without_leaking_details`, `test_apply_rolls_back_*`, `test_apply_requires_confirmation_and_revalidates_archive` | OK: `INVALID_UPDATE_ARCHIVE`, `UPDATE_MANIFEST_INVALID`, `UPDATE_HASH_MISMATCH`, `UPDATE_PROTECTED_PATH`, `UPDATE_TOO_LARGE`, `UPDATE_CONFIRMATION_REQUIRED`, `UPDATE_APPLY_FAILED`; sin `str(exc)`, rutas ni `Traceback`. |
| Respaldo preventivo + `.env` | `updater.py:706-757` (`apply_update_archive`): `create_local_backup(session, storage)` antes de modificar; copia `.env` a `job_dir/env.copy`; errores de backup mapeados (`409`/`501`/`413`/`503`) | OK: backup diario en `.backups/` creado en apply; `.env` original intacto (comparado byte a byte); rollback por migración/copia deja data/env/backups intactos. |
| Staging confinado | `updater.py:492-519` (`_ensure_staging_root` bajo `<app_root>/.update-staging`, rechaza reparse/no directorio y exige `parent == resolved_root`; job con UUID), extracción con `resolve(strict=True)` + `is_relative_to` + `O_EXCL`/`O_NOFOLLOW` (`:342-370`) | OK: inspección no deja staging; apply directo limpia `<job>`; modo gestionado conserva `<job>` para el worker y luego `apply-update.ps1` lo limpia. |
| Aplicación atómica y rollback | `updater.py:531-545` (`_place_file` temporal + `fsync` + `os.replace`), `apply_staged_update` (`:608-654`): valida ruta/protegida/whitelist, confina destino a `resolved_root`, copia previos a `previous/`, registra nuevos, ejecuta migración y `_rollback` (`:594-605`) restaura previos/elimina nuevos; `test_apply_staged_update_*`, `test_apply_rolls_back_on_migration_failure_and_reports_500`, `test_apply_rolls_back_on_copy_failure` | OK: restaura previos, elimina nuevos, preserva `data/`, `.env`, `.backups/`, usuarios y comprobantes; `500 UPDATE_APPLY_FAILED` sin detalles; estado `failed` grabado. |
| Modo gestionado | `updater.py:657-703` (`managed_restart_enabled`, `launch_managed_update` con `Popen(argv_list, shell=False)`, script `<app_root>` → `tools/dist/apply-update.ps1` no reparse, `ServerPid=os.getpid()`, detached), `routes.py:641-644` (`BackgroundTasks` + `schedule_process_shutdown` con SIGINT si `running_under_uvicorn`), `test_apply_managed_mode_spawns_detached_worker_and_keeps_staging`, smoke Uvicorn del Developer | OK: staging conservado con payload/env.copy, estado `restarting`, versión actual intacta hasta que el worker aplica; cierre gestionado verificado en smoke (`server_exit 0`, `shutdown_signal_worked True`). |
| `default_migration_runner` sin shell | `updater.py:566-591` (`subprocess.run([python, "-m", "alembic", "upgrade", "head"], cwd=backend_dir, check=False, capture_output=True)`) | OK: lista de argumentos, sin `shell=True`; carga `.env` leyendo pares clave/valor al entorno del proceso, sin evaluar código. |
| `app_root` aislado / status / last_update_status | `routes.py:74-80` (prioridad `app.state.update_app_root` → `settings.app_root` → `PROJECT_ROOT`), `updater.py:454-489` (`read_app_version`, `record_update_status`, `read_update_status` atómico con `os.replace`); `test_status_admin_reads_isolated_root_and_enforces_rbac`, `test_status_uses_settings_app_root_when_state_override_is_absent`, `test_apply_in_process_preserves_*` | OK: status devuelve `current_version`, `update_supported`, `last_update_status`; apply in-process sobre root aislado expone `last_update_status="applied"` y nueva versión; fallo → `failed`; los tests nunca aplican sobre la raíz real del repo (siempre `update_root` en `tests/.tmp`). |

Pruebas backend CA-04: 45 casos unitarios (`test_imp20_updater.py`) + 11 de API (`test_imp20_update_api.py`) + contratos; los 83 casos focales ejecutados por el Auditor pasaron.

---

## 7. Frontend, UX y contratos (§22)

**Veredicto: CONFORME** (residual `L05` LOW).

- **CA-01 (`SystemTab.tsx`):** grupo `.backup-actions` con «Descargar» y «Eliminar» solo `admin` (`canManageSystem`); `aria-label` con `filename`; diálogo `[data-testid="settings-delete-backup-dialog"]` con `role="dialog"`, `aria-modal`, `aria-labelledby/describedby`, `useFocusTrap`, Escape/Cancelar sin borrar, botones deshabilitados y texto «Eliminando…» mientras borra; error traducido por `deleteBackupErrorKey` (códigos/estados 401/403/404/422 y genérico) en `role="alert"` y éxito `role="status"`; limpieza de `selectedBackup` solo si coincide y refresco. Sin `str(exc)`.
- **CA-04 (`SystemTab.tsx`):** subsección `[data-testid="settings-update-section"]` solo `admin`, después de Recuperación; muestra `Versión actual: v{...}` con `formatVersion`, estados de carga/error (`role="status"`/`role="alert"`), `update_supported` con aviso y bloqueo; `<input type="file" accept=".zip,application/zip" data-testid="settings-update-file" class="visually-hidden-file">` activado por botón (sin campo de texto); `inspect` con secuencia anti-respuestas obsoletas; tarjeta con nombre saneado (`sanitizeUpdateFilename`), `vActual → vNueva`, archivos/tamaño, integridad SHA-256 y avisos `same-version`/`downgrade`; confirmación con `useFocusTrap`, avisos de respaldo preventivo y conservación de comprobantes/usuarios/configuración; `applied` con refetch de status; `restarting` con polling cada 2000 ms hasta 45 intentos (≈ 90 s), `clearTimeout` en cleanup y bandera `cancelled` para no actualizar tras desmontar; timeout con error traducido; `updateErrorKey` cubre códigos estables + 401/403/413/422 y genérico; i18n ES/EN con paridad tipada (typecheck 0).
- **Estilos/accesibilidad:** CSS `styles.css` con `flex-wrap`, `min-width: 0`, `overflow-wrap: anywhere`, tokens semánticos Claro/Oscuro, botón destructivo `.button-danger` contraste declarado/medido por Designer (4.83:1 Claro / 6.18:1 Oscuro); sin `gradient` funcional (solo comentarios «0 gradientes»); capturas y mediciones del Designer (0 overflow a 360 px) disponibles en `reports/implementation/IMP20/evidence/`. Las 3 suites frontend nuevas (33 pruebas) pasaron; las suites existentes solo ampliaron mocks de hooks (verificado en diff de los 9 archivos de test tocados, sin debilitar aserciones).
- **Contratos/§22:** `docs/architecture/04-api-and-component-contract.md` §22 (5163 chars) coincide con endpoints (`GET settings/update/status`, `POST settings/update/inspect`, `POST settings/update/apply`), hooks (`useUpdateStatus(enabled)`, `useInspectUpdate`, `useApplyUpdate`, `useDeleteBackup`), `accept`, textos, códigos de error, polling y limpieza; `endpoints.ts` usa `route(...)` con `encodeURIComponent`; `v1-planned-types.ts`/`schema.ts` contienen `UpdateStatusResponse`, `UpdateInspectionResponse`, `UpdateApplyResponse`; `export-contracts.py --check` sin drift y guardia 4/4. `docs/architecture/contracts-manifest.json` con hashes válidos y 48 `operationId` únicos.
- **Residual `L05`:** carrera de polling si el servidor antiguo sigue respondiendo `/api/v1/health` antes de completar el reinicio.

---

## 8. Hallazgos (7 campos)

| ID | Severidad | Archivo:línea | Causa / síntoma | Impacto | Fix sugerido | Evidencia / Recomendación |
|---|---|---|---|---|---|---|
| `M01` | **MEDIUM** | `tools/scripts/build-release.py:103-125` (loop `rglob` y `is_symlink` en `:111-124`; `_write_update_zip`:192-227) | `_collect_update_files` usa `Path.rglob` y solo descarta `is_symlink()`; en Windows una *junction* de directorio (`is_junction() == True`, `is_symlink() == False`) se atraviesa y sus archivos se empaquetan bajo una ruta de prefijo permitido. La guardia de prohibidos y la exclusión de symlinks quedan evadidas. | Un archivo externo/sensible colocado tras una *junction* dentro de `backend/app`, `backend/alembic` o `frontend/dist` (o si una raíz de prefijo es *junction*) entra en `doclenz-update-v*.zip` y `doclenz-installer-v*.zip` con ruta whitelisted; fuga potencial de datos/secretos en el distribuible. En el repo actual no hay reparse points en esos árboles (0 hallazgos de escaneo), riesgo latente. | Rechazar con `ReleaseError` cualquier symlink, *junction* o reparse point en archivos exactos, raíces de prefijo y subdirectorios; sustituir `rglob` por recorrido explícito con `os.scandir`/`Path.iterdir` que no siga enlaces y compruebe `is_junction()`/`stat.FILE_ATTRIBUTE_REPARSE_POINT` antes de descender; añadir test sintético con *junction* (skip si no se puede crear) que espere aborto. | **REPRODUCED** (árbol sintético: `LEAKED_ENTRIES ['frontend/dist/link/private_note.txt']`, contenido externo sintético en el ZIP; evidencia `IMP20-audit-findings-repro.txt`). **RECOMENDACIÓN: REMEDIATE** antes de usar el empaquetador para un release real o cerrar `P-05-IMP20`. Sin `G-10`. |
| `L01` | LOW | `backend/app/modules/settings/updater.py:292-331,412-446` (`_manifest_files`, `validate_update_archive`) | El esquema de `manifest.json` valida `version` con regex pero no contrasta el contenido de la entrada `VERSION` empaquetada con `manifest.version`; además `files: []` (ZIP solo con manifiesto) se acepta como actualización válida. | Un ZIP incoherente/corrupto puede inspeccionarse como `target_version` distinta de la versión que realmente escribirá, o "aplicarse" con 0 archivos y reportar una versión nueva sin cambiar nada; la UI mostraría una versión engañosa (el `VERSION` real permanece). Solo `admin` y sin impacto en datos/seguridad. | Exigir que `files` no esté vacío y que incluya `VERSION`; leer/decodificar `VERSION` y exigir `content.strip() == manifest["version"]` (si no, `UPDATE_MANIFEST_INVALID`); añadir pruebas de manifiesto incoherente y archivo vacío. | **REPRODUCED** (`mismatch_inspect`: `valid=True`, `target_version=9.9.9` con `VERSION=1.0.0`; `empty_inspect`: `valid=True`, `file_count=0`). **RECOMENDACIÓN: REMEDIATE** (bajo impacto; puede agruparse con la corrección de `M01`). |
| `L02` | LOW | `tools/dist/install-doclenz.ps1:224-231` | Descarga `uv` desde `https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip` y lo extrae sin fijar versión ni verificar SHA-256 (solo TLS). | Riesgo de cadena de suministro: una alteración del artefacto o del canal de descarga ejecutaría un `uv.exe` no verificado durante la instalación (sin privilegios de administrador, pero con acceso al usuario); el resto de dependencias sí se validan con `uv.lock`. | Fijar una versión concreta de `uv` y verificar el SHA-256 oficial del ZIP (o de `uv.exe`) antes de extraer/usar; fallar cerrado si no coincide; documentar la fuente en README de instalación. | **CORROBORATED** (revisión estática). **RECOMENDACIÓN: DEFER** a `P-05b` o remediar si se publica el instalador antes. No es riesgo aceptado; sin `G-10`. |
| `L03` | LOW | `tools/dist/install-doclenz.ps1:254-275` (`:257,265`); `backend/app/core/config.py:29`; `backend/app/core/dependencies.py:33-40`; `tests/unit/test_imp20_build_release.py:333-334` | El instalador escribe dos secretos aleatorios, `DOCLENZ_AUTH_SECRET` y `DOCLENZ_JWT_SECRET`; la aplicación solo lee `auth_secret` (`DOCLENZ_AUTH_SECRET`). `DOCLENZ_JWT_SECRET` es una variable muerta que el test estático exige conservar. | Confusión operativa/rotación de secretos y falsa sensación de doble control; no hay bypass de autenticación (el secreto usado es aleatorio de 64 hex). | Eliminar la línea `DOCLENZ_JWT_SECRET` del `.env` generado (o mapearla explícitamente si se desea compatibilidad) y ajustar el contrato estático/test; documentar solo el secreto vigente. | **CORROBORATED** (grep de configuración/dependencias y test). **RECOMENDACIÓN: REMEDIATE**. |
| `L04` | LOW | `tools/dist/install-doclenz.ps1:132-141` | La detección de carpeta de desarrollo solo comprueba si la propia carpeta destino contiene `.git` o `frontend\src`; no recorre ancestros ni detecta que el destino sea subcarpeta de un repo de desarrollo (o su carpeta padre). | Un usuario podría instalar dentro de una subcarpeta de un repo (p. ej. `docs`/`tools`) o de su carpeta padre sin ser advertido, copiando producto/`.env`/`data` allí y contaminando el árbol de desarrollo; no sobrescribe una instalación existente porque exige que no haya marcadores en el destino. | Rechazar si algún ancestro de `$destination` contiene `.git` o `frontend/src` (recorrer hasta la raíz de volumen) y, si se conoce, comparar contra la carpeta del repo/instalador; añadir advertencia explícita. | **CORROBORATED** (revisión estática del algoritmo de comprobación). **RECOMENDACIÓN: REMEDIATE**. |
| `L05` | LOW | `frontend/src/features/settings/components/SystemTab.tsx:228-235,350-393,694-702` | Tras `apply` en modo `restarting`, el primer sondeo a `/api/v1/health` ocurre a los 2 s y basta un `200` para detener el polling y mostrar `applied` con `restartTargetVersion`; no se exige haber observado caída/reinicio ni que el `current_version` reconsultado coincida con `target_version`. | Si el servidor antiguo tarda en apagarse o el cierre falla, el primer `health` puede responder `200` del proceso viejo: la UI muestra «Actualización aplicada. Nueva versión vTarget» mientras la versión visible sigue siendo la anterior y el reinicio real puede fallar después. Bajo impacto (sin pérdida de datos; el worker sigue operando), pero el estado puede ser engañoso. | Exigir al menos una caída de salud o, tras el primer `200`, reconsultar `status` y declarar aplicado solo si `current_version == target_version`; mientras no coincida, seguir sondeando/refrescando hasta el timeout o mostrar estado pendiente. | **CORROBORATED** (análisis del flujo temporal). **RECOMENDACIÓN: REMEDIATE**. |
| `I01` | INFO | `frontend/package.json:4` | La versión de `frontend/package.json` sigue en `0.1.0` mientras la versión canónica `VERSION` es `1.0.0`. | No afecta al CA-02 (la lista canónica exigida es `VERSION`, `backend/pyproject.toml`, `uv.lock`, `version.py`); posible confusión si se consulta la versión frontend. | Alinear en `P-05b` o documentar que la versión de producto es `VERSION`/backend. | **CORROBORATED** (diff/árbol). **RECOMENDACIÓN: DEFER**. |
| `I02` | INFO | `tools/dist/apply-update.ps1:83-114`; `backend/app/modules/settings/updater.py:718-722,734-748` | El worker PowerShell copia los archivos del payload extraído sin releer `manifest.json`/recalcular SHA-256; la verificación completa (ZIP → manifiesto → extracción confinada) la hace el servidor antes de lanzar el worker (el manifiesto no se incluye en `payload`). | Defensa en profundidad limitada si un proceso local alterara `.update-staging/<job>/payload` entre la validación y la copia; ese actor con escritura en la carpeta de instalación ya podría alterar producto/`.env`, por lo que no amplía privilegios. | Opcional: conservar una lista de hashes validada por el servidor (o el manifiesto) en el job y verificarla en `apply-update.ps1` antes de copiar cada archivo. | **CORROBORATED** (revisión estática). **RECOMENDACIÓN: DEFER** a `P-05b` si se desea endurecimiento adicional. |

Sin `RIESGO ACEPTADO` y sin `G-10` citado; las recomendaciones no equivalen a aceptación de riesgo.

---

## 9. Contratos, calidad, alcance e higiene

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `export-contracts.py --check` | 0 drift; hashes válidos | `IMP20-audit-contracts.txt` |
| Guardia de contratos | 4/4 | `IMP20-audit-contracts.txt` |
| `operationId` únicos | 48/48 (nuevos `delete_backup`, `get_update_status`, `inspect_update`, `apply_update`) | `IMP20-audit-contracts.txt` |
| `ruff check` | 0 | `IMP20-audit-static.txt` |
| `mypy --strict` | 0 en 99 archivos | `IMP20-audit-static.txt` |
| `tsc --noEmit` / `eslint src` / `vite build` | 0 / 0 / OK (warning chunk preexistente) | `IMP20-audit-static.txt` |
| `uv lock --check` / `uv audit` | OK / 0 vulnerabilidades (74 paquetes) | `IMP20-audit-static.txt` |
| `pnpm audit` | 1 `LOW` dev (`minimatch`, cadena eslint; heredado, `P-05b`) | `IMP20-audit-static.txt` |
| Pruebas focales IMP20 | backend **83 passed**; frontend **33 passed**; guardia 4 passed | `IMP20-audit-tests.txt` |
| Dependencias nuevas | 0 (solo versión de proyecto en backend) | `IMP20-audit-scope.txt` |
| `check-hygiene.py` | **0 findings** en HEAD + auditoría; 2 findings transitorios en artefactos concurrentes del Tester fuera del HEAD (no tocados; pendientes de normalización por Tester/Architect) | `IMP20-audit-hygiene.txt` |
| `temporary/` (`G-11`) | intacto: 50 entradas recursivas; no tocado/borrado | `IMP20-audit-scope.txt` |
| `dist-releases/` versionado | 0 archivos; patrón en `.gitignore` | `IMP20-audit-scope.txt` |
| Git | sin commit/push; solo nuevos archivos de auditoría en `reports/audits/IMP20/` | `IMP20-audit-scope.txt` |

**Limitaciones:** auditoría estática + pruebas focales; no se ejecutó el Gate E2E ni las suites completas (corresponden a Tester/Architect). La verificación de los flujos en vivo (modo producción con Uvicorn + frontend real, `DELETE` real y aplicar actualización gestionada real) queda cubierta por el smoke del Developer y el Tester; no se detectaron defectos bloqueantes `CRITICAL`/`HIGH` en el código auditado.

---

## 10. Evidencias

- `reports/audits/IMP20/evidence/IMP20-audit-scope.txt`
- `reports/audits/IMP20/evidence/IMP20-audit-static.txt`
- `reports/audits/IMP20/evidence/IMP20-audit-contracts.txt`
- `reports/audits/IMP20/evidence/IMP20-audit-tests.txt`
- `reports/audits/IMP20/evidence/IMP20-audit-findings-repro.txt`
- `reports/audits/IMP20/evidence/IMP20-audit-hygiene.txt`

---

## §Reauditoría final — Loop 2 (`152fe5f..3381cea`)

- **Fecha:** `2026-12-14` · **Base de reauditoría:** `152fe5f` · **HEAD de producto auditado:** `3381cea` (`fix(IMP20): harden release walk, manifest version check and restart confirmation`).
- **Modo:** solo lectura de producto/tests + escritura limitada a `reports/audits/IMP20/`. Sin commit ni `git push`; `temporary/` intacto (50 entradas recursivas); `docs/images/`, `IMP/`, `IMP2/` y `docs/sdd/` sin cambios en el diff.
- **Evidencias:** `reports/audits/IMP20/evidence/IMP20-auditor-final-{scope,findings,static,e2e-review,hygiene}.txt`.

### Resumen de cierre

| Severidad | Original 152fe5f | Estado tras Loop 2 (3381cea) |
|---|---|---|
| `CRITICAL` | 0 | **0** |
| `HIGH` | 0 | **0** |
| `MEDIUM` | 1 (`M01`) | **0 restantes** (`M01` cerrado) |
| `LOW` | 5 (`L01`–`L05`) + `L02` diferido | `L01`, `L03`, `L04`, `L05` cerrados; permanece `L02` diferido a `P-05b`; nuevo `L06` de trazabilidad (test loop2 no versionado) |
| `INFO` | `I01`, `I02` | `I02` implementado/cerrado; `I01` permanece informativo |

**Dictamen final: `READY_WITH_CONCERNS`.** Cero `CRITICAL`/`HIGH`/`MEDIUM` restantes; `M01`, `L01`, `L03`, `L04`, `L05` e `I02` quedan **verificados y cerrados**. Las reservas son no bloqueantes de producto: `L06` (el test nuevo `tests/frontend/imp20-t02-loop2.test.tsx` está en el árbol de trabajo pero no versionado en `3381cea`; debe entrar en el commit de cierre) y la confirmación documental pendiente de la re-verificación completa del Tester sobre `3381cea`: las evidencias dedicadas `IMP20-T03-final-ca02-production.json`, `IMP20-T03-final-ca03-release.json` y `IMP20-T03-final-ca04-update.json` ya están presentes (22:37–22:38, posteriores al commit) y son coherentes con Loop 2; al cierre de esta auditoría `IMP20-T03-tester.md` y las evidencias Gate/suites/teardown-final aún declaran `152fe5f` y deben actualizarse tras la re-ejecución en curso.

### 1. `M01` (MEDIUM) — cerrado

- `tools/scripts/build-release.py:103-224` ya no usa `Path.rglob`: `_collect_update_files` resuelve la raíz, valida cada archivo exacto con `_resolve_safe_source_file` y recorre cada prefijo con `_walk_whitelisted_directory` (`os.scandir` ordenado). `_is_link_or_reparse` detecta `is_symlink()`, `is_junction()`, `stat.S_ISLNK` y `FILE_ATTRIBUTE_REPARSE_POINT` vía `os.lstat`; rechaza cualquier symlink/junction/reparse en raíces whitelisted (incluido un `frontend/dist` que sea junction), subdirectorios y archivos con `ReleaseError` antes de crear los ZIP. Cada entrada resuelta se confina con `_assert_within_source_root` (`resolve(strict=True)` + `is_relative_to(source_root)`). El recorrido se aplica también a los archivos del instalador en `_write_installer_zip`.
- `_write_installer_zip` usa `_resolve_safe_source_file` para `Instalar-DocLenz.bat`, `install-doclenz.ps1` y `README-INSTALACION.txt`; la guardia de prohibidos y la whitelist se conservan sin regresión (`validate_release_entries` en archivos y verificación posterior del ZIP).
- Pruebas nuevas: `test_build_release_rejects_nested_directory_junction`, `test_build_release_rejects_whitelisted_root_directory_junction` (junctions reales `mklink /J`, **2/2 passed** en esta corrida), `test_build_release_rejects_directory_symlink_outside_source_root`, `test_build_release_rejects_file_symlink_outside_source_root` (**2 skipped reales documentados** por permisos de Windows, no fingidos; se ejecutan en Linux/CI con permiso). El contrato estático de `tools/dist` también se amplió.
- Reproducción propia del Auditor: árbol sintético con junction `frontend/dist/link` → carpeta externa: `build_release(..., skip_build=True)` lanza `ReleaseError` y el directorio de salida queda vacío (`out_exists False`). Escaneo del repo real: 0 reparse points en `backend/app`, `backend/alembic`, `frontend/dist`; la guardia de prohibidos sigue rechazando todas las rutas de control.

### 2. `L01` — cerrado

- `backend/app/modules/settings/updater.py:48-51,292-331,334-460`: `MAX_VERSION_FILE_BYTES=1024`; `_manifest_files` exige `files` no vacío y `VERSION` presente (con tope de tamaño); `_extract_verified_files` retiene el contenido real de `VERSION`, verifica SHA-256 y tamaño y luego exige `version_text.strip() == manifest["version"]`; los fracasos devuelven `UPDATE_MANIFEST_INVALID` (código estable ya mapeado por la UI, sin `str(exc)` ni rutas). `validate_update_archive` pasa `target_version` a la extracción verificada.
- Pruebas nuevas en `tests/unit/test_imp20_updater.py:186-223`: versión del manifiesto distinta de `VERSION`, archivo sin `VERSION` y `files=[]`, las 3 en verde. Sonda propia: `manifest.version=9.9.9` con `VERSION=1.0.0` → `UPDATE_MANIFEST_INVALID`; `files=[]` → `UPDATE_MANIFEST_INVALID`.
- Documentación: §22 mantiene el mapeo de `UPDATE_MANIFEST_INVALID`; no hay cambio de esquema/contrato (`export-contracts.py --check` sin drift).

### 3. `L03` / `L04` — cerrados

- **`L03`:** `tools/dist/install-doclenz.ps1` ya no contiene `$jwtSecret` ni `DOCLENZ_JWT_SECRET`; solo genera `DOCLENZ_AUTH_SECRET` con `New-RandomHex -ByteCount 32` (64 hex, criptográfico). El contrato estático exige `DOCLENZ_AUTH_SECRET` y prohíbe `DOCLENZ_JWT_SECRET`/`jwtSecret`.
- **`L04`:** `Test-DevelopmentFolderOrAncestor` (`install-doclenz.ps1:44-61`) recorre `$destination` y todos sus ancestros hasta la raíz de unidad buscando `.git` o `frontend\src`; se invoca antes de validar el resto (`:166`). Sonda PowerShell 5.1 real con la función extraída del script: ancestro con `.git` → `True`; ancestro con `frontend\src` → `True`; ruta existente fuera de repo → `False`.
- **Helper SHA-256:** `Get-Sha256Hex` (`.NET SHA256` + `File.OpenRead`, `finally` Dispose) en ambos scripts devuelve 64 hex en minúsculas y coincide exactamente con `hashlib.sha256` de Python para el mismo archivo; verificado ejecutando la función extraída de `install-doclenz.ps1` en PowerShell 5.1. El parser real de PowerShell no reporta errores de sintaxis en ambos scripts (`test_powershell_scripts_parse_without_syntax_errors` en verde).

### 4. `L05` — cerrado

- `frontend/src/features/settings/components/SystemTab.tsx:317-393,636-654`: `refetchStatusAndSync` devuelve `Promise<string | null>`; el efecto de polling, tras `health` (`200`), reconsulta `update/status` y **solo** hace `setRestarting(false)` + `setAppliedVersion(restartTargetVersion)` si `confirmedVersion !== null` y `formatVersion(confirmedVersion) === formatVersion(restartTargetVersion)`. Si no coincide (o no hay dato), continúa el polling hasta `UPDATE_HEALTH_POLL_MAX_ATTEMPTS` y agota con `restartTimeout`; el cleanup de `timer` y la bandera `cancelled` se conservan. El flujo `applied` directo mantiene su refresco.
- Prueba nueva `tests/frontend/imp20-t02-loop2.test.tsx` (**3/3 passed** ejecutada por el Auditor): health 200 con versión vieja no declara applied y el tick siguiente con `1.1.0` sí; timeout tras 45 intentos si nunca coincide; desmontaje limpia timer y no hay más fetch/refetch. Suite focal IMP20 (4 archivos) **36/36 passed**; `tsc --noEmit` y `eslint src` 0.
- `docs/architecture/04-api-and-component-contract.md` §22 actualizada de forma coherente (un `200` de health no basta; comparación con `formatVersion`; timeout; prueba `imp20-t02-loop2` referenciada).

### 5. `I02` — implementado y cerrado sin riesgo nuevo relevante

- `tools/dist/apply-update.ps1:79-135,158`: `Assert-PayloadMatchesArchive` abre `$JobDir/archive.zip`, lee `manifest.json`, valida `app == "doclenz"`/`format_version == 1`, revalida rutas con `Assert-SafeRelativePath` (whitelist + protegidos), exige conjunto exacto manifiesto ↔ archivos reales de `payload`, reverifica SHA-256 y tamaño reales con `Get-Sha256Hex` y comprueba `VERSION` contra `manifest.version` **antes** de copiar nada a `AppRoot`. Si falla, el `catch` deja el root intacto, escribe `failed` y limpia `env.copy`/`archive.zip`; smoke del Developer confirma éxito y tamper rechazado con versión 1.0.0.
- **`archive.zip` en staging gestionado:** el backend siempre lo conserva: `routes.py:601` crea `archive_path = job_dir / "archive.zip"` y lo escribe con `_stage_update_upload`; `apply_update_archive` lo valida/extrae pero no lo borra; `launch_managed_update` recibe `job_dir`; en `routes.py:642` se marca `keep_job = True` y `routes.py:657-658` omite `cleanup_update_job(job_dir)`. Si faltara en un uso manual, el script falla cerrado (`failed`, root intacto), no aplica archivos.
- **Riesgos nuevos revisados:** el worker no extrae `archive.zip` (solo lee `manifest.json`), por lo que zip-slip/symlink en el ZIP no se materializa; el payload proviene de la extracción verificada del servidor (`O_EXCL`/`O_NOFOLLOW`, sin enlaces); el bucle principal sigue rechazando atributos `ReparsePoint` antes de copiar. Un actor local con escritura en `.update-staging` podría alterar archive+payload coherentemente, pero ya tendría escritura en la instalación (sin elevación de privilegios) y no puede salir de la whitelist ni tocar `data/`/`.env`/`.backups/` por la validación de rutas. Sin riesgo nuevo bloqueante; se mantiene como defensa en profundidad.

### 6. Sin regresiones — verificación independiente

- `ruff check` **0** (backend/app, tools/scripts, tests IMP20); `mypy --strict` **0** en 99 archivos; `tsc --noEmit` **0**; `eslint src` **0**; `uv lock --check` OK (75 paquetes).
- `export-contracts.py --check`: **0 drift**; guardia **4/4** (`test_contract_guard.py`); **48/48 `operationId` únicos**; `docs/architecture/04` §22 coherente con L05/L01.
- Pytest focal IMP20 + guardia (7 archivos): **92 passed, 2 skipped, 0 failed** (los 2 skipped son los symlinks reales por permisos; las junctions reales pasaron). Frontend focal IMP20 (4 archivos): **36/36 passed**.
- `check-hygiene.py`: **0 findings (P4 = 0)** en el árbol completo al cierre (los 2 findings transitorios del Tester del informe previo quedaron normalizados). `temporary/` intacto (50 entradas); `docs/images/` sin cambios versionados; `dist-releases/` no versionado; sin dependencias nuevas; `STATE.md`/`docs/sdd/tasks.md`/`IMP/`/`IMP2/` sin cambios en `3381cea`.
- **Límite de cobertura:** el Auditor no re-ejecutó las suites completas ni el Gate E2E; verificó código, pruebas focales y estáticos. La re-verificación del Tester sobre `3381cea` sigue en curso.

### 7. Revisión E2E y estado documental del Tester

- **`tests/e2e/battery.py` (`S106`):** revisado el diff añadido al final (sin modificar escenarios previos). Usa API real (`ctx.admin`/`ctx.user`) y navegador real; sin `page.route`/mocks; crea 4 respaldos reales + 1 con cookie `Origin :8000`; verifica botones ES/EN, diálogo accesible y foco, overflow/contraste, Escape/Cancelar sin borrar, `DELETE 204` + refresco/selector, éxito `role=status`, 404 real en UI con alerta, 422/404/403 API, CSRF origen ajeno, RBAC y UI de `user`; `finally` limpia por API y confirma respaldos preexistentes intactos y creados eliminados; comprueba 0 HTTP 5xx nuevos. (La única llamada `page.route` en `battery.py:8956` pertenece a un escenario previo ajeno a IMP20.)
- **`tests/e2e/test_imp20_production.py`:** revisado (untracked del Tester). Sin mocks/`page.route`/overrides; Playwright Chromium real + HTTP directo; workdirs aislados en `tests/.tmp/imp20-*`, nunca `temporary/` ni `%TEMP%`. CA-02: Uvicorn real `:8000` con `DOCLENZ_APP_ROOT`, DB, storage y dist aislados, bytes reales de SPA/assets, health/404 API/docs/openapi, traversal incluido doble encoding, HEAD, CORS/CSRF/mutaciones reales, navegador real y 0 pageerror/5xx. CA-03: `build-release.py` real en salida aislada para 1.0.0/1.0.1, manifiesto/SHA-256/VERSION/prohibidos/whitelist/installer exacto/parseo PowerShell/sin Invoke-Expression. CA-04: root aislado con `.env` sintético, centinela en `data/`, SQLite migrada+seed y comprobante sintético; aplicar real directo (`DOCLENZ_MANAGED_RESTART=0`) con `applied`, UI v1.0.0→v1.0.1, `.env`, `data/`, usuarios y documentos intactos, respaldo preventivo válido, staging limpio, `last_update_status=applied`, errores reales 422/403 y RBAC. `finally` garantiza `_stop_production_server` con assert de puerto 8000 libre + `_cleanup_workdir`.
- **0 rutas del host/secretos:** `check-hygiene.py = 0` cubre S106, `test_imp20_production.py` y evidencias Tester.
- **Estado documental (22:40, ver evidencia `IMP20-auditor-final-e2e-review.txt`):**
  - **Presentes y coherentes sobre `3381cea`:** `IMP20-T03-final-ca02-production.json` (index real servido coincide; assets reales `index-wXpOXjbp.js` e `index-CVmCDmhK.css`; traversal 404; CSRF `patch_8000=200`, `patch_localhost=200`, `patch_foreign=403`, `delete_foreign=403`, `delete_8000=204`; 0 pageerror/5xx), `IMP20-T03-final-ca03-release.json` (`jwt_secret_removed=true`, `powershell_parser` OK para ambos scripts, `prohibited_entries=0`, `pycache_entries=0`, `invoke_expression=0`, update/installer 1.0.0 y 1.0.1 con `VERSION` sellado, `apply_payload_reverify=true`, `installer_dev_ancestor_check=true`), `IMP20-T03-final-ca04-update.json` (`l01_version_mismatch_rejected=true`, `l01_empty_files_rejected=true`, `l01_valid_v101_accepted=true`, `UPDATE_MANIFEST_INVALID` visible en UI, `applied` v1.0.1, `.env`, centinela, `data/`, usuarios y documentos preservados, respaldo preventivo, staging limpio, RBAC user, 0 pageerror/5xx). El test dedicado incluye aserciones reales nuevas para `L01` (ZIPs de manifiesto incoherente/vacío vía UI/API) y mantiene las de CA-02..CA-04.
  - **Precisión de evidencia (INFO `I03`, no defecto de producto):** en `final-ca03-release.json`, los campos `installer_dev_ancestor_check` e `apply_payload_reverify` se escriben como `true` en el test dedicado a partir de comprobaciones estáticas del contenido de los scripts (`Test-DevelopmentFolderOrAncestor`/`Assert-PayloadMatchesArchive` presentes), no de una ejecución viva de `install-doclenz.ps1`/`apply-update.ps1` (imposible para el instalador GUI); la ejecución real de `apply-update.ps1` con `archive.zip` y tamper está en `IMP20-T01-smoke.txt`. Se recomienda nombrar esos campos como chequeo estático o no presentarlos como ejecución viva.
  - **Pendiente de confirmación documental:** `IMP20-T03-tester.md` sigue declarando HEAD verificado `152fe5f` (Gate 107/107, 108 nodos, backend 1071, frontend 742) y las evidencias Gate/suites (`IMP20-T03-e2e-*`, `gate-pytest`, `tester-frontend-suite`, `tester-backend-*`, `tester-teardown-final`) mantienen timestamps 21:57–22:22 de `152fe5f`, mientras `IMP20-T03-final-teardown-baseline.txt` ya cita `3381cea`. La re-verificación final del Gate/suites y el reporte Tester sobre `3381cea` quedan pendientes de confirmación documental (no se detectaron defectos en la revisión estática del código E2E).

### 8. Hallazgo residual del Loop 2 (7 campos)

| ID | Severidad | Archivo:línea | Causa / síntoma | Impacto | Fix sugerido | Evidencia / Recomendación |
|---|---|---|---|---|---|---|
| `L06` | LOW | `tests/frontend/imp20-t02-loop2.test.tsx` (untracked); `3381cea` no lo incluye; referenciado en `docs/architecture/04-api-and-component-contract.md` §22 y en `reports/implementation/IMP20/IMP20-T02-designer.md` | El commit de producto `3381cea` corrige `SystemTab.tsx` y actualiza docs/reportes, pero no versiona el archivo de prueba nuevo (existe solo en el árbol de trabajo). | Un checkout limpio de `3381cea` no contiene las 3 pruebas de regresión de `L05` (la suite frontend queda en 742 en lugar de 745) pese a que la documentación/evidencia del commit afirma 91 archivos/745 pruebas. Sin impacto en runtime/seguridad; riesgo de pérdida de cobertura si no se versiona. | `git add tests/frontend/imp20-t02-loop2.test.tsx` en el commit de cierre (junto con `tests/e2e/battery.py`, `tests/e2e/test_imp20_production.py`, `IMP20-T03-tester.md` y evidencias Tester cuando termine la re-verificación) y revalidar la suite/higiene. | **CORROBORATED** (`git ls-files` vacío; `?? tests/frontend/imp20-t02-loop2.test.tsx` en `git status`). **RECOMENDACIÓN: REMEDIATE** en el commit de cierre. |

`L02` (descarga `uv` `latest` sin versión fija/checksum) permanece **LOW diferido a `P-05b`** sin `G-10`; `I01` (`frontend/package.json` en `0.1.0`) permanece informativo. Sin `CRITICAL`/`HIGH`/`MEDIUM` restantes y sin `RIESGO ACEPTADO`.

### 9. Evidencias de reauditoría

- `reports/audits/IMP20/evidence/IMP20-auditor-final-scope.txt`
- `reports/audits/IMP20/evidence/IMP20-auditor-final-findings.txt`
- `reports/audits/IMP20/evidence/IMP20-auditor-final-static.txt`
- `reports/audits/IMP20/evidence/IMP20-auditor-final-e2e-review.txt`
- `reports/audits/IMP20/evidence/IMP20-auditor-final-hygiene.txt`
