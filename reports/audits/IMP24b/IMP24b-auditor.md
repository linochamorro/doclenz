# `IMP24B-T02` — Auditoría independiente de cierre `P-05-IMP24b` (selector «Buscar en:», exclusión de `document_title` obsoleto, resaltado de frase completa y release `v1.0.6`)

- **Fecha:** `2026-12-17` · **Auditor:** independiente (OpenCode Harness) · **Paquete:** `docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md` (`CA-01`..`CA-03`)
- **Base auditada:** `HEAD 6cff68c` (`feat(IMP24b-T01): field search selector, exclude stale title and phrase highlight (v1.0.6)`), diff completo contra la base `HEAD abbd9c2`.
- **Alcance de Auditor:** verificación independiente de código real (`backend/app/domain/search.py`, `backend/app/modules/search/{routes,service,structured}.py`, `frontend/src/features/search/{SearchView.tsx,searchState.ts,components/SearchFilters.tsx,components/SafeHighlight.tsx}`, `frontend/src/shared/api/{endpoints,hooks,v1-planned-types}.ts`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `frontend/src/features/shell/Footer.tsx`), contratos/versión, pruebas nuevas/adaptadas, estáticos, dependencias, paquetes finales en `dist-releases/` (no versionados), seguridad, accesibilidad e higiene. No implementa correcciones, no edita producto/tests/docs, no hace commit ni push, no lee/escribe/ejecuta la instalación real de Lino en disco `C:`.
- **Gates:** `G-12` cerrado (0 remotos, sin commit ni `git push`); sin Docker (`G-7`); sin LLM reales (`G-5`); 100 % datos sintéticos; `temporary/` ausente; sin scratch en `%TEMP%`; sin `G-10`; ningún hallazgo marcado como `RIESGO ACEPTADO`.
- **Cobertura:** `SUFFICIENT` sobre el alcance estático/técnico, seguridad, contratos y paquetes de `P-05-IMP24b`; `LIMITED` sobre la verificación visual/interactiva en navegador real (360 px, contraste Claro/Oscuro, edición en lote en vivo, actualización real aislada `v1.0.5 -> v1.0.6`) y el Gate E2E completo, que ejecuta el Tester concurrente y no fueron reejecutados por el Auditor para no duplicar el Gate ni ocupar los puertos del usuario. El Auditor sí ejecutó las pruebas focales nuevas y adaptadas (146 backend + 60 frontend), estáticos, auditorías de dependencias, recálculo independiente de paquetes y una sonda propia de borde. Las adaptaciones E2E concurrentes del Tester fueron revisadas en solo lectura (sin debilitar cobertura) pero no ejecutadas.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad | IDs |
|---|---:|---|
| `CRITICAL` | **0** | — |
| `HIGH` | **0** | — |
| `MEDIUM` | **0** | — |
| `LOW` | **1** | `L01` |
| `INFO` | **1** | `I01` |
| **Total** | **2** | — |

- **Objetivo `0 CRITICAL / 0 HIGH / 0 MEDIUM`: CUMPLIDO.**
- **Veredicto por criterios (alcance Auditor):** `CA-01` CONFORME · `CA-02` CONFORME · `CA-03` CONFORME (paquetes, versiones y contratos recalculados; el ciclo real aislado y el Gate E2E corresponden al Tester concurrente).
- **Dictamen de Auditor:** **`READY_WITH_CONCERNS`** (0 `CRITICAL`/`HIGH`/`MEDIUM`; `L01` LOW e `I01` INFO no bloqueantes, sin `G-10`).
- **Paquetes independientemente recalculados** (exactamente 2 en `dist-releases/`, ignorados por Git):
  - `doclenz-update-v1.0.6.zip` — **1 052 751 B**, SHA-256 `65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042`; manifiesto `app=doclenz`, `version=1.0.6`, `format_version=1`; `VERSION=1.0.6\n`; **118 entradas únicas = manifiesto + 117 archivos**; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; 0 fuera de whitelist; 0 rutas absolutas/backslash; `tools/dist/README-INSTALACION.txt` presente; 117/117 archivos idénticos al árbol y a `frontend/dist` reconstruido por el Auditor; sin residuos de versión `1.0.5` en el payload salvo la mención histórica documentada del README.
  - `doclenz-installer-v1.0.6.zip` — **1 051 215 B**, SHA-256 `27d7429dde1f44f74ba3b0adb6cd927a805dd09c2e8cab3ad764e478bf4ca7fe`; 4 entradas exteriores exactas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.6.zip`); payload embebido idéntico byte a byte al update (`1 052 751 B`, mismo SHA-256); los 3 archivos exteriores idénticos al árbol.
- **Contratos:** `export-contracts.py --check` = 0 drift (exit 0); guardia 4/4 (`test_contract_guard.py`); 41 paths y **49 `operationId` únicos**; `field` query param opcional `enum` de 7 valores/default `all`; `exact` query param booleano opcional/default `false`; `SearchRequest` sin `field` ni `exact`; hashes del manifiesto correctos.
- **Estáticos/dependencias:** `ruff` 0, `mypy --strict` 0 (95 archivos), `pnpm typecheck` 0, `pnpm lint` 0, `pnpm build` 0 (solo aviso informativo de chunk >500 kB), `uv lock --check` OK (76 paquetes), `uv audit` 0 vulnerabilidades (75 paquetes), `pnpm audit` 0; sin dependencias nuevas en el diff.
- **Pruebas focales propias:** backend **146 passed** (8 archivos: IMP24b unit/integración, IMP24 exact unit/integración, contract guard, versión/updater/scripts-release), 3 warnings preexistentes; frontend **8 archivos / 60 pruebas passed** (IMP24b, IMP24, update progress, safe-highlight y Footers); 0 failed.
- **Higiene:** `check-hygiene.py` **0 findings (P4=0)**; `temporary/` ausente; `tests/.tmp/` presente únicamente por el Tester concurrente (sin residuos propios del Auditor); `dist-releases/` no versionado; 0 remotos; `HEAD` sin cambios por el Auditor.

---

## 2. Método y cobertura

1. **Lectura previa obligatoria:** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md`, `reports/implementation/IMP24b/IMP24B-T02-task.md`, `IMP24B-T01-developer.md`, `IMP24B-T01-designer.md` y evidencias T01 (`IMP24B-T01-*`).
2. **Código real en `HEAD 6cff68c` (solo lectura):** diff `abbd9c2..6cff68c`; revisión completa de `backend/app/domain/search.py` (`SearchField`, `SearchQuery.field`, `normalize_text`, `format_citation`), `backend/app/modules/search/service.py` (`receipt_field_values`, `receipt_matches_needle`, `run_structured_search`, `run_exact_search`, `run_search`, `_filter_only_candidates`), `routes.py` (`field` query param, `receipt_display_title` en título y cita), `structured.py` (`receipt_display_title`), `frontend/src/features/search/SearchView.tsx` (`parseQuery`, `baseRequest`, `terms` exacto), `SearchFilters.tsx` (`SEARCH_FIELDS`, `.search-scope-row`, checkbox único), `searchState.ts` (sanitización estricta), `SafeHighlight.tsx`, `endpoints.ts`, `hooks.ts` (`toSearchWire`, `keys.search`, `useSearch`), `v1-planned-types.ts`, `dictionaries.ts`, `styles.css`, `Footer.tsx`, `backend/app/core/version.py`, `tools/dist/README-INSTALACION.txt` y `docs/architecture/04-api-and-component-contract.md` §26.
3. **Pruebas nuevas/adaptadas revisadas (sin debilitar):** `tests/unit/search/test_imp24b_field_search_unit.py` (26 unitarias con parametrizaciones), `tests/integration/search/test_imp24b_field_search.py` (21 integración API), `tests/frontend/imp24b-t01-search-field-ui.test.tsx` (11), `tests/frontend/imp24b-t01-search-field-api.test.tsx` (5), y diffs de `test_imp24_exact_search_unit.py`, `test_imp24_exact_search.py` (adaptadas a la exclusión de título/direcciones), `imp22-t02-footer.test.tsx`, `imp23-t02-footer.test.tsx`, `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23_scripts_and_release.py`, `test_imp23b_managed_windows.py` (par real `1.0.6 -> 1.0.7`, mismas aserciones de centinela/`$job`/`MainWindowHandle=0`/datos intactos). Las adaptaciones actualizan expectativas de versión/exclusión sin retirar aislamiento, filtros, orden, paginación, RBAC ni no-embeddings.
4. **Adaptaciones E2E del Tester concurrente (revisión de solo lectura, no ejecución):** `tests/e2e/battery.py` (`1.0.6` viva), `test_imp20_production.py` (`1.0.6`/`1.0.7`, rama forzada sin `dist-releases/`, payload embebido), `test_imp23_clean_copy.py` (`1.0.6` + personas/sha finales), `test_imp23b_clean_install_update.py` (ciclo real `1.0.5 -> 1.0.6` con barra/Footer/Sistema/búsqueda/datos), `test_imp24_progress_exact_search.py` (extendido con `field`/`exact` y resaltado tras actualizar) y nuevo `tests/e2e/test_imp24b_search_field.py` (1 259 líneas, API + UI reales, 0 mocks). No se detectó reducción de cobertura.
5. **Paquetes:** recálculo propio con `hashlib`/`zipfile`/`json` y `build-release.py` (`validate_release_entries`, whitelist/exclusiones) de tamaños, SHA-256, entradas/duplicados, manifiesto, hash y tamaño por archivo, prohibidos/excluidos/whitelist, paridad con el árbol, README, payload embebido, `frontend/dist` tras `pnpm build` independiente, versiones sincronizadas y residuos de versión.
6. **Pruebas focales propias:** ejecutadas sin Gate E2E ni servidores; sin tocar `tests/.tmp` de terceros; sonda propia en subdirectorio temporal propio eliminado al terminar. Evidencias en `IMP24b-auditor-focused-tests.txt`, `IMP24b-auditor-focused-tests-frontend.txt` y `IMP24b-auditor-probes.txt`.
7. **Estáticos, contratos, dependencias e higiene:** comandos registrados en `IMP24b-auditor-static.txt`, `IMP24b-auditor-contracts.txt` y `IMP24b-auditor-hygiene.txt`.
8. **Confinamiento:** la instalación real de Lino en disco `C:` no fue leída, escrita ni ejecutada; no se usaron los puertos `8000`/`5173`; no se ejecutó Docker ni LLM reales; no se escribió en `%TEMP%`; el Auditor solo creó este reporte y las 7 evidencias `IMP24b-auditor-*`. Los cambios concurrentes del Tester en `tests/e2e/` no fueron tocados ni ejecutados.

Evidencias normalizadas del Auditor:
- `reports/audits/IMP24b/evidence/IMP24b-auditor-packages.txt`
- `reports/audits/IMP24b/evidence/IMP24b-auditor-contracts.txt`
- `reports/audits/IMP24b/evidence/IMP24b-auditor-static.txt`
- `reports/audits/IMP24b/evidence/IMP24b-auditor-focused-tests.txt`
- `reports/audits/IMP24b/evidence/IMP24b-auditor-focused-tests-frontend.txt`
- `reports/audits/IMP24b/evidence/IMP24b-auditor-probes.txt`
- `reports/audits/IMP24b/evidence/IMP24b-auditor-hygiene.txt`

---

## 3. Hallazgos por severidad

### `CRITICAL`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `CRITICAL`. | — | — | — | — | — |

### `HIGH`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `HIGH`. | — | — | — | — | — |

### `MEDIUM`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `MEDIUM`. | — | — | — | — | — |

### `LOW`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `REPRODUCED` (`IMP24b-auditor-probes.txt` §1; sonda SQLite propia: `exact=False/field=issuer_name`, `exact=True/field=issuer_name` y `exact=True/field=all` devuelven `total=0` con `query=""` + `phrase="BOTICA PRÓCERES FARMA"`) | `frontend/src/features/search/SearchView.tsx:65-78,608-627`; `backend/app/modules/search/service.py:467-482,238-260` | Si el usuario escribe **solo** una frase entre comillas en la barra (p. ej. `"BOTICA PRÓCERES FARMA"`), `parseQuery` envía `query=""` y `phrase="BOTICA PRÓCERES FARMA"`; con `exact=true` o con un `field` concreto el backend evalúa `needle` vacío y retorna `_filter_only_search_page` antes de aplicar `phrase`, por lo que sin otros filtros devuelve 0 resultados. En modo exacto, además, el resaltado recibe `[query.trim()]` con las comillas incluidas y no marcaría la frase del comprobante. | `run_structured_search` retorna temprano cuando `q.strip()` está vacío sin considerar `filters.phrase`; el resaltado exacto usa la consulta cruda. El camino `exact=true` ya tenía este comportamiento en `IMP24` y el nuevo camino `field != "all"` lo hereda. | Bajo (caso de borde): las consultas habituales sin comillas y todos los criterios del paquete funcionan y están cubiertos; existe alternativa (quitar comillas, usar el campo «Frase exacta» o incluir un término adicional). No afecta seguridad, integridad, contratos ni paquetes. | Ninguna; las 146 pruebas backend + 60 frontend focales pasan; el caso no está cubierto por una prueba y no contradice los ejemplos sin comillas del contrato. | Si se desea cubrir la sintaxis de frase entre comillas también en modo estructurado: cuando `needle` esté vacío pero `filters.phrase` no, usar la frase normalizada como `needle` (mismo `field` y regla `exact`/`normalize`), y en el resaltado exacto quitar comillas envolventes del término (o alinear `terms` con el texto parseado); añadir prueba unitaria/integración y UI del caso `"FRASE"` con `field`/`exact`. | `DEFER` |

### `INFO`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `I01` | `INFO` | `CORROBORATED` | `backend/app/modules/search/structured.py:49-75,157-188`; `backend/app/modules/search/routes.py:85-98` | Residual heredado de `IMP24` (`L02` ya diferido): en modo `exact=true`, la ficha enriquecida (`matched_items` y extracto de `clean_snippet`) sigue calculándose con `query_terms`/`normalize_text` (insensible a tildes). Un comprobante aceptado por `issuer_name` con tilde puede listar como ítem coincidente uno con la variante sin tilde, que el resaltado exacto no marcará. | `SearchResult`/`build_search_receipt` no reciben el flag `exact`; reutilizan la normalización histórica para ítems/extracto. | Informativo de presentación: no cambia el conjunto de resultados, `total`, título, cita ni paginación, que son exactos. | Ninguna; pruebas de API verifican resultados y `matched_items` con texto acentuado. | Si se busca coherencia visual total, propagar `exact` a `build_search_receipt`/`clean_snippet` para usar `casefold()` preservando tildes en modo exacto y añadir prueba de ítem con/sin tilde; documentarlo como comportamiento conocido mientras tanto. | `DEFER` |

**Nota de dictamen:** no se declara `RIESGO ACEPTADO` en ningún hallazgo; no existe autorización `G-10`. `L01` es un caso de borde no bloqueante y `I01` es un residual heredado no bloqueante; ambos quedan `DEFER` para deuda posterior.

---

## 4. Veredicto por criterio de aceptación

| CA | Veredicto | Verificación independiente |
|---|---|---|
| `CA-01` | **CONFORME** (alcance Auditor) | **Parámetro y contrato:** `routes.py:34-35` añade `field: Annotated[SearchField, Query()] = "all"` retrocompatible; `SearchField` es `Literal` de 7 valores en `domain/search.py:21-29`; `SearchRequest` no cambia (`field`/`exact` solo query params); `routes.py:59` propaga `field` a `SearchQuery`; OpenAPI expone `field` enum 7/default `all` y `exact` bool/default `false`; `field` inválido → 422; 401 sin sesión y 200 para rol `user`. **Caminos:** `service.py:709-717` desvía `exact=True` (cualquier `field`, `normalize=False`) y `exact=False` + `field != "all"` (`normalize=True`) a `run_structured_search` antes de FTS5/semántica; `run_exact_search` conserva compatibilidad. `receipt_field_values` (`service.py:397-433`) selecciona exactamente `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`/`series`/`correlative`/`series-correlative`, `items.description`; `field="all"` excluye `document_title`, `issuer_address` y `customer_address`. `receipt_matches_needle` (`service.py:436-454`) usa `strip().casefold()` preservando tildes en exacto y `normalize_text` (NFKD sin combinantes + casefold) en campo no exacto. Caso real `issuer_name="BOTICA PROCERES FARMA"` + título obsoleto `"BOTICA PRÓCERES FARMA"` excluido en `field="all"` y `field="issuer_name"` (pruebas unitarias e integración, en verde). **Filtros/paginación:** solo `confirmed` con `JOIN Receipt`, `profile_id`, `date_eq`/`date_from`/`date_to` sobre `coalesce(issue_date, document_date)`, `amount_min`/`amount_max`, `phrase` con la misma regla de normalización y mismo `field`, `total` real, orden determinista (fecha efectiva desc con nulos al final → `created_at` desc → `id` desc), `page_size <= 1000` (1001 → 422), consulta vacía conserva `_filter_only_search_page`; `exact=False` + `field="all"` conserva el flujo híbrido RRF; espía de embeddings confirma 0 llamadas en caminos estructurados. **Título/cita:** `structured.py:121-129` deriva `receipt_display_title` del `receipt_type` + `receipt_number` (o `series-correlative`) + `issuer_name` actuales, truncado a 300; `routes.py:102-115` lo usa como `title` y en `format_citation(replace(hit, document_title=title))` cuando existe `Receipt`; prueba API verifica título y cita coherentes sin el texto obsoleto. Pruebas focales backend 146 passed; `L01` (frase solo entre comillas) es borde no bloqueante e `I01` residual heredado. |
| `CA-02` | **CONFORME** (alcance Auditor) | `SearchFilters.tsx:163-199` renderiza `.search-scope-row` directamente bajo `#search-query` y antes de `<fieldset class="filter-fieldset">` (fuera de filtros secundarios): `<select id="search-field" data-testid="search-field">` con `<label htmlFor="search-field">` «Buscar en:» / «Search in:» y exactamente 7 opciones ES/EN aprobadas (`all` «Todos los campos»/«All fields», `issuer_name` «Razón social del emisor»/«Issuer legal name», `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`, `items`), y una única instancia `<input id="search-exact" data-testid="search-exact" type="checkbox">` con «Búsqueda exacta (distingue tildes)» / «Exact match (accent-sensitive)», `aria-describedby="search-exact-hint"`; se eliminó la copia del fieldset inferior. `hasActiveFilters`/`hasSearchInput` no cuentan `field`/`exact` (sin texto/filtros sigue bloqueado con aviso de validación). `searchState.ts:67-80` persiste `field` y `exact` en `filters` y `submitted.filters` (`sessionStorage`), sanitiza `field` solo entre los 7 válidos (rechaza `document_title`, direcciones, mayúsculas y tipos inválidos → `"all"`) y `exact` solo booleano `true`; restaura con «← Atrás» solo con `restoreOnReturn`. `SearchView.tsx:608-638` incluye `field` en `baseRequest` y con `exact=True` pasa `[query.trim()]` como términos, con `exact=False` conserva `termsFromQuery`. `endpoints.ts:162-177` emite `?exact=true` y/o `?field=<valor>` con orden estable y omite defaults; `hooks.ts:123-148` `toSearchWire` excluye `exact` y `field` del cuerpo JSON; `keys.search` serializa el request completo distinguiendo combinaciones. `SafeHighlight.tsx` conserva render React seguro, escape de regex y flags `giu`/`gi`; pruebas UI verifican `<mark>` solo con la frase completa `BOTICA PRÓCERES FARMA`, nunca `BOTICA`/`FARMA` sueltos, y ausencia de resaltado con variante sin tilde en exacto. Claves ES/EN en paridad tipada (`dictionaries.ts`); CSS `.search-scope-row`/`.search-scope-exact`/`.search-exact-toggle` con `flex-wrap`, `min-width: 0`, `max-width: 100%`, apilado a `max-width: 640px`, tokens semánticos, sin gradientes; tema oscuro operativo; `docs/architecture/04-api-and-component-contract.md` §26 documento el contrato. Pruebas focales frontend 8 archivos / 60 passed; la verificación visual real 360 px/Claro/Oscuro/ES-EN y edición en lote queda en el Tester concurrente. |
| `CA-03` | **CONFORME** (alcance Auditor) | Versión `1.0.6` sincronizada en `VERSION`, `backend/pyproject.toml` (`[project].version`), `backend/uv.lock` (`doclenz-backend`, `uv lock --check` exit 0), `frontend/package.json` y `_FALLBACK_VERSION` de `backend/app/core/version.py`; `Footer.tsx` lee `package.json` (sin hardcodes de versión en `frontend/src`); `tools/dist/README-INSTALACION.txt` coherente con `1.0.6` manteniendo menciones históricas `1.0.2`/`1.0.3`/`1.0.5` y sin rutas del host. Contratos regenerados con hash correcto, `--check` = 0 drift, guardia 4/4, 49 `operationId` únicos, `field`/`exact` en query y `SearchRequest` limpio. `dist-releases/` contiene exactamente los 2 ZIP `v1.0.6` no versionados e ignorados por Git; tamaños/SHA-256/entradas/manifiesto/117 hashes/0 prohibidos/excluidos/README/payload embebido idéntico/reconstrucción `frontend/dist` verificados de forma independiente (ver §5). Sin residuos de versión `1.0.5` en artefactos de versión (solo la mención histórica del README). La actualización real aislada `v1.0.5 -> v1.0.6` en 1 paso y el Gate E2E corresponden al Tester concurrente; el Auditor no tocó la instalación real de Lino ni levantó servidores. |

---

## 5. Verificación de paquetes y hashes

| Paquete (en `dist-releases/`, no versionado) | Tamaño (B) | SHA-256 recalculado | Entradas / contenido | Resultado |
|---|---:|---|---|---|
| `doclenz-update-v1.0.6.zip` | **1 052 751** | `65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042` | 118 entradas únicas = `manifest.json` + 117 archivos; manifiesto `app=doclenz`, `version=1.0.6`, `format_version=1`; `VERSION=1.0.6\n`; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; 0 fuera de whitelist; 0 rutas absolutas/backslash; `tools/dist/` con 5 entradas (`Detener-DocLenz.bat`, `Iniciar-DocLenz.bat`, `Iniciar-DocLenz.vbs`, `README-INSTALACION.txt`, `apply-update.ps1`); `frontend/dist/` con 5 entradas (`index-CWxqxa61.css`, `index-CtolBhUi.js`, `favicon.svg`, `index.html`, `login-hero.png`); 117/117 archivos idénticos al árbol y a `frontend/dist` reconstruido por el Auditor; assets referenciados por `index.html` presentes; sin `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1` | **OK** |
| `doclenz-installer-v1.0.6.zip` | **1 051 215** | `27d7429dde1f44f74ba3b0adb6cd927a805dd09c2e8cab3ad764e478bf4ca7fe` | 4 entradas exteriores exactas: `Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.6.zip`; los 3 archivos exteriores idénticos al árbol (`tools/dist/Instalar-DocLenz.bat`, `tools/dist/README-INSTALACION.txt`, `tools/dist/install-doclenz.ps1`); payload embebido `doclenz-update-v1.0.6.zip` idéntico byte a byte al update (`1 052 751 B`, SHA-256 `65695fc7...a8e042`), 118/117 y 117/117 hashes válidos | **OK** |

Comprobaciones adicionales de paquete:
- `dist-releases/` contiene exactamente los 2 ZIP esperados (`git ls-files dist-releases` = 0; `.gitignore:33 dist-releases/` los cubre); 0 push/remoto.
- Sin `data/`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `.env*`, `*.db`/`*.sqlite*`, `__pycache__` ni rutas fuera de whitelist; `manifest.json` sin entradas duplicadas, tamaños negativos ni rutas absolutas/backslash; manifiesto `format_version=1`.
- `frontend/dist` del payload coincide byte a byte con el rebuild independiente del Auditor (`pnpm build` exit 0): `index-CWxqxa61.css` (62.34 kB), `index-CtolBhUi.js` (609.98 kB), `favicon.svg`, `index.html`, `login-hero.png`.
- Único archivo del payload con mención `1.0.5`: `tools/dist/README-INSTALACION.txt` (referencia histórica «Las actualizaciones v1.0.4, v1.0.5 y v1.0.6…», admitida por el contrato); `VERSION`, `backend/`, `frontend/dist` y el resto de artefactos están en `1.0.6`.

---

## 6. Estáticos, pruebas focales, higiene y teardown

| Verificación | Resultado | Evidencia |
|---|---|---|
| `ruff check .` (backend) | All checks passed! (exit 0) | `IMP24b-auditor-static.txt` |
| `mypy --strict` (backend, `files=[app]`) | Success: no issues found in 95 source files (exit 0) | `IMP24b-auditor-static.txt` |
| `uv lock --check` (backend) | Resolved 76 packages (exit 0) | `IMP24b-auditor-static.txt` |
| `uv audit` (backend) | Found no known vulnerabilities and no adverse project statuses in 75 packages (exit 0); 0 CRITICAL/HIGH → sin hallazgo que requiera dictamen contextual de explotabilidad | `IMP24b-auditor-static.txt` |
| `pnpm typecheck` / `pnpm lint` | exit 0 / exit 0 | `IMP24b-auditor-static.txt` |
| `pnpm build` (`tsc --noEmit && vite build`) | exit 0; `index-CWxqxa61.css` (62.34 kB) e `index-CtolBhUi.js` (609.98 kB); solo aviso informativo de chunk >500 kB | `IMP24b-auditor-static.txt` |
| `pnpm audit` | No known vulnerabilities found (exit 0) | `IMP24b-auditor-static.txt` |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos; 0 drift (exit 0) | `IMP24b-auditor-contracts.txt` |
| `tests/unit/test_contract_guard.py` | 4 passed (guardia 4/4); 41 paths / 49 `operationId` únicos; `field` query enum 7 default `all`; `exact` query bool default false; `SearchRequest` sin `field`/`exact`; hashes de manifiesto coinciden | `IMP24b-auditor-contracts.txt` |
| Pruebas focales backend | **146 passed**, 3 warnings preexistentes (Starlette/httpx, Operation ID duplicado y `Duplicate name: VERSION` del test de ZIP) en 84.76 s: archivos IMP24b unit/integración, IMP24 unit/integración, contract guard, `test_imp20_production_mode`, `test_imp20_updater`, `test_imp23_scripts_and_release` | `IMP24b-auditor-focused-tests.txt` |
| Pruebas focales frontend | **8 archivos / 60 pruebas passed** (IMP24b UI/API, IMP24 exact UI/API, update progress, safe-highlight, Footers IMP22/IMP23), 0 failed (9.71 s) | `IMP24b-auditor-focused-tests-frontend.txt` |
| Revisión de TDD/evidencia previa | Evidencias T01 RED→GREEN revisadas: backend unit `1 error` de importación → integración `19 failed, 2 passed` → focal `146 passed`; frontend `15 failed | 1 passed (16)` → `33 passed` focal → suite `102 archivos/843`; suites backend `1282 passed, 5 skipped` en orden canónico e invertido; pruebas nuevas/adaptadas sin debilitar | `reports/implementation/IMP24b/evidence/` |
| Sondas de seguridad propias | 0 llamadas a embeddings en caminos estructurados; `casefold()` con tildes; filtros/RBAC 401/200/422; sin SQL dinámico; render React seguro sin HTML crudo; regex escapada en `SafeHighlight`; sin gradientes; sin rutas del host en payload; sonda `L01` reproducida en subdirectorio propio eliminado | `IMP24b-auditor-probes.txt` |
| Adaptaciones E2E del Tester | Revisadas en solo lectura: versiones `1.0.6`/`1.0.7`, rama forzada sin `dist-releases/`, ciclo real `1.0.5 -> 1.0.6`, ampliación de búsqueda por campo/exacta; no ejecutadas por el Auditor (Gate E2E corresponde al Tester) | `tests/e2e/` (concurrente) |
| `check-hygiene.py` | **0 findings (P4=0, no secrets or prohibited indexed files)** (exit 0) | `IMP24b-auditor-hygiene.txt` |
| `Test-Path temporary` | `False` (ausente) | `IMP24b-auditor-hygiene.txt` |
| `tests/.tmp` | Presente únicamente por el Tester concurrente (`_t02_logs`, `imp20-prod-ca04-*`, `imp23-ca05-*`, `imp24-ca03-*` y temporales de prueba); sin residuos `imp24b-auditor-*`; no fue borrado ni tocado por el Auditor; la limpieza final corresponde al Tester/Architect | `IMP24b-auditor-hygiene.txt` |
| Git / remoto / push | `HEAD 6cff68c`; `remotes_count = 0`; sin commit ni push del Auditor; `dist-releases` tracked = 0; cambios E2E concurrentes del Tester presentes en `git status` y no tocados | `IMP24b-auditor-hygiene.txt` |
| Listeners / procesos | 0 listeners/servidores iniciados por el Auditor; puerto `8000` preexistente (PID `19252`) del usuario no tocado; sin procesos colgados propios | `IMP24b-auditor-hygiene.txt` |

**Calidad y TDD revisados (sin debilitar):**
- **Backend IMP24b:** 26 unitarias + 21 de integración con datos 100 % sintéticos; cubren exclusión de `document_title`/direcciones en `all` exacto, caso real de título obsoleto con tilde, aislamiento de los 6 campos con `exact=True/False`, `items` solo `receipt_items`, variantes de `receipt_number` (`receipt_number`, `series`, `correlative`, `serie-correlativo`) incluso con `receipt_number=None`, normalización sin tildes por campo con `exact=False` vs distinción con `exact=True`, `phrase` con misma regla, filtros combinados (`profile_id`, fecha con fallback `document_date`, montos), exclusión de `draft`, orden determinista, páginas 1/2/3, `page_size=1000/1001`, consulta vacía/filter-only, omisión de comprobantes sin chunk real, híbrido `exact=False`/`field=all`, RBAC 401/200/422, espía de embeddings 0 llamadas, título/cita coherentes y exposición OpenAPI.
- **Frontend IMP24b:** 11 UI + 5 API cubren selector/etiqueta/7 opciones ES/EN, posición exacta bajo `#search-query` antes del fieldset, checkbox único con ARIA/teclado, `emptyFilters`/`hasActiveFilters`, envío de `field`, persistencia/restauración con «← Atrás» y no rehidratación sin marcador, sanitización estricta de `field`/`exact` en `filters` y `submitted`, resaltado exacto solo de frase completa con/sin tilde, resaltado por palabras con `exact=False`, `endpoints.search` con orden estable, `useSearch` con query params y ausencia de `field`/`exact`/`receipt_type` en el JSON, y `keys.search` distinguiendo combinaciones; CSS/360/tema oscuro sin gradientes.
- **Regresiones ajustadas:** `test_imp24_exact_search_*` se adaptaron a la exclusión de título/direcciones (antes esperaban coincidencia por título/direcciones) sin eliminar aserciones de aislamiento/filtros/orden/paginación/RBAC; Footers actualizados a `1.0.6` manteniendo normalización `v`/`vv`; `test_imp23b_managed_windows` conserva todas las aserciones del ciclo real Windows con el par `1.0.6 -> 1.0.7`.

---

## 7. Seguridad, accesibilidad y riesgos residuales

- **Búsqueda estructurada:** `field` está restringido por `Literal` (422 fuera de catálogo); sin FTS5 ni embeddings en caminos `exact=True` y `field != "all"` (el espía de embeddings recibe 0 llamadas; el desvío ocurre antes de `fts_match_expression`/`_semantic_candidates`); `casefold()` preserva tildes en exacto y `NFKD` sin combinantes + `casefold()` normaliza solo en no exacto; solo comprobantes `confirmed` con `JOIN Receipt`; filtros y `page_size` validados; 401 sin sesión, 200 para `user`, `can_delete` intacto; sin concatenación SQL ni regex de entrada; el match es subcadena en Python sobre datos ya cargados con consultas ORM parametrizadas. No se identifican vectores de inyección, elevación de privilegios ni fuga de borradores.
- **XSS y render:** `SafeHighlight` renderiza solo nodos React (`<mark>`/`Fragment`), nunca HTML crudo; no hay `dangerouslySetInnerHTML` en las vistas de búsqueda; escape de regex completo `[.*+?^${}()|[\]\\]`; los términos del usuario se escapan antes de construir la alternancia; flags `giu`/`gi`; `L01` es un borde funcional, no de seguridad.
- **UI/accesibilidad:** selector con `<label htmlFor>` y checkbox único con `aria-describedby`; foco visible global y operable con teclado; `hasSearchInput` bloquea búsquedas vacías sin consultar; CSS sin gradientes, con `flex-wrap`, `min-width: 0`, `max-width: 100%`, apilado a 640 px y tokens semánticos para Claro/Oscuro. La verificación de layout/contraste real a 360 px, ES/EN, edición en lote y actualización real queda en el Tester concurrente (`LIMITED` en este informe).
- **Paquetes/actualización:** payload íntegro (117/117 hashes), manifiesto válido, 0 prohibidos/excluidos/fuera de whitelist, sin rutas absolutas/backslash/traversal, sin `.env`/bases; instalador con 4 entradas exactas y payload idéntico al update; `dist-releases/` no versionado; lectura/escritura/ejecución de la instalación real de Lino no realizada por el Auditor.
- **Riesgos residuales:** `L01` (frase solo entre comillas en modo `field`/`exact`, `DEFER`), `I01` (ficha enriquecida con normalización sin tildes en exacto, residual `IMP24` `L02`, `DEFER`). Ninguno afecta seguridad, integridad de datos, contratos ni paquetes; no se emite `RIESGO ACEPTADO` ni se invoca `G-10`.
- **Límite declarado:** el dictamen funcional `PASSED` del Gate E2E/Human-Like, las suites completas, la actualización real aislada `v1.0.5 -> v1.0.6` y la verificación en navegador real corresponden al Tester concurrente; el Auditor revisó su diseño/pruebas/evidencias, ejecutó las comprobaciones focales, estáticas, de paquetes y la sonda descritas, y no tocó producto/tests/docs, `tests/e2e/` ni la instalación real de Lino. Los únicos artefactos añadidos por el Auditor son este reporte y las 7 evidencias `IMP24b-auditor-*`.

---

## 8. Firma

- Auditor independiente (`IMP24B-T02`): OpenCode Harness · `2026-12-17`
- Base: `HEAD 6cff68c` · Dictamen: **`READY_WITH_CONCERNS`** (0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`; `L01` LOW e `I01` INFO, sin `G-10`; objetivo de auditoría cumplido).
