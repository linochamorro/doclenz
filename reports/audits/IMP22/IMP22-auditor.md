# `P-05-IMP22` - Auditoría independiente `IMP22-T03`

- **Paquete:** `docs/sdd/packages/P-05-IMP22-windows-managed-update-and-footer-version.md` (`CA-01`..`CA-03`).
- **Base:** `01050b0` · **HEAD auditado:** `78443ae` (`a55bfc8` T01 + `78443ae` T02).
- **Fecha:** `2026-12-16` · **Rol:** Auditor independiente.
- **Modo:** solo lectura + reporte/evidencias en `reports/audits/IMP22/`. Sin cambios en producto, tests, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `dist-releases/` ni commit/push.
- **Gates:** `temporary/` ausente y no recreado; `G-12` cerrado (sin remoto ni push); sin Docker ni LLM reales; datos 100 % sintéticos; sin `G-10`.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad |
|---|---|
| `CRITICAL` | **0** |
| `HIGH` | **0** |
| `MEDIUM` | **0** |
| `LOW` | **3** (`L01`, `L02`, `L03`) |
| `INFO` | **2** (`I01`, `I02`) |

**Dictamen final: `READY_WITH_CONCERNS`.** Cero `CRITICAL` / `HIGH` / `MEDIUM`; no se invoca `G-10`. Los tres criterios (`CA-01`, `CA-02`, `CA-03`) quedan **CONFORMES** sobre HEAD `78443ae`. Los `LOW` son: versión de build de fallback desactualizada en el paquete `v1.0.2` (`L01`, cosmético mientras `api/v1/health` no responde), ausencia de relanzamiento si falla una comprobación previa al `try` después de detener el servidor antiguo (`L02`, ruta anómala), y el test unitario de `health.version` puede dejar el directorio vacío `tests/.tmp` (`L03`, higiene de test). Los `INFO` recogen la evaluación de `_pytest_active`/`PYTEST_CURRENT_TEST` (sin riesgo real en producción) y el estado del árbol concurrente del Tester (diff E2E que refuerza el Gate; dos evidencias T03 sin normalizar con hallazgo P4 ajeno a HEAD).

---

## 2. Método y cobertura

1. Lectura de `AGENTS.md`, `STATE.md`, paquete `P-05-IMP22`, reportes `IMP22-T01-developer.md` e `IMP22-T02-designer.md`, `docs/architecture/04-api-and-component-contract.md` §24 y `.agents/roles/auditor.md`.
2. Revisión estática del diff `01050b0..78443ae` (56 archivos: `backend/app/modules/settings/{updater.py,routes.py}`, `backend/app/main.py`, `tools/dist/apply-update.ps1`, `tools/dist/Iniciar-DocLenz.bat`, `frontend/src/features/shell/Footer.tsx`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/shared/api/{hooks.ts,endpoints.ts,v1-planned-types.ts,schema.ts}`, `frontend/src/styles.css`, `dictionaries.ts`, `docs/architecture/04` §24, contratos OpenAPI/TS/manifiesto, pruebas backend/frontend y reportes T01/T02).
3. Lectura íntegra de `tests/unit/test_imp22_updater_windows.py` (12 pruebas), `tests/integration/ingestion/test_imp22_managed_windows.py` (655 líneas), `tests/frontend/imp22-t02-footer.test.tsx` (14 pruebas) y de los diffs de pruebas existentes (`test_health_and_config.py`, `test_imp20_build_release.py`, `test_imp20_update_api.py`, `imp20-t02-update-ui.test.tsx`, mocks de `hooks` en 6 archivos frontend).
4. Comprobaciones ejecutadas por el Auditor (salidas normalizadas en `reports/audits/IMP22/evidence/IMP22-audit-*.txt`):
   - `ruff check .` = 0; `mypy --strict` = 0 (94 archivos).
   - `tsc --noEmit` = 0; `eslint src` = 0; `vite build` = 0 (aviso preexistente de chunk > 500 kB).
   - `pnpm --dir frontend exec vitest run ../tests/frontend/imp22-t02-footer.test.tsx` = **14/14 passed**.
   - `pytest` focal de contratos (`test_contract_guard.py` + `test_imp20_contracts.py`) = **9 passed** (guardia 4/4, 49/49 `operationId`).
   - `export-contracts.py --check` = **0 drift**; hashes del manifiesto coinciden con los bytes reales; `HealthPayload.version` requerido en OpenAPI y `schema.ts`.
   - `uv lock --check` = OK (76 paquetes); `uv audit` = 0 (75 paquetes); `pnpm audit` = 0.
   - Parser PowerShell sobre `tools/dist/apply-update.ps1` = OK (0 errores, 2373 tokens); sin `Invoke-Expression`.
   - Recálculo independiente de tamaños, SHA-256, entradas, manifiesto, hashes/tamaños de 113 archivos, prohibidos, payload embebido del instalador y comparación byte a byte con el árbol de trabajo de los 4 ZIP de `dist-releases/`.
   - Revisión de capturas/mediciones visuales T02 (login 1366×768, 1440×900, 360×800 y home; Claro/Oscuro) y del JSON de métricas; verificación de 16 PNG `imp-*` en `docs/images/`.
5. **Cobertura limitada declarada:** el Auditor no re-ejecutó la suite completa backend (1135 pruebas), el Gate E2E en vivo ni la prueba Windows real `managed=True` (los ejecuta el Tester); se revisaron código, aserciones y evidencias de T01/T02 y la evidencia concurrente del Tester. El Tester estaba ejecutando el Gate al cierre de esta auditoría (diff E2E sin confirmar y `tests/.tmp/` activo; ver `I01`).

Evidencias: `reports/audits/IMP22/evidence/IMP22-audit-{static-checks,packages,contracts-hygiene,windows-and-e2e,higiene-final}.txt`.

---

## 3. Hallazgos (7 campos obligatorios)

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `CORROBORATED` | `frontend/src/features/shell/Footer.tsx:20-24`; `frontend/package.json:3`; `tools/scripts/build-release.py:293` | El fallback de build del Footer es `frontend/package.json` (`1.0.1`) también dentro del paquete `doclenz-update-v1.0.2.zip` (su `VERSION` es `1.0.2`); mientras `api/v1/health` no responde o falla tras actualizar, el Footer puede mostrar `DocLenz v1.0.1`. | `build-release.py --version 1.0.2` sintetiza solo la entrada `VERSION` del ZIP; no sincroniza `frontend/package.json` ni inyecta `VERSION` en el bundle. El paquete v1.0.2 difiere del árbol únicamente en `VERSION`. | Cosmético y transitorio: con el servidor sano `api/v1/health` devuelve `1.0.2` y el Footer muestra `DocLenz v1.0.2`; el fallback solo aparece mientras carga o ante fallo de red. `CA-02` acepta explícitamente el fallback de build; sin impacto funcional ni de seguridad. | No aplica (no es defecto funcional). | Sincronizar `frontend/package.json` con la versión del release o inyectar `VERSION` como constante de build en `vite.config.ts`/`build-release.py` para futuras versiones. | `DEFER` (LOW no bloqueante; sin `G-10`) |
| `L02` | `LOW` | `CORROBORATED` | `tools/dist/apply-update.ps1:158-197` | Si tras detener/forzar el cierre de `$ServerPid` falla una comprobación previa al `try` (carpeta raíz inexistente, payload ausente o error al crear `previous`), el script termina sin llamar a `Start-DocLenzServer` y la aplicación queda caída. | Las validaciones de `:195-197` y la creación de `previous` están fuera del `try`; el relanzamiento solo existe en el camino de éxito (`:311`) y en el `catch` (`:293`). | Solo en una condición anómala de sistema de archivos: en el flujo normal el backend ya creó `job_dir/payload` y verificó el ZIP antes de lanzar el worker. No afecta al camino ejercitado por la prueba real ni al rollback (que sí relanza). | No aplica (ruta no cubierta por la prueba real, declarada como riesgo en T01 §8). | Mover las comprobaciones/creación de `previous` dentro del `try` o envolver los fallos posteriores al cierre del servidor para relanzar `Iniciar-DocLenz.bat --no-browser` antes de salir. | `REMEDIATE` (LOW no bloqueante; sin `G-10`) |
| `L03` | `LOW` | `CORROBORATED` | `tests/unit/test_health_and_config.py:28-52` | `test_health_version_reads_app_root_and_falls_back` crea `tests/.tmp/imp22-health-<hex>` con `mkdir(parents=True)` y en `finally` solo elimina su subdirectorio; si `tests/.tmp` no existía, queda el directorio vacío `tests/.tmp` tras ejecutar el test. | El test no usa el fixture `tmp_path` ni retira el padre `tests/.tmp` cuando queda vacío. | Higiene de pruebas: no afecta al producto ni al gate si la suite/cierre limpia `tests/.tmp`; en una ejecución focal aislada deja el directorio vacío. | No aplica. | Usar el fixture `tmp_path` de pytest o retirar `tests/.tmp` si queda vacío en el `finally`. | `REMEDIATE` (LOW no bloqueante; sin `G-10`) |
| `I01` | `INFO` | `CORROBORATED` | `reports/implementation/IMP22/evidence/IMP22-T03-tester-managed-windows.txt`; `reports/implementation/IMP22/evidence/IMP22-T03-tester-production.txt`; `tests/e2e/battery.py`; `tests/e2e/test_imp20_production.py`; `.pi/`; `tests/.tmp/` | Al cierre de esta auditoría el Tester estaba ejecutando el Gate y mantenía archivos concurrentes sin confirmar: `tests/e2e/test_imp20_production.py` (+555/-5) y `tests/e2e/battery.py` (+343, escenario S108), evidencias T03 y `tests/.tmp/` activo. `check-hygiene.py` reporta **2 findings globales** (rutas del host en el resumen de `pytest`/plataforma dentro de `IMP22-T03-tester-managed-windows.txt` e `IMP22-T03-tester-production.txt`), ambos fuera de HEAD y fuera del alcance de escritura del Auditor. | Ejecución concurrente de `IMP22-T03` mientras el Auditor revisaba HEAD; las evidencias capturan la salida cruda de pytest con la ruta del host. | Ninguno en producto ni en los paquetes; el diff E2E revisado **refuerza** el Gate y no elimina ni debilita aserciones (solo 5 líneas reemplazadas por aserciones más estrictas: payload exacto de health con `version` y constantes actualizadas de los ZIP v1.0.1 reconstruidos). Impide `check-hygiene.py = 0` global y `tests/.tmp` ausente hasta que el Tester normalice/limpie al cerrar. | No aplica. | Tester/Architect: normalizar las evidencias T03 retirando rutas del host, confirmar el diff E2E revisado, no versionar `.pi/` y retirar `tests/.tmp/` al cierre. | `DEFER` (corresponde a Tester/Architect) |
| `I02` | `INFO` | `CORROBORATED` | `backend/app/modules/settings/updater.py:792-819`; `tools/dist/Iniciar-DocLenz.bat:15-16` | Evaluación solicitada de `_pytest_active()` (`"pytest" in sys.modules` + `PYTEST_CURRENT_TEST`) y de `DOCLENZ_PORT`: un uvicorn de producción lanzado desde una consola que heredara `PYTEST_CURRENT_TEST` desactivaría `running_under_uvicorn()`/`schedule_process_shutdown()`; el `.bat` no valida que `DOCLENZ_PORT` sea numérico. | `PYTEST_CURRENT_TEST` solo existe durante una sesión pytest y se hereda a subprocesos; el test real `_clean_child_env` retira `PYTEST*` y `DOCLENZ_*`. `DOCLENZ_PORT` es una variable de entorno local del usuario que ejecuta la app. | Sin riesgo real en producción: el doble clic en `Iniciar-DocLenz.bat` no lleva marcas de pytest; el proceso uvicorn real no importa `pytest`; la prueba real demuestra cierre ordenado (código 0 en ~1.2-1.3 s). Un `DOCLENZ_PORT` inválido solo afecta a quien lo configura manualmente. | No aplica. | Opcional: validar el puerto con patrón numérico en el `.bat` y/o limitar `_pytest_active()` a `"pytest" in sys.modules` cuando no se espere subproceso de test; no es requisito para cerrar. | `DEFER` |

---

## 4. Veredictos por criterio de aceptación

### `CA-01` - Reinicio y aplicación real de actualizaciones ZIP en Windows (`managed=True`): **CONFORME**

- **`updater.py`:**
  - `_pytest_active()` (`:792-795`) detecta pytest por `"pytest" in sys.modules` o `PYTEST_CURRENT_TEST`; `running_under_uvicorn()` (`:803-806`) exige `"uvicorn.server" in sys.modules` y no-pytest, independiente de `sys.argv` (cubre `uvicorn` y `python -m uvicorn`; ver `I02` sobre el env heredado, sin riesgo real en producción).
  - `schedule_process_shutdown(delay=0.75)` (`:809-819`): es no-op bajo pytest; espera `0.75 s` (la respuesta ya salió porque `BackgroundTasks` se ejecuta tras enviar la respuesta ASGI), intenta `SIGINT` capturando `OSError`/`ValueError` y programa un `threading.Timer(1.5)` daemon cuyo callback `_watchdog_force_exit()` solo ejecuta `os._exit(0)` en `os.name == "nt"`. No puede matar antes del 200 ni en no-Windows.
  - `launch_managed_update(..., port=8000)` (`:684-726`): confina el script a `tools/dist/apply-update.ps1` bajo `<app_root>` (verifica `is_file()` y `_is_reparse_point`), pasa `-Port <puerto>` con `shell=False`, `DEVNULL`, `close_fds=True`; en Windows usa `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` (corrige el `DETACHED_PROCESS` que impedía ejecutar al worker; fallo real reproducido en T01 `D01`). `routes.py:613` propaga `app_settings.port`; `test_imp20_update_api.py` verifica `-Port 8123` y `test_imp22_updater_windows.py` cubre `-Port` explícito y por defecto.
- **`tools/dist/apply-update.ps1`:**
  - Parámetros `-Port 8000` y `[bool]$NoBrowser = $true`; parser PowerShell OK; sin `Invoke-Expression`.
  - Espera 12 s a que `$ServerPid` termine solo; si sigue vivo obtiene `.Path`, lo normaliza con `GetFullPath`, calcula `<AppRoot>\backend\.venv` con separador final y exige `StartsWith(..., OrdinalIgnoreCase)` y nombre `python.exe` case-insensitive; si no pertenece o no se puede leer lanza error **sin matar**; solo entonces `Stop-Process -Id $ServerPid -Force` y espera hasta 5 s (si persiste, error). Un PID reciclado ajeno no puede ser terminado.
  - `uv sync --project <root>\backend --no-dev --frozen` solo si cambió `backend/uv.lock` (comparación SHA-256), con `UV_PYTHON_INSTALL_DIR`/`UV_CACHE_DIR` locales y fallback a `uv` en PATH; si falla, lanza error y va a rollback.
  - `Start-DocLenzServer` fija `$env:DOCLENZ_PORT = [string]$Port` y usa `Start-Process -FilePath <Iniciar-DocLenz.bat> -ArgumentList '--no-browser' -WorkingDirectory $root` (o fallback `tools/dist`); en éxito limpia staging, marca `applied` y relanza con `--no-browser`; en `catch` revierte nuevos/guardados, marca `failed`, escribe `update-error.log` solo con paso + tipo de excepción (sin secretos ni rutas), limpia `env.copy`/`archive.zip` y relanza con `--no-browser` antes de `exit 1`. `Assert-PayloadMatchesArchive` re-verifica manifiesto (`app`, `format_version=1`), rutas seguras/lista blanca, conjunto exacto, SHA-256/tamaños de 113 archivos y `VERSION` contra `manifest.version`.
  - Residual `L02` (precondiciones fuera del `try` tras detener el servidor) no afecta al flujo normal ni al rollback.
- **`tools/dist/Iniciar-DocLenz.bat`:**
  - Parsea `--no-browser` en cualquier posición (case-insensitive) y solo abre navegador si `NO_BROWSER=0` (doble clic sin argumentos conserva el comportamiento actual).
  - `DOCLENZ_PORT` con default 8000 si no está definido o está vacío, usado en health, `--port` de uvicorn, URL del navegador y entorno heredado por `Start-Process`; mantiene `DOCLENZ_MANAGED_RESTART=1` y `DOCLENZ_APP_ROOT=%APP_ROOT%`.
- **Pruebas:** `test_imp22_updater_windows.py` (12) con aserciones reales (no-op pytest, señal, watchdog Windows/no Windows, `-Port`); `test_imp22_managed_windows.py` (655 líneas) ejecuta un uvicorn real en copia aislada con puerto efímero y ZIP 1.0.2 reales, con aserciones sobre 200 `restarting`, muerte del PID antiguo, nuevo PID, `health.version` 1.0.2, `.env`, documento, centinela, BD, usuarios y comprobantes intactos, `VERSION`, estado `applied`, staging limpio, sin `update-error.log`, respaldo y limpieza robusta de procesos/workdir; evidencia Tester concurrente 1 passed (46.80 s) y Developer 1 passed (42.28 s).
- **`SystemTab.tsx`:** polling 1500 ms × 60 (~90 s), `probeUpdateHealth()` devuelve `false` ante error de red/fetch rechazado y el bucle continúa; `refetchStatusAndSync()` devuelve `null` si falla y no marca error prematuro; `restartTimeout` solo al agotar 60 intentos; `L05` intacto (solo `applied` si `current_version` reconsultado coincide con `restartTargetVersion`); limpia timer/efecto al desmontar.

### `CA-02` - Versión del sistema visible en el Footer de todas las páginas: **CONFORME**

- **Backend (`backend/app/main.py:110-215`):** `HealthPayload` añade `version: str`; `GET api/v1/health` devuelve `read_app_version(app_root)` con `active_settings.app_root` (o raíz del proyecto) y fallback `APP_VERSION`; endpoint público, solo expone la versión, sin rutas ni secretos. Tests de `test_health_and_config.py` cubren versión dinámica desde `VERSION`, `app_root` con `9.9.9` y fallback `APP_VERSION`.
- **Contratos:** `HealthPayload.version` requerido en `docs/architecture/openapi-v1.json` y `"version": string` en `frontend/src/shared/api/schema.ts`; manifiesto con hashes coincidentes; `export-contracts.py --check` 0 drift; guardia **4/4**; **49/49** `operationId` únicos (verificado en los 9 tests focales).
- **Frontend (`Footer.tsx`, `hooks.ts`, `endpoints.ts`, `v1-planned-types.ts`, `dictionaries.ts`, `styles.css`):** `useHealth` consulta `GET api/v1/health` con `credentials: "include"`, `retry: false`, `staleTime: 5 s`, `refetchInterval: 30 s` en ventana activa, `refetchOnWindowFocus`; `useHealthVersion` normaliza `v` inicial y vacíos; `requestHealthRefresh()` invalida `keys.health` desde `SystemTab` al confirmar la versión nueva (rama `applied` y reconexión) sin recargar ni remontar. `Footer` muestra `DocLenz v<version>` en `[data-testid="footer-version"]` con `aria-label` ES/EN junto al selector ES/EN en login y rutas autenticadas; fallback de build limpio (`L01`, solo cosmético en v1.0.2).
- **Estilo/visual:** `.footer` flex con `flex-wrap`, `space-between`, `gap`, `min-width: 0`, `min-height: 48px`; `.footer-version` 13 px con `overflow-wrap: anywhere` y `--color-muted-foreground`; contraste 7.58:1 Claro y 8.29:1 Oscuro; cero gradientes (test CSS sobre todo `styles.css`); capturas revisadas de login 1366×768 y 360×800 muestran `DocLenz v1.0.1` y ES/EN sin solaparse; métricas T02: login 1366×768/1440×900 `scrollHeight == innerHeight` en ambos temas, 0 overflow horizontal a 360/1366/1440, 0 `pageerror`. A 360 el login tiene scroll vertical normal esperado, sin overflow horizontal.
- **Pruebas:** `imp22-t02-footer.test.tsx` 14/14 verificado por el Auditor; mock de `useHealthVersion` añadido en 6 archivos sin debilitar aserciones; `imp20-t02-update-ui` actualiza expectativa 2000→1500 y añade 60 intentos conservando `>= 90000`; `docs/architecture/04` §24 refleja contrato, refresco, Footer, polling, L05 y pruebas.

### `CA-03` - Prueba real Windows `managed=True` y paquetes listos para Lino: **CONFORME**

- **Prueba real:** revisada íntegra (ver §4 CA-01 y `IMP22-audit-windows-and-e2e.txt`); sin muletas en Windows, entorno hijo limpio de marcas pytest/DocLenz, puerto efímero, ZIP 1.0.2 real en workdir aislado (nunca en `dist-releases/`), aserciones de preservación de datos/BD/`.env` y limpieza final de procesos/workdir/`tests/.tmp`.
- **`doclenz-installer-v1.0.1.zip`:** 1 038 727 B, SHA-256 `1c8675363cb4ce98e604c16c87712ede9ca1ece015ddbf96e89cf1181711496c` (recalculados, coinciden); 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`); payload idéntico byte a byte a `doclenz-update-v1.0.1.zip`; script con bootstrap del admin (`app.modules.auth.bootstrap`, hasta 3 intentos) y `uv 0.13.15` fijado con SHA-256 `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c` verificado antes de extraer.
- **`doclenz-update-v1.0.1.zip`:** 1 041 098 B, SHA-256 `c767ba106c60270e416b3e53e287d4ff3eee74ea62cc3929ed4f6eb6f16c2838`; 114 entradas = manifiesto + 113 archivos; `VERSION=1.0.1`; 0 discrepancias de hash/tamaño; 0 prohibidos; coincide byte a byte con el árbol de trabajo (incluye el fix Windows, `health.version` y Footer nuevo).
- **`doclenz-update-v1.0.2.zip` (paquete para Lino `v1.0.1 → v1.0.2`):** 1 041 097 B, SHA-256 `201d24d18b0a5123965a50ee7192f70a01fa93aa5a0fc21c1a536ace774abea2`; 114 entradas = manifiesto + 113 archivos; `manifest.version=1.0.2`; `VERSION` empaquetado `1.0.2`; 113/113 archivos con SHA-256 y tamaño reales coincidentes; **0 prohibidos** (`data/`, `.env`, `.backups/`, usuarios/comprobantes de datos, `tests/`, `reports/`, `temporary/`, `*.db`, `*.sqlite*`, `__pycache__`, `Generar-Release.bat`, etc.); única diferencia con el árbol: `VERSION`. Incluye `backend/app/modules/settings/updater.py` (watchdog/`CREATE_NO_WINDOW`), `main.py` con `version`, `apply-update.ps1` con `--frozen`/`Stop-Process`/`--no-browser`/`-Port`, `Iniciar-DocLenz.bat` con `DOCLENZ_PORT`/`--no-browser` y `frontend/dist` nuevo con `footer-version` (assets `index-C_eADabK.js`/`index-DJFIb4Kq.css` coincidentes con el build actual y sin fuga de metadatos de `package.json`).
- **Extra coexistente:** `doclenz-installer-v1.0.2.zip` 1 038 736 B, SHA-256 `5fc85eb0e70f04b25bd97c9873b52460606736feaa31ad147133e8bb6507ed55`, 4 entradas exactas, payload idéntico a `doclenz-update-v1.0.2.zip`; no exigido por CA-03.
- **Git:** `dist-releases/` ignorado (`.gitignore:33`), sin archivos versionados; sin remoto ni push.

---

## 5. Estáticos, contratos, calidad e higiene

| Comprobación | Resultado |
|---|---|
| `ruff check .` / `mypy --strict` | **0** / **0** (94 archivos) |
| `tsc --noEmit` / `eslint src` / `vite build` | **0** / **0** / **OK** (aviso informativo de chunk > 500 kB preexistente) |
| `export-contracts.py --check` | **0 drift** (sincronizados y hashes válidos) |
| Guardia de integridad / contratos IMP20 | **4/4** + 5/5 = **9 passed** |
| `operationId` | **49/49** únicos, 0 duplicados |
| `HealthPayload.version` | Presente y requerido en `openapi-v1.json` y `schema.ts` |
| Backend focal contratos | **9 passed** (3.69 s) |
| Frontend focal IMP22-T02 | **14/14 passed** (6.23 s) |
| `uv lock --check` | OK (76 paquetes; uv 0.11.22 local) |
| `uv audit` / `pnpm audit` | **0** (75 paquetes) / **0** vulnerabilidades |
| Parser PowerShell `apply-update.ps1` | OK (0 errores, 2373 tokens) |
| `docs/images/` | **16 PNG** `imp-*` vigentes |
| `temporary/` | `Test-Path = False` al inicio y al cierre; no recreado |
| `tests/.tmp/` | Ausente al inicio y en las verificaciones focales; presente al cierre por el Gate concurrente del Tester (`I01`), no creado por el Auditor |
| `check-hygiene.py` | **2 findings globales** al cierre, ambos exclusivamente en evidencias concurrentes del Tester (`IMP22-T03-tester-managed-windows.txt`, `IMP22-T03-tester-production.txt`; `I01`); **0 findings en HEAD y 0 en archivos del Auditor** (`IMP22-audit-higiene-final.txt`) |
| Alcance | Commits `a55bfc8` y `78443ae` solo en `backend/`, `frontend/`, `tools/dist/`, `docs/architecture/`, paquete IMP22, `tests/{unit,integration,frontend}` y reportes IMP22; sin cambios fuera de alcance en HEAD; sin remoto ni push |

---

## 6. Revisión de la prueba real y del Gate concurrente (constancia)

- **Prueba Windows real `managed=True`:** revisada en código y evidencias; cubre el ciclo completo con aserciones reales y sin muletas; el Tester la ejecutó en paralelo con resultado `1 passed` en 46.80 s y salida `IMP22_MANAGED_WINDOWS` con `version_before=1.0.1`, `version_after=1.0.2`, `old_process_exit_seconds=1.312`, `relaunch_health_seconds=13.047`, preservación de `.env`, centinela, documento, usuarios y comprobantes, y staging limpio.
- **Diff E2E concurrente del Tester (sin confirmar, fuera de HEAD `78443ae`):**
  - `tests/e2e/test_imp20_production.py` (+555/-5): reemplaza la aserción parcial de health por igualdad exacta con `version` (`1.0.1`); añade comprobaciones de Footer `DocLenz v<version>` en `login` sin sesión, ruta autenticada, tras aplicar sin recargar, tras recargar y en 360 EN Oscuro; actualiza constantes de los ZIP `v1.0.1` reconstruidos y agrega constantes `v1.0.2`; añade test real de actualización `1.0.1 → 1.0.2` con paquetes reales de `dist-releases/` copiados a workdir aislado.
  - `tests/e2e/battery.py` (+343): añade escenario `S108` de Footer (login/autenticado, ES/EN, Claro/Oscuro, 1366/1440/360, contraste, sin solapamiento, sin overflow).
  - **Evaluación:** las únicas 5 líneas eliminadas son la aserción parcial anterior y 4 constantes de hash/tamaño de los ZIP v1.0.1, reemplazadas por aserciones más estrictas y valores recalculados; no se debilita ni elimina ninguna garantía del Gate. `.pi/` y las evidencias T03 permanecen sin confirmar y fuera del alcance del Auditor (`I01`).

---

## 7. Higiene, gates y cierre

- **Archivos del Auditor:** `reports/audits/IMP22/IMP22-auditor.md` y `reports/audits/IMP22/evidence/IMP22-audit-*.txt`; sin modificar producto, tests, `STATE.md`, `docs/sdd/tasks.md`, `temporary/` ni `dist-releases/`.
- **`check-hygiene.py`:** los archivos del Auditor y el contenido versionado en HEAD `78443ae` contribuyen **0 findings**; el escaneo global devuelve **2 findings** exclusivamente en `reports/implementation/IMP22/evidence/IMP22-T03-tester-managed-windows.txt` y `IMP22-T03-tester-production.txt` (rutas del host en la salida cruda de pytest), archivos concurrentes del Tester fuera de HEAD y fuera del alcance de escritura del Auditor (`I01`). Tester/Architect deben normalizarlos antes del commit de cierre para restaurar `check-hygiene.py = 0`.
- **`tests/.tmp/`:** ausente al inicio de la auditoría, tras las verificaciones focales del Auditor y en las comprobaciones estáticas; al cierre estaba presente por la ejecución concurrente del Gate del Tester (`I01`), no creado por el Auditor; el Tester debe retirarlo al terminar.
- **`temporary/`:** ausente (`Test-Path = False`), no recreado.
- **Gates:** `G-12` cerrado (sin remoto, sin push); sin Docker ni LLM reales; datos 100 % sintéticos; sin `G-10`.

---

## 8. Dictamen final

**`READY_WITH_CONCERNS`** — **0 `CRITICAL`, 0 `HIGH`, 0 `MEDIUM`**, 3 `LOW` no bloqueantes (`L01` fallback de build `1.0.1` en el paquete `v1.0.2` solo mientras `api/v1/health` no responde; `L02` precondiciones fuera del `try` tras detener el servidor en `apply-update.ps1`; `L03` `tests/.tmp` vacío residual en `test_health_and_config.py`) y 2 `INFO` (`I01` árbol concurrente del Tester con 2 evidencias T03 que requieren normalización P4 antes del cierre, diff E2E que refuerza el Gate y `tests/.tmp` activo; `I02` evaluación sin riesgo real de `_pytest_active`/`PYTEST_CURRENT_TEST` y `DOCLENZ_PORT`). **`CA-01`, `CA-02` y `CA-03` quedan CONFORMES** sobre HEAD `78443ae`, con los paquetes `v1.0.1` y `v1.0.2` íntegros y `doclenz-update-v1.0.2.zip` apto para la prueba de actualización `v1.0.1 → v1.0.2` de Lino. No se invoca `G-10`.
