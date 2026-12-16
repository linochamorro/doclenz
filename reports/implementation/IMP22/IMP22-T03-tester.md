# IMP22-T03 — Tester independiente: verificación en vivo `P-05-IMP22`

- **Bloque:** `P-05-IMP22` · **Tarea:** `IMP22-T03` · **Fecha:** `2026-12-16`
- **Rol:** Tester independiente (sesión hija, sin suplantación)
- **HEAD verificado:** `78443ae` (base `01050b0`) · **Dictamen:** **`CONFORME`**
- **Alcance de escritura:** únicamente `tests/e2e/battery.py`, `tests/e2e/test_imp20_production.py`, este reporte y evidencias `reports/implementation/IMP22/evidence/IMP22-T03-tester-*`. No se tocó producto, `tests/frontend`, `tests/unit`, `tests/integration`, `STATE.md`, `docs/sdd`, `dist-releases`, `temporary` ni `docs/images` (restaurado a HEAD). Sin commit ni push (`G-12` cerrado).
- **Datos:** 100 % sintéticos; sin Docker ni LLM reales; sin `page.route`/mocks de API. Playwright real (Chromium/Edge headless) sobre Uvicorn + Vite (batería) y Uvicorn producción `:8000` (dedicadas).

## 1. Resultado por criterio de aceptación

| CA | Resultado | Evidencia principal |
|---|---|---|
| `CA-01` — Reinicio gestionado real en Windows (`managed=True`) y cierre fiable | **CONFORME / PASSED** | `IMP22-T03-tester-managed-windows.txt`, `IMP22-T03-tester-production.txt`, `IMP22-T03-tester-imp22-ca03-real-update.json` |
| `CA-02` — Versión viva `DocLenz v<version>` en el Footer de todas las páginas + `health.version` | **CONFORME / PASSED** | `IMP22-T03-tester-results.json` (`S108`), 12 capturas `IMP22-T03-tester-footer-*.png`, `IMP22-T03-tester-imp22-ca03-real-update.json` |
| `CA-03` — Paquetes reales en `dist-releases/` y actualización real `1.0.1 → 1.0.2` | **CONFORME / PASSED** | `IMP22-T03-tester-packages.txt`, `IMP22-T03-tester-imp22-ca03-packages.json`, `IMP22-T03-tester-imp22-ca03-real-update.json`, `IMP22-T03-tester-nodist-production.txt` |

### 1.1 `CA-01` y `CA-03` — prueba real Windows `managed=True`

Reejecutada de forma independiente el `2026-12-16` sobre HEAD `78443ae`:

- **Comando:** `uv run --project backend python -m pytest -c backend/pyproject.toml tests/integration/ingestion/test_imp22_managed_windows.py -q -s`
- **Resultado:** **1 passed** (warning preexistente `StarletteDeprecationWarning` de `TestClient`) en `46.80 s`.
- **Hechos reales observados:** `uvicorn` aislado en puerto efímero `60249`, `DOCLENZ_MANAGED_RESTART=1`, `POST api/v1/settings/update/apply` con multipart real (`confirm=true`, Bearer admin sintético): `200 {"status":"restarting"}` en `6.328 s`; `old_pid 6128` terminó con código `0` en **`1.312 s`** (límite 10 s); `new_pid 3284` distinto; `GET api/v1/health` pasó de `"version": "1.0.1"` a **`"1.0.2"`** en **`13.047 s`** (límite 90 s); `apply-update.ps1` real aplicó y relanzó `Iniciar-DocLenz.bat --no-browser` con `-Port 60249`.
- **Integridad:** `.env` idéntico byte a byte; centinela y documento sintético intactos; usuarios `admin.imp22`/`user.imp22`, documento y comprobante sintéticos intactos en SQLite; `1` respaldo preventivo; staging `.update-staging` limpio; sin `update-error.log`; `VERSION` en disco `1.0.2`; `.update-status.json = {"status":"applied"}`; `api/v1/settings/update/status` admin `current_version=1.0.2`, `last_update_status=applied`.
- **Teardown independiente:** puerto efímero `60249` con **`0` listeners** tras la prueba; workdir `tests/.tmp/imp22-managed-7f29f2a3d17b48ff` eliminado; `tests/.tmp` ausente; `0` procesos Python/uvicorn del proyecto.

### 1.2 `CA-03` — paquetes reales verificados en `dist-releases/`

Copiados a workdir aislado para probar; los originales permanecen intactos y fuera de `git status`. SHA-256 y tamaños reales:

| Paquete | Bytes | SHA-256 real = esperado |
|---|---:|---|
| `doclenz-installer-v1.0.1.zip` | `1 038 727` | `1c8675363cb4ce98e604c16c87712ede9ca1ece015ddbf96e89cf1181711496c` |
| `doclenz-update-v1.0.1.zip` | `1 041 098` | `c767ba106c60270e416b3e53e287d4ff3eee74ea62cc3929ed4f6eb6f16c2838` |
| `doclenz-update-v1.0.2.zip` | `1 041 097` | `201d24d18b0a5123965a50ee7192f70a01fa93aa5a0fc21c1a536ace774abea2` |
| `doclenz-installer-v1.0.2.zip` | `1 038 736` | `5fc85eb0e70f04b25bd97c9873b52460606736feaa31ad147133e8bb6507ed55` |

- **`doclenz-installer-v1.0.1.zip`:** exactamente `4` entradas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`, `scripts/install-doclenz.ps1`), `0` prohibidos, payload idéntico byte a byte a `doclenz-update-v1.0.1.zip` (mismo SHA-256 `c767ba10…c2838`).
- **`doclenz-update-v1.0.2.zip`:** `114` entradas = `manifest.json` + `113` archivos (`2 089 038` B), `manifest.version = 1.0.2`, `VERSION = 1.0.2\n`, todos los SHA-256 y tamaños del manifiesto coinciden, `0` prohibidos, `Generar-Release.bat` ausente; incluye los archivos nuevos de `updater.py` (`CREATE_NO_WINDOW`, watchdog `os._exit(0)`), `main.py` (`version: str`, `read_app_version`), `apply-update.ps1` (`-Port`, `-NoBrowser`, `Stop-Process`, `--no-dev --frozen`, `Start-DocLenzServer`, `--no-browser`), `Iniciar-DocLenz.bat` (`--no-browser`, `DOCLENZ_PORT`) y `frontend/dist` (bundles JS/CSS con `footer-version`). Parser PowerShell: `PARSE_OK install-doclenz.ps1` y `PARSE_OK apply-update.ps1`.
- **`doclenz-installer-v1.0.2.zip`:** `4` entradas exactas, `0` prohibidos, payload idéntico byte a byte a `doclenz-update-v1.0.2.zip` (SHA-256 `201d24d1…abea2`).

### 1.3 `CA-03` — actualización real `1.0.1 → 1.0.2` con el ZIP real y regresión `1.0.0 → 1.0.1`

La prueba dedicada `tests/e2e/test_imp20_production.py` reejecutada completa: **6 passed** en `152.28 s` (rama real) y **6 passed** en `163.74 s` con `DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1` (rama autosuficiente sin `dist-releases/`).

- **Nuevo `test_imp22_ca03_release_packages_dist_releases`:** valida los 4 ZIP reales/instaladores y deja los originales sin cambios (`IMP22-T03-tester-imp22-ca03-packages.json`).
- **Nuevo `test_imp22_ca03_real_update_101_to_102_8000`:** sobre root aislado `VERSION=1.0.1` y servidor producción real `:8000`, con el `doclenz-update-v1.0.2.zip` real copiado a workdir: inspección UI `v1.0.1 → v1.0.2` (`valid=true`, `sha256_verified=true`, `113 archivos`, `2 089 038` B, sin avisos de misma versión/bajada); diálogo con respaldo preventivo; `POST api/v1/settings/update/apply` real `200 {"status":"applied","previous_version":"1.0.1","target_version":"1.0.2","backup_created":true,"restart_required":false}`; banner «Actualización aplicada. Nueva versión: v1.0.2.»; `VERSION` del root pasa a `1.0.2\n`; `GET api/v1/health` (sin cookie) devuelve `"version": "1.0.2"`; el Footer muestra **`DocLenz v1.0.2` sin recargar manualmente**; `.env` y centinela con bytes idénticos; usuarios, documentos y comprobante sintéticos idénticos al baseline; respaldo preventivo `doclenz-backup-20261216-01.zip` válido (`metadata.json`, `testzip() = None`); staging limpio; `.update-status.json = applied`; tras recarga, 360 px oscuro EN muestra `DocLenz v1.0.2` (`aria-label` «DocLenz version: v1.0.2») con `overflow = 0`; `user` sin sección Sistema y `403` en status/inspect/apply; `0 pageerror` y `0` HTTP 5xx; ZIP originales de `dist-releases/` intactos.
- **Regresión `1.0.0 → 1.0.1` (`test_imp21_ca03_real_release_update_100_to_101_8000`):** actualizada a los hashes/tamaños nuevos de los paquetes `v1.0.1` regenerados; `1.0.0 → 1.0.1` real con inspección/aplicación/respaldo; health y Footer muestran `1.0.0` antes y `1.0.1` después sin recargar (demuestra que el Footer usa la versión viva de `health` por encima del fallback de build `1.0.1`). Rama forzada sin `dist-releases/`: `package_source = generated-forced-absence`, ZIP generado aislado (`1 041 098` B) aplicado real en workdir, `VERSION` final `1.0.1`, datos preservados; `dist-releases/` real intacto.
- **Producción `:8000`:** `test_imp20_ca02_production_mode_8000` exige `health` exacto con `"version": "1.0.1"` público, Footer `DocLenz v1.0.1` en login sin sesión y tras login, rutas SPA, assets reales, traversal sin fuga, CORS/CSRF; `test_imp20_ca04_update_isolated_root_8000` verifica actualización `1.0.1 → 1.0.2` y Footer actualizado sin recarga; `0 pageerror`/`0` 5xx.

### 1.4 `CA-02` — Gate E2E: escenario nuevo `S108` (Footer con versión viva)

`tests/e2e/battery.py` añade `S108` (PASSED en Gate en `23.328 s`). Sin debilitar escenarios existentes:

- **API pública:** `GET api/v1/health` sin cookie responde `200 {"status":"ok","db_backend":"sqlite","llm_enabled":false,"version":"1.0.1"}`; desde navegador anónimo `fetch('api/v1/health')` también `200` con `version=1.0.1`.
- **Login sin sesión (6 combinaciones):** `1366×768` y `1440×900` en Claro/Oscuro y ES/EN; `[data-testid="footer-version"]` visible con `DocLenz v1.0.1`, `aria-label` traducido (`Versión de DocLenz: v1.0.1` / `DocLenz version: v1.0.1`), junto al selector ES/EN visible y sin solaparse; **`scrollHeight <= innerHeight`** (`768/768` y `900/900`) en ES y EN tras alternar idioma; **`0` overflow horizontal** en `360×800` (scroll vertical móvil esperado `862/800`); ambos temas medidos con `data-theme` correcto.
- **Rutas autenticadas (`12` combinaciones):** Inicio, Biblioteca y Configuración en `1440×900`/`360×800` Claro/Oscuro ES/EN; cada ruta solicita `api/v1/health` (`200`), el valor del Footer coincide con `health.version`, `DocLenz v1.0.1`, `aria-label` correcto, visible, dentro del Footer, sin solaparse con el selector, `overflow = 0`.
- **Contraste WCAG AA:** `7.58:1` en Claro y `8.29:1` en Oscuro en todas las mediciones (umbral `>= 4.5:1`); 18 mediciones totales.
- **Evidencias:** 12 capturas `IMP22-T03-tester-footer-*.png` (6 login + 6 rutas autenticadas).

## 2. Gate E2E Human-Like (0 muletas)

```powershell
$env:DOCLENZ_E2E_EVIDENCE_DIR = 'reports/implementation/IMP22/evidence'
$env:DOCLENZ_E2E_EVIDENCE_STEM = 'IMP22-T03-tester'
$env:DOCLENZ_IMP21_EVIDENCE_PREFIX = 'IMP22-T03-tester'
$env:DOCLENZ_IMP22_EVIDENCE_PREFIX = 'IMP22-T03-tester'
uv run --project backend python -m pytest -c backend/pyproject.toml tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Valor real |
|---|---|
| Resultado pytest | **110 passed** en `829.13 s` (`0 failed`) |
| Escenarios de batería | **109 / 109 PASSED** (`S00`..`S108`, incluido `S30`; `0 FAILED`) + `test_e2e_screenshots` = `110` nodos |
| `S108` (nuevo IMP22) | PASSED (`23.328 s`) |
| `pageerror` | **0** |
| HTTP 5xx | **0** en `192` eventos de red registrados |
| Eventos de consola | `193` (solo 401/4xx esperados de sondas sin sesión y rechazos; `0` errores propios de app) |
| Capturas | `16 / 16`; las 2 del visor reescritas por el Gate restauradas a HEAD; 16 PNG `imp-*` verificados |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |
| Muletas | `0` mocks/overrides/rutas que sustituyan APIs. Se mantiene el `page.route` preexistente de `S88` solo para el asset estático `login-hero.png` (no intercepta API) |
| `temporary/` | ausente antes y durante todo el Gate; no recreado |

Evidencias: `IMP22-T03-tester-gate-pytest.txt`, `IMP22-T03-tester-results.{json,txt}`, `IMP22-T03-tester-console.{json,txt}`, `IMP22-T03-tester-green.txt`, `IMP22-T03-tester-footer-*.png` (12) y `IMP22-T03-tester-account-*.png` (4, de `S107`). Salidas legadas ajenas al prefijo `IMP22-T03-tester-*` retiradas de `reports/implementation/IMP22/evidence/`; evidencias históricas `IMP12`/`IMP13` y `docs/images` restauradas a HEAD tras el Gate.

## 3. Suites, estáticos, contratos y auditorías

| Comprobación | Resultado real | Evidencia |
|---|---|---|
| Backend canónica (`unit`, `integration`, `evals`) | **1135 passed, 5 skipped** (`599.39 s`) | `IMP22-T03-tester-backend-canonical.txt` |
| Backend invertida (`evals`, `integration`, `unit`) | **1135 passed, 5 skipped** (`557.25 s`) | `IMP22-T03-tester-backend-inverted.txt` |
| Frontend completo (`pnpm --dir frontend test`) | **93 archivos / 785 passed** (`77.55 s`) | `IMP22-T03-tester-frontend-tests.txt` |
| `ruff check .` (cwd `backend`) | **0** (`All checks passed!`) | `IMP22-T03-tester-static.txt` |
| `mypy --strict` (cwd `backend`) | **0** en `94` archivos | `IMP22-T03-tester-static.txt` |
| `pnpm --dir frontend typecheck` (`tsc`) | **0** | `IMP22-T03-tester-static.txt` |
| `pnpm --dir frontend lint` (`eslint src`) | **0** | `IMP22-T03-tester-static.txt` |
| `pnpm --dir frontend build` | **OK** (`frontend/dist` generado; solo aviso preexistente de chunk > 500 kB) | `IMP22-T03-tester-static.txt` |
| `uv lock --check` (cwd `backend`) | **0** (`76` paquetes) | `IMP22-T03-tester-static.txt` |
| `uv audit --project backend` | **0** vulnerabilidades (`75` paquetes) | `IMP22-T03-tester-static.txt` |
| `pnpm --dir frontend audit` | **0** vulnerabilidades | `IMP22-T03-tester-static.txt` |
| `export-contracts.py --check` | **0 drift** (`Contratos sincronizados y hashes válidos`) | `IMP22-T03-tester-static.txt` |
| Guardia de contrato (`test_contract_guard.py`) | **4/4 passed** | `IMP22-T03-tester-static.txt` |
| `operationId` únicos | **49/49** (`all_present=True`) | `IMP22-T03-tester-static.txt` |
| Producción/actualización dedicadas | **6/6 passed** reales (`152.28 s`) y **6/6 passed** rama sin `dist-releases/` (`163.74 s`) | `IMP22-T03-tester-production.txt`, `IMP22-T03-tester-nodist-production.txt` |

Auditoría independiente `reports/audits/IMP22/IMP22-auditor.md` no forma parte de esta verificación de Tester; no se modificó.

## 4. Ajustes del arnés (sin debilitar garantías)

- `tests/e2e/battery.py`: nuevo escenario `S108` (Footer vía `api/v1/health`, público sin cookie, login y 3 rutas autenticadas, matrices de viewport/tema/idioma, contraste WCAG calculado con estilos reales, `scrollHeight <= innerHeight`, `overflow <= 0`, sin solapamiento); no se cambió ningún escenario existente.
- `tests/e2e/test_imp20_production.py`: hashes/tamaños de `doclenz-update-v1.0.1.zip` y `doclenz-installer-v1.0.1.zip` actualizados a los paquetes reales regenerados; aserciones de `health.version` y Footer añadidas en producción y actualización (`1.0.1`, `1.0.1 → 1.0.2`, `1.0.0 → 1.0.1`, transición sin recarga y recarga 360 oscuro EN); nuevos tests de verificación de paquetes reales y de actualización real `1.0.1 → 1.0.2`; se conserva la rama autosuficiente sin `dist-releases/` (`DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1`) y no se hardcodean rutas del host.
- **0 defectos de producto**; 0 loops de producto; sin `G-10`.

## 5. Higiene, teardown y evidencias

- `check-hygiene.py`: **0 findings (`P4 = 0`)**, verificado tras las últimas escrituras de evidencia/reporte (textos de pytest normalizados con `<PROJECT_ROOT>`/`<HOST_PATH>`).
- `temporary/`: **ausente** (`Test-Path temporary == False`), no recreado en ningún momento.
- `tests/.tmp/`: **eliminado** al cierre (workdirs de suites, Gate, producción, actualización real, rama nodist y prueba managed eliminados; `tests/.tmp` ausente).
- `docs/images/`: `16` PNG `imp-*`, restaurados a HEAD (0 modificaciones pendientes); evidencias históricas `IMP12`/`IMP13` restauradas a HEAD.
- `dist-releases/`: `4` ZIP presentes, intactos (mismos tamaños/SHA-256) y fuera de `git status`.
- `0` listeners en `8000`/`5173` y en el puerto efímero `60249`; `0` procesos Python/uvicorn colgados; `HEAD` sigue en `78443ae`; **0 commit, 0 push**.
- Evidencias normalizadas en `reports/implementation/IMP22/evidence/`:
  - Windows managed: `IMP22-T03-tester-managed-windows.txt`.
  - Paquetes y actualización: `IMP22-T03-tester-packages.txt`, `IMP22-T03-tester-imp22-ca03-packages.json`, `IMP22-T03-tester-imp22-ca03-real-update.json`, `IMP22-T03-tester-imp21-ca03-real-update.json`, `IMP22-T03-tester-ca0{2,3,4}-*.json`, `IMP22-T03-tester-production.txt`, `IMP22-T03-tester-nodist-production.txt`, `IMP22-T03-tester-nodist-imp21-ca03-real-update.json`, capturas `IMP22-T03-tester-imp22-update-*.png`, `IMP22-T03-tester-update-*.png`, `IMP22-T03-tester-imp21-update-*.png`, `IMP22-T03-tester-prod-system-1440-light.png`.
  - Gate E2E: `IMP22-T03-tester-gate-pytest.txt`, `IMP22-T03-tester-results.{json,txt}`, `IMP22-T03-tester-console.{json,txt}`, `IMP22-T03-tester-green.txt`, `IMP22-T03-tester-footer-*.png` (12), `IMP22-T03-tester-account-*.png` (4).
  - Suites/estáticos: `IMP22-T03-tester-backend-canonical.txt`, `IMP22-T03-tester-backend-inverted.txt`, `IMP22-T03-tester-frontend-tests.txt`, `IMP22-T03-tester-static.txt`, `IMP22-T03-tester-summary.txt`.

## 6. Dictamen

**`CONFORME`** — `P-05-IMP22` sobre HEAD `78443ae` (base `01050b0`) cumple `CA-01`, `CA-02` y `CA-03` en verificación independiente con Playwright CLI real y 0 muletas: reinicio gestionado real Windows **PASSED** (PID viejo muere en `1.312 s`, `apply-update.ps1` real aplica y relanza, `health.version` `1.0.1 → 1.0.2`, datos intactos, 0 listeners), paquetes reales de `dist-releases/` con hashes/tamaños/estructura esperados e intactos, actualización real **`1.0.1 → 1.0.2`** con el ZIP real (Footer `DocLenz v1.0.2` sin recarga), Gate E2E **109/109 escenarios** (`110` nodos, `0 pageerror`, `0` HTTP 5xx, teardown `0` listeners), backend canónico/invertido **1135+1135** (`5 skipped`), frontend **785/785** (`93` archivos), estáticos/contratos/auditorías en verde (`49/49 operationId`, guardia `4/4`, `0 drift`, `uv/pnpm audit 0`), higiene **0** (`P4=0`) y cierre limpio sin `temporary/` ni `tests/.tmp/`, sin commit ni push. **0 defectos de producto; 0 bloqueos.**
