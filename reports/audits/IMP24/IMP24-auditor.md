# `IMP24-T03` — Auditoría independiente de cierre `P-05-IMP24` (progreso de actualización, búsqueda exacta sensible a tildes y release `v1.0.5`)

- **Fecha:** `2026-12-17` · **Auditor:** independiente (OpenCode Harness) · **Paquete:** `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md` (`CA-01`..`CA-03`)
- **Base auditada:** `HEAD 67d96e0` (`feat(IMP24-T01/T02): exact accent-sensitive search, update progress bar and v1.0.5`), diff completo contra la base `HEAD d82ba97`.
- **Alcance de Auditor:** verificación independiente de código real (`backend/app/modules/search/`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/features/search/`, `frontend/src/shared/api/`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`), contratos/versión, pruebas nuevas/adaptadas, estáticos, dependencias, paquetes finales en `dist-releases/` (no versionados), seguridad, accesibilidad y higiene. No implementa correcciones, no edita producto/tests/docs, no hace commit ni push, no lee/escribe/ejecuta `<CLEAN_INSTALL_ROOT>`.
- **Gates:** `G-12` cerrado (0 remotos, sin commit ni `git push`); sin Docker (`G-7`); sin LLM reales (`G-5`); 100 % datos sintéticos; `temporary/` ausente; sin scratch en `%TEMP%`; sin `G-10`; ningún hallazgo marcado como `RIESGO ACEPTADO`.
- **Cobertura:** `SUFFICIENT` sobre el alcance estático/técnico, seguridad, contratos y paquetes de `P-05-IMP24`; `LIMITED` sobre la verificación visual/interactiva en navegador real (360 px, contraste Claro/Oscuro, actualización real `v1.0.4 -> v1.0.5`), el Gate E2E completo y las suites backend/frontend completas, que ejecuta el Tester concurrente y no fueron reejecutados por el Auditor para no duplicar el Gate ni interferir con los puertos `8000`/`5173`. El Auditor sí ejecutó las pruebas focales nuevas y las regresiones ajustadas (31 backend + 60 frontend), estáticos, auditorías de dependencias y recálculo independiente de paquetes.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad | IDs |
|---|---:|---|
| `CRITICAL` | **0** | — |
| `HIGH` | **0** | — |
| `MEDIUM` | **0** | — |
| `LOW` | **2** | `L01`, `L02` |
| `INFO` | **2** | `I01`, `I02` |
| **Total** | **4** | — |

- **Objetivo `0 CRITICAL / 0 HIGH / 0 MEDIUM`: CUMPLIDO.**
- **Veredicto por criterios (alcance Auditor):** `CA-01` CONFORME · `CA-02` CONFORME · `CA-03` CONFORME (paquetes, versiones y contratos recalculados; el ciclo real aislado y el Gate E2E corresponden al Tester concurrente).
- **Dictamen de Auditor:** **`READY_WITH_CONCERNS`** (0 `CRITICAL`/`HIGH`/`MEDIUM`; `L01`/`L02` LOW e `I01`/`I02` INFO no bloqueantes; sin `G-10`).
- **Paquetes independientemente recalculados** (exactamente 2 en `dist-releases/`, ignorados por Git):
  - `doclenz-update-v1.0.5.zip` — **1 051 422 B**, SHA-256 `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb`; manifiesto `app=doclenz`, `version=1.0.5`, `format_version=1`; `VERSION=1.0.5`; **118 entradas únicas = manifiesto + 117 archivos**; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; 0 rutas fuera de whitelist; 0 nombres absolutos/backslash; `tools/dist/README-INSTALACION.txt` presente; sin residuos de versión `1.0.3`/`1.0.4` en los archivos del payload (salvo la mención histórica documentada del README); 112 archivos de `backend/`, `VERSION`, `.env.example` y `tools/dist/` idénticos a `HEAD 67d96e0`; `frontend/dist` (5 entradas) idéntico al rebuild independiente del Auditor.
  - `doclenz-installer-v1.0.5.zip` — **1 049 825 B**, SHA-256 `269582a6f143dc28e9d1fbedaa2d9536fdac3e3f4c55ef6c66c6365643e49c06`; 4 entradas exteriores exactas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.5.zip`); payload embebido idéntico byte a byte al update (`1 051 422 B`, SHA-256 `b331957b...ac7eb`); los 3 archivos exteriores idénticos al árbol.
- **Contratos:** `export-contracts.py --check` = 0 drift (exit 0); guardia 4/4 (`test_contract_guard.py`); 41 paths y **49 `operationId` únicos**; `exact` expuesto como query param booleano opcional `default=false` en `api/v1/search`; `SearchRequest` sin `exact` y `SearchResponse` sin cambios; hashes del manifiesto correctos.
- **Estáticos/dependencias:** `ruff` 0, `mypy --strict` 0 (95 archivos), `pnpm typecheck` 0, `pnpm lint` 0, `pnpm build` 0 (solo aviso informativo de chunk >500 kB), `uv lock --check` OK (76 paquetes), `uv audit` 0 vulnerabilidades (75 paquetes), `pnpm audit` 0; sin dependencias nuevas en el diff.
- **Pruebas focales propias:** backend **31 passed** (14 unit IMP24 + 13 integración API IMP24 + 4 contract guard); frontend **7 archivos / 60 pruebas passed** (IMP24 nuevos + 4 archivos de regresión ajustados); 0 failed.
- **Higiene:** `check-hygiene.py` **0 findings (P4=0)**; `temporary/` y `tests/.tmp/` ausentes al cierre; `dist-releases/` no versionado; 0 remotos; `HEAD` sin cambios.

---

## 2. Método y cobertura

1. **Lectura previa obligatoria:** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md`, `reports/implementation/IMP24/IMP24-T03-task.md`, `IMP24-T01-developer.md`, `IMP24-T02-designer.md` y evidencias de T01/T02 (`IMP24-T01-*`, `IMP24-T02-*`).
2. **Código real en `HEAD 67d96e0` (solo lectura):** diff `d82ba97..HEAD`; revisión completa de `backend/app/modules/search/routes.py` y `service.py` (`run_exact_search`, `exact_match_needle`, `receipt_matches_needle`, `_first_real_chunks`), `frontend/src/features/search/SearchView.tsx`, `searchState.ts`, `components/SearchFilters.tsx`, `SafeHighlight.tsx`, `ResultCard.tsx`, `SystemTab.tsx`, `shared/api/{endpoints,hooks,v1-planned-types}.ts`, `dictionaries.ts`, `styles.css`, `backend/app/domain/search.py`, `backend/app/modules/search/structured.py`, `schemas.py`, `backend/app/core/version.py`, `tools/scripts/build-release.py` y `tools/dist/README-INSTALACION.txt`.
3. **Pruebas nuevas/adaptadas revisadas (sin debilitar):** `tests/unit/search/test_imp24_exact_search_unit.py` (14), `tests/integration/search/test_imp24_exact_search.py` (13), `tests/frontend/imp24-t02-update-progress.test.tsx` (8), `imp24-t02-exact-search-ui.test.tsx` (10, incluido caso `6b` de Loop 1), `imp24-t02-exact-search-api.test.tsx` (4), y diffs de `imp20-t02-loop2`, `imp20-t02-update-ui`, `imp22-t02-footer`, `imp23-t02-footer`, `test_imp20_production_mode`, `test_imp20_updater`, `test_imp23_scripts_and_release`, `test_imp23b_managed_windows` (par real `1.0.5 -> 1.0.6`, mismas aserciones). Las adaptaciones de versión/progreso refuerzan o actualizan expectativas sin reducir cobertura.
4. **Paquetes:** recálculo propio con `hashlib`/`zipfile`/`json` de tamaños, SHA-256, entradas/duplicados, manifiesto, hash y tamaño por archivo, prohibidos/excluidos/whitelist, paridad con el árbol, README, payload embebido y `frontend/dist` tras rebuild independiente.
5. **Pruebas focales propias:** ejecutadas sin Gate E2E ni servidores; temporales de pruebas bajo `tests/.tmp` eliminados; `tests/.tmp` quedó ausente. Evidencia en `IMP24-auditor-focused-tests.txt`.
6. **Estáticos, contratos, dependencias e higiene:** comandos registrados en `IMP24-auditor-static.txt`, `IMP24-auditor-contracts.txt` y `IMP24-auditor-hygiene.txt`.
7. **Confinamiento:** `<CLEAN_INSTALL_ROOT>` no fue leído, escrito ni ejecutado; no se usaron los puertos `8000`/`5173`; no se ejecutó Docker ni LLM reales; no se escribió en `%TEMP%`; el Auditor solo creó este reporte y 5 evidencias `IMP24-auditor-*`. Los cambios concurrentes del Tester en `tests/e2e/` (`battery.py`, `test_imp20_production.py`, `test_imp23_clean_copy.py`) no fueron tocados ni ejecutados.

Evidencias normalizadas del Auditor:
- `reports/audits/IMP24/evidence/IMP24-auditor-packages.txt`
- `reports/audits/IMP24/evidence/IMP24-auditor-contracts.txt`
- `reports/audits/IMP24/evidence/IMP24-auditor-static.txt`
- `reports/audits/IMP24/evidence/IMP24-auditor-focused-tests.txt`
- `reports/audits/IMP24/evidence/IMP24-auditor-hygiene.txt`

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
| `L01` | `LOW` | `CORROBORATED` | `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md:14-16,35-40`; `docs/architecture/04-api-and-component-contract.md:283`; `backend/app/modules/search/routes.py:26-33`; `frontend/src/features/settings/components/SystemTab.tsx:245-255,756-762`; `backend/app/modules/search/service.py:425-443` | El documento de entrada del paquete tiene inconsistencias internas frente al contrato aplicado: la tabla `CA-01` (§1) indica `10 % -> 35 % -> 65 % -> 90 % -> 100 %`, mientras §2 y `IMP24-T03-task.md` especifican `15 % -> 40 % -> 45-90 % -> 100 %` (implementado y probado); §2 menciona `GET api/v1/search`, pero el endpoint real es `POST api/v1/search`; §2 enumera filtros `receipt_type`, `currency` e `issuer_ruc` que no existen en el DTO congelado `SearchRequest` (los filtros reales aplicados son `profile_id`, `date_eq`/`date_from`/`date_to`, `amount_min`/`amount_max` y `phrase`). Además §25 de `04-api-and-component-contract.md` lista 9 pruebas para `imp24-t02-exact-search-ui.test.tsx` cuando el archivo tiene 10 tras el caso `6b` de Loop 1. | Redacción del paquete previa a la implementación y actualización parcial tras el Loop 1; la implementación siguió la especificación técnica §2 y la checklist de `IMP24-T03`. | Bajo (trazabilidad documental): no afecta el runtime, los contratos generados ni la aceptación verificada contra §2/T03; puede confundir a futuras revisiones si se lee solo la tabla §1. | Ninguna; los tests de etapas (`15/40/45-90/100`), el contrato OpenAPI (`POST`) y los filtros del DTO pasan. | Alinear en una pasada documental el paquete `P-05-IMP24` (tabla §1 con 15/40/45-90/100, método `POST`, filtros reales del DTO) y el conteo de pruebas de §25; no requiere regenerar los paquetes `v1.0.5`. | `REMEDIATE` |
| `L02` | `LOW` | `CORROBORATED` | `backend/app/modules/search/structured.py:49-64,67-75,158-177`; `backend/app/modules/search/routes.py:81-97`; `backend/app/modules/search/service.py:413-485` | En modo `exact=true`, la inclusión de resultados es correctamente sensible a tildes, pero la ficha enriquecida (`matched_items` y el extracto de `clean_snippet`) se calcula con `query_terms`/`_contains`/`normalize_text`, que eliminan diacríticos. Un comprobante que coincide por `issuer_name` con `"PRÓCERES"` puede listar como ítem coincidente una descripción con `"PROCERES"` sin tilde, y el resaltado exacto del frontend no marcará ese texto. | `SearchResult` no recibe el flag `exact`; `structured.py` reutiliza la normalización histórica insensible a tildes para decidir ítems y extracto. | Bajo (solo presentación): el conjunto de resultados, `total`, citas y paginación son exactos; únicamente la lista de ítems coincidentes/extracto puede mostrar coincidencias sin tilde dentro de un comprobante ya aceptado. | Ninguna; pruebas de API verifican `matched_items` con texto acentuado y la búsqueda exacta excluye comprobantes sin tilde. | Si se desea coherencia visual total, propagar `exact` a la construcción del bloque estructurado (o calcular `matched_items` con `casefold()` preservando tildes en modo exacto) y añadir una prueba de ítem con/sin tilde en modo exacto; de lo contrario, documentarlo como comportamiento conocido. | `DEFER` |

### `INFO`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `I01` | `INFO` | `CORROBORATED` | `backend/app/modules/search/service.py:426-451,452-460` | `run_exact_search` carga todos los comprobantes `confirmed` con sus ítems (`selectinload`) y filtra la subcadena en Python; no hay empuje del filtro literal a SQL ni límite de candidatos previo. | Diseño simple y portable SQLite/PostgreSQL que garantiza `casefold()` Unicode con preservación de tildes sin depender de `LIKE`/colación del motor. | Informativo para el equipo objetivo (1 `admin` + hasta 3 `user`, uso local): con el volumen típico de comprobantes es despreciable; con miles de comprobantes podría aumentar latencia/memoria por consulta. | Ninguna; pruebas de 5 comprobantes/1000 `page_size` y 27 tests focales en verde. | Si crece el corpus, evaluar columna normalizada indexada con `casefold()` preservando diacríticos o pre-filtro SQL por prefijo/trigramos manteniendo la verificación literal en Python. | `DEFER` |
| `I02` | `INFO` | `CORROBORATED` | `frontend/src/features/settings/components/SystemTab.tsx:398-402,1531-1564`; `frontend/src/features/settings/components/SystemTab.tsx:245-255` | El bloque `role="status"` + `aria-live="polite"` actualiza su etiqueta con el porcentaje en cada intento de sondeo (cada 1.5 s, hasta 60 intentos), lo que algunos lectores de pantalla podrían anunciar repetidamente durante la espera de reconexión. | La especificación `CA-01` exige porcentaje visible y `role="status"`/`aria-live="polite"`; se implementó de forma literal. | Informativo de accesibilidad: cumple el contrato y no impide el uso; el anuncio repetido es potencialmente verboso, no un bloqueo WCAG. | Ninguna; pruebas de ARIA/etapas pasan. | Opcional: anunciar solo cambios de etapa con `aria-live="polite"` y dejar el porcentaje del sondeo fuera de la región viva (o espaciar actualizaciones anunciadas), conservando `<progress>` con `aria-valuenow`. | `DEFER` |

**Nota de dictamen:** no se declara `RIESGO ACEPTADO` en ningún hallazgo; no existe autorización `G-10`. Los cuatro residuales son no bloqueantes; `L01` es documental (`REMEDIATE` sin impacto en paquetes) y `L02`/`I01`/`I02` quedan `DEFER` para deuda posterior.

---

## 4. Veredicto por criterio de aceptación

| CA | Veredicto | Verificación independiente |
|---|---|---|
| `CA-01` | **CONFORME** (alcance Auditor) | `SystemTab.tsx`: bloques de progreso con `<progress data-testid="update-progress-bar" value={percent} max={100} aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100} aria-label=...>` dentro de `role="status"` + `aria-live="polite"`; etapas `15 %` (validando/respaldo al iniciar envío, línea 756), `40 %` (al recibir `restarting`, línea 762), `45 % -> 90 %` monótono en `updateProgressPercentForAttempt` (líneas 245-255; intento 1 = 45, intento 60 = 90), `100 %` con `flushSync` antes del banner `update-applied` (líneas 417-424 y 765-770); `requestHealthRefresh` refresca el Footer; error de `apply` (líneas 775-778) y timeout (líneas 430-434) limpian la barra y muestran `role="alert"`; botón `update-apply` deshabilitado con `appliedVersion !== null` (líneas 1513-1515) y rehabilitado/limpiado en `handleUpdateFileChange` (líneas 704-713). Claves ES/EN con paridad (`dictionaries.ts`), estilos `.update-progress*` con tokens semánticos, `min-width: 0`, `max-width: 100%`, `flex-wrap: wrap`, `overflow-wrap: anywhere` y sin gradientes (`styles.css`). Pruebas T02 revisadas (8 casos) y focalizadas en verde (incluida regresión ajustada `imp20-t02-loop2`/`update-ui`/`imp22-t02-footer`, 3 de los 7 archivos del focal). 360 px/contraste real y actualización en vivo quedan a cargo del Tester concurrente. |
| `CA-02` | **CONFORME** (alcance Auditor) | **Backend:** `routes.py:26-33` añade `exact: Annotated[bool, Query()] = False` (retrocompatible; `SearchRequest` sin cambios) y lo propaga a `run_search(..., exact=exact)`; `service.py:620-621` desvía a `run_exact_search` antes de FTS5/semántica (el adaptador `embed()` nunca se invoca; verificado con espía que falla y con `spy.calls == 0` en pruebas unitarias/integración). `exact_match_needle` usa `strip().casefold()` preservando tildes; `receipt_matches_needle` comprueba subcadena literal sobre `issuer_name`, `issuer_ruc`, `issuer_address`, `customer_name`, `customer_doc_number`, `customer_address`, `series`, `correlative`, `Document.title` y descripciones de `Receipt.items` (con guarda de `None`); `"BOTICA PRÓCERES FARMA"` ≠ `"BOTICA PROCERES FARMA"`. Solo `Document.review_status == 'confirmed'` con `JOIN Receipt` y `selectinload(Receipt.items)`; filtros `profile_id` (`Receipt.receipt_type`), `date_eq`/`date_from`/`date_to` sobre `coalesce(issue_date, document_date)`, `amount_min`/`amount_max` sobre `total_amount`; `phrase` literal en modo exacto; orden determinista (fecha efectiva desc con nulos al final -> `created_at` desc -> `id` desc); `total` exacto y paginación `page_size <= 1000` (validación Pydantic `le=1000`); consulta vacía conserva `_filter_only_candidates`; comprobantes sin chunk real se omiten sin romper; errores de validación 422 (`INVALID_DATE`, `INVALID_DATE_RANGE`, `INVALID_AMOUNT`, `INVALID_AMOUNT_RANGE`); 401 sin sesión y 200 para rol `user`; RBAC y `can_delete` intactos; sin SQL dinámico ni regex de entrada (ORM con parámetros ligados). **Frontend:** checkbox `#search-exact` accesible en `<label htmlFor>` ES/EN con pista `aria-describedby` (`SearchFilters.tsx:262-277`); `exact` en `FilterValues`, `emptyFilters`, `searchState.ts` (sanitización estricta `record.exact === true`, líneas 66-69) y restauración con «← Atrás» sin rehidratar sin marcador; `SearchView.tsx:622` lo incluye en `baseRequest` y `ResultCard` propaga `exact` a `SafeHighlight` (fragmento, contexto e ítems); `endpoints.search(exact)` añade solo `?exact=true`; `useSearch` envía query param y `toSearchWire` elimina `exact` del cuerpo JSON; `keys.search` serializa el request completo y distingue el modo; `SafeHighlight` mantiene render React seguro (sin HTML), escapa regex y usa `highlightFlags` `giu`/`gi` (Loop 1), sensible a tildes (`PRÓCERES` resalta `PRÓCERES`/`próceres`, nunca `PROCERES`); `ResultCard` no usa `dangerouslySetInnerHTML`. Pruebas focalizadas 31 backend + 60 frontend en verde; `L02` LOW (ítems/extracto enriquecidos) e `I01` INFO (rendimiento) documentados como no bloqueantes. |
| `CA-03` | **CONFORME** (alcance Auditor) | Versión `1.0.5` sincronizada en `VERSION`, `backend/pyproject.toml` (`[project].version`), `backend/uv.lock` (`doclenz-backend`), `frontend/package.json` y `_FALLBACK_VERSION` de `backend/app/core/version.py`; `Footer.tsx` lee `package.json` y `frontend/src` no contiene `1.0.3`/`1.0.4` hardcodeados; único hit de versión histórica en fuente es docstring del puente `v1.0.3` en `tools/scripts/build-release.py:438` (no es artefacto de versión). `dist-releases/` contiene exactamente los 2 ZIP finales no versionados e ignorados por Git; tamaños/SHA-256/entradas/manifiesto/117 hashes/0 prohibidos/excluidos/README/payload embebido idéntico/reconstrucción `frontend/dist` verificados de forma independiente (ver §5); `tools/dist/README-INSTALACION.txt` coherente con `1.0.5` sin rutas del host; sin residuos `1.0.3`/`1.0.4` en los artefactos del update. La actualización real aislada `v1.0.4 -> v1.0.5` en 1 paso y el Gate E2E corresponden al Tester concurrente; el Auditor no tocó la instalación real de Lino ni levantó servidores. |

---

## 5. Verificación de paquetes y hashes

| Paquete (en `dist-releases/`, no versionado) | Tamaño (B) | SHA-256 recalculado | Entradas / contenido | Resultado |
|---|---:|---|---|---|
| `doclenz-update-v1.0.5.zip` | **1 051 422** | `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb` | 118 entradas únicas = `manifest.json` + 117 archivos; manifiesto `app=doclenz`, `version=1.0.5`, `format_version=1`; `VERSION=1.0.5\n`; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; 0 fuera de whitelist; 0 rutas absolutas/backslash; `tools/dist/` con 5 entradas (`Detener-DocLenz.bat`, `Iniciar-DocLenz.bat`, `Iniciar-DocLenz.vbs`, `README-INSTALACION.txt`, `apply-update.ps1`); `frontend/dist/` con 5 entradas coherentes con `index.html`; 112 archivos de `backend/`, `VERSION`, `.env.example` y `tools/dist/` idénticos a `HEAD 67d96e0`; `frontend/dist` idéntico al rebuild independiente | **OK** |
| `doclenz-installer-v1.0.5.zip` | **1 049 825** | `269582a6f143dc28e9d1fbedaa2d9536fdac3e3f4c55ef6c66c6365643e49c06` | 4 entradas exteriores exactas: `Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.5.zip`; los 3 archivos exteriores idénticos al árbol; payload embebido `doclenz-update-v1.0.5.zip` idéntico byte a byte al update (`1 051 422 B`, SHA-256 `b331957b0c51fe3f4cbcd994417e252696e694858bc098d169d48986e2bac7eb`), 118/117 y 117/117 hashes válidos | **OK** |

Comprobaciones adicionales de paquete:
- `dist-releases/` contiene exactamente los 2 ZIP esperados; `git ls-files dist-releases` = 0; `.gitignore:33 dist-releases/` los cubre; `pnpm build` independiente regeneró `frontend/dist` con los mismos 5 archivos y bytes que el payload (`index-DJVed8Bl.css`, `index-DTZrWIxA.js`, `favicon.svg`, `index.html`, `login-hero.png`).
- Sin `data/`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `.env*`, `*.db`/`*.sqlite*`, `__pycache__` ni rutas fuera de whitelist; `install-doclenz.ps1`, `Instalar-DocLenz.bat` y `Generar-Release.bat` ausentes del update.
- `manifest.json` sin entradas duplicadas, tamaños negativos ni rutas absolutas/backslash; manifiesto `format_version=1`.
- árbol Git en `1.0.5`; `dist-releases/` no versionado; 0 push/remoto.

---

## 6. Estáticos, pruebas focales, higiene y teardown

| Verificación | Resultado | Evidencia |
|---|---|---|
| `ruff check .` (backend) | All checks passed! (exit 0) | `IMP24-auditor-static.txt` |
| `mypy --strict` (backend, `files=[app]`) | Success: no issues found in 95 source files (exit 0) | `IMP24-auditor-static.txt` |
| `uv lock --check` (backend) | Resolved 76 packages (exit 0) | `IMP24-auditor-static.txt` |
| `uv audit` (backend) | Found no known vulnerabilities and no adverse project statuses in 75 packages (exit 0); 0 CRITICAL/HIGH → sin hallazgo que requiera dictamen contextual de explotabilidad | `IMP24-auditor-static.txt` |
| `pnpm typecheck` / `pnpm lint` | exit 0 / exit 0 | `IMP24-auditor-static.txt` |
| `pnpm build` (`tsc --noEmit && vite build`) | exit 0; `index-DJVed8Bl.css` (61.82 kB) e `index-DTZrWIxA.js` (608.02 kB); solo aviso informativo de chunk >500 kB | `IMP24-auditor-static.txt` |
| `pnpm audit` | No known vulnerabilities found (exit 0) | `IMP24-auditor-static.txt` |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos; 0 drift (exit 0) | `IMP24-auditor-contracts.txt` |
| `tests/unit/test_contract_guard.py` | 4 passed (guardia 4/4); 41 paths / 49 `operationId` únicos; `exact` query bool opcional default false; `SearchRequest` sin `exact`; hashes de manifiesto coinciden | `IMP24-auditor-contracts.txt` |
| Pruebas focales backend | **31 passed**, 1 warning (StarletteDeprecationWarning preexistente) en 27.71 s: 14 unit IMP24 + 13 integración API IMP24 + 4 contract guard | `IMP24-auditor-focused-tests.txt` |
| Pruebas focales frontend | **7 archivos / 60 pruebas passed** (IMP24: 3 archivos/22 pruebas; regresiones ajustadas: 4 archivos/38 pruebas), 0 failed | `IMP24-auditor-focused-tests.txt` |
| Revisión de TDD/evidencia previa | Evidencias T01 RED→GREEN (`1 error` unit + `7 failed, 6 passed` integración → `27 passed`) y T02 RED→GREEN (`21 failed | 5 passed` → `59 passed` focal; Loop 1 → `827` suite) revisadas; pruebas nuevas y adaptadas sin debilitar | `reports/implementation/IMP24/evidence/` |
| Sondas de seguridad propias | Sin FTS5/semántica en `exact=true` (espía `embed()` 0 llamadas), `casefold()` con tildes, filtros/RBAC 401/200/422, sin SQL dinámico/regex de entrada, render React seguro sin HTML, regex escapada en `SafeHighlight`, sin rutas del host en payload | `IMP24-auditor-focused-tests.txt`, `IMP24-auditor-packages.txt` |
| `check-hygiene.py` | **0 findings (P4=0, no secrets or prohibited indexed files)** (exit 0, verificado también al cierre) | `IMP24-auditor-hygiene.txt` |
| `Test-Path temporary` / `Test-Path tests/.tmp` | `False` / `False` (ausentes) | `IMP24-auditor-hygiene.txt` |
| Git / remoto / push | `HEAD 67d96e0`; `remotes_count = 0`; sin commit ni push del Auditor; `dist-releases` tracked = 0; cambios E2E concurrentes del Tester presentes en `git status` y no tocados | `IMP24-auditor-hygiene.txt` |
| Listeners / procesos | 0 listeners/servidores iniciados por el Auditor; no se usaron puertos `8000`/`5173`; sin procesos colgados propios | `IMP24-auditor-hygiene.txt` |

**Calidad y TDD revisados (sin debilitar):**
- **T01 (backend):** 14 unitarios + 13 de integración API con datos 100 % sintéticos; cubren `casefold()` con tildes, todos los campos estructurados, exclusión de la variante sin tilde, `phrase` literal, filtros combinados con fallback de fecha, scope `confirmed` (excluye `draft`), orden determinista con nulos al final y desempate `created_at`/`id`, paginación 1/2/3 y `page_size=1000/1001`, omisión sin chunks, consulta vacía, 401/200/422, parámetro OpenAPI, y retrocompatibilidad `exact=false` (término solo OCR sigue encontrándose con `exact=false` y no con `exact=true`). Las adaptaciones de versión actualizan constantes (`1.0.5`) y el par real gestionado a `1.0.5 -> 1.0.6` conservando aserciones de centinela/`$job`/`MainWindowHandle=0`/datos intactos.
- **T02 (frontend):** 22 pruebas nuevas cubren helper de porcentaje, etapas/ARIA, 100 % antes del banner, botón deshabilitado y rehabilitación con `.zip` nuevo, limpieza en error/timeout, ES/EN + tema oscuro, CSS 360 px/sin gradientes; checkbox ES/EN y teclado/guardia vacía, filtros combinados, persistencia/restauración y sanitización de `exact`, `SafeHighlight`/`ResultCard`, edición en lote sobre resultados exactos, resaltado exacto sin marcar `PROCERES`, `highlightFlags` `giu`/`gi` con escape `u` y plegado Kelvin, wire `?exact=true` sin `exact` en JSON, y `keys.search`. Regresiones `imp20/22/23` ajustadas a la barra persistente al 100 % y botón deshabilitado, sin retirar aserciones.
- **Evidencia RED documentada:** el archivo unitario de T01 se renombró de `test_imp24_exact_search.py` a `test_imp24_exact_search_unit.py` por colisión de basename, con nota explícita en la evidencia; el RED histórico corresponde al mismo contenido de pruebas.

---

## 7. Seguridad, accesibilidad y riesgos residuales

- **Búsqueda exacta:** no usa FTS5 ni canal semántico/embeddings; el espía confirma 0 llamadas a `embed()` en modos `hybrid`/`semantic`/`lexical`. La normalización `strip().casefold()` preserva tildes y diacríticos y pliega mayúsculas Unicode; no hay `normalize_text` en la decisión de coincidencia. Filtros y `page_size` se validan en el DTO/consulta; solo se exponen comprobantes `confirmed`; 401 sin sesión, 200 para `user`, `can_delete` intacto. Sin concatenación SQL ni regex construida con la consulta en backend; el match es subcadena en Python sobre datos ya cargados. No se identifican vectores de inyección, elevación de privilegios ni fuga de borradores.
- **XSS en `SafeHighlight`:** renderiza únicamente nodos React (`<mark>`/`Fragment`), nunca HTML crudo; escape de regex completo `[.*+?^${}()|[\]\\]`; los términos del usuario se escapan antes de construir la alternancia; el modo exacto usa `giu` sin cuantificadores anidados ni retroceso catastrófico; el contenido hostil de documentos se mantiene como texto literal. Probado con metacaracteres `a.b`, `(x)`, `[100]`.
- **Actualización/UI:** la barra usa `<progress>` determinado con ARIA y porcentaje textual; `role="status"` + `aria-live="polite"`; error/timeout en `role="alert"`; botón deshabilitado tras éxito y rearmado con archivo nuevo; sin `dangerouslySetInnerHTML`; sin gradientes; CSS con tokens semánticos y sin anchos fijos nuevos. La verificación de layout/contraste real a 360 px y temas Claro/Oscuro queda en el Tester concurrente (`LIMITED` en este informe).
- **Riesgos residuales:** `L01` (trazabilidad documental del paquete), `L02` (presentación de ítems/extracto en modo exacto), `I01` (escalabilidad si crece el corpus), `I02` (verbosidad potencial de `aria-live` durante el sondeo). Ninguno afecta seguridad, integridad de datos, contratos ni packages; no se emite `RIESGO ACEPTADO` ni se invoca `G-10`.
- **Límite declarado:** el dictamen funcional `PASSED` del Gate E2E/Human-Like, las suites completas, la actualización real aislada `v1.0.4 -> v1.0.5` y la verificación en navegador real corresponden al Tester concurrente; el Auditor revisó su diseño/pruebas/evidencias y ejecutó las comprobaciones focales, estáticas y de paquetes descritas. El Auditor no tocó la instalación real de Lino en el disco `C:`, ni `tests/e2e/`, ni producto/tests/docs; los únicos artefactos añadidos son este reporte y las 5 evidencias `IMP24-auditor-*`.

---

## 8. Firma

- Auditor independiente (`IMP24-T03`): OpenCode Harness · `2026-12-17`
- Base: `HEAD 67d96e0` · Dictamen: **`READY_WITH_CONCERNS`** (0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`; `L01`/`L02` LOW e `I01`/`I02` INFO, sin `G-10`; objetivo de auditoría cumplido).
