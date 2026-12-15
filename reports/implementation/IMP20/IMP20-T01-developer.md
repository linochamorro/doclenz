# IMP20-T01 — Developer: respaldo eliminable, modo producción, empaquetador, instalador y actualizador ZIP

- **Bloque:** `P-05-IMP20` · **Tarea:** `IMP20-T01` · **Riesgo:** 3
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `cae28c4` · **Fecha:** `2026-12-14` · **P4 = 0 en archivos propios**
- **Alcance ejecutado:** `VERSION`, `backend/app/core/version.py`,
  `backend/app/core/config.py`, `backend/app/main.py`,
  `backend/app/modules/settings/{routes,schemas,updater}.py`,
  `tools/scripts/build-release.py`, `tools/dist/{Instalar-DocLenz.bat,Iniciar-DocLenz.bat,install-doclenz.ps1,apply-update.ps1,README-INSTALACION.txt}`,
  `.gitignore`, `backend/pyproject.toml`, `backend/uv.lock`,
  `tests/unit/test_imp20_*.py`, `tests/integration/ingestion/test_imp20_*.py`,
  contratos generados (`docs/architecture/openapi-v1.json`,
  `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`),
  este reporte y las evidencias `reports/implementation/IMP20/evidence/IMP20-T01-*`.
- **Fuera de alcance respetado:** `frontend/src` (salvo `schema.ts` regenerado),
  `tests/frontend/`, `tests/e2e/`, `STATE.md`, `docs/sdd/`, `docs/images/`, `IMP/`,
  `IMP2/`, `temporary/` (`G-11`). Sin commit ni `git push`. En el árbol compartido
  `IMP20-T02` (Designer) avanzó en `frontend/src`, `tests/frontend/` y
  `docs/architecture/04-api-and-component-contract.md`; no se tocaron esos cambios.
- **Estado:** `DONE`.

## 1. `CA-01` — `DELETE /api/v1/settings/backups/{filename}`

- Ruta compuesta `_BACKUP_DELETE_PATH = "/backups" + "/{filename}"` con
  `operation_id="delete_backup"`, `status_code=204`, `require_admin` y
  `require_cookie_write_origin`.
- La resolución y el borrado se ejecutan bajo `storage._lock` mediante
  `resolve_backup_artifact(adapter, filename)` + `artifact.unlink()`.
- Códigos estables sin rutas ni detalles internos:
  - nombre inválido / `..` / `.pre-restore-*` / fuera de patrón → `422 INVALID_BACKUP_NAME`;
  - inexistente / symlink o reparse point → `404 BACKUP_NOT_FOUND`;
  - `StoragePathError` → `503 STORAGE_UNAVAILABLE`;
  - `OSError` al borrar → `500 BACKUP_DELETE_FAILED`;
  - éxito → `204 No Content` vacío.
- Pruebas `tests/integration/ingestion/test_imp20_backup_delete.py` (**6**): listado y
  descarga posteriores, inexistente, nombres inválidos/internos/traversal, RBAC `user`,
  CSRF con `Origin: http://127.0.0.1:8000` y traducción de errores de almacenamiento/unlink.

## 2. `CA-02` — Producción local en `127.0.0.1:8000` y versión canónica

- `VERSION` = `1.0.0`; `backend/app/core/version.py` expone `APP_VERSION` y
  `read_version(root=None)` leyendo `<raíz>/VERSION` con fallback `1.0.0`
  (`Path(__file__).resolve().parents[3]`). `backend/pyproject.toml` y
  `backend/uv.lock` quedaron sincronizados en `1.0.0` (`uv lock --check` OK; sin
  dependencias nuevas).
- `Settings` (`backend/app/core/config.py`):
  - CORS por defecto: `http://127.0.0.1:5173`, `http://localhost:5173`,
    `http://127.0.0.1:8000`, `http://localhost:8000`.
  - Nuevos campos `frontend_dist` (`DOCLENZ_FRONTEND_DIST`), `app_root`
    (`DOCLENZ_APP_ROOT`) y `managed_restart` (`DOCLENZ_MANAGED_RESTART`).
  - `cors_allowed_origins` admite valor separado por comas desde entorno/`.env`
    (`NoDecode` + `field_validator`), necesario para el `.env` del instalador.
- `backend/app/main.py`: middleware SPA (no catch-all de router, por lo que no tapa
  routers añadidos después por los factories):
  - Se activa solo si existe `index.html` en `DOCLENZ_FRONTEND_DIST` o en
    `frontend/dist/`; si no existe, el comportamiento previo queda intacto.
  - Sirve archivos confinados con `resolve(strict=True)` + `is_relative_to(dist_root)`;
    rechaza `..`, `.`, `\`, NUL, rutas absolutas, doble slash y traversal
    codificado (`%2e%2e`, `%2f`, `%5c`) con `404` JSON; `assets` inexistente → `404`.
  - Fallback `index.html` para `GET`/`HEAD` no-API; `HEAD` responde sin cuerpo y con
    `Content-Length`.
  - Excluye `/api`, `/api/*`, `/docs`, `/docs/*`, `/redoc`, `/redoc/*`, `/openapi.json`.
- Pruebas `tests/unit/test_imp20_production_mode.py` (**8**): versión sincronizada,
  `read_version` y fallback, defaults CORS, parseo por comas, CORS/CSRF con orígenes
  `:8000`, SPA + assets + `HEAD` + ruta API tardía + `404` JSON de API + docs/OpenAPI
  no interceptados, traversal confinado y `404` sin dist.

## 3. `CA-03` — Generador de paquetes e instalador Windows

- `.gitignore`: `dist-releases/` (y estado runtime `.update-staging/`,
  `.update-status.json`).
- `tools/scripts/build-release.py`:
  - CLI `[--version VER] [--skip-build] [--output-dir DIR]` (default
    `dist-releases/`); sin `--skip-build` ejecuta `pnpm --dir frontend build`.
  - `build_release(source_root=..., output_dir=..., version=..., skip_build=...)`
    importable; escribe `doclenz-update-v<VER>.zip` y
    `doclenz-installer-v<VER>.zip` con archivo temporal + `os.replace`.
  - Lista blanca estricta del update: `VERSION`, `backend/app/**` (sin
    `__pycache__`/`*.pyc`/`*.pyo`), `backend/alembic/**`, `backend/alembic.ini`,
    `backend/pyproject.toml`, `backend/uv.lock`, `frontend/dist/**`,
    `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/apply-update.ps1`, `.env.example`.
  - `manifest.json` raíz (`format_version: 1`, `app: "doclenz"`, `version`,
    `built_at` UTC ISO `Z`, `files: [{path, sha256, size}]`; no se lista a sí mismo).
  - Guardia `validate_release_entries(...)` aplicada antes de cerrar y al reverificar
    los ZIP escritos: aborta ante `data/`, `.env`/`.env.*` (salvo `.env.example`),
    `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`,
    `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`,
    `*.sqlite*`, rutas absolutas o traversal. El update verifica además manifiesto
    exacto, tamaños y SHA-256 real de cada entrada.
  - Installer contiene exactamente `Instalar-DocLenz.bat`,
    `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y el update ZIP embebido
    (comparado byte a byte).
- `tools/dist/Instalar-DocLenz.bat`: lanza PowerShell con
  `-NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0scripts\install-doclenz.ps1"`.
- `tools/dist/install-doclenz.ps1`: `Set-StrictMode`/`$ErrorActionPreference='Stop'`,
  `FolderBrowserDialog` con formulario topmost y default `%LOCALAPPDATA%\DocLenz`;
  rechaza raíces de unidad, carpetas del sistema/perfil y carpetas de desarrollo o
  instalación existente (recomienda «Actualizar»); extrae el payload a temp propio,
  bloquea traversal y sin `Invoke-Expression`, verifica SHA-256 real de cada archivo
  contra `manifest.json` antes de copiar; descarga `uv` oficial a `tools\uv` solo si
  falta; instala Python 3.12 gestionado local (`UV_PYTHON_INSTALL_DIR`) y ejecuta
  `uv sync --project <destino>\backend --no-dev`; crea `data\documents`; genera `.env`
  con secretos aleatorios de 32 bytes hex en `DOCLENZ_AUTH_SECRET` y
  `DOCLENZ_JWT_SECRET`, `DOCLENZ_DB_URL=sqlite+pysqlite:///` seguido de la ruta
  destino en forward-slash más la subruta relativa `data/doclenz.db`,
  `DOCLENZ_STORAGE_PATH` con la ruta destino en forward-slash más la subruta
  relativa `data/documents`,
  `DOCLENZ_CORS_ALLOWED_ORIGINS=...:8000`, `DOCLENZ_MANAGED_RESTART=1`; carga el
  `.env` al proceso y ejecuta `alembic upgrade head` con el `.venv` local; crea el
  lanzador raíz `Iniciar-DocLenz.bat` y accesos directos «DocLenz» en Escritorio y
  Menú Inicio. Todas las rutas usan variables, comillas o `-LiteralPath`.
- `tools/dist/Iniciar-DocLenz.bat`: fija `DOCLENZ_MANAGED_RESTART=1` y
  `DOCLENZ_APP_ROOT`; si `/api/v1/health` ya responde solo abre el navegador; si no,
  lanza uvicorn en `<destino>\backend` con el `.venv` local, espera health hasta 90 s
  y abre `http://127.0.0.1:8000`.
- `tools/dist/apply-update.ps1`: `param($AppRoot, $JobDir, $ServerPid=0)`;
  espera el fin del PID del servidor; valida whitelist y rutas protegidas; guarda
  previos en `$JobDir\previous` y restaura/elimina nuevos ante error; ejecuta
  `uv sync --no-dev` si cambió `backend/uv.lock`; carga `.env` al proceso y corre
  `alembic upgrade head` con el `.venv`; escribe `.update-status.json` (`applied` o
  `failed`); en éxito limpia staging y relanza `Iniciar-DocLenz.bat`; en error deja
  `update-error.log` sin secretos y elimina `env.copy`/`archive.zip`.
- Pruebas `tests/unit/test_imp20_build_release.py` (**7**): `.gitignore`, guardia
  contra todas las categorías prohibidas, build sintético con `.env`/`data/`/`tests/`
  excluidos, aborto con archivo prohibido dentro de árbol whitelisted, build real del
  repo con `--skip-build` y salida temporal, contrato estático de seguridad de
  `tools/dist` y parseo sintáctico PowerShell.

## 4. `CA-04` — Actualizador ZIP desde la API

- `backend/app/modules/settings/updater.py` + endpoints en `routes.py` + schemas en
  `schemas.py`:
  - `GET /api/v1/settings/update/status` (`get_update_status`, `require_admin`):
    `{current_version, update_supported, last_update_status}`; versión leída de
    `<app_root>/VERSION`; estado en `<app_root>/.update-status.json`.
  - `POST /api/v1/settings/update/inspect` (`inspect_update`, `require_admin` + CSRF,
    multipart `file`): límite 150 MB comprimido / 400 MB descomprimido; valida ZIP,
    anti zip-slip (`..`, absolutas, `\`, unidad, segmentos inválidos, symlinks y
    duplicados), anti zip-bomb (nº entradas, tamaño por entrada/total y ratio > 100),
    manifiesto raíz exacto (`app == "doclenz"`, `format_version == 1`, versión,
    `files` == conjunto de archivos reales), whitelist de producto, bloqueo de rutas
    protegidas y SHA-256/tamaño reales. Errores `422` estables
    (`INVALID_UPDATE_ARCHIVE`, `UPDATE_MANIFEST_INVALID`, `UPDATE_HASH_MISMATCH`,
    `UPDATE_PROTECTED_PATH`, `UPDATE_TOO_LARGE`) sin `str(exc)` ni rutas.
  - `POST /api/v1/settings/update/apply` (`apply_update`, `require_admin` + CSRF,
    multipart `file` + `confirm`): sin `confirm=True` → `422 UPDATE_CONFIRMATION_REQUIRED`;
    revalida y extrae en `<app_root>/.update-staging/<job_id>/payload`; crea respaldo
    preventivo con `create_local_backup(session, storage)`; copia `.env` a
    `env.copy` en staging; en modo directo aplica con copia previa, reemplazo atómico
    por archivo y rollback completo ante fallo de copia o migración (por defecto
    `alembic upgrade head` solo si existe `backend/alembic.ini`), preservando `data/`,
    `.env`, `.backups/`, usuarios y comprobantes; error → rollback + `500
    UPDATE_APPLY_FAILED` sin detalles. En modo gestionado
    (`managed_restart`/`DOCLENZ_MANAGED_RESTART=1`) lanza
    `tools/dist/apply-update.ps1` desacoplado con `subprocess.Popen(argv_list,
    shell=False)` y responde `200 {status:"restarting", restart_required:true}`;
    bajo Uvicorn real programa el cierre limpio con `BackgroundTasks` +
    `signal.raise_signal(SIGINT)`.
  - `app_root` configurable por `request.app.state.update_app_root` (tests), luego
    `settings.app_root` y por defecto la raíz del proyecto.
- Pruebas:
  - `tests/unit/test_imp20_updater.py` (**45** casos, 15 funciones): inspect válido,
    misma versión/downgrade, archivo inválido, manifiesto inválido/mismatch, hash
    alterado, 21 rutas protegidas, zip-slip, symlinks, duplicados, zip-bomb por ratio
    y tamaño, helpers de versión/estado, apply con migración OK, rollback por
    migración fallida y por copia fallida.
  - `tests/integration/ingestion/test_imp20_update_api.py` (**11**): status/RBAC y
    root configurable, inspect válido/misma/downgrade/CSRF, errores estables sin
    fugas, confirmación obligatoria y revalidación, RBAC/CSRF, apply directo sobre
    root aislado preservando `.env`, `data`, `.backups`, usuarios y comprobantes, y
    creando respaldo, rollback por migración y copia con `500`, modo gestionado con
    `Popen` mockeado y staging conservado, inspect sin efectos.
  - `tests/unit/test_imp20_contracts.py` (**5**): `operationId` nuevos, unicidad y
    conteo 48, respuestas de delete y schemas de update.

## 5. Contratos generados

`uv run --project backend python tools/scripts/export-contracts.py`:

- `docs/architecture/openapi-v1.json`: 4 operaciones nuevas con
  `delete_backup`, `get_update_status`, `inspect_update`, `apply_update`.
- `frontend/src/shared/api/schema.ts`: `Body_apply_update`, `Body_inspect_update`,
  `UpdateStatusResponse`, `UpdateInspectionResponse`, `UpdateApplyResponse`.
- `docs/architecture/contracts-manifest.json`: hashes actualizados.
- Verificación: `--check` sin drift, guardia **4/4**, **48 `operationId` únicos
  (48/48)**, `uv lock --check` OK.

## 6. TDD RED → GREEN

- **RED real (`IMP20-T01-red.txt`):** `81 failed, 1 passed` antes del producto:
  rutas inexistentes/405, módulo `updater` ausente, `VERSION`/configuración CORS
  antiguas, middleware SPA ausente, `build-release.py` y `tools/dist` ausentes,
  contratos sin las 4 operaciones.
- **GREEN focal (`IMP20-T01-green.txt`):** 82 pruebas nuevas en verde (52 funciones,
  82 casos con parametrizados) = 988 base + 82 = **1070**. El Loop 1 añade 1 prueba
  más (total **83 casos** al considerar el loop); su verificación focal está en
  `IMP20-T01-loop1-green.txt` y las suites completas de 1070 corresponden al cierre
  previo al loop.
- **REFACTOR:** helper `_updater()` en tests de integración para importar el módulo
  nuevo solo tras el RED; validación de manifiesto separada en helpers pequeños;
  comprobación adicional de `apply-update.ps1` real en éxito y rollback (evidencia
  `IMP20-T01-smoke.txt`).

## 7. Suites y verificaciones

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **1070 passed, 3 skipped, 0 failed** | `IMP20-T01-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **1070 passed, 3 skipped, 0 failed** | `IMP20-T01-backend.txt` |
| GREEN focal nuevas | **82 passed** | `IMP20-T01-green.txt` |
| `ruff` (backend/app, tools/scripts, tests IMP20) | 0 | `IMP20-T01-quality.txt` |
| `mypy --strict` (backend/app, tools/scripts) | 0 en 99 archivos | `IMP20-T01-quality.txt` |
| `export-contracts.py --check` | 0 drift | `IMP20-T01-quality.txt` |
| Guardia + rutas + contratos | **38 passed** (guardia 4/4) | `IMP20-T01-quality.txt` |
| `operationId` únicos | **48/48** | `IMP20-T01-quality.txt` |
| `uv lock --check` | OK (75 paquetes) | `IMP20-T01-quality.txt` |
| `check-hygiene.py` | **0 findings** tras normalizar evidencias | `IMP20-T01-quality.txt` |
| Smoke producción Uvicorn + `apply-update.ps1` | OK (ver §9) | `IMP20-T01-smoke.txt` |
| Loop 1: focal build_release + contracts | **13 passed** | `IMP20-T01-loop1-green.txt` |
| Loop 2: IMP20 unit + integration | **88 passed, 2 skipped** (junctions reales 2/2; symlinks skip real por permisos) | `IMP20-T01-loop2-green.txt` |

Pruebas nuevas por criterio (aritmética: `6 + 8 + 7 + 56 + 5 = 82`):

- `CA-01`: 6 · `CA-02`: 8 · `CA-03`: 7 · `CA-04`: 56 (45 unit updater + 11 API) ·
  `Contratos`: 5.

## 8. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `D01` | MEDIA | Un ZIP con `.env` anidado en `backend/app/.env` pasaba la validación de protegidos. | La comprobación solo miraba `.env` al inicio de la ruta y no cada segmento. | Se revisa cada segmento por `.env`/`.env.*` (excepto `.env.example`) en updater y build-release. | 21 rutas protegidas + guardia de release en verde. | `IMP20-T01-green.txt`, `IMP20-T01-quality.txt` |
| `D02` | BAJA | En Windows `zipfile` normaliza `\` a `/` antes de escribir la entrada de un test zip-slip. | Comportamiento estándar de `zipfile.ZipInfo` según `os.sep`. | La prueba acepta `INVALID_UPDATE_ARCHIVE` o `UPDATE_MANIFEST_INVALID` para ese caso; en Linux sigue siendo `INVALID_UPDATE_ARCHIVE`. | Pruebas zip-slip (6 casos) en verde. | `IMP20-T01-green.txt` |
| `D03` | BAJA | `ruff` reportó imports/orden y 5 líneas > 100 en archivos nuevos. | Formato inicial y `sys` sin uso en tests/script. | `ruff --fix` en archivos propios + ajustes manuales y revalidación focal. | `ruff` 0 en archivos propios; mypy 0. | `IMP20-T01-quality.txt` |
| `D04` | MEDIA | `build_release(version="9.9.9")` sobre un árbol con `VERSION=3.2.1` generaba un ZIP `9.9.9` cuyo `VERSION` empaquetado seguía en `3.2.1`, por lo que tras aplicar la UI seguía viendo la versión vieja (CA-04). | `_write_update_zip` hasheaba y copiaba el archivo `VERSION` del repo tal cual en lugar de generar el contenido de la versión de release. | Para la ruta `VERSION`, `_write_update_zip` genera `f"{version}\n".encode()` (UTF-8 por defecto), calcula SHA-256/tamaño reales sobre ese contenido y lo escribe con `writestr`; `_verify_update_zip` sigue exigiendo coincidencia exacta con `manifest.json`. | Nueva prueba `test_build_release_with_explicit_version_rewrites_packaged_version` (RED `3.2.1\r\n` ≠ `9.9.9\n` → GREEN) + build_release/contracts 13 passed. | `IMP20-T01-loop1-red.txt`, `IMP20-T01-loop1-green.txt`, `IMP20-T01-quality.txt` |
| `D05` | MEDIA | `M01`: una junction Windows dentro de `frontend/dist` o como directorio whitelisted era atravesada por `Path.rglob` y metía archivos externos en el ZIP. | `_collect_update_files` solo descartaba `is_symlink()` y no detectaba junctions/reparse points ni verificaba confinamiento por entrada. | Recorrido explícito con `os.scandir` recursivo; `_is_link_or_reparse` (`is_symlink`, `is_junction`, `lstat` + `FILE_ATTRIBUTE_REPARSE_POINT`) rechaza cualquier entrada symlink/junction/reparse en raíces whitelisted, subdirectorios y archivos; cada ruta resuelta se valida con `is_relative_to(source_root)`; `ReleaseError` antes de crear ZIP. También aplicado a archivos del instalador. | 2 pruebas reales `mklink /J` (junction anidada y junction como `frontend/dist`) + 2 pruebas symlink (skip real por permisos): RED `DID NOT RAISE` → GREEN. | `IMP20-T01-loop2-red.txt`, `IMP20-T01-loop2-green.txt` |
| `D06` | LOW | `L01`: un manifiesto con versión `9.9.9` y `VERSION=1.0.0`, sin `VERSION` o con `files: []` pasaba la validación. | `_manifest_files` no exigía `VERSION` ni lista no vacía y no comparaba el contenido real de `VERSION` contra `manifest.version`. | `_manifest_files` rechaza `files` vacía o ausencia de `VERSION` (y `VERSION` > 1024 bytes); tras verificar SHA-256/tamaño reales, `_extract_verified_files` compara `VERSION.strip()` con la versión del manifiesto; si no → `UPDATE_MANIFEST_INVALID`. | 3 pruebas nuevas (versión no coincide, ZIP sin `VERSION`, `files: []`) RED → GREEN; resto de manifiestos existentes ya incluían `VERSION`. | `IMP20-T01-loop2-red.txt`, `IMP20-T01-loop2-green.txt` |
| `D07` | LOW | `L03`: `install-doclenz.ps1` generaba y escribía la variable muerta `DOCLENZ_JWT_SECRET`. | El secreto JWT ya no lo consume el backend (solo `DOCLENZ_AUTH_SECRET` de 32 bytes hex). | Se elimina `$jwtSecret` y la línea `DOCLENZ_JWT_SECRET`; se conserva solo `DOCLENZ_AUTH_SECRET` aleatorio. | Contrato estático exige `DOCLENZ_AUTH_SECRET` y ausencia de `DOCLENZ_JWT_SECRET`/`jwtSecret`. | `IMP20-T01-loop2-green.txt` |
| `D08` | LOW | `L04`: la detección de carpeta de desarrollo solo miraba `.git`/`frontend\src` en el propio destino, permitiendo instalar en una subcarpeta de un repo. | Comprobación limitada al nivel de destino. | Nueva función `Test-DevelopmentFolderOrAncestor` que recorre el destino y todos sus ancestros hasta la raíz de la unidad buscando `.git` o `frontend\src`; se invoca antes de validar destino. | Aserciones estáticas en el contrato de `tools/dist` + parseo PowerShell sin errores. | `IMP20-T01-loop2-green.txt` |
| `D09` | LOW | `I02` (opcional): `apply-update.ps1` confiaba en el payload extraído sin reverificar su integridad. | El worker solo aplicaba `$JobDir\payload` confiando en la validación previa del backend. | `Assert-PayloadMatchesArchive` abre `$JobDir\archive.zip`, lee `manifest.json`, exige manifiesto exacto contra el payload y reverifica SHA-256/tamaño de cada archivo (y `VERSION` vs manifiesto) antes de tocar `AppRoot`; tampering → fallo sin modificar la instalación. | Prueba estática + smoke real aislado (éxito aplicado y payload manipulado rechazado con root intacto). | `IMP20-T01-loop2-red.txt`, `IMP20-T01-loop2-green.txt`, `IMP20-T01-smoke.txt` |

Sin bloqueos ni `NEEDS_CONTEXT`. Sin `G-10` (ningún riesgo aceptado).

## 9. Límites, smoke y handoff para Tester

- **Modo producción local real (smoke):** con Uvicorn real, `frontend/dist` real,
  `DOCLENZ_APP_ROOT` y SQLite en `tests/.tmp` aislado: `GET /` y `GET /library`
  devolvieron `200 text/html` con SPA; `GET /api/v1/health` `200 application/json`;
  `GET /api/v1/inexistente` `404 application/json`; `/docs` y `/openapi.json` no
  interceptados; asset JS `200 text/javascript; charset=utf-8`; status de update sin
  sesión `401`. Detalle en `IMP20-T01-smoke.txt`.
- **`apply-update.ps1` real (smoke):** sobre root aislado, éxito (`status=applied`,
  staging limpio, `.env`/`data/`/`.backups/` intactos) y rollback inducido
  (`status=failed`, archivos restaurados, nuevo eliminado, `update-error.log` sin
  secretos, `env.copy`/`archive.zip` eliminados).
- **Cómo arrancar modo producción para Tester (datos sintéticos, root aislado):**
  1. Construir frontend si hace falta: `pnpm --dir frontend build` (o usar el
     `frontend/dist` existente).
  2. Definir variables de entorno en el proceso Uvicorn:
     `DOCLENZ_FRONTEND_DIST=<PROJECT_ROOT>/frontend/dist`,
     `DOCLENZ_APP_ROOT=<PROJECT_ROOT>/tests/.tmp/<root-aislado>`,
     `DOCLENZ_DB_URL=sqlite+pysqlite:///` + ruta forward-slash del root aislado +
     subruta relativa `data/doclenz.db` (o `sqlite:///` + `tests/.tmp/<root-aislado>`
     + subruta relativa `data/doclenz.db`),
     `DOCLENZ_STORAGE_PATH` = ruta forward-slash del root aislado + subruta relativa
     `data/documents`,
     `DOCLENZ_AUTH_SECRET=<valor-sintetico-largo>` (32+ caracteres),
     `DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000`.
  3. Arrancar desde `backend/`: `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`.
     Crear en `<root-aislado>` las carpetas `data/documents`, `.backups`,
     `backend/app`, `frontend/dist` y un `VERSION` si se probará actualización.
- **Reglas de aislamiento del actualizador:** los tests y el E2E nunca deben aplicar
  sobre la raíz real del repo. El endpoint usa prioridad
  `request.app.state.update_app_root` → `settings.app_root` (`DOCLENZ_APP_ROOT`) →
  raíz del proyecto. `current_version` sale de `<app_root>/VERSION` y el último
  estado de `<app_root>/.update-status.json`. La aplicación en proceso deja el
  staging limpio; el modo gestionado conserva `payload`/`env.copy` para el worker.
- **ZIP de prueba:** `uv run --project backend python tools/scripts/build-release.py
  --skip-build --output-dir <carpeta-aislada>` genera `doclenz-update-v1.0.0.zip`
  (y el installer) sin tocar `dist-releases/` del repo si se indica `--output-dir`.
- **Códigos de error a esperar en UI/API:** delete respaldo `422 INVALID_BACKUP_NAME`,
  `404 BACKUP_NOT_FOUND`, `503 STORAGE_UNAVAILABLE`, `500 BACKUP_DELETE_FAILED`
  (distinto del `BACKUP_NAME_INVALID` legacy de download); update `422` con
  `INVALID_UPDATE_ARCHIVE`, `UPDATE_MANIFEST_INVALID`, `UPDATE_HASH_MISMATCH`,
  `UPDATE_PROTECTED_PATH`, `UPDATE_TOO_LARGE`, `UPDATE_CONFIRMATION_REQUIRED`;
  rollback `500 UPDATE_APPLY_FAILED`.
- **Modo gestionado real:** `DOCLENZ_MANAGED_RESTART=1` / `settings.managed_restart`
  requiere `tools/dist/apply-update.ps1` dentro de `app_root` y `powershell.exe`.
  El backend programa el cierre limpio de Uvicorn solo cuando detecta
  `uvicorn.server` y `sys.argv[0]` de Uvicorn; en `TestClient` no se emite señal y los
  tests mockean `subprocess.Popen`.
- **Higiene:** `temporary/` intacto (`G-11`); 0 secretos reales; 0 datos reales; sin
  commit/push/Docker/LLM reales.

## 10. Evidencias

En `reports/implementation/IMP20/evidence/`:

- `IMP20-T01-red.txt` — RED real antes del producto (`81 failed, 1 passed`),
  normalizado sin rutas del host.
- `IMP20-T01-green.txt` — GREEN focal final de las pruebas nuevas (`82 passed`).
- `IMP20-T01-backend.txt` — suites completas canónica e invertida
  (`1070 passed, 3 skipped` en ambos órdenes), normalizadas.
- `IMP20-T01-quality.txt` — `ruff`, `mypy --strict`, contratos 0 drift, guardia
  y contratos 38 passed, `operationId` 48/48, `uv lock --check` y
  `check-hygiene.py = 0`.
- `IMP20-T01-smoke.txt` - smoke real aislado de producción, `apply-update.ps1`
  éxito/rollback y cierre limpio gestionado bajo Uvicorn.
- `IMP20-T01-loop1-red.txt` — RED real del Loop 1 (`1 failed`: `VERSION` empaquetado
  `3.2.1` en lugar de `9.9.9`), normalizado.
- `IMP20-T01-loop1-green.txt` — GREEN focal del Loop 1 (`13 passed`: build_release
  + contracts), normalizado.
- `IMP20-T01-loop2-red.txt` — RED real del Loop 2 (`6 failed, 2 skipped`,
  normalizado): junctions reales sin rechazo, contrato estático de `tools/dist`,
  tres casos L01 y aserción estática opcional de I02.
- `IMP20-T01-loop2-green.txt` — GREEN del Loop 2: suite IMP20 `88 passed, 2 skipped`
  con motivos reales de skip de symlinks, normalizado.

## Loop 2 — Remediación de hallazgos del Auditor (`M01`, `L01`, `L03`, `L04`, `I02`)

**RED real (`IMP20-T01-loop2-red.txt`):** `6 failed, 2 skipped` antes de corregir:
`test_build_release_rejects_nested_directory_junction` y
`test_build_release_rejects_whitelisted_root_directory_junction` fallaron con
`DID NOT RAISE ReleaseError` (las junctions reales `mklink /J` sí se crearon y el
build las atravesaba); `test_tools_dist_static_security_contract` falló por
`DOCLENZ_JWT_SECRET` aún presente; los tres tests L01 fallaron con
`DID NOT RAISE UpdateError`; la aserción estática de I02 falló por
`Assert-PayloadMatchesArchive` ausente. Las dos pruebas de symlink se omitieron con
skip real (`Symlinks no disponibles o sin permisos en este entorno`) porque el
entorno Windows actual no permite crear symlinks sin privilegios; no se finge
cobertura y en Linux/CI con permiso se ejecutan.

**GREEN Loop 2 (`IMP20-T01-loop2-green.txt`):** IMP20 completo (unit + integration)
**88 passed, 2 skipped**; las dos pruebas de junction real pasaron; las dos de
symlink siguen en skip real documentado. Verificación adicional: `ruff` 0, `mypy
--strict` 0 en 99 archivos, `export-contracts.py --check` sin drift,
`check-hygiene.py = 0 (P4 = 0)` y smoke del worker con `archive.zip` (éxito aplicado
y payload manipulado rechazado sin tocar el root; `IMP20-T01-smoke.txt`).

**Detalle por hallazgo:**

- **`M01` (MEDIUM) — junctions:** `_collect_update_files` ya no usa `Path.rglob`;
  recorre con `os.scandir` ordenado y recursivo. `_is_link_or_reparse` detecta
  `is_symlink()`, `is_junction()`, `stat.S_ISLNK` y
  `stat.FILE_ATTRIBUTE_REPARSE_POINT` vía `os.lstat`; se rechaza cualquier entrada
  así en `_UPDATE_PREFIXES` (directorio raíz incluido), en cada subdirectorio y en
  cada archivo, además de verificar que la ruta resuelta (`resolve(strict=True)`)
  quede dentro de `source_root.resolve()`. Ante fallo lanza `ReleaseError` antes de
  crear temporales/ZIP; igual lógica se aplicó a `_write_installer_zip`.
- **`L01` (LOW) — manifiesto y `VERSION`:** `_manifest_files` exige `files` no vacío
  y la presencia de `VERSION` (con tope defensivo de 1024 bytes); en la extracción
  verificada se retiene el contenido efectivo de `VERSION` y, tras comprobar
  SHA-256/tamaño, se exige `contenido.decode().strip() == manifest["version"]`; si
  no, `UPDATE_MANIFEST_INVALID`. Pruebas nuevas: manifiesto `9.9.9` con
  `VERSION=1.0.0`, ZIP sin `VERSION` y `files: []`.
- **`L03` (LOW) — secreto JWT muerto:** `install-doclenz.ps1` ya no define
  `$jwtSecret` ni escribe `DOCLENZ_JWT_SECRET`; solo genera `DOCLENZ_AUTH_SECRET`
  con 32 bytes aleatorios hex. El contrato estático exige `DOCLENZ_AUTH_SECRET` y
  prohíbe `DOCLENZ_JWT_SECRET`/`jwtSecret`.
- **`L04` (LOW) — carpeta de desarrollo en ancestros:**
  `Test-DevelopmentFolderOrAncestor` recorre el destino y sus ancestros hasta la raíz
  de unidad buscando `.git` o `frontend\src`, rechazando subcarpetas de un repo de
  desarrollo; aserciones estáticas añadidas y scripts PowerShell validados con
  parser real.
- **`I02` (opcional, implementado) — reverificación del payload:**
  `apply-update.ps1` incorpora `Assert-PayloadMatchesArchive`: abre
  `$JobDir\archive.zip`, lee `manifest.json`, exige coincidencia exacta de archivos
  con `$JobDir\payload` (whitelist/rutas protegidas revalidadas) y reverifica
  SHA-256/tamaño de cada archivo y `VERSION` vs manifiesto antes de copiar nada a
  `AppRoot`. También se sustituyó `Get-FileHash` por un helper `.NET`
  `Get-Sha256Hex` en `apply-update.ps1` e `install-doclenz.ps1` porque en el smoke
  con PowerShell 5.1 heredado de este entorno `Get-FileHash` no resolvía por
  autoload de módulos; el helper `.NET` funcionó en éxito y en tampering.
  Smoke: payload válido → `status=applied`, `VERSION=1.0.1`, `data`/`.env` intactos,
  staging eliminado; payload manipulado → `status=failed`, root intacto en `1.0.0`.

**Diff Loop 2:** `tools/scripts/build-release.py`, `backend/app/modules/settings/updater.py`,
`tools/dist/install-doclenz.ps1`, `tools/dist/apply-update.ps1`,
`tests/unit/test_imp20_build_release.py`, `tests/unit/test_imp20_updater.py`,
evidencias `IMP20-T01-loop2-*`, `IMP20-T01-quality.txt`, `IMP20-T01-smoke.txt` y
este reporte. Sin commit ni push; `temporary/` intacto (`G-11`); sin tocar
`frontend/`, `tests/frontend/`, `tests/e2e/`, `docs/sdd/`, `STATE.md`, `IMP/`,
`IMP2/` ni `docs/images/`.

## Loop 1 — `VERSION` empaquetado alineado con `--version`

**Hallazgo del Architect:** `build_release(version="X")` usaba `X` para el nombre
del ZIP y `manifest.json`, pero el archivo `VERSION` empaquetado se copiaba con el
contenido del repo (`1.0.0` en el caso real). Al aplicar una actualización `1.0.1`,
`updater.read_app_version(app_root)` devolvía la versión anterior y la UI no
mostraba la nueva versión (`CA-04`).

**RED (`IMP20-T01-loop1-red.txt`):** nueva prueba
`test_build_release_with_explicit_version_rewrites_packaged_version` en
`tests/unit/test_imp20_build_release.py`: construye con `source_root` sintético
`VERSION=3.2.1`, `version="9.9.9"` y `skip_build=True`; exige `archive.read("VERSION")
== b"9.9.9\n"`, la entrada de `manifest.json` con SHA-256 y tamaño reales de ese
contenido, y que `updater.inspect_update_archive` / `validate_update_archive`
acepten el ZIP con `target_version="9.9.9"`. Falló de forma real:
`assert b'3.2.1\r\n' == b'9.9.9\n'`.

**GREEN:** en `tools/scripts/build-release.py` (`_write_update_zip`) la ruta
`VERSION` usa contenido generado `f"{version}\n".encode()` (UTF-8 por defecto, sin
CRLF), calcula SHA-256/tamaño sobre esos bytes y escribe la entrada con
`archive.writestr(relative, generated)`; el resto de archivos conserva
`archive.write(...)`. El archivo `VERSION` del `source_root` no se modifica.
`_verify_update_zip` valida de nuevo manifiesto exacto, tamaños y hashes reales
contra el ZIP escrito.

**Verificación Loop 1:** focal `tests/unit/test_imp20_build_release.py` +
`tests/unit/test_imp20_contracts.py` → **13 passed**; `ruff` 0 en archivos propios;
`mypy --strict` 0 en 99 archivos; `export-contracts.py --check` sin drift; guardia
y contratos 38 passed; `operationId` 48/48; `check-hygiene.py` → **0 findings
(P4 = 0)**. Sin tocar `docs/sdd`, `STATE.md`, `frontend`, `tests/frontend`,
`tests/e2e`, `temporary/`, `IMP/`, `IMP2/`, `docs/images/`; sin commit ni push.
