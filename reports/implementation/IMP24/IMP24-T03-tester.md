# `IMP24-T03` — Tester independiente: verificación de `P-05-IMP24` (`CA-01`..`CA-03`)

- **Fecha:** `2026-12-17` · **Rol:** Tester independiente (OpenCode Harness).
- **Base verificada:** `HEAD 67d96e0` (`feat(IMP24-T01/T02): exact accent-sensitive search, update progress bar and v1.0.5`).
- **Paquete:** `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md`.
- **Alcance:** verificación real en Windows, Playwright real sin mocks de API, copia aislada bajo `tests/.tmp`, Gate E2E Human-Like, paquetes finales `dist-releases/`, suites, estáticos y contratos.
- **Dictamen:** **`CONFORME / PASSED`** (`CA-01`, `CA-02`, `CA-03` PASSED; 0 defectos bloqueantes del Tester).
- **Gates:** `G-12` cerrado (sin remoto, sin commit, sin `git push`); sin Docker (`G-7`); sin LLM/API LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real del usuario (disco `C:`, carpeta `DocLenz`) **no leída/escrita/ejecutada** y su proceso preexistente en el puerto `8000` no fue detenido ni tocado; `temporary/` y `tests/.tmp/` ausentes al cierre; sin scratch en `%TEMP%`.

---

## 1. Matriz de criterios de aceptación

| CA | Resultado | Evidencia principal |
|---|---|---|
| `CA-01` Barra de progreso determinada/ARIA/etapas `15→40→45-90→100`/botón tras éxito/ES-EN/Claro-Oscuro/360 px en actualización real | **PASSED** | Observación real en navegador con `MutationObserver` durante actualización gestionada `v1.0.4 → v1.0.5`: log `validating:15 → applying:40 → waiting:45..58 monótona → completed:100`; `<progress>` con `value`/`max`/`aria-valuenow`/`aria-valuemin`/`aria-valuemax`/`aria-label`, bloque `role="status"` + `aria-live="polite"`; `100 %` junto al banner y botón «Aplicar actualización» deshabilitado; ES/EN, Claro/Oscuro y 360 px con overflow `0`; evidencia `IMP24-T03-tester-ca01-ca03-real-update.json`, `IMP24-T03-tester-ca03-clean-install-update.json` y capturas `IMP24-T03-tester-ca01-*` / `-ca03-*` |
| `CA-02` Búsqueda exacta sensible a tildes en `/search` (backend real + UI real + resaltado + persistencia «← Atrás» + filtros/paginación + edición en lote sobre resultados exactos) | **PASSED** | 24 documentos sintéticos reales vía API/UI (22 con `BOTICA PRÓCERES FARMA`, 1 `BOTICA PROCERES FARMA`, 1 solo-OCR con emisor distinto). `POST /api/v1/search?exact=true` total `22` excluyendo sin tilde y solo-OCR/semántico; UI checkbox accesible ES/EN operable con teclado; `<mark>` solo con tilde; «← Atrás» restaura checkbox/consulta/resultados `20/22`; filtros exactos boleta `1`, fechas `6`, montos `4`; paginación `20 → 2`; `exact` desmarcado total `24` (incluye ambos); edición en lote de 1 seleccionado actualiza solo ese documento y mantiene coherencia exacta; 360 Oscuro EN sin overflow; 0 `pageerror`, 0 5xx; evidencia `IMP24-T03-tester-ca02-exact-search.json` y capturas `-ca02-*` |
| `CA-03` Bump `1.0.5`, paquetes v1.0.5 íntegros y actualización directa `v1.0.4 → v1.0.5` en 1 paso sin reinstalar | **PASSED** | `dist-releases/` exactamente 2 ZIP con tamaños/SHA-256 intactos; update `1 051 422 B` / `b331957b…ac7eb` (118/117, 117/117 hashes, 0 prohibidos) e installer `1 049 825 B` / `269582a6…e49c06` (4 entradas, payload embebido byte-idéntico al update); copias aisladas equivalentes `v1.0.4` actualizadas en 1 solo paso a `DocLenz v1.0.5` (health/Footer/Sistema/VERSION, `MainWindowHandle=0`, centinela ausente, 5 archivos `tools/dist/`, `$job`/`.update-staging` limpios, datos/usuarios/`.env`/respaldos intactos, `Detener-DocLenz.bat` exit 0, 0 listeners); evidencia `IMP24-T03-tester-paquetes.txt`, `IMP24-T03-tester-imp24-ca03-packages.json`, `IMP24-T03-tester-ca01-ca03-real-update.json`, `IMP24-T03-tester-ca03-clean-install-update.json`, `IMP24-T03-tester-ca05-real-update-104-105.json` |

---

## 2. `CA-01` / `CA-03` — actualización real en vivo `v1.0.4 → v1.0.5` (1 paso, copia aislada)

Evidencias: `IMP24-T03-tester-ca01-ca03-real-update.json`, `IMP24-T03-tester-ca01-*` (capturas), `IMP24-T03-tester-ca03-clean-install-update.json`, `IMP24-T03-tester-ca05-real-update-104-105.json`, `IMP24-T03-tester-e2e-imp24.txt`, `IMP24-T03-tester-imp23b-adapted-live.txt`.

- **Aislamiento:** raíz aislada bajo `tests/.tmp` reproducida desde el payload embebido `doclenz-update-v1.0.5.zip` del instalador final (payload idéntico byte a byte al update; 4 entradas; 118/117; 117 hashes/tamaños; 0 prohibidos/excluidos; `tools/dist/README-INSTALACION.txt`), con `VERSION=1.0.4` equivalente, `.env` sintético, SQLite/almacén, usuarios, documentos/recibos, respaldo preexistente, accesos directos VBS/Detener, venv aislado, modelos OCR/FastEmbed copiados y `HF_HUB_OFFLINE=1`.
- **Prueba `CA-01/CA-03` en 360×800 Oscuro/EN + 1440×900 Claro/ES (`test_imp24_ca01_ca03_real_update_v104_to_v105_progress_360_dark_en`):**
  - Arranque silencioso VBS: envío `0.672 s`; health `1.0.4` en `19.625 s`; PID `7656` con `MainWindowHandle=0`; log `data/logs/doclenz.log` creado.
  - Sistema/Footer antes: `Current version: v1.0.4` / `DocLenz v1.0.4` en 360 Oscuro/EN.
  - Inspección UI: `doclenz-update-v1.0.5.zip`, `v1.0.4 → v1.0.5`, `117 files`, `2 124 980 B`, SHA-256 verificado.
  - `POST api/v1/settings/update/apply` (confirm real en UI): `200 restarting` en `4.547 s` (`previous_version=1.0.4`, `target_version=1.0.5`, `backup_created=true`, `restart_required=true`).
  - PID antiguo `7656` muere en `0.578 s`; health `1.0.5` en `25.344 s`; PID nuevo `3652` con `MainWindowHandle=0`.
  - **Barra de progreso observada:** `validating 15 % → applying 40 % → waiting 45,46,…,58 % (monótona, acotada) → completed 100 %`; cada estado con `role="status"`, `aria-live="polite"`, `<progress>` `max=100`, `aria-valuemin=0`, `aria-valuemax=100`, `aria-valuenow == value`, etiqueta ES/EN correcta; `100 %` junto al banner `Update applied. New version: v1.0.5.` y botón `disabled`; overflow `0` a 360 px Oscuro/EN y 1440 Claro/ES.
  - Tras reiniciar sin recargar: Footer `DocLenz v1.0.5` y Sistema `Current version: v1.0.5`; tras recargar: Footer `DocLenz v1.0.5` y Sistema `Versión actual: v1.0.5`.
  - Disco/worker/datos: centinela del `apply-update.ps1` instalado ausente; `apply-update.ps1` final = ZIP y 5 archivos `tools/dist/` copiados exactos (incluido `README-INSTALACION.txt` y excluidos ausentes); `VERSION=1.0.5`; `$job`/`.update-staging` limpios sin `update-error.log`; `.update-status.json={"status":"applied"}`; `.env`, centinela, documento semilla y 2 documentos acento par intactos; respaldo preexistente intacto + 1 respaldo preventivo nuevo (total 2); usuarios `admin`/`user` y 3 documentos/3 recibos intactos; accesos VBS/Detener migrados; log con `Uvicorn running`; **búsqueda exacta tras el reinicio**: `BOTICA PRÓCERES FARMA` exact total `1` (solo acentuado) y `BOTICA PROCERES FARMA` exact total `1` (solo sin tilde), no exacta contiene ambos; `Detener-DocLenz.bat` exit `0`; 0 listeners; paquetes fuente sin modificar; 0 `pageerror`, 0 5xx.
- **Prueba adaptada `test_imp23b_clean_install_update.py` (`test_imp24_ca03_clean_install_v104_boleta_evals_update_v105`, 1 passed en `96.31 s`):**
  - Arranque VBS `0.343 s`; health `1.0.4` `9.407 s`; PID `17412` `MainWindowHandle=0`; login/Footer `DocLenz v1.0.4`; boletas PNG/JPG `201` con `RapidOCR ONNX CPU`; Evals `201 completed`.
  - Actualización real desde UI 1440×900 Claro/ES: inspección `117 archivos`; apply `200 restarting` `4.828 s`; PID antiguo muere `0.625 s`; health `1.0.5` `13.828 s`; PID nuevo `11952` `MainWindowHandle=0`.
  - Barra observada `15 → 40 → 45..53 → 100` (12 entradas), `100 %` + banner `Actualización aplicada. Nueva versión: v1.0.5.`, botón deshabilitado; bloque completado en 360 Oscuro/EN con `Update completed (100 %).`, `Update applied. New version: v1.0.5.`, overflow `0`.
  - Integridad: centinela ausente; `apply-update.ps1` = ZIP; 5 archivos `tools/dist/`; `VERSION=1.0.5`; staging limpio; sin `update-error.log`; `.env`, centinela, documento semilla y respaldo preexistente intactos + respaldo preventivo; 5 documentos, 5 recibos y 2 usuarios; Footer/Sistema `v1.0.5` sin recargar y tras recargar; búsqueda exacta tras reinicio `1/1` y no exacta contiene ambos; `Detener` exit 0; 0 listeners; 0 `pageerror`/5xx.
- **Prueba real `test_imp23_clean_copy.py` (3 passed en `189.30 s`):** copia limpia aislada desde `doclenz-installer-v1.0.5.zip` / payload `doclenz-update-v1.0.5.zip` (`1 051 422 B` / `b331957b…ac7eb`, idéntico al update final); actualización real `1.0.4 → 1.0.5` `managed=True`: apply `10.297 s`, PID antiguo `1.235 s`, health `17.14 s`, `MainWindowHandle=0`, migración `FASTEMBED_CACHE_PATH`, accesos VBS/Detener, datos intactos, staging limpio, 0 listeners; además copia limpia con provision/idempotencia/OCR/upload/search/Evals y copia sin modelos `503 OCR_MODEL_UNAVAILABLE` ES/EN.

---

## 3. `CA-02` — búsqueda exacta sensible a tildes en vivo (Playwright real)

Evidencia: `IMP24-T03-tester-ca02-exact-search.json`, capturas `IMP24-T03-tester-ca02-search-exact-results.png` y `IMP24-T03-tester-ca02-search-exact-360x800-dark-en.png`.

- **Entorno real aislado:** backend Uvicorn real `v1.0.5` (`health_seconds=4.859 s`, puerto efímero, SQLite/almacén bajo `tests/.tmp`), frontend real `frontend/dist`, login real admin/user; **24 documentos sintéticos** creados por API real (upload PDF digital + `PATCH receipt` + confirmación): 22 con `BOTICA PRÓCERES FARMA S.A.C. NN` (21 facturas + 1 boleta, fechas 2026-06-01..22, montos 101..122), 1 con `BOTICA PROCERES FARMA S.A.C.` y 1 con emisor estructurado `EMISOR DISTINTO S.A.C.` cuyo texto OCR contiene `BOTICA PRÓCERES FARMA`.
- **API de contrato:** `POST api/v1/search?exact=true` con `BOTICA PRÓCERES FARMA` → `total=22` y exactamente los 22 IDs acentuados (excluye sin tilde y solo-OCR); con `exact` desmarcado, query `BOTICA` → `total=24` incluyendo sin tilde y solo-OCR (comportamiento híbrido/léxico actual intacto).
- **UI `/search`:** checkbox accesible `Búsqueda exacta (distingue tildes)` / `Exact match (accent-sensitive)` con `label`, pista y operación por teclado (`Espacio`); la petición sale como `POST /api/v1/search?exact=true` y **no** incluye `exact` en el cuerpo JSON; resultados `20` en página 1 de `22`, contador `1–20 de 22`; ningún resultado sin tilde ni solo-OCR; `<mark>` contiene `PRÓCERES` acentuado y nunca `PROCERES` sin tilde.
- **Persistencia «← Atrás»:** abrir resultado → visor → `[data-testid="viewer-back"]` restaura consulta, checkbox marcado, petición `?exact=true` y resultados `20/22` sin tilde.
- **Filtros exactos activos:** tipo `boleta` → `1`; rango fechas `2026-06-10..2026-06-15` → `6`; rango montos `115..118` → `4`; todos con `?exact=true`.
- **Paginación:** `Siguiente` → página 2 con `2` resultados (`total=22`, `page=2`, contador `21–22 de 22`) y `?exact=true`; vuelta a página 1.
- **Edición en lote sobre resultados exactos:** checkbox de 1 tarjeta (documento `28ac6669-f40c-403c-a930-e2baa931cb49`), `Editar en lote`, campo `issuer_name` → `BOTICA PRÓCERES FARMA SEDE CENTRO S.A.C.`; `POST api/v1/receipts/bulk-update` con `document_ids=[seleccionado]` y `fields={issuer_name}`; resultado `1 comprobantes actualizados.`; solo el seleccionado cambió (`is_manually_edited=true`), el segundo resultado y el sin tilde quedaron intactos; búsqueda exacta tras el lote sigue `total=22` y `SEDE CENTRO` exacto devuelve solo el editado (`total=1`).
- **ES/EN + 360 px Oscuro:** checkbox EN accesible, visible, overflow `0`; `page_errors=0`, `server_errors=0` (11 peticiones de búsqueda registradas, 0 mocks).

---

## 4. Paquetes finales `dist-releases/` (recalculados sin modificar originales)

Evidencia: `IMP24-T03-tester-paquetes.txt`, `IMP24-T03-tester-imp24-ca03-packages.json`.

- `dist-releases/` contiene exactamente 2 archivos ignorados por Git (`git check-ignore` OK), con tamaños/SHA-256 intactos al cierre.

| Paquete | Tamaño | SHA-256 | Verificación independiente |
|---|---:|---|---|
| `dist-releases/doclenz-update-v1.0.5.zip` | **1 051 422 B** | `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb` | Manifiesto `format_version=1`, `app=doclenz`, `version=1.0.5`; `VERSION=1.0.5`; **118 entradas = manifiesto + 117 archivos**; **117/117** hashes/tamaños OK; **0 prohibidos**; ausentes `tools/dist/Generar-Release.bat`, `tools/dist/Instalar-DocLenz.bat`, `tools/dist/install-doclenz.ps1`; presente `tools/dist/README-INSTALACION.txt`; incluye `search-exact`/`update-progress-bar` en bundle y `run_exact_search` en backend; parser PS 5.1 `PARSE_OK`; sin `Invoke-Expression` |
| `dist-releases/doclenz-installer-v1.0.5.zip` | **1 049 825 B** | `269582a6f143dc28e9d1fbedaa2d9536fdac3e3f4c55ef6c66c6365643e49c06` | **4 entradas exactas** (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.5.zip`); payload embebido **1 051 422 B**, SHA-256 `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb`, **idéntico byte a byte al update**; 118/117, 117/117 hashes; 0 prohibidos; parser PS 5.1 `PARSE_OK`; `uv 0.13.15` + SHA-256, bootstrap admin, OCR/FastEmbed, lanzador VBS y Detener presentes |

- Comparación update vs payload embebido: `differing_files=[]`, manifiestos idénticos (`version=1.0.5`, mismo `built_at`, mismos registros 117/117); `sources_unmodified=true`.

---

## 5. Adaptación/ampliación E2E y Gate E2E Human-Like

Evidencias: `IMP24-T03-tester-gate.txt`, `IMP24-T03-tester-e2e-*-results.json/.txt/.console.json/.green.txt`, `IMP24-T03-tester-e2e-battery-pytest.txt`, `IMP24-T03-tester-e2e-dedicated.txt`, `IMP24-T03-tester-e2e-imp20-production.txt`, `IMP24-T03-tester-e2e-forced-no-dist.txt`, `IMP24-T03-tester-e2e-clean-copy.txt`, `IMP24-T03-tester-e2e-imp24.txt`.

- **Gate E2E (`pytest tests/e2e/test_e2e_battery.py -q`):** **111 / 111 nodos PASSED en `879.83 s`** (`110 / 110` escenarios de batería, `0 FAILED`; `S30` y `16/16` capturas, 2 renovadas del Visor 1440×900), **0 `pageerror`**, **0 HTTP 5xx** (194 eventos de red registrados), **0 mocks de API** (sin `page.route`/`context.route` de API; único `page.route` preexistente aborta `login-hero.png` para el fallback del login).
- **Teardown:** `port 18000: 0 listeners`, `port 15173: 0 listeners`, `workdir removed: yes`; `5173` libre; 0 listeners en puertos propios/efímeros. **Observación de entorno:** el puerto `8000` estaba ocupado por un proceso preexistente de la instalación real del usuario (iniciado antes de esta tarea), que **no fue detenido, leído ni tocado**. Para no violar ese gate, el arnés admite `DOCLENZ_E2E_API_PORT`/`DOCLENZ_E2E_UI_PORT` (default `8000`/`5173` sin cambios) y la corrida Gate se ejecutó aislada en `18000`/`15173` con Vite real (config temporal con proxy al API aislado); el proceso ajeno sigue intacto en `8000`.
- **`docs/images/`:** restaurado a `HEAD` con los 16 PNG `imp-*` (`git status docs/images` vacío); evidencias laterales de la batería renombradas con prefijo `IMP24-T03-tester-battery-*`; evidencias históricas ajenas reescritas por la batería (`IMP12`/`IMP13`) restauradas a `HEAD`.
- **Adaptación sin debilitar (`tests/e2e/`):**
  - `battery.py`: `S108` y `S109` a versión viva `1.0.5` (sin cambiar escenarios/cobertura).
  - `test_imp20_production.py`: versiones `1.0.5`/`1.0.6`, builder/instalador con `README-INSTALACION.txt` y marcadores `v1.0.4 y v1.0.5`; rama `dist-releases` con `doclenz-installer-v1.0.5.zip`/`doclenz-update-v1.0.5.zip` y payload embebido idéntico (comparación endurecida: `differing_files=[]`); actualización real `1.0.4 → 1.0.5`; rama forzada sin `dist-releases/` generando `1.0.5`/`1.0.6`; puerto de producción configurable (`DOCLENZ_E2E_PROD_PORT`, default `8000`).
  - `test_imp23_clean_copy.py`: constantes v1.0.5 y ciclo real `1.0.4 → 1.0.5` con payload embebido idéntico al update final.
  - `test_imp23b_clean_install_update.py`: ciclo real `v1.0.4 equivalente → v1.0.5` desde la UI con barra de progreso, botón deshabilitado, Footer/Sistema, búsqueda exacta con/sin tilde y datos intactos.
  - `test_imp24_progress_exact_search.py` (nuevo): `CA-01/CA-02/CA-03` en vivo; `2 passed` en `162.56 s`.
- **Pruebas E2E dedicadas ejecutadas:** `test_imp20_production.py` **6 passed** (`181.76 s`) + rama forzada sin `dist-releases/` **1 passed** (`48.70 s`); `test_imp23_clean_copy.py` **3 passed** (`189.30 s`); `test_imp23b_clean_install_update.py` **1 passed** (`96.31 s`); `test_imp24_progress_exact_search.py` **2 passed** (`162.56 s`). Sin `pageerror`/5xx, teardown 0 listeners y workdirs eliminados en cada prueba.

---

## 6. Suites completas, focalizados, estáticos y contratos

Evidencias: `IMP24-T03-tester-focalizados-search.txt`, `IMP24-T03-tester-focalizados-frontend.txt`, `IMP24-T03-tester-real-windows.txt`, `IMP24-T03-tester-suites-backend-canonical.txt`, `IMP24-T03-tester-suites-backend-invertida.txt`, `IMP24-T03-tester-suites-frontend.txt`, `IMP24-T03-tester-staticos.txt`, `IMP24-T03-tester-openapi-check.txt`.

| Verificación | Resultado |
|---|---|
| Focalizados T01 (`tests/unit/search/test_imp24_exact_search_unit.py` + `tests/integration/search/test_imp24_exact_search.py`) | **27 passed** (14 unit + 13 integración, `25.17 s`, exit 0) |
| Focalizados T02 (`tests/frontend/imp24-t02-exact-search-api.test.tsx`, `-exact-search-ui.test.tsx`, `-update-progress.test.tsx`) | **3 archivos / 22 pruebas PASSED** (`59.77 s`, exit 0) |
| Reales Windows (`tests/integration/ingestion/test_imp23b_managed_windows.py` 2 + `test_imp22_managed_windows.py` 1) | **3 passed** (`2 passed` + `1 passed`, `206.17 s`, exit 0; `1.0.5→1.0.6`, `1.0.2→1.0.3`) |
| Backend canónica (`tests/unit tests/integration tests/evals`) | **1235 passed, 5 skipped** (`836.24 s`, exit 0) |
| Backend invertida (`tests/evals tests/integration tests/unit`) | **1235 passed, 5 skipped** (`831.33 s`, exit 0) |
| Frontend completo (`pnpm --dir frontend test`) | **100 archivos · 827/827 pruebas PASSED** (`138.69 s`, exit 0) |
| `ruff check .` (backend) | `All checks passed!` (exit 0) |
| `mypy --strict` (backend) | `Success: no issues found in 95 source files` (exit 0) |
| `uv lock --check` (backend) | `Resolved 76 packages` (exit 0) |
| `uv audit` (backend) | 0 vulnerabilidades conocidas / 0 estados adversos en 75 paquetes (exit 0) |
| `pnpm --dir frontend typecheck` / `lint` / `build` / `audit` | exit 0 / exit 0 / exit 0 (aviso informativo de chunk > 500 kB preexistente) / `No known vulnerabilities found` (exit 0) |
| `tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (exit 0; 0 drift) |
| `tests/unit/test_contract_guard.py` | **4 passed** (guardia 4/4) |
| `docs/architecture/openapi-v1.json` | **49 `operationId`** (49 únicos, 0 faltantes); `api/v1/search` expone query param booleano opcional `exact` con `default=false` |

---

## 7. Higiene, separación de activos y teardown

Evidencia: `IMP24-T03-tester-higiene-teardown.txt`.

- **`check-hygiene.py`:** **`0 findings (P4=0, no secrets or prohibited indexed files)`** re-ejecutado tras la normalización de evidencias y al cierre.
- **`temporary/` y `tests/.tmp/`:** ausentes (`False`); sin scratch en `%TEMP%`.
- **Instalación real del usuario:** no leída, escrita ni ejecutada; su proceso preexistente en `8000` no fue tocado. Todo lo real ocurrió en copias aisladas bajo `tests/.tmp/` eliminadas al cerrar, o servidores aislados en puertos efímeros/alternos.
- **Separación de activos:** cambios del Tester solo en `tests/e2e/` (`battery.py`, `support/constants.py`, `support/runtime.py`, `test_imp20_production.py`, `test_imp23_clean_copy.py`, `test_imp23b_clean_install_update.py`, `test_imp24_progress_exact_search.py`) y `reports/implementation/IMP24/` (este reporte y evidencias `IMP24-T03-tester-*`). Sin cambios en `backend/`, `frontend/` versionado, `tools/`, `tests/unit`, `tests/integration`, `tests/frontend`, `tests/evals`, `docs/`, `STATE.md`, `docs/sdd/` ni `reports/audits/IMP24/` (Auditor paralelo).
- **`dist-releases/`:** exactamente 2 ZIP finales con tamaños/SHA-256 intactos, fuera de `git status` (ignorado).
- **Procesos/puertos:** 0 listeners en puertos propios (`18000`, `15173`, `18001`, `5173`, efímeros); 0 procesos Python/uvicorn/Node/VBS de prueba colgados; `HEAD 67d96e0`; sin commit, sin remoto nuevo y sin `git push`.

---

## 8. Riesgos / observaciones

1. **Puerto `8000` ocupado por la instalación real del usuario durante la sesión:** no se tocó. El arnés conserva los defaults `8000/5173` y solo usa `DOCLENZ_E2E_API_PORT`/`DOCLENZ_E2E_UI_PORT`/`DOCLENZ_E2E_PROD_PORT` cuando el Tester los define; la corrida Gate y las pruebas de producción se hicieron en puertos aislados (`18000`/`15173`, `18001`) con servidores reales y 0 listeners propios al cierre. En un entorno con `8000` libre, la misma suite corre sin variables adicionales.
2. **Progreso observado no alcanza 90 % en actualizaciones rápidas:** el rango real observado fue `45..58 %` (ventana de reconexión ~10-25 s); la fórmula y el tope `45..90` están cubiertos por unitarias/frontend y la UI mostró la etapa `waiting` monótona hasta `100 %`; no es defecto.
3. **Evidencia lateral de la batería:** los escenarios históricos escriben capturas con nombres de fases previas en el directorio de evidencias; fueron renombradas a `IMP24-T03-tester-battery-*` y los PNG versionados de `IMP12`/`IMP13` restaurados a `HEAD`.
4. **Sin defectos de producto bloqueantes** (`CRITICAL`/`HIGH`/`MEDIUM`) detectados por el Tester. El dictamen definitivo de auditoría corresponde al Auditor en paralelo; este reporte no modifica `reports/audits/`, `STATE.md` ni `docs/sdd/tasks.md`.

---

## 9. Dictamen

**`CONFORME / PASSED`** — `CA-01`, `CA-02` y `CA-03` verificados de forma independiente con Playwright real (0 mocks de API, 0 `pageerror`, 0 HTTP 5xx), actualización real en 1 solo paso `v1.0.4 → v1.0.5` en copias aisladas desde el payload/instalador final, búsqueda exacta sensible a tildes en vivo con edición en lote, Gate E2E Human-Like 110/110 escenarios (111/111 nodos), paquetes finales v1.0.5 íntegros, suites backend canónica/invertida, frontend completo, reales Windows, estáticos y contratos en verde, e higiene/teardown conformes. Sin commit ni `git push` realizados por el Tester.
