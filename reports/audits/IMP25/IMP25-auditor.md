# `IMP25-T03` — Auditoría independiente de cierre `P-05-IMP25` (`/search` simplificado, «Limpiar filtros», recarga automática, depuración de `reports/` y release `v1.0.7`)

- **Fecha:** `2026-12-20` · **Auditor:** independiente (OpenCode Harness) · **Paquete:** `docs/sdd/packages/P-05-IMP25-search-cleanup-autoreload-reports-prune.md` (`CA-01`..`CA-05`).
- **Base auditada:** `HEAD cd91319` (`feat(IMP25-T01): simplify search filters, add clear filters, autoreload after update and bump v1.0.7`), diff completo `b7f55a7..cd91319` (33 archivos, +1 579/−141). Árbol de trabajo al corte: eliminaciones masivas `D` staged bajo `reports/` (3 663 rutas, solo `reports/`; T02 Opción A) y 6 archivos `tests/e2e/*` modificados en working tree por el Tester concurrente (revisión de solo lectura, no ejecutados por el Auditor).
- **Alcance de Auditor:** verificación independiente de código real (`backend/app/main.py`, `backend/app/core/version.py`, `frontend/src/features/search/{SearchView.tsx,searchState.ts,components/SearchFilters.tsx}`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `docs/architecture/04-api-and-component-contract.md` §27), versión/contratos, pruebas nuevas/adaptadas, estáticos, dependencias, paquetes finales en `dist-releases/` (no versionados), seguridad, accesibilidad e higiene. No implementa correcciones, no toca producto/tests/`tools/`/`dist-releases/`/`STATE.md`/`docs/`/otros reportes, no lee/escribe/ejecuta la instalación real de Lino en disco `C:`, no inicia servidores ni ocupa los puertos `8000`/`5173`, no usa Docker, LLM reales ni `%TEMP%`.
- **Gates:** `G-12` cerrado (0 remotos, sin commit ni push del Auditor); sin `G-10`; ningún hallazgo marcado como `RIESGO ACEPTADO`.
- **Cobertura:** `SUFFICIENT` sobre alcance estático, producto, contratos, paquetes, estáticos y pruebas focales propias; `LIMITED` sobre la verificación visual/interactiva en navegador real, el Gate E2E completo y la actualización real aislada `v1.0.6 -> v1.0.7`, que ejecuta el Tester concurrente y que el Auditor no reejecutó para no duplicar el Gate ni tocar `tests/.tmp` ajeno. Las adaptaciones E2E concurrentes se revisaron en solo lectura.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad | IDs |
|---|---:|---|
| `CRITICAL` | **0** | — |
| `HIGH` | **0** | — |
| `MEDIUM` | **0** | — |
| `LOW` | **0** | — |
| `INFO` | **2** | `I01`, `I02` |
| **Total** | **2** | — |

- **Objetivo `0 CRITICAL / 0 HIGH / 0 MEDIUM`: CUMPLIDO.**
- **Veredicto por criterio:** `CA-01` **CONFORME** · `CA-02` **CONFORME** · `CA-03` **CONFORME** · `CA-04` **CONFORME** · `CA-05` **CONFORME** (todos con alcance Auditor; ver §4).
- **Dictamen de Auditor:** **`READY_WITH_CONCERNS`** (0 `CRITICAL`/`HIGH`/`MEDIUM`; `I01` e `I02` INFO no bloqueantes, sin `G-10`).
- **Paquetes recalculados de forma independiente** (exactamente 2 en `dist-releases/`, ignorados por Git):
  - `doclenz-update-v1.0.7.zip` — **1 052 901 B**, SHA-256 `a8b5a5f3d851e7e913322f54ca6fb4f23c1d05896dd42f4c652f31ac213f8a9c`; 118 entradas = `manifest.json` + 117 archivos; manifiesto `app=doclenz`, `version=1.0.7`, `format_version=1`; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; 0 fuera de whitelist; `VERSION=1.0.7\n`; 117/117 archivos idénticos al árbol y `frontend/dist` reconstruido; `tools/dist/README-INSTALACION.txt` presente.
  - `doclenz-installer-v1.0.7.zip` — **1 051 350 B**, SHA-256 `ab0fcac7b43cec7daf5e99db8c0dc37ff26232e10e36bed5f454fa801e70670c`; 4 entradas exteriores exactas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.7.zip`); los 3 archivos exteriores idénticos al árbol; payload embebido idéntico byte a byte al update (`1 052 901 B`, mismo SHA-256).
- **Estáticos y dependencias:** `ruff` 0; `mypy --strict` 0 (95 archivos); `pnpm typecheck` 0; `pnpm lint` 0; `pnpm build` 0 (2 258 módulos; solo aviso informativo de chunk >500 kB); `uv lock --check` OK (76 paquetes); `uv audit` 0 (75 paquetes); `pnpm audit` 0; `export-contracts.py --check` 0 drift; `test_contract_guard.py` 4/4; 41 paths / 49 `operationId` únicos; `check-hygiene.py` 0 (`P4=0`).
- **Pruebas focales propias:** backend **73 passed** (5 archivos, 3 warnings preexistentes); frontend **10 archivos / 90 pruebas passed**; 0 failed.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4=0)`; `temporary/` ausente; sin residuos `imp25-auditor-*`; `tests/.tmp/` solo presente/vacío por el Tester concurrente y no borrado por el Auditor; `dist-releases/` no versionado; 0 listeners propios; 0 commit/push.

---

## 2. Hallazgos

### `CRITICAL` / `HIGH` / `MEDIUM` / `LOW`

Sin hallazgos en estas severidades.

### `INFO`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `I01` | `INFO` | `CORROBORATED` | `docs/architecture/00-overview.md:87`; `docs/architecture/05-ui-design-direction.md:6`; `docs/decisions/ADR-002-local-ocr-and-hybrid-search.md:41`; `docs/sdd/constitution.md:5`; `STATE.md:5-24` | Tras la limpieza Opción A, algunos documentos históricos y `STATE.md` conservan referencias a reportes/evidencias eliminados (`reports/implementation/F00..F05/evidence/...`, `reports/verification/P05-IMP24b-architect.md`, etc.); `STATE.md` sigue describiendo `v1.0.6`. | Los reportes se podaron por aprobación de Lino; los enlaces históricos no se reescribieron y `STATE.md` se actualiza en el cierre `T03` del Architect. | Solo documental: `check-hygiene.py`, `export-contracts.py`, `contract_integrity.py`, guardia y pruebas pasan; no afecta producto, contratos ni paquetes. | Ninguna. | Actualizar `STATE.md` en el cierre `T03`; para documentos históricos/specs, dejar constancia o retirar enlaces si se desea. | `DEFER` |
| `I02` | `INFO` | `CORROBORATED` | `tools/dist/README-INSTALACION.txt:55,58` | El README del instalador (incluido en el payload) conserva «Las actualizaciones v1.0.4, v1.0.5 y v1.0.6…» y «corresponde a DocLenz v1.0.6», mientras el paquete es `v1.0.7`. | `tools/` debe permanecer intacto en `P-05-IMP25` por contrato (`CA-04`/`CA-05`); el bump solo aplica a `README.md`, versiones y artefactos indicados. | Cosmético/documental en el README del instalador; no altera versión real (`VERSION=1.0.7`, health `1.0.7`, Footer `v1.0.7`) ni integridad del paquete. | Ninguna; 117/117 hashes válidos y `tools/` sin cambios en el diff. | Actualizar el README de `tools/dist/` en el próximo paquete que autorice cambios en `tools/`. | `DEFER` |

**Nota de dictamen:** no se declara `RIESGO ACEPTADO` en ningún hallazgo; no existe autorización `G-10`. `I01` e `I02` son observaciones informativas no bloqueantes. El `.pi/` no versionado (con `_aud_test_diff.txt` vacío del `2026-12-09`) es preexistente, quedó fuera del alcance y no fue tocado.

---

## 3. Método y verificación independiente

1. **Lectura obligatoria:** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, paquete `P-05-IMP25-search-cleanup-autoreload-reports-prune.md`; reportes T01 recuperados de `HEAD cd91319` (`IMP25-T01-{task,developer,designer}.md`, luego `D` staged por T02).
2. **Código y diff reales:** `git diff b7f55a7..cd91319` completo y revisión directa de los archivos de producto; sin cambios en `backend/app/modules/search/` ni `frontend/src/shared/api/` (contrato backend intacto).
3. **Pruebas nuevas/adaptadas revisadas:** `tests/unit/test_imp25_static_cache.py` (95 líneas), `tests/frontend/imp25-t01-search-cleanup.test.tsx` (8 pruebas), `tests/frontend/imp25-t01-update-autoreload.test.tsx` (9 pruebas) y diffs de los 8 archivos frontend adaptados y 4 backend adaptados; se conservan aserciones de contrato, sanitización, filtros, RBAC, versión y ciclo real; no se retiraron archivos de `tests/` (`tools/` y `tests/unit/test_imp23_legacy_bridge.py` intactos).
4. **TDD revisado en evidencia T01:** backend `RED` `KeyError: 'cache-control'` -> `GREEN` 1 passed; frontend `RED` 2 archivos / `14 failed | 3 passed (17)` -> `GREEN` 17 -> focal ajustado 13 archivos / 133 -> suite completa reportada 104 archivos / 860 pruebas (no reejecutada completa por el Auditor); adaptaciones sin debilitar.
5. **Paquetes:** recálculo propio con `hashlib`, `zipfile`, `json` y `build-release.py` (`validate_release_entries`, whitelist/exclusiones) de tamaños, SHA-256, entradas únicas, manifiesto, 117 hashes/tamaños, prohibidos/excluidos/whitelist, paridad con el árbol, README, payload embebido, `frontend/dist` tras `pnpm build` y `VERSION`.
6. **Pruebas focales propias ejecutadas sin Gate E2E ni servidores** (ver §5).
7. **Adaptaciones E2E concurrentes del Tester (solo lectura, no ejecución):** al corte están modificados `tests/e2e/{battery.py,test_imp20_production.py,test_imp23_clean_copy.py,test_imp23b_clean_install_update.py,test_imp24_progress_exact_search.py,test_imp24b_search_field.py}`: `battery.py` eliminó los 19 usos de `#search-mode` (reemplazados por `#search-exact` o híbrido por defecto) y actualizó `S108`/`S109` a `1.0.7`, `#search-field` en contraste y ausencia de `#search-phrase`/`#search-mode`; los archivos restantes actualizan versiones a `1.0.7`/`1.0.8` conservando `1.0.6` solo como versión previa sintética, y añaden observación de recarga automática + aviso restaurado + ausencia de `#search-phrase`/`#search-mode`. No se observó debilitamiento; el Gate E2E y la verificación visual real corresponden al Tester.
8. **Higiene/teardown:** comandos ejecutados al cierre tras escribir este reporte (§5).

---

## 4. Veredicto por criterio de aceptación

| CA | Veredicto | Verificación independiente |
|---|---|---|
| `CA-01` | **CONFORME** (alcance Auditor) | `SearchFilters.tsx` ya no renderiza `#search-phrase` ni `#search-mode` ni `MODES`; controles visibles: `#search-query`, `#search-field` (7 opciones), `#search-exact`, `#search-receipt-type`, `#search-date-from/to`, `#search-amount-min/max`, botones Buscar y Limpiar filtros. `FilterValues`/`emptyFilters` contienen solo `receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max`, `exact`, `field`; `searchState.ts` ignora `phrase`/`mode` legacy en `sessionStorage` sin romper. `SearchView.tsx` envía `mode: "hybrid"` fijo y `phrase` solo derivado de `parseQuery` (comillas) o `null`; el backend mantiene `SearchRequest.mode = "hybrid"` por defecto y `phrase` opcional sin cambios en el diff. Claves `search.filter.phrase`, `search.filter.mode`, `search.mode.*` eliminadas en ES/EN con paridad tipada; `styles.css` `.search-clear-filters` con `min-width:0`, `max-width:100%`, `overflow-wrap:anywhere` y `.form-actions` con `flex-wrap:wrap`, sin gradientes; docs §27 actualizado. Pruebas nuevas 8 + adaptadas pasan; adaptaciones E2E revisadas en solo lectura sin debilitar (no ejecutadas). |
| `CA-02` | **CONFORME** (alcance Auditor) | Botón `<button type="button" data-testid="search-clear-filters" class="button-secondary search-clear-filters">` junto a Buscar, etiquetas ES «Limpiar filtros» / EN «Clear filters» (`search.action.clear`). `hasClearableSearch(query, filters, submitted)` habilita con texto, filtros visibles, `field !== "all"`, `exact === true` o envío previo y deshabilita en estado limpio. `handleClearFilters` fija `query=""`, `filters=emptyFilters()`, `submitted=null`, `submitCount=0`, `page=1`, `requiredError=false`, `skipNextSaveRef=false` y llama `clearSearchState()`; al desmontar `SearchResults` desaparecen selección/cola/diálogos y no se emite nueva búsqueda (vuelve a `search-initial`); nueva búsqueda posterior usa `page=1`, `phrase=null`, `mode=hybrid`, `field=all`. Verificado por pruebas 5–8 (incluye habilitación por cada campo, limpieza con página/storage/selección, limpieza de errores y CSS 360/tema oscuro). La comprobación visual real ES/EN, Claro/Oscuro y 360 px sin overflow queda en el Tester concurrente. |
| `CA-03` | **CONFORME** (alcance Auditor) | Backend: `_file_response` añade `Cache-Control: no-cache, no-store, must-revalidate` cuando `path.name == "index.html"`, cubriendo raíz, rutas SPA, acceso directo e `HEAD`; `assets/*` conserva caché normal (sin `no-cache`/`no-store`) y `X-Content-Type-Options: nosniff`. Frontend: `SystemTab` acepta `reload?: () => void` (por defecto `window.location.reload()` real); `UPDATE_APPLIED_NOTICE_KEY = "doclenz.updateAppliedNotice.v1"` con `saveUpdateAppliedNotice`/`clearUpdateAppliedNotice`/`consumeUpdateAppliedNotice` tolerantes a SSR/errores; al confirmar el 100 % (inmediato o polling con versión objetivo confirmada) guarda la versión y dispara la recarga una sola vez (`reloadDispatchedRef`); al montar consume una vez el aviso, restaura `appliedVersion` y muestra `[data-testid="update-applied"]`, con «Aplicar actualización» deshabilitado; error y timeout (`restartTimeout`) no guardan aviso ni recargan; `.zip` nuevo limpia aviso/estado/flag y rehabilita. Prueba backend nueva y 9 frontend nuevas en verde; actualización real aislada y recarga real de navegador corresponden al Tester concurrente. |
| `CA-04` | **CONFORME** (alcance Auditor) | `reports/` sin archivos al corte (0 archivos versionados tras 3 663 eliminaciones staged; solo directorios vacíos `audits/IMP25` e `implementation/IMP25`), sin `evidence/`; `tools/` sin cambios en diff ni working tree; `tests/` sin archivos eliminados y sin debilitar (solo adaptaciones de versión/UI y pruebas nuevas); `tests/unit/test_imp23_legacy_bridge.py` conservado justificadamente (`tools/` mantiene el puente y el test pasa 4/4). `check-hygiene.py = 0 (P4=0)`, `export-contracts.py --check = 0 drift`, `test_contract_guard.py` 4/4; sin referencias rotas en scripts/pruebas (las adaptaciones E2E del Tester corrigieron rutas de evidencia de `battery.py` hacia `ctx.recorder.evidence_dir`; `run_battery.py:226` solo conserva una mención documental). `I01` registra enlaces históricos en docs/`STATE.md` no bloqueantes. |
| `CA-05` | **CONFORME** (alcance Auditor) | Versión `1.0.7` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`, `uv lock --check` exit 0), `frontend/package.json`, `_FALLBACK_VERSION` y `README.md` (sin restos `1.0.0`–`1.0.6` en README); `tools/` intacto. `export-contracts.py --check` 0 drift, guardia 4/4, 41 paths / 49 `operationId` únicos. `dist-releases/` contiene exactamente los 2 ZIP `v1.0.7` no versionados e ignorados por Git; recálculo independiente de tamaño, SHA-256, entradas, manifiesto, 117 hashes, 0 prohibidos/excluidos/fuera de whitelist, `VERSION=1.0.7\n`, README, payload embebido idéntico y reconstrucción `frontend/dist` conforme (§6). Sin residuos de versiones anteriores en `dist-releases/`; `I02` documenta la mención histórica del README de `tools/` que el contrato obliga a no tocar. |

---

## 5. Estáticos, pruebas focales, higiene y teardown

| Verificación | Resultado |
|---|---|
| `ruff check .` (backend) | All checks passed! (exit 0) |
| `mypy --strict app` (backend) | Success: no issues found in 95 source files (exit 0) |
| `pnpm typecheck` / `pnpm lint` | exit 0 / exit 0 |
| `pnpm build` | `tsc --noEmit && vite build`, 2 258 módulos, exit 0 (solo aviso informativo de chunk >500 kB); `frontend/dist` resultante (5 archivos) idéntico al payload y al rebuild recalculado |
| `uv lock --check --project backend` | Resolved 76 packages (exit 0) |
| `uv audit --project backend` | Found no known vulnerabilities and no adverse project statuses in 75 packages (exit 0); 0 `CRITICAL`/`HIGH` |
| `pnpm audit` | No known vulnerabilities found (exit 0) |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (exit 0) |
| `tests/unit/test_contract_guard.py` | 4 passed (guardia 4/4); 41 paths / 49 `operationId` únicos |
| Pruebas focales backend propias | **73 passed**, 3 warnings preexistentes (Starlette/httpx, Operation ID duplicado del test lambda de producción, `Duplicate name: VERSION` del test de ZIP), 16.71 s: `test_imp25_static_cache.py`, `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23_scripts_and_release.py`, `test_imp23_legacy_bridge.py` |
| Pruebas focales frontend propias | **10 archivos / 90 pruebas passed** (15.00 s): `imp25-t01-search-cleanup`, `imp25-t01-update-autoreload`, `t03-search`, `imp24-t02-exact-search-ui`, `imp24-t02-update-progress`, `imp20-t02-update-ui`, `imp20-t02-loop2`, `imp22-t02-footer`, `imp23-t02-footer`, `imp12-t02-pase-a` |
| Revisión TDD/evidencia previa | Red→GREEN documentado en `IMP25-T01-developer.md`/`IMP25-T01-designer.md` (recuperados de `HEAD cd91319`): backend 1 failed -> 1 passed; frontend 14 failed/3 passed -> 17 passed -> 133 focal -> 104 archivos/860 suite reportada; pruebas nuevas/adaptadas revisadas sin debilitar |
| Adaptaciones E2E concurrentes | 6 archivos modificados por el Tester en working tree, revisados en solo lectura (selectores nuevos, versiones `1.0.7`, ausencia `#search-phrase`/`#search-mode`, recarga automática/aviso restaurado); no ejecutados por el Auditor; 0 `#search-mode` funcional en `battery.py` |
| `check-hygiene.py` | **0 findings (P4=0, no secrets or prohibited indexed files)** (exit 0, tras escribir este reporte) |
| `temporary/` / `tests/.tmp/` | `temporary/` ausente (`False`); `tests/.tmp/` sin residuos `imp25-auditor-*`; no se borró `tests/.tmp` mientras el Tester concurrente trabaja |
| Git / push / secretos | `HEAD cd91319`; sin remotos; 0 commit/push del Auditor; `git ls-files dist-releases` = 0; `.gitignore:33` cubre `dist-releases/`; sin secretos reales ni datos reales (100 % sintético) |
| Listeners / procesos | 0 servidores/listeners iniciados por el Auditor; puertos `8000`/`5173` no tocados; sin Docker ni LLM reales |
| Archivos escritos por el Auditor | Únicamente este reporte; sin carpeta `evidence/` ni archivos sueltos |

---

## 6. Verificación independiente de paquetes y hashes

| Paquete (en `dist-releases/`, no versionado) | Tamaño (B) | SHA-256 recalculado | Entradas / contenido | Resultado |
|---|---:|---|---|---|
| `doclenz-update-v1.0.7.zip` | **1 052 901** | `a8b5a5f3d851e7e913322f54ca6fb4f23c1d05896dd42f4c652f31ac213f8a9c` | 118 entradas únicas = `manifest.json` + 117 archivos; manifiesto `app=doclenz`, `version=1.0.7`, `format_version=1`; `VERSION=1.0.7\n`; 117/117 hashes y tamaños válidos; 0 prohibidos; 0 excluidos; 0 fuera de whitelist; `tools/dist/` con 5 entradas (`Detener-DocLenz.bat`, `Iniciar-DocLenz.bat`, `Iniciar-DocLenz.vbs`, `README-INSTALACION.txt`, `apply-update.ps1`); `frontend/dist/` con 5 entradas (`assets/index-DdU6HP2D.css`, `assets/index-DKG7FP-B.js`, `favicon.svg`, `index.html`, `login-hero.png`); 117/117 archivos idénticos al árbol y a `frontend/dist` reconstruido por el Auditor; assets referenciados por `index.html` presentes; sin `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1` | **OK** |
| `doclenz-installer-v1.0.7.zip` | **1 051 350** | `ab0fcac7b43cec7daf5e99db8c0dc37ff26232e10e36bed5f454fa801e70670c` | 4 entradas exteriores exactas: `Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.7.zip`; los 3 archivos exteriores idénticos al árbol (`tools/dist/Instalar-DocLenz.bat`, `tools/dist/README-INSTALACION.txt`, `tools/dist/install-doclenz.ps1`); payload embebido `doclenz-update-v1.0.7.zip` idéntico byte a byte al update (`1 052 901 B`, SHA-256 `a8b5a5f3...8a9c`) | **OK** |

Comprobaciones adicionales:
- `dist-releases/` contiene exactamente 2 ZIP (`doclenz-update-v1.0.7.zip` y `doclenz-installer-v1.0.7.zip`), ninguno versionado por Git y ambos cubiertos por `.gitignore`; sin residuos `v1.0.6`.
- `validate_release_entries` y `_is_whitelisted_update_path` de `tools/scripts/build-release.py` aceptan las 118 entradas del update y las 4 del instalador; `_is_prohibited` y `_is_excluded_update_path` no devuelven ninguna entrada.
- `frontend/dist` reconstruido con `pnpm build` reproduce los 5 archivos y hashes del payload (`favicon.svg`, `index.html`, `login-hero.png`, `assets/index-DdU6HP2D.css`, `assets/index-DKG7FP-B.js`); `index.html` referencia exactamente los dos assets presentes en el ZIP.
- Sin `data/`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `.env` real, `*.db`/`*.sqlite*`, `__pycache__` ni rutas absolutas/backslash/traversal.
- Única mención de versión anterior en el payload: `tools/dist/README-INSTALACION.txt` (`v1.0.6` histórica, ver `I02`); `VERSION`, `backend/`, `frontend/dist` y manifiesto están en `1.0.7`.

---

## 7. Seguridad, accesibilidad y riesgos residuales

- **Seguridad:** sin cambios en autenticación/RBAC, ingesta, SQL ni LLM; `main.py` solo añade cabecera de caché a `index.html` sin afectar `api/*` ni `assets/*`; `SearchView` no añade HTML crudo; `sessionStorage` del aviso escribe solo la versión objetivo y tolera errores; sin secretos en paquetes ni en este reporte.
- **Accesibilidad/UX:** botón con texto visible ES/EN, `type="button"`, estado `disabled` nativo y `data-testid`; controles con `<label htmlFor>`; foco/teclado conservados; CSS sin gradientes, con `flex-wrap`, `min-width:0`, `max-width:100%`, `overflow-wrap:anywhere` y tokens semánticos Claro/Oscuro. La verificación visual real a 360 px, ES/EN y ambos temas queda en el Tester concurrente (`LIMITED`).
- **Paquetes/actualización:** payload íntegro (117/117 hashes), manifiesto válido, 0 prohibidos/excluidos/fuera de whitelist, payload del instalador idéntico; `dist-releases/` no versionado; instalación real de Lino no tocada.
- **Riesgos residuales:** `I01` (referencias históricas en docs/`STATE.md`, `DEFER`) e `I02` (README de `tools/` con mención `v1.0.6`, `DEFER`); ninguno bloquea producto, contratos, paquetes ni Gate E2E. No se invoca `G-10` ni se declara `RIESGO ACEPTADO`.
- **Límite declarado:** el dictamen funcional `PASSED`, el Gate E2E Human-Like 110/110, la actualización real aislada `v1.0.6 -> v1.0.7` con recarga automática real y la medición visual/360 px corresponden al Tester concurrente; el Auditor revisó código, pruebas, contratos, paquetes, estáticos y adaptaciones E2E en solo lectura sin ejecutarlas.

---

## 8. Firma

- Auditor independiente (`IMP25-T03`): OpenCode Harness · `2026-12-20`
- Base: `HEAD cd91319` · Dictamen: **`READY_WITH_CONCERNS`** (0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`; `I01` e `I02` INFO no bloqueantes, sin `G-10`; objetivo de auditoría cumplido).
