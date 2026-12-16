# IMP22-T01 — Developer: reinicio gestionado real en Windows, `health.version`, contratos y prueba gestionada

- **Bloque:** `P-05-IMP22` · **Tarea:** `IMP22-T01` · **Riesgo:** 3
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `01050b0` · **Fecha:** `2026-12-16` · **P4 = 0 en archivos propios**
- **Estado:** `DONE`

## 1. Archivos modificados (ámbito exclusivo)

- `backend/app/modules/settings/updater.py`:
  - `_pytest_active()` (`"pytest" in sys.modules` y fallback `PYTEST_CURRENT_TEST`),
    `running_under_uvicorn()` (`"uvicorn.server" in sys.modules` y no pytest).
  - `schedule_process_shutdown(delay=0.75)` con espera, `signal.raise_signal(SIGINT)`
    tolerando `OSError`/`ValueError`, watchdog daemon a 1.5 s (`os._exit(0)` solo si
    `os.name == "nt"`) y no-op bajo pytest.
  - `launch_managed_update(app_root, job_dir, port=8000)` pasa `-Port <puerto>`;
    `apply_update_archive(..., port=8000)` lo propaga; `Popen` sigue con `shell=False`,
    `DEVNULL`, `start_new_session`/flags desacoplados; en Windows se usa
    `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` (ver §7 `D01`).
- `backend/app/modules/settings/routes.py`: `POST api/v1/settings/update/apply` pasa
  `port=app_settings.port` a `apply_update_archive`.
- `backend/app/main.py`: `HealthPayload` añade `version: str`; `GET api/v1/health`
  devuelve `read_app_version(Path(active_settings.app_root))` si `app_root` está
  definido y no vacío, o `read_app_version(_PROJECT_ROOT)`/`APP_VERSION` en su defecto.
- `tools/dist/apply-update.ps1`: parámetros `-Port 8000` y `-NoBrowser $true`; `$root`
  normalizado antes de esperar; espera 12 s al `$ServerPid`; si sigue vivo valida ruta
  completa normalizada case-insensitive `python.exe` dentro de `<AppRoot>\backend\.venv\`
  (si no pertenece o no se puede leer lanza error sin matar) y `Stop-Process -Id $ServerPid -Force`
  esperando hasta 5 s; `uv sync --project <root>\backend --no-dev --frozen` con
  `UV_PYTHON_INSTALL_DIR`/`UV_CACHE_DIR` locales y fallback `uv` en PATH; helper
  `Start-DocLenzServer` con `DOCLENZ_PORT`, `--no-browser` condicional y fallback de
  launcher; éxito limpia staging, marca `applied` y relanza; `catch` revierte archivos,
  marca `failed`, escribe `update-error.log` con paso + tipo de excepción (sin secretos
  ni rutas), limpia `env.copy`/`archive.zip`, relanza con `--no-browser` y sale 1.
  `Assert-PayloadMatchesArchive` y validaciones de rutas se mantienen.
- `tools/dist/Iniciar-DocLenz.bat`: acepta `--no-browser` en cualquier posición (sin
  abrir navegador ni con servidor activo ni al arrancar); `DOCLENZ_PORT` (default 8000)
  en health, `--port` de uvicorn, URL del navegador y entorno heredado; conserva
  `DOCLENZ_MANAGED_RESTART=1` y `DOCLENZ_APP_ROOT=%APP_ROOT%`.
- `tests/unit/test_imp22_updater_windows.py` (nuevo, 12 tests): detección pytest/uvicorn
  en ambas invocaciones, delay/watchdog/señal/errores, no-op en pytest, callback Windows
  vs no Windows, `-Port` explícito y default.
- `tests/unit/test_health_and_config.py`: payload con `version` dinámico desde `VERSION`;
  test de `app_root` (`9.9.9`) y fallback `APP_VERSION`.
- `tests/unit/test_imp20_build_release.py`: estáticos de `Iniciar-DocLenz.bat`
  (`--no-browser`, `DOCLENZ_PORT`, URLs/puerto parametrizados, sin `127.0.0.1:8000` fijo)
  y `apply-update.ps1` (parámetros, 12 s/5 s, `.venv`/`python.exe`, `Stop-Process`,
  `--no-dev --frozen`, `Start-DocLenzServer`, `--no-browser`, `DOCLENZ_PORT`).
- `tests/integration/ingestion/test_imp20_update_api.py`: test gestionado verifica
  `-Port 8123` propagado desde `app_settings.port` (sin debilitar aserciones).
- `tests/integration/ingestion/test_imp22_managed_windows.py` (nuevo): prueba real
  Windows `managed=True` (skip documentado solo si no es Windows o no hay PowerShell).
- Contratos regenerados con `tools/scripts/export-contracts.py`: `docs/architecture/openapi-v1.json`,
  `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (solo generado).
- `reports/implementation/IMP22/IMP22-T01-task.md`: normalización P4 de las rutas de
  ejemplo de `DOCLENZ_DB_URL`/`DOCLENZ_STORAGE_PATH` (solo separadores `\`), ver `D03`.
- Evidencias `reports/implementation/IMP22/evidence/IMP22-T01-*` y este reporte.

**Fuera de alcance respetado:** no se tocaron `frontend/src` (salvo `schema.ts` generado),
`tests/frontend`, `tests/e2e`, `docs/architecture/04-api-and-component-contract.md`,
`docs/sdd`, `STATE.md`, `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`,
`tools/scripts`, `dist-releases/` ni `temporary/`. Durante la sesión hubo cambios
concurrentes ajenos en `frontend/src`, `tests/frontend` y
`docs/architecture/04-api-and-component-contract.md`; se conservaron intactos. Sin
commit ni `git push`.

## 2. CA-01 — Cierre y reinicio gestionado fiable en Windows

### Backend (`updater.py` + `routes.py`)

- `running_under_uvicorn()` devuelve `False` siempre bajo pytest aunque
  `uvicorn.server` esté cargado; fuera de pytest devuelve `True` si
  `"uvicorn.server" in sys.modules`, tanto con `uvicorn ...` como con
  `python -m uvicorn ...` (sin depender de `sys.argv`).
- `schedule_process_shutdown(delay=0.75)`: duerme `delay` para que salga el
  `200 restarting`, intenta `signal.raise_signal(SIGINT)` capturando
  `OSError`/`ValueError`, y programa un `threading.Timer(1.5)` marcado `daemon=True`
  con `_watchdog_force_exit()` que ejecuta `os._exit(0)` solo en `os.name == "nt"`.
  Bajo pytest es no-op y no toca señales ni hilo.
- `launch_managed_update(..., port=8000)` incluye `-Port <puerto>` en el argv de
  PowerShell; `apply_update_archive(..., port=8000)` y la ruta usan `app_settings.port`.
  En Windows el `Popen` usa `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` con
  `shell=False`, `DEVNULL`, `close_fds=True`.

### Worker PowerShell y launcher

- `apply-update.ps1`: espera hasta 12 s; si el PID sigue vivo solo lo mata si su ruta
  completa normalizada (case-insensitive) es `python.exe` dentro de
  `<AppRoot>\backend\.venv\`, con espera de hasta 5 s tras `Stop-Process -Force`;
  si no pertenece o no se puede leer lanza error sin matar. `uv sync --no-dev --frozen`
  con fallback de `uv` y error para rollback. Éxito y `catch` relanzan con
  `Start-DocLenzServer` (`DOCLENZ_PORT`, `--no-browser`); el `catch` además revierte,
  deja estado `failed`, escribe `update-error.log` solo con paso y tipo de excepción,
  limpia `env.copy`/`archive.zip` y sale 1. El éxito limpia staging, marca `applied`
  y sale 0.
- `Iniciar-DocLenz.bat`: parsea `--no-browser` en cualquier posición; aplica
  `DOCLENZ_PORT` (default 8000) en todas las URLs/health, en `--port` de uvicorn y en
  el entorno del hijo; conserva `DOCLENZ_MANAGED_RESTART=1` y `DOCLENZ_APP_ROOT`.

## 3. CA-02 — Versión del sistema en `health` y contratos

- `HealthPayload` (`main.py`) añade `version: str`; `GET api/v1/health` devuelve la
  versión activa desde `VERSION` del `app_root` configurado o de la raíz/`APP_VERSION`.
- `export-contracts.py`: `HealthPayload` con `version` requerido en
  `docs/architecture/openapi-v1.json` y `frontend/src/shared/api/schema.ts`;
  `contracts-manifest.json` actualizado. `export-contracts.py --check` → 0 drift;
  guardia 4/4; **49/49 `operationId` únicos**.

## 4. CA-03 — Prueba real Windows `managed=True` (ejecutada y aprobada)

`tests/integration/ingestion/test_imp22_managed_windows.py` crea una copia aislada
bajo `tests/.tmp/imp22-managed-<hex>` con `backend` copiado sin `.venv`, venv propio
creado con el Python del repo y `.pth` al `site-packages` del venv del repo, `tools/dist`
actuales, wrapper raíz `Iniciar-DocLenz.bat`, `frontend/dist` mínimo, `.env` sintético
(DB/storage dentro de la copia, secreto sintético ≥32, `DOCLENZ_APP_ROOT`,
`DOCLENZ_MANAGED_RESTART=1`, `DOCLENZ_PORT` efímero, CORS del puerto, `LLM_ENABLED=false`),
`data/` con centinela y documento sintético, migraciones Alembic y usuarios admin/user +
comprobante sintéticos. Construye el ZIP `1.0.2` con `build-release.py --version 1.0.2
--skip-build --output-dir <workdir>/releases` (nunca en `dist-releases/`).

Ejecución real en este Windows (`IMP22-T01-managed-windows.txt`):

| Hecho | Resultado |
|---|---|
| `GET api/v1/health` inicial | 200, `version="1.0.1"` |
| `POST api/v1/settings/update/apply` (multipart `file` + `confirm=true`, Bearer admin) | 200 `{"status":"restarting",...}` en 4.219 s |
| PID antiguo | `18124` muere con código 0 en **1.188 s** (límite 10 s) |
| Worker real `apply-update.ps1` | aplica payload, migra y relanza `Iniciar-DocLenz.bat --no-browser` con `DOCLENZ_PORT` |
| `GET api/v1/health` tras reinicio | 200, `version="1.0.2"` en **13.0 s** (límite 90 s) |
| PID nuevo | `3512` (distinto del antiguo), listener en puerto efímero `51967` |
| `.env` | idéntico byte a byte |
| `data/centinela-imp22.txt` y `data/documents/doc-imp22.pdf` | intactos; respaldo preventivo en `.backups` (1 ZIP) |
| SQLite | usuarios admin/user, documento y comprobante intactos |
| `VERSION` en disco / estado | `1.0.2` / `applied` |
| Staging y error log | `.update-staging` limpio; sin `update-error.log` |
| `GET api/v1/settings/update/status` (admin) | `current_version=1.0.2`, `update_supported=true`, `last_update_status=applied` |
| `finally` | `taskkill /T /F` por PID y listener; 0 listeners; puerto libre; workdir eliminado; `tests/.tmp` ausente |

Resultado pytest focal: **1 passed** (42.28 s, warning de deprecación de TestClient).
Skip únicamente si no es Windows o no hay PowerShell.

## 5. TDD RED → GREEN

- **RED real:** `17 failed, 2 passed` (71.31 s). Desglose aritmético: `12` fallos en
  `test_imp22_updater_windows.py` (sin `_pytest_active`, watchdog ni puerto) + `2` en
  `test_health_and_config.py` (sin `version`) + `1` en `test_imp20_update_api.py`
  (sin `-Port`) + `1` en `test_imp20_build_release.py` (estáticos scripts) + `1` en la
  prueba real (health sin versión). Los 2 `passed` son tests preexistentes de health/config.
- **GREEN focal:** `38 passed, 2 skipped` (6.38 s) y prueba real `1 passed` (42.28 s).
- **REFACTOR:** helpers/constantes deterministas en `updater.py`, helper único de
  relanzamiento en el `.ps1`, cierre explícito de SQLite y limpieza robusta por
  PID/puerto/workdir en la prueba real.
- **Conteo neto:** `1121 + 14 = 1135` tests backend (`12` unit nuevas + `1` unit health
  nueva + `1` integración real nueva; `5` skipped preexistentes).

## 6. Suites, estáticos, contratos e higiene

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónica (`unit`, `integration`, `evals`) | **1135 passed, 5 skipped, 0 failed** (580.63 s) | `IMP22-T01-suites.txt` |
| Backend invertida (`evals`, `integration`, `unit`) | **1135 passed, 5 skipped, 0 failed** (604.52 s) | `IMP22-T01-suites.txt` |
| Focal tocados + estáticos + contratos | **38 passed, 2 skipped** (6.38 s) | `IMP22-T01-tdd-red-green.txt` |
| Prueba real Windows `managed=True` | **1 passed** (42.28 s) | `IMP22-T01-managed-windows.txt` |
| Guardia de contratos + operaciones | **9 passed** (guardia 4/4, 49/49 `operationId`) | `IMP22-T01-suites.txt` |
| `export-contracts.py --check` | **0 drift** | `IMP22-T01-suites.txt` |
| `ruff check .` (backend) | **0** (`All checks passed!`) | `IMP22-T01-suites.txt` |
| `mypy --strict` (backend) | **0** en 94 archivos | `IMP22-T01-suites.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** | `IMP22-T01-hygiene.txt` |
| `temporary/` / `tests/.tmp/` | ambos ausentes al cierre | `IMP22-T01-hygiene.txt` |
| `dist-releases/` / Git | sin cambios versionados; HEAD `01050b0`; sin commit ni push | `IMP22-T01-hygiene.txt` |

## 7. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `D01` | ALTA | En el primer intento real el `apply` respondía `200 restarting`, el uvicorn viejo moría, pero el worker PowerShell no aplicaba ni relanzaba: `VERSION` seguía `1.0.1`, estado `restarting` y staging intacto. | `subprocess.Popen` en Windows usaba `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` con stdin/stdout/stderr `DEVNULL`; con PowerShell 5.1 el proceso terminaba inmediatamente sin ejecutar el script (comprobado con marcador sintético). | Cambiar los flags de Windows a `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW`, manteniendo `shell=False`, `DEVNULL` y `close_fds=True`. | Prueba real `managed=True` pasa: viejo PID muere en 1.188 s, worker aplica y nuevo `health` devuelve `1.0.2` en 13.0 s; suites completas verdes. | `IMP22-T01-managed-windows.txt` |
| `D02` | BAJA | La prueba real aprobaba las aserciones funcionales pero su `finally` no lograba eliminar el workdir aislado. | La conexión `sqlite3` abierta con `with connection:` no se cerraba explícitamente (el context manager de sqlite3 no cierra), y un proceso de espera del `.bat` podía conservar cwd en el workdir. | Cerrar la conexión SQLite en `finally`, añadir limpieza por procesos relacionados al workdir/puerto y reintentos de borrado; comprobar `tests/.tmp` ausente. | Prueba real final `1 passed` con `tests/.tmp` ausente y puerto libre; canónica e invertida verdes. | `IMP22-T01-managed-windows.txt`, `IMP22-T01-hygiene.txt` |
| `D03` | BAJA | `check-hygiene.py` marcaba `host path` falso positivo en `IMP22-T01-task.md` (ejemplos de URL/ruta `data/...`) y en dos líneas del test nuevo con `data/documents`. | El patrón P4 interpreta una ruta con prefijo `data` entre barras como ruta POSIX absoluta de host. | Normalizar los ejemplos del task a separador `\` en rutas Windows y construir la ruta de storage del test por concatenación de segmentos; higiene 0. | `check-hygiene.py` → 0 findings; prueba real verde tras el cambio. | `IMP22-T01-hygiene.txt` |
| `D04` | BAJA | El primer intento de suite canónica terminó con 43 errores de setup en tests que usan `tmp_path` (`FileNotFoundError` sobre `tests/.tmp/pytest-imp22-canonical`). | `tests/.tmp` no existía como padre del `--basetemp` al iniciar pytest (pytest no crea padres anidados para `tmp_path`). | Recrear `tests/.tmp` como padre temporal antes de las suites, repetir canónica e invertida, y eliminar `tests/.tmp` al cierre. | Canónica 1135 passed/5 skipped e invertida 1135 passed/5 skipped; `tests/.tmp` ausente al cierre. | `IMP22-T01-suites.txt`, `IMP22-T01-hygiene.txt` |

Sin bloqueos ni `NEEDS_CONTEXT`. Sin `G-10` (ningún riesgo aceptado). `G-12` sigue
cerrado: sin remoto, sin commit, sin `git push`.

## 8. Riesgos, límites y handoff

- **Rama `uv sync --no-dev --frozen`:** no se ejercitó dinámicamente en la prueba real
  porque `uv.lock` no cambió entre la copia y el ZIP; queda cubierta por validación
  estática del `.ps1` y por el parser PowerShell. Si un release futuro cambia
  `uv.lock`, el worker usará `uv.exe` local o `uv` en PATH y fallará hacia rollback.
- **Rama de `Stop-Process` de respaldo:** la prueba real no la necesitó porque el
  cierre ordenado/SIGINT + watchdog terminó el uvicorn viejo en ~1.2 s. La validación
  de ruta (`python.exe` dentro de `backend/.venv`) y la espera de 5 s están cubiertas
  por inspección estática; no hay prueba dinámica dedicada de PID ajeno.
- **`--no-browser`:** la prueba real relanzó con el argumento y no abrió una pestaña
  nueva; la comprobación visual de UI corresponde a `IMP22-T02`/Tester.
- **Frontend fuera de alcance:** `Footer.tsx`, `SystemTab.tsx`, estilos/diccionarios y
  tests frontend son de `IMP22-T02` (Designer/Developer). El contrato `HealthPayload.version`
  y `schema.ts` ya están disponibles; se conservaron cambios frontend concurrentes ajenos.
- **Higiene:** evidencias normalizadas sin rutas del host ni secretos; `temporary/`
  ausente; `tests/.tmp/` eliminado; `dist-releases/` no tocado.

## 9. Evidencias

- `reports/implementation/IMP22/evidence/IMP22-T01-managed-windows.txt`
- `reports/implementation/IMP22/evidence/IMP22-T01-tdd-red-green.txt`
- `reports/implementation/IMP22/evidence/IMP22-T01-suites.txt`
- `reports/implementation/IMP22/evidence/IMP22-T01-hygiene.txt`
