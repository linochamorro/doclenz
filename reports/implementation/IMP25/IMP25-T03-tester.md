# `IMP25-T03` — Verificación independiente Tester (`P-05-IMP25`, `v1.0.7`)

**Rol:** Tester independiente (OpenCode Harness) · **Fecha:** `2026-12-20` · **Producto:** `HEAD cd91319` (`feat(IMP25-T01): simplify search filters, add clear filters, autoreload after update and bump v1.0.7`) + depuración `reports/` de `IMP25-T02` (eliminaciones staged, sin commit). **Paquete:** `docs/sdd/packages/P-05-IMP25-search-cleanup-autoreload-reports-prune.md` (`CA-01`..`CA-05`). **Datos:** 100 % sintéticos; sin Docker, sin LLM reales, sin `git push` (`G-12` cerrado); puerto `8000` preexistente del usuario no leído, no detenido ni tocado.

## 1. Dictamen (7 campos)

| Campo | Valor |
|---|---|
| 1. Tarea / rol | `IMP25-T03` — Tester independiente |
| 2. Fecha / base verificada | `2026-12-20` · `HEAD cd91319` |
| 3. Veredicto | **`CONFORME / PASSED`** |
| 4. Criterios verificados | `CA-01`..`CA-05`: **5/5 PASSED** |
| 5. Evidencia ejecutada | `tests/e2e/test_imp25_search_cleanup_autoreload.py` (2/2), Gate E2E **110/110 escenarios (111 nodos)**, 5 dedicadas adaptadas + rama forzada, backend **1283+1283** (5 skipped), frontend **104 archivos / 860 pruebas**, estáticos, contratos, paquetes y higiene |
| 6. Hallazgos bloqueantes | **0** (`0 CRITICAL/HIGH/MEDIUM`) |
| 7. Riesgos / observaciones | Sin riesgos bloqueantes. Observación no bloqueante: `tools/dist/README-INSTALACION.txt` (y su copia empaquetada) conserva la mención histórica a `v1.0.6`; `CA-05` exige `README.md`, que sí está en `1.0.7` y los paquetes `v1.0.7` están íntegros. Cambios de `tests/e2e/` sin commit por ámbito `G-12` cerrado. |

## 2. Resultados por criterio

| CA | Resultado | Verificación independiente |
|---|---|---|
| `CA-01` `/search` simplificado | **PASSED** | Playwright real aislado (backend/frontend reales, 0 mocks): `#search-phrase` y `#search-mode` ausentes; textos «Frase exacta»/«Modo» ausentes en ES/EN; controles permitidos presentes (`#search-query`, `#search-field` con exactamente 7 opciones, `#search-exact`, tipo, fechas desde/hasta, montos mínimo/máximo, botones Buscar y Limpiar filtros); sin opciones de modo retiradas; 360×800 Claro/Oscuro ES/EN sin overflow; contrato `mode: "hybrid"` fijo y `phrase` solo por comillas; unit `tests/unit/test_imp25_static_cache.py` y frontend `imp25-t01-search-cleanup.test.tsx` verdes. |
| `CA-02` «Limpiar filtros» / «Clear filters» | **PASSED** | Deshabilitado en estado limpio; habilitado con texto, cada filtro (tipo, fechas, montos), cambio de campo, exacta y búsqueda enviada; al pulsar limpia consulta, filtros, envío, página, errores y `sessionStorage` (`doclenz.searchState.v1` ausente), descarta selección/cola activa y vuelve a `[data-testid="search-initial"]` sin emitir ningún `POST /api/v1/search`; tras limpiar, buscar de nuevo funciona y «← Atrás» restaura consulta, campo, exacta, tipo, fechas, montos y resultados. |
| `CA-03` recarga automática + `no-cache` | **PASSED** | `GET`/`HEAD` reales de `/`, `/search`, `/settings`, `/library`, `/index.html` → `Cache-Control: no-cache, no-store, must-revalidate` y `X-Content-Type-Options: nosniff`; `assets/*` con hash sin `no-cache`/`no-store`. Ciclo real aislado `v1.0.6 → v1.0.7` en 1 paso con payload embebido del instalador final (`doclenz-installer-v1.0.7.zip`, 4 entradas, payload idéntico a `doclenz-update-v1.0.7.zip`): inicio silencioso `v1.0.6` (`MainWindowHandle=0`, health/Footer/Sistema `1.0.6`), centinela del `apply-update.ps1` instalado, `inspect` 200 (117 archivos, SHA-256 válido), `apply` 200 `restarting` (`previous_version=1.0.6`, `target_version=1.0.7`, `backup_created=true`, `restart_required=true`), barra observada `15 → 40 → 45..90 → 100 %` con `role=status`/`aria-live=polite` y atributos ARIA consistentes; **recarga automática real** del navegador (contador JS de navegación = 1, sin `Ctrl+F5`); tras la recarga, aviso `[data-testid="update-applied"]` con `v1.0.7`, botón «Aplicar actualización» deshabilitado, aviso `sessionStorage` consumido, Footer/Sistema `DocLenz v1.0.7` y nueva UI de `/search` operativa sin recarga manual. PID viejo muere; health `1.0.7`; PID nuevo `MainWindowHandle=0`; `VERSION=1.0.7`; centinela ausente y `apply-update.ps1` igual al payload; 5 archivos `tools/dist/` copiados y excluidos ausentes; `$job`/`.update-staging` limpios y sin `update-error.log`; `.env`, centinela, documento semilla, usuarios, comprobantes y respaldo preexistente intactos + 1 respaldo preventivo ZIP válido con `metadata.json`; `Detener-DocLenz.bat` exit 0; 0 listeners/procesos propios; 0 `pageerror` y 0 HTTP 5xx. |
| `CA-04` depuración `reports/` (Opción A) | **PASSED** | `reports/` en working tree solo contiene `reports/audits/IMP25/IMP25-auditor.md` (preservado) y este reporte; sin `IMP5`, `IMP12`, `IMP13`, `evidence/` ni archivos sueltos. Las escrituras laterales de `battery.py` (`IMP12`/`IMP13`) redirigidas a `ctx.recorder.evidence_dir`; Gate ejecutado con evidencia bajo `tests/.tmp` y eliminada después; `check-hygiene.py = 0` (`P4 = 0`). `tests/unit/test_imp23_legacy_bridge.py` y `tests/unit/test_imp23_scripts_and_release.py` siguen vigentes y verdes. |
| `CA-05` versión `1.0.7` y paquetes | **PASSED** | `dist-releases/` conserva exactamente 2 ZIP `v1.0.7` intactos: `doclenz-update-v1.0.7.zip` (1 052 901 B; SHA-256 `a8b5a5f3d851e7e913322f54ca6fb4f23c1d05896dd42f4c652f31ac213f8a9c`) y `doclenz-installer-v1.0.7.zip` (1 051 350 B; SHA-256 `ab0fcac7b43cec7daf5e99db8c0dc37ff26232e10e36bed5f454fa801e70670c`); update 118 entradas/117 archivos, instalador 4 entradas y payload embebido idéntico; versión `1.0.7` verificada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, fallback y `README.md`; contratos `0` drift, guardia `4/4`, `49 operationId`. |

## 3. Gate E2E y pruebas dedicadas

- **Gate E2E Human-Like (`tests/e2e/test_e2e_battery.py`):** **111 passed** = **110/110 escenarios (111 nodos)**, `0` `pageerror`, `0` HTTP 5xx, `0` mocks/`page.route`; capturas `16/16` (`2` renovadas y restauradas a `HEAD`, `14` existentes); teardown `0` listeners en puertos propios `8013`/`5183` y workdir eliminado; evidencia dirigida a `tests/.tmp/gate-evidence` y eliminada. `docs/images/` restaurado a los 16 PNG `imp-*` de `HEAD` sin cambios en Git.
- **Nueva E2E IMP25 (`tests/e2e/test_imp25_search_cleanup_autoreload.py`):** **2 passed** (búsqueda/limpieza/caché en 27.08 s; actualización real gestionada con recarga automática en 61.84 s), Playwright real, 0 mocks de API.
- **Dedicadas adaptadas:** `test_imp20_production.py` **6 passed** (161.88 s) + rama forzada sin `dist-releases/` **1 passed** (46.52 s); `test_imp23_clean_copy.py` **3 passed** (195.68 s); `test_imp23b_clean_install_update.py` **1 passed** (80.84 s); `test_imp24_progress_exact_search.py` + `test_imp24b_search_field.py` **3 passed** (130.79 s). Controles retirados eliminados de las E2E sin debilitar búsqueda, filtros, paginación, citas ni RBAC; contratos `mode: "hybrid"` fijo y `exact`/`field` verificados.

## 4. Suites y estáticos

| Verificación | Resultado |
|---|---|
| Backend canónico (`tests/unit tests/integration tests/evals`) | **1283 passed, 5 skipped** (16:24) |
| Backend invertido (`tests/evals tests/integration tests/unit`) | **1283 passed, 5 skipped** (15:32) |
| Frontend completo (`vitest run`) | **104 archivos / 860 pruebas passed** |
| Focalizados T01 + legacy/scripts | **17 passed** (`test_imp25_static_cache.py`, `test_imp23_legacy_bridge.py`, `test_imp23_scripts_and_release.py`) |
| Frontend focal IMP25 | **2 archivos / 17 pruebas passed** (`imp25-t01-search-cleanup.test.tsx`, `imp25-t01-update-autoreload.test.tsx`) |
| `ruff check .` (desde `backend/`, configuración canónica) | **0 errores** |
| `mypy --strict` | **0 errores** (95 archivos) |
| `pnpm typecheck` / `pnpm lint` / `pnpm build` | **0** / **0** / **0** (tsc + Vite build) |
| `uv lock --check` / `uv audit` / `pnpm audit` | **0** / **0** (75 paquetes) / **0** |
| Contratos `export-contracts.py --check` + guardia | **0 drift**, **4/4**, **49 operationId** |

## 5. Higiene, teardown y cierre

- `tools/scripts/check-hygiene.py`: **0 findings (`P4 = 0`)**.
- `dist-releases/`: exactamente los 2 ZIP `v1.0.7` con tamaños y SHA-256 sin alteración.
- `reports/`: solo `IMP25-auditor.md` y `IMP25-T03-tester.md`; sin `evidence/` ni carpetas de iteraciones pasadas.
- `temporary/` y `tests/.tmp/`: **ausentes**; sin residuos propios en `%TEMP%`; `0` listeners/procesos propios al cierre; `8000` del usuario intacto.
- Sin cambios de producto (`backend/`, `frontend/`, `tools/`, `docs/`, `dist-releases/`, `STATE.md`); ámbito de escritura limitado a `tests/e2e/` y este reporte; **sin commit ni push**.
