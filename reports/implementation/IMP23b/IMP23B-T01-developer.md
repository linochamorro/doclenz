# IMP23B-T01 - Developer: whitelist por prefijo `tools/dist/`, worker del payload verificado y prueba real Windows 1 paso `1.0.3 -> 1.0.4`

- **Estado:** `DONE`
- **Fecha:** `2026-12-17` · **Base:** `HEAD 0913c59` · **Paquete:** `P-05-IMP23b` (`CA-01`..`CA-03`) · **Contrato:** `reports/implementation/IMP23b/IMP23B-T01-task.md`.
- **Gates:** `G-12` cerrado (sin remoto, sin `git push`, **sin commit**: revisa y commitea el Architect); sin Docker (`G-7`); sin LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; `<CLEAN_INSTALL_ROOT>` no leído, escrito ni ejecutado. La versión versionada del repo sigue en **1.0.3** (`VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` intactos).

## 1. Resumen de entrega

- **`CA-01` Whitelist por prefijo `tools/dist/`:**
  - `backend/app/modules/settings/updater.py`: `UPDATE_WHITELIST_EXACT` queda en 5 exactos (`VERSION`, `backend/alembic.ini`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example`) y `UPDATE_WHITELIST_PREFIXES` en 4 prefijos (`backend/app/`, `backend/alembic/`, `frontend/dist/`, `tools/dist/`). `_is_whitelisted_path()` rechaza explícitamente `tools/dist/Generar-Release.bat` sin distinguir mayúsculas/minúsculas (vía `_EXCLUDED_UPDATE_PATHS`). Todos los bloqueos previos (`data/`, `.env`, `.backups/`, `*.db`/`*.sqlite*`, `..`, `\`, absolutas/UNC, symlinks/reparse, `docs/sdd/`, etc.) permanecen intactos.
  - `tools/dist/apply-update.ps1` y `tools/dist/install-doclenz.ps1`: misma regla (`$allowedExact` 5, `$allowedPrefix` 4 incluyendo `tools/dist/`) y rechazo case-insensitive de `tools/dist/Generar-Release.bat`; parser PowerShell 5.1 válido, sin `Invoke-Expression`.
  - `tools/scripts/build-release.py`: `_UPDATE_EXACT` 5 y `_UPDATE_PREFIXES` 4 (incluye `tools/dist/`). La recolección omite explícitamente (case-insensitive) `Generar-Release.bat`, `Instalar-DocLenz.bat` e `install-doclenz.ps1` del payload de actualización sin fallar; `README-INSTALACION.txt` entra en el update. `_is_whitelisted_update_path()` devuelve `False` para excluidos y `validate_release_entries()` rechaza `tools/dist/Generar-Release.bat`. `build_legacy_bridge()` sigue operativo con sus constantes legacy propias.
- **`CA-02` Worker del payload verificado y limpieza robusta de `$job`:**
  - `launch_managed_update()` resuelve `job_dir/payload/tools/dist/apply-update.ps1`; lo usa solo si es archivo regular (`is_file()`), no es reparse/symlink y `resolve(strict=True)` queda confinado dentro de `job_dir.resolve(strict=True)`. En caso contrario (ausente, directorio, reparse o escape) hace fallback al `app_root/tools/dist/apply-update.ps1` instalado con la validación previa; si tampoco existe/es seguro lanza `UPDATE_APPLY_FAILED` (500). Se conservan `shell=False`, `CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW`, `DEVNULL`, `close_fds=True` y argumentos `-AppRoot -JobDir -ServerPid -Port`. `apply_update_archive()` no se modificó: sigue validando manifiesto y SHA-256 de todo el payload antes de lanzar.
  - `apply-update.ps1`: la limpieza final de `$job` tras `applied` reintenta hasta 5 veces con espera breve (250 ms) y `-ErrorAction Stop`, dentro de `try/catch`, y nunca impide `Update-DocLenzShortcuts` ni `Start-DocLenzServer` (`Iniciar-DocLenz.vbs`). El rollback (`catch`) conserva `update-error.log`, `exit 1` y relanzamiento. Verificado en Windows real ejecutándose desde dentro de `$job/payload/tools/dist/apply-update.ps1`: `$job`/`.update-staging` quedaron limpios y sin `update-error.log`.
- **`CA-03` TDD y prueba real Windows 1 paso `1.0.3 -> 1.0.4`:**
  - Prueba real con ZIP `doclenz-update-v1.0.4.zip` generado por `build-release.py --version 1.0.4 --skip-build` en workdir aislado (el `VERSION` del repo siguió en `1.0.3`), con el `apply-update.ps1` instalado sustituido por un stub centinela que escribe `data/installed-worker-used.txt` y sale con código 1.
  - Resultado: `200 restarting`; centinela **no** ejecutado; `tools/dist/apply-update.ps1` final idéntico al del ZIP; `README-INSTALACION.txt` copiado desde el payload; `$job`/`.update-staging` limpio; `VERSION=1.0.4`; `GET api/v1/health` con `version="1.0.4"`; `MainWindowHandle=0`; log `data/logs/doclenz.log`; `.env`, datos, usuarios, documentos y respaldos intactos; 0 listeners tras `Detener-DocLenz.bat`. ZIP derivado con `tools/dist/nota-prueba.txt` también aplicado en 1 paso y copiado con bytes exactos.

## 2. Archivos tocados

**Producto**
- `backend/app/modules/settings/updater.py` - whitelist 5+4 (`tools/dist/`), exclusión case-insensitive de `Generar-Release.bat`, selección segura/confinada del worker del payload con fallback.
- `tools/dist/apply-update.ps1` - whitelist 5+4, rechazo de `Generar-Release.bat`, limpieza de `$job` con reintentos/try-catch sin bloquear shortcuts/relanzamiento.
- `tools/dist/install-doclenz.ps1` - whitelist 5+4 y rechazo de `Generar-Release.bat`.
- `tools/scripts/build-release.py` - `_UPDATE_EXACT` 5 / `_UPDATE_PREFIXES` 4, empaquetado de `tools/dist/` omitiendo los 3 excluidos, `README-INSTALACION.txt` incluido, prohibición explícita de `Generar-Release.bat`.

**Pruebas**
- Nuevos: `tests/unit/test_imp23b_forward_updater.py` (20 casos), `tests/integration/ingestion/test_imp23b_managed_windows.py` (2 pruebas reales Windows: ZIP real y derivado con `nota-prueba.txt`).
- Actualizados sin debilitar: `tests/unit/test_imp20_build_release.py`, `tests/unit/test_imp22_updater_windows.py`, `tests/unit/test_imp23_legacy_bridge.py`, `tests/unit/test_imp23_scripts_and_release.py`, `tests/integration/ingestion/test_imp20_update_api.py`.

**Reportes/evidencias**
- `reports/implementation/IMP23b/IMP23B-T01-developer.md`.
- `reports/implementation/IMP23b/evidence/IMP23B-T01-{tdd-red-green,real-windows,static,suites,hygiene}.txt`.

**No tocados:** `frontend/`, `tests/frontend/`, `tests/e2e/`, `tests/evals/`, `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `reports/verification/`, `dist-releases/`, `temporary/`, `.pi/`, ni el paquete `P-05-IMP23b` (solo lectura).

## 3. TDD RED -> GREEN

- **RED real** (pruebas definitivas contra productivo `HEAD 0913c59`, restaurado temporalmente desde Git con respaldo y verificación SHA-256 de restauración): **19 failed, 65 passed, 2 skipped** en 26.33 s. Fallos de comportamiento esperados: whitelist 5+4, aceptación de nuevos archivos `tools/dist/`, exclusión de `Generar-Release.bat`, preferencia del worker del payload, rechazo API de variantes/rutas protegidas, `--version` sin tocar `VERSION`, limpieza con reintentos y rechazo en `validate_release_entries`.
- **GREEN** mismo comando focalizado (6 archivos): **84 passed, 2 skipped** en 27.79 s.
- **GREEN ampliado:** suites backend canónica e invertida completas **1208 passed, 5 skipped** cada una; prueba real Windows IMP23B **2 passed**; regresión real IMP22/launcher **2 passed**.
- Evidencia y listado de casos: `evidence/IMP23B-T01-tdd-red-green.txt`.

## 4. Prueba real Windows `managed=True` 1 paso (`1.0.3 -> 1.0.4`)

Workdirs aislados bajo `tests/.tmp` (eliminados y verificados ausentes); puertos efímeros; root v1.0.3 con backend actual, `frontend/dist` real copiado, OCR local pre-sembrado, BD/usuarios/documentos/sentinel/respaldo preexistente sintéticos, `.env` con `FASTEMBED_CACHE_PATH`, shortcuts iniciales y `Detener-DocLenz.bat`.

| Prueba | ZIP | Apply | PID viejo muere | Health `1.0.4` | Nuevo PID / MainWindowHandle | `$job`/staging | Centinela instalado | `README-INSTALACION.txt` | `nota-prueba.txt` | Datos/`.env`/respaldo |
|---|---|---:|---:|---:|---|---|---|---|---|---|
| Principal | `doclenz-update-v1.0.4.zip` (118 entradas/117 archivos) | `200 restarting` (6.546 s) | 1.204 s (exit 0) | 14.812 s | 16404 / 0 | limpio, sin `update-error.log` | ausente (no ejecutado) | copiado = ZIP | no aplica | intactos exactos; 2 respaldos |
| Derivada | `doclenz-update-v1.0.4-nota.zip` | `200 restarting` (4.765 s) | 1.203 s (exit 0) | 14.329 s | 13272 / 0 | limpio, sin `update-error.log` | ausente (no ejecutado) | copiado = ZIP | copiado = ZIP (bytes exactos) | intactos exactos; 2 respaldos |

- En ambas: `tools/dist/apply-update.ps1` final coincide byte a byte con el del ZIP verificado; `VERSION=1.0.4`; `GET api/v1/settings/update/status` devuelve `current_version="1.0.4"` y `last_update_status="applied"`; `.update-status.json={"status":"applied"}`; log `data/logs/doclenz.log` creado; accesos directos de Escritorio y Menú Inicio apuntan a `wscript.exe` + `Iniciar-DocLenz.vbs` y `Detener DocLenz.lnk` a `Detener-DocLenz.bat`; `Detener-DocLenz.bat` salió 0 y dejó 0 listeners; usuarios (2), documentos (1) y receipts (1) intactos; respaldo preexistente intacto y respaldo preventivo nuevo creado.
- **Regresión real existente en verde:** `test_imp22_managed_windows.py` (`1.0.2 -> 1.0.3`): apply 6.937 s, PID viejo muere 1.219 s, health `1.0.3` 17.609 s, `MainWindowHandle=0`, staging limpio, datos/`.env` intactos. `test_imp23_launcher_windows.py`: lanzador silencioso + log + Detener reales en verde. Ambas incluidas también en las suites completas.
- Evidencia: `evidence/IMP23B-T01-real-windows.txt`.

## 5. Suites, estáticos y contratos

| Verificación | Resultado | Evidencia |
|---|---|---|
| Suite backend canónica (`tests/unit`, `tests/integration`, `tests/evals`) | **1208 passed, 5 skipped** (767.94 s), exit 0 | `IMP23B-T01-suites.txt` |
| Suite backend invertida (`tests/evals`, `tests/integration`, `tests/unit`) | **1208 passed, 5 skipped** (743.61 s), exit 0 | `IMP23B-T01-suites.txt` |
| Aritmética de conteo | Base `0913c59` 1173 (1169 + 4 hotfix bridge) + 35 nuevos/ampliados = 1208; 5 skipped preexistentes | `IMP23B-T01-suites.txt` |
| `ruff check .` (en `backend`) | **All checks passed!** (exit 0) | `IMP23B-T01-static.txt` |
| `mypy --strict` (`backend/app tools/scripts` / en `backend`) | **Success: no issues found in 100 / 95 source files** | `IMP23B-T01-static.txt` |
| `export-contracts.py --check` | **0 drift**, hashes válidos; guardia **4/4**; **49 operationId** | `IMP23B-T01-static.txt` |
| `uv lock --check` / `uv audit` (en `backend`) | lock OK (76 packages) / 0 vulnerabilidades conocidas (75 packages) | `IMP23B-T01-static.txt` |
| Empaquetado sintético y real `--version 1.0.4 --skip-build` | 118 entradas/117 archivos; `nota-prueba.txt` con hash/tamaño; 3 excluidos ausentes; 0 prohibidos; `VERSION` del repo sigue `1.0.3` | `IMP23B-T01-static.txt` |

## 6. Higiene y teardown

- `check-hygiene.py`: **0 findings (P4=0)** tras cada escritura de evidencia y al cierre.
- `tests/.tmp` eliminado físicamente (`Test-Path tests/.tmp == False`); `temporary/` ausente y no recreado (`Test-Path temporary == False`); 0 listeners y 0 procesos de prueba al cierre; sin scratch en `%TEMP%`.
- Sin commit ni `git push`; `dist-releases/` sin tocar; `<CLEAN_INSTALL_ROOT>` no accedido.
- Evidencia: `evidence/IMP23B-T01-hygiene.txt`.

## 7. Riesgos y observaciones

1. **`tests/e2e/` fuera de ámbito y con conteos históricos 117/116:** no se editó ni ejecutó; contiene aserciones hardcodeadas de 117 entradas/116 archivos para `v1.0.3` (p. ej. `test_imp23_clean_copy.py`, `test_imp20_production.py`) que deben adaptarse al nuevo payload de 118 entradas/117 archivos en `IMP23B-T02` (Tester). El Gate E2E y la regeneración de `doclenz-installer-v1.0.3.zip` y `doclenz-update-v1.0.4.zip` en `dist-releases/` corresponden a T02/Architect.
2. **`dist-releases/` no regenerado:** el ZIP `v1.0.4` de la verificación se construyó solo en workdir aislado temporal y se eliminó; los paquetes finales para Lino deben generarse en T02 con el código ya actualizado (el `v1.0.3` previo no contiene aún este updater/worker forward-compatible).
3. **Prueba real Windows:** `test_imp23b_managed_windows.py` requiere Windows + PowerShell y los modelos OCR locales del repo para pre-sembrar el root aislado; en otros SO se marca `skip` explícito (el contrato de la prueba real se cumple en Windows). Usa `FASTEMBED_CACHE_PATH` apuntando a la caché local del repo en modo lectura para evitar red; no escribe en esa caché.
4. **`ruff` sobre `tests/`:** el proyecto mantiene hallazgos preexistentes de estilo/imports en múltiples tests antiguos (y `tools/scripts/export-contracts.py`, `check-hygiene.py`) ajenos a este ámbito; `ruff check .` en `backend` (app) y los archivos nuevos/modificados de este bloque están limpios. No se reformatearon archivos fuera del ámbito.
5. **`apply-update.ps1` limpieza no fatal:** si `$job` permaneciera bloqueado tras los 5 reintentos, el relanzamiento y los accesos directos ocurren igualmente (sin error fatal), dejando el directorio para limpieza posterior; el caso normal verificado en Windows real deja `$job` y `.update-staging` limpios incluso ejecutándose el propio script desde dentro.
