# Auditoría estática y de seguridad — `IMP17-T03` (`P-05-IMP17`: Login compacto, modal ancho, visor sticky, «Aplicar» oculto, «Ver todos» y filtro de fechas)

- **Tarea:** `IMP17-T03` · **Bloque:** `P-05-IMP17` · **Riesgo:** `3` (auditoría de cierre con cambios de backend, contratos, UI y rendimiento de listados).
- **Rol:** `Auditor` independiente en sesión hija separada. Solo lectura de producto, pruebas, contratos, evidencias y estado; únicamente se escribieron este reporte y sus evidencias en `reports/audits/IMP17/`.
- **Base auditada:** `HEAD ee7409c` (`test(IMP17-T03): cover compact login, sticky viewer, view all and date filter`), producto `08579df` (`feat(IMP17-T02)` + `feat(IMP17-T01)` en `d2ca0a5`), sobre `05abd03` (cierre `P-05-IMP16`). Sin remoto y sin `push`.
- **Rango de diff:** `05abd03..ee7409c` — 85 archivos: 4 de backend, 8 de frontend, 3 de contratos/documentación, pruebas nuevas/ajustadas, reportes y evidencias `IMP17`.
- **Fecha:** `2026-12-10` · **P4 = 0** · 100 % datos sintéticos · sin secretos · sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` / 3 `LOW` / 6 `INFO`**; **0 `RIESGO ACEPTADO`** (no existe `G-10`).
- **Evidencias (misma carpeta, `P4 = 0`):** `IMP17-T03-auditor-static.txt`, `IMP17-T03-auditor-scope.txt`, `IMP17-T03-auditor-ca06.txt`, `IMP17-T03-auditor-ca07.txt`, `IMP17-T03-auditor-docdrift.txt`, `IMP17-T03-auditor-perf.txt`.
- **G-11:** `temporary/` no fue leído, modificado ni eliminado.

> La conformidad funcional (`PASSED`/`NO-PASSED`) es del Tester independiente y del Gate E2E; este informe no la emite y no ejecutó Gate, suites, servidores ni `pnpm build`.
>
> **Reauditoría del fix `9eeb637` (2026-12-11):** ver **§7**. Dictamen final: **`READY_WITH_CONCERNS`**, 0 `CRITICAL`/0 `HIGH`, con `M01-R` (export de 1000 por GET) y `L04` (trazabilidad E2E/Tester) pendientes.

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP17`, `IMP17-T0{1,2,3}-task.md`, `IMP17-T01-developer.md`, `IMP17-T02-designer.md`, `IMP17-T03-e2e.md`; backend `domain/search.py`, `modules/search/{service,schemas,routes,query_service}.py`, `modules/ingestion/{routes,schemas}.py`, `modules/receipts/{service,schemas,routes,export}.py`, `adapters/db/models.py`; frontend `App.tsx`, `features/auth/LoginView.tsx`, `features/library/LibraryView.tsx`, `features/search/SearchView.tsx`, `features/search/components/BulkEditDialog.tsx`, `shared/ui/ViewSizeSelector.tsx`, `shared/i18n/dictionaries.ts`, `shared/api/{endpoints,hooks}.ts`, `styles.css`; pruebas `imp17-t02-*.test.tsx`, `test_imp17_*`, `tests/e2e/battery.py` (`S92..S97`, ajustes `S88`/`S91`); contratos `openapi-v1.json` + `contracts-manifest.json` + `04-api-and-component-contract.md §19`; evidencias `IMP17-T0{1,2,3}-*`.

**Checks ejecutados (sin Gate, suites, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings** (`P4 = 0`) sobre el árbol completo |
| `ruff check backend` (config del proyecto) | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| Contratos (cálculo propio sobre `openapi-v1.json`) | **42 operaciones / 42 `operationId` únicos**, 0 duplicados, 0 sin id |
| Alcance | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`; 0 dependencias nuevas; 0 Docker; 0 LLM |
| Redacción/análisis del diff | 0 `dangerouslySetInnerHTML`/`innerHTML`/`eval`, 0 ruta absoluta del host en producto/pruebas, 0 secreto, 0 llamada externa nueva |
| Git | Solo `main` en `ee7409c`, sin remotos; `git status` limpio salvo `.pi/` y la carpeta de esta auditoría; 0 push |

**Cobertura y límites:**

- **Git:** `HEAD ee7409c` + diff completo desde `05abd03`; sin remoto. Cobertura de archivos `SUFFICIENT`; historial/refs no escaneados (no aplica a este bloque).
- **Ejecución funcional:** Tester en paralelo; aquí solo lectura de evidencias. Se recalcularon 98 escenarios PASSED en `IMP17-T03-e2e-results.txt` + `test_e2e_screenshots` = 99 nodos declarados, `0 pageerror` y `0 HTTP 5xx`.
- **Cobertura estática:** `SUFFICIENT` (fechas en los cuatro caminos, contratos, RBAC, a11y/i18n, CSS, límites de lote y alcance). **Cobertura de rendimiento a 1000:** `LIMITED` (el Gate usó 45 documentos y 22 resultados; no hay medición de latencia/payload a 1000).
- **Cobertura de `/query`:** `LIMITED` (sin superficie de UI desde `IMP14`; no lo ejercita el Gate actual).

---

## 2. Veredicto por criterio

### `CA-01` — Login compacto en 1 pantalla, centrado — **CONFORME**

- **Shell y centrado:** `App.tsx:203-210` añade `main-content-login` solo en `/login`; `.main-content-login` es `display:flex; flex-direction:column; padding:16px` (`styles.css:649-654`) y `justify-content:center` desde 960 px (`styles.css:756-758`). El `main` ya es `flex:1` dentro de `.shell-body`, por lo que el centrado vertical usa el alto real entre topbar y footer.
- **Hero acotado:** `max-height: clamp(190px, 34vh, 290px)` (`styles.css:686`), `object-fit: contain` (`styles.css:702`), `4/3` desde 960 px; se retiraron `max-height:none` y la `min-height` fija.
- **Evidencia real:** `S92` mide 2 columnas 496/496, `scrollHeight <= innerHeight` en 1440×900 (`900/900`) y 1366×768 (`768/768`), `overflow == 0` y hero 290/261 px en Claro y Oscuro (`battery.py:9448-9485`). En 360×800: 1 columna, `overflow == 0`, apilado (`:9509-9533`).
- **A11y intacta:** `h1` del hero (`LoginView.tsx:181-183`), tarjeta `h2`, `label htmlFor` + `aria-required`, error `role="alert"` (`:195-227`); imagen decorativa `alt="" aria-hidden="true"` y SVG de respaldo `role="presentation"` (`:38-41, 165-170`).
- **Observación:** el scroll vertical a 360×800 (862/800) está declarado en `IMP17-T02-I02` y el paquete solo exige «sin overflow horizontal» en móvil; no es defecto (`I05`).

### `CA-02` — Copy breve y natural — **CONFORME**

- **ES exacto:** eyebrow `COMPROBANTES SUNAT · BOLETAS Y FACTURAS`, titular `Organiza tus boletas y facturas en segundos.` y subtítulo con `—` (`dictionaries.ts:98-101`).
- **EN exacto:** `SUNAT RECEIPTS · INVOICES & SALES RECEIPTS`, `Organize your receipts and invoices in seconds.` y `100% on your machine` (`dictionaries.ts:910-913`).
- **Sin «buscables» ni viñetas:** 0 referencias a `auth.hero.point.*`/`login-hero-point` en producto y pruebas; `S92` valida el copy y `points == []` en ES/EN (`battery.py:9468-9472, 9495-9501`).
- **Paridad i18n:** `TranslationKey = keyof typeof es` + `en: Record<TranslationKey, string>`; las claves nuevas (`common.all`, `library.viewSize.label`, `search.viewSize.label`) existen en ambos locales.

### `CA-03` — Modal «Importar carpeta» de 680 px sin scroll — **CONFORME**

- **Ancho y compactación:** `.import-folder-dialog` usa `width: min(680px, 92vw)`, `max-width: 680px`, `max-height: calc(100vh - 32px)` y `padding: 18px 20px` (`styles.css:2135-2139`); resumen en rejilla 2 columnas, límites compactos e incidencias con scroll propio.
- **Evidencia real:** `S93` mide 680×401 vacío y 680×507 con carpeta, `scrollHeight == clientHeight` en 1440×900 y 1366×768; botones dentro del viewport; 331 px (92 vw) en 360 sin overflow X (`IMP17-T03-e2e.md:37-42`).
- **Flujo intacto:** picker nativo, fallback `webkitdirectory`, ruta manual y estados normal/carga/éxito/error conservados; la prueba RTL verifica picker/fallback y botones (`imp17-t02-layout.test.tsx:89-109`).

### `CA-04` — Imagen del Visor sticky — **CONFORME CON DESVIACIÓN DOCUMENTADA**

- **Sticky solo escritorio:** `@media (min-width: 768px)` aplica `position: sticky`, `top: calc(64px + 1rem)`, `align-self: start`, `max-height: calc(100vh - 6rem)`, `overflow: hidden` (`styles.css:1321-1328`); imagen y OCR scrollean dentro (`:1331-1337`). En móvil no hay sticky (regla base).
- **Zoom/pan intactos:** `ZOOM_MIN 50`/`ZOOM_MAX 300` y `handlePanStart`/`data-can-pan` sin cambios (`DocumentView.tsx:433-473, 754-766`). `S94` verifica zoom 100→200, `canPan=true`, arrastre y «Restablecer» (`IMP17-T03-e2e.md:44-49`).
- **Desviación:** el paquete pedía literalmente `top: 1rem`; el código usa `calc(64px + 1rem)` para no ocultar pestañas/zoom bajo el topbar sticky de 64 px (`styles.css:165-171, 1319-1320`). Está declarada en `IMP17-T02-I01` y es técnicamente correcta; queda `I01` para actualizar el paquete/contrato, no un defecto funcional.

### `CA-05` — «Aplicar» ausente tras el éxito — **CONFORME**

- **Render condicional:** `result === null` es la única condición que pinta `[data-testid="bulk-apply"]`; con resultado solo quedan `bulk-result` y `Cerrar` como `button-primary` (`BulkEditDialog.tsx:241-263`).
- **Defensa adicional:** `handleApply` aborta si `result !== null` (`:121-124`); error y resultado siguen excluyentes (`:225-239`).
- **Evidencia real:** `S95` verifica 1 `POST` real, `bulk-apply` inexistente, `bulk-result` con «2 comprobantes actualizados.», `Cerrar` primario, 0 `bulk-error` y 0 segundo envío (`battery.py:9751-9820`; `IMP17-T03-e2e.md:51-55`).
- **Sin regresión:** el snapshot `bulkDocumentIds` no cambia; el test de error/reintento conserva la selección y refuerza la exclusividad (`imp16-t01-bulk-edit.test.tsx`).

### `CA-06` — «Ver todos» con `page_size=1000` — **CONFORME CON RESERVA `MEDIUM` (`M01`)**

- **Backend:** `GET /documents` acepta `le=1000` manteniendo default 50 (`ingestion/routes.py:663`); `POST /search` acepta `le=1000` manteniendo default 20 (`search/schemas.py:26`); `MAX_PAGE_SIZE = 1000` y mensaje coherente (`domain/search.py:24, 227-228`). `1001` → 422 en ambos (pruebas `test_imp17_*_page_size.py`).
- **Contratos:** solo cambian los `maximum` de `SearchRequest.page_size` y del query param de `/documents`; 0 drift, guardia 4/4, **42/42 `operationId`** únicos. Sin rutas ni ids nuevos.
- **Frontend:** `ViewSizeSelector` accesible (`<label for>` + `<select>`) con `10/25/50/Todos` en Biblioteca (default 10) y `20/50/Todos` en Búsqueda (default 20) (`ViewSizeSelector.tsx`, `LibraryView.tsx:37-40, 307-314`, `SearchView.tsx:49-52, 309-321`). «Todos» pide 1000, reinicia página/selección y aplica scroll (`table-scroll-all` 64vh / `result-list-scroll` 62vh); la paginación sigue visible si `total > pageSize` (`LibraryView.tsx:468`, `SearchView.tsx:527`).
- **Evidencia real:** `S96` carga 45/45 y 22/22, verifica `page_size=1000`, scroll, selección y botón de export habilitado (`battery.py:9823-10013`).
- **Reserva:** seleccionar «Todos» permite marcar hasta 1000, pero `export.xlsx` (200), `bulk-update` (200) y `bulk-delete` (200) conservan topes menores y responden 422; con 201–1000 la promesa «exportar/editar en lote todos los filtrados» no se cumple. Detalle en `M01`.

### `CA-07` — Filtro de fechas con `COALESCE` y sincronización — **CONFORME CON RESERVA `LOW` (`L01`)**

- **Los cuatro caminos:** léxico y recall de resumen exponen `COALESCE(r.issue_date, d.document_date) AS document_date` (`search/service.py:34-57`); semántico usa `issue_date` con fallback (`:403-429`); solo filtros usa `func.coalesce` para `date_eq`, `date_from`, `date_to` y el orden (`:275-301`); el candidato de solo filtros usa `receipt.issue_date or document.document_date` (`:340`).
- **Sincronización:** ingesta y re-extracción escriben `document.document_date = data.issue_date` y la edición `= payload.issue_date` (`receipts/service.py:224, 285, 442`); no hizo falta tocar `receipts/service.py` porque los tres caminos ya lo hacían.
- **TDD:** 9 pruebas de fechas cubren léxico/semántico/híbrido con `document_date` NULL y desfasado, `date_eq`, solo filtros con `issue_date` y fallback (`test_imp17_date_filter.py:92-195`); 3 pruebas de sincronización ingesta/PATCH/reextracción (`test_imp17_document_date_sync.py:69-112`).
- **E2E:** `S97` fuerza `document_date = NULL` en la BD aislada, busca texto+rango y comprueba léxico/híbrido; tras el `PATCH` verifica `document_date=2026-08-20`, la nueva búsqueda de agosto y la exclusión de julio (`battery.py:10055-10153`).
- **Reserva:** `POST /query` (Consulta) sigue leyendo `documents.document_date` en su SQL léxico y semántico (`query_service.py:46, 303`). No tiene superficie de UI desde `IMP14` y las Evals usan `run_search`; queda como inconsistencia de contrato menor (`L01`).

---

## 3. Contratos, alcance y seguridad general — **CONFORME**

- **0 drift / 42 `operationId`:** `export-contracts.py --check` → «Contratos sincronizados y hashes válidos»; cálculo propio → 42 operaciones, 42 ids únicos, 0 duplicados, 0 sin id. Solo dos `maximum: 200 → 1000` en OpenAPI; `schema.ts` no cambia porque el generador no emite cotas numéricas.
- **Diff acotado:** 85 archivos; 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`; 0 dependencias (`pyproject.toml`/`uv.lock`/`package.json`/`pnpm-lock`), 0 Docker/CI, 0 LLM.
- **RBAC:** `/documents` y `/search` siguen exigiendo `current_user` (`ingestion/routes.py:658-660`, `search/routes.py:27-31`); no se relajó ningún permiso. Los topes de export/bulk mantienen RBAC por documento; el fallo por volumen es de capacidad, no de autorización.
- **XSS/inyección:** 0 `dangerouslySetInnerHTML`/`innerHTML`/`eval`; el nuevo selector usa texto i18n y `value` controlado; `page_size` es entero validado por Pydantic/FastAPI.
- **Secretos y privacidad:** `check-hygiene = 0`; 0 credenciales, tokens o datos reales en producto, pruebas, reportes ni evidencias; el E2E usa PDFs/consultas sintéticas y una BD aislada.
- **Pruebas existentes:** las suites `imp16-t01-login-split` y `imp16-t01-bulk-edit` se ajustan al contrato nuevo sin retirar garantías; la consolidación de exclusividad mantiene error/resultado y snapshot. No se añadieron `skip`/`xfail` ni muletas en `S92..S97`.
- **`temporary/`:** intacto (`G-11`); no se leyó, escribió ni borró.

---

## 4. Mapa de evidencia por hallazgo (tabla de severidades)

| ID | Sev. | CA | Condición (resumen) | Evidencia | Recomendación |
|---|---|---|---|---|---|
| `M01` | MEDIUM | CA-06 | «Todos» llega a 1000, pero export/bulk-update/bulk-delete siguen limitados a 200 | CORROBORATED | REMEDIATE |
| `L01` | LOW | CA-07 | `/query` sigue usando `documents.document_date` (sin UI; Evals usan `run_search`) | CORROBORATED | DEFER |
| `L02` | LOW | CA-01/04/06 | `docs/architecture/04 §19` describe CSS distinto al implementado | CORROBORATED | REMEDIATE |
| `L03` | LOW | CA-06 | `page_size=1000` en `/documents` provoca N+1 de receipts sin `selectinload`; no hay medición a 1000 | CORROBORATED / INDICATIVE | DEFER |
| `I01` | INFO | CA-04 | Desviación literal `top: 1rem` → `calc(64px + 1rem)` | CORROBORATED | DEFER |
| `I02` | INFO | CA-06 | En Biblioteca de un `user`, la selección está acoplada al permiso de borrado | CORROBORATED | DEFER |
| `I03` | INFO | CA-06 | `S96` usa 45/22 y no ejecuta un export real con «Todos» | CORROBORATED | DEFER |
| `I04` | INFO | CA-07 | `S97` calcula el hit semántico pero no lo asevera (la integración sí) | CORROBORATED | DEFER |
| `I05` | INFO | CA-01 | Login 360×800 scrollea en vertical (862/800), declarado y permitido por el paquete | CORROBORATED | DEFER |
| `I06` | INFO | — | `git diff --check`: 3 «new blank line at EOF» (doc + 2 evidencias); `check-hygiene` sigue 0 | CORROBORATED | REMEDIATE |

---

## 5. Hallazgos con los 7 campos obligatorios

### `M01` — MEDIUM — «Ver todos» permite 1000 seleccionados pero export/edición/borrado en lote rechazan más de 200 (`CA-06`)

1. **Ubicación:** `backend/app/modules/receipts/export.py:22, 44-54` (`MAX_EXPORT_DOCUMENT_IDS = 200` → `TOO_MANY_DOCUMENT_IDS` → 422 en `receipts/routes.py:110-112`); `backend/app/modules/receipts/schemas.py:129` (`BulkUpdateRequest.document_ids` `max_length=200`); `backend/app/modules/ingestion/schemas.py:228` (`BulkDeleteRequest.document_ids` `max_length=200`); frontend `LibraryView.tsx:111-114, 193, 398-403` y `SearchView.tsx:177, 228-240, 252-255, 367`.
2. **Condición:** con «Todos», el frontend carga hasta 1000 filas/tarjetas y «seleccionar todo» marca todos los ids visibles. `handleExportSelected` envía `selectedIds` (Biblioteca) o `confirmedSelectedIds` (Búsqueda) sin trocear; `openBulkEdit` congela hasta 1000 ids y `BulkDeleteDialog` recibe hasta 1000. Con 201–1000, el backend rechaza el lote completo con 422 y la UI muestra el error genérico de export/lote. La promesa del paquete «exportar a Excel o editar en lote todos los comprobantes filtrados sin quedar cortado por página» queda incompleta justo en el rango que motiva «Todos».
3. **Evidencia:** `CORROBORATED` (código backend + payload frontend, sin navegador). Comandos y líneas en `IMP17-T03-auditor-ca06.txt`. El `S96` solo selecciona 45/22 y **no** ejecuta el export; el reporte `IMP17-T03-e2e.md:60` afirma «export de las 45 filas», pero `battery.py:9885-9893` solo comprueba `is_enabled()` (`I03`).
4. **Impacto:** funcional y de expectativa. No hay pérdida de datos, corrupción ni escalada: export devuelve 422 sin escribir; `bulk-delete` valida antes de mutar y el diálogo conserva la selección para reintentar; `bulk-update` falla completo sin commit parcial. El trabajo con lotes de 201–1000 no se puede completar en una acción.
5. **Recomendación:** `REMEDIATE` antes de declarar `CA-06` completo. Opciones: (a) alinear los tres topes a 1000 con contrato regenerado (el export por `GET` requeriría `POST` o troceo para no romper el límite de URL), (b) trocear en frontend export/bulk-update/bulk-delete en lotes de 200 con resumen agregado, o (c) limitar «Todos» a 200 con aviso explícito y renombrar la opción; esta última cambia el alcance aprobado. Añadir una prueba con 201+ ids que exija éxito o un mensaje accionable, no el error genérico.
6. **Límites:** no reproducido en navegador (Tester en paralelo); la conclusión depende solo de los contratos de entrada y del envío íntegro del frontend, no del entorno. No se declara riesgo aceptado ni se propone `G-10`.
7. **Trazabilidad:** paquete `P-05-IMP17 §2 CA-06` («hasta 1000 … exportar … editar en lote todos los comprobantes filtrados»); `IMP17-T02-designer.md:74` y `IMP17-T03-e2e.md:60-62` declaran cobertura con 12/25/45/22 registros, por debajo del tope heredado de 200.

### `L01` — LOW — `POST /query` conserva la fecha del documento y no la efectiva (`CA-07`)

1. **Ubicación:** `backend/app/modules/search/query_service.py:46` (`_QUERY_LEXICAL_SQL` selecciona `d.document_date`) y `:303` (candidato semántico con `document.document_date`); contraste con `search/service.py:275, 340, 429`.
2. **Condición:** `/query` filtra en Python con `apply_filters` sobre esa fecha. Un comprobante con `document_date = NULL` o desfasado (el escenario que motiva `CA-07`) sigue quedando excluido en Consulta con rango de fechas, aunque ya aparezca en `/search`.
3. **Evidencia:** `CORROBORATED` (lectura de código); salida en `IMP17-T03-auditor-ca07.txt`.
4. **Impacto:** bajo. El panel «Consulta / Preguntar» no se expone desde `IMP14` (`SearchView.tsx:9-11`) y las Evals usan `run_search` (`evals/harness.py:56, 414-427`), que sí quedó corregido. Solo un llamador directo del endpoint vería la inconsistencia.
5. **Recomendación:** `DEFER` a `P-05b`: unificar `_QUERY_LEXICAL_SQL` y el candidato semántico con `COALESCE(Receipt.issue_date, Document.document_date)` (o reutilizar el servicio de búsqueda) y añadir una prueba de `/query` con `document_date` NULL.
6. **Límites:** no ejecutado; el endpoint no tiene superficie de UI ni cobertura E2E actual.
7. **Trazabilidad:** paquete `P-05-IMP17 §2 CA-07` («en todos los caminos de búsqueda»); `IMP17-T01-developer.md §1` enumera solo los cuatro caminos de `search/service.py`.

### `L02` — LOW — El contrato de UI documentado no coincide con el CSS implementado (`CA-01`/`CA-04`/`CA-06`)

1. **Ubicación:** `docs/architecture/04-api-and-component-contract.md:201` afirma `align-items: center; justify-content: center; min-height: calc(100vh - 112px)` para `.main-content-login`; el código es `display:flex; flex-direction:column; justify-content:flex-start; padding:16px` y `justify-content:center` solo ≥960 (`styles.css:649-654, 756-758`), sin `align-items` ni `min-height`. La línea `:203` documenta `top: 1rem`, pero el código usa `calc(64px + 1rem)` (`styles.css:1323`). La línea `:205` documenta paginación oculta con `total > pageSize && !allView`, pero el código no aplica `!allView` (`LibraryView.tsx:468`, `SearchView.tsx:527`).
2. **Condición:** un mantenedor que implemente desde §19 obtendría un layout distinto (altura fija y offset sticky bajo el topbar) y una paginación que ocultaría filas cuando `total > 1000`.
3. **Evidencia:** `CORROBORATED`; comparación en `IMP17-T03-auditor-docdrift.txt`.
4. **Impacto:** documentación/arquitectura, no runtime. El comportamiento real es el validado por `S92`/`S94`/`S96`.
5. **Recomendación:** `REMEDIATE` antes del cierre documental: describir el flex real, `top: calc(64px + 1rem)` y la condición `total > pageSize` sin `!allView`; alinear también el paquete si el CTO acepta la desviación `I01`.
6. **Límites:** solo lectura de docs/CSS; no se modificó documentación.
7. **Trazabilidad:** `IMP17-T02-designer.md:145` declara la actualización de §19; `IMP17-T02-I03` documenta el trabajo paralelo, no esta deriva.

### `L03` — LOW — `page_size=1000` en `/documents` multiplica consultas por receipt y no se midió a 1000 (`CA-06`)

1. **Ubicación:** `backend/app/modules/ingestion/routes.py:671-700` (una consulta de lista + `receipt_response(row.receipt, include_items=False)` por fila); `backend/app/adapters/db/models.py:167-168` (`Document.receipt` sin `lazy="selectin"`); `include_items=False` evita los ítems, no la carga del receipt.
2. **Condición:** con 1000 documentos se ejecutan ~1 count + 1 lista + 1000 `SELECT` de receipt (N+1); el payload incluye cabecera de receipt por fila (~1–2 MB estimados), sin ítems. En local/SQLite el coste probablemente sea tolerable, pero crece linealmente y no está medido; el Gate usó 45 documentos.
3. **Evidencia:** `CORROBORATED` por código; **`INDICATIVE`** en latencia/memoria (sin benchmark). Salida en `IMP17-T03-auditor-perf.txt`.
4. **Impacto:** rendimiento del listado y presión de memoria en la vista «Todos»; no afecta corrección ni seguridad. Con 4 usuarios locales y lotes puntuales, el riesgo es bajo.
5. **Recomendación:** `DEFER` a `P-05b`: añadir `selectinload(Document.receipt)` (y medir 1000 filas) o aplicar un DTO de lista sin receipt completo; fijar un presupuesto de latencia/payload con `performance-review`.
6. **Límites:** no se ejecutaron servidores ni benchmarks (contrato de esta auditoría); la estimación de payload es aritmética sobre el DTO.
7. **Trazabilidad:** paquete `P-05-IMP17 §3.3` («rendimiento/seguridad de `page_size=1000`»); `IMP17-T01-developer.md §5` valida solo aceptación/rechazo, no volumen real.

### `I01` — INFO — Offset sticky `calc(64px + 1rem)` en lugar del literal `1rem`

- **Ubicación:** `styles.css:1323` vs paquete `CA-04` y `docs/architecture/04:203`.
- **Condición:** el topbar sticky mide 64 px (`styles.css:164-171`); con `top: 1rem` las pestañas y el zoom quedaban ocultos, como documenta `IMP17-T02-I01`.
- **Evidencia:** `S94` mide `tabsTop=80` con `topbarBottom=64` y la columna fija; el comportamiento es correcto (`IMP17-T03-e2e.md:44-49`).
- **Impacto:** desviación de forma, no de función; el requisito de visibilidad se cumple mejor.
- **Recomendación:** `DEFER`: que CTO/Lino acepten la desviación y se actualicen paquete/contrato (relacionado con `L02`).
- **Límites:** no se modificó el paquete.
- **Trazabilidad:** `IMP17-T02-I01`; paquete `CA-04`.

### `I02` — INFO — En Biblioteca, la selección de un `user` está acoplada al permiso de borrado

- **Ubicación:** `LibraryView.tsx:111-114` (`deletableIds`), `:398-403` (seleccionar todo usa `deletableIds`), `:456-458` (checkbox deshabilitado sin permiso).
- **Condición:** `user` solo puede marcar comprobantes propios; los compartidos no se pueden seleccionar para exportar por selección, aunque sí aparecen en la vista y en el export global por tipo.
- **Evidencia:** `CORROBORATED`.
- **Impacto:** limitación de UX preexistente (selección creada para borrado en `IMP10`), no una regresión de `IMP17`; RBAC correcto.
- **Recomendación:** `DEFER` a `P-05b`: desacoplar «seleccionar para exportar» de «eliminable» si Lino quiere exportar selección de ajenos.
- **Límites:** no se probó con rol `user` en navegador en esta auditoría.
- **Trazabilidad:** `CA-06` («marcar con checkboxes y exportar»); `canDeleteDocument` en `shared/domain/rbac.ts`.

### `I03` — INFO — El Gate no ejecuta un export real con «Todos» ni carga 1000 registros

- **Ubicación:** `battery.py:9885-9893` (45 filas; solo `is_enabled()`), `:9971-9975` (22 resultados; solo `is_enabled()`); `IMP17-T03-e2e.md:60` afirma «export de las 45 filas».
- **Condición:** la evidencia prueba el selector, el scroll y la habilitación, no la llamada de export con la selección completa; el dataset queda por debajo del tope heredado de 200.
- **Evidencia:** `CORROBORATED`.
- **Impacto:** cobertura insuficiente para `M01`; no invalida los PASSED del resto de `S96`.
- **Recomendación:** `DEFER` al Tester: añadir un escenario con >200 ids que verifique export/lote o el mensaje accionable, y otro con 1000 filas para latencia.
- **Límites:** no se ejecutó el Gate.
- **Trazabilidad:** `M01`; paquete `CA-06`.

### `I04` — INFO — `S97` no asevera el hit semántico

- **Ubicación:** `battery.py:10095-10096` calcula `semantic_hit` y `:10143` lo guarda en el resultado, pero no hay `assert`; el reporte `IMP17-T03-e2e.md:70` afirma que aparece en semántico.
- **Condición:** en modo semántico sin embeddings disponibles el backend cae a léxico; el E2E no distingue ambos casos. La prueba de integración sí parametriza `semantic` con `DeterministicEmbeddingAdapter` habilitado (`test_imp17_date_filter.py:92-135`).
- **Evidencia:** `CORROBORATED`.
- **Impacto:** evidencia E2E ligeramente sobredeclarada; la cobertura real del camino semántico está en integración.
- **Recomendación:** `DEFER`: añadir `assert semantic_hit` si el entorno E2E garantiza embeddings, o declarar el fallback en el reporte.
- **Límites:** no se ejecutó el escenario.
- **Trazabilidad:** `CA-07`; `IMP17-T03-e2e.md:70`.

### `I05` — INFO — Login 360×800 con scroll vertical

- **Ubicación:** `styles.css:649-654` (móvil `justify-content:flex-start`); `IMP17-T02-I02` mide 862/800.
- **Condición:** el paquete exige en móvil «1 columna sin overflow horizontal»; no exige una sola pantalla.
- **Evidencia:** `S92` valida 1 columna y `overflow == 0` en 360×800 (`battery.py:9509-9533`).
- **Impacto:** ninguno frente al contrato; si Lino quiere móvil sin scroll, requiere recortar copy/tarjeta (decisión de producto).
- **Recomendación:** `DEFER` a validación manual.
- **Límites:** no se modificó nada.
- **Trazabilidad:** `IMP17-T02-I02`.

### `I06` — INFO — Líneas en blanco al final de archivo

- **Ubicación:** `docs/architecture/04-api-and-component-contract.md:207`, `reports/implementation/IMP17/evidence/IMP17-T02-green.txt:48`, `reports/implementation/IMP17/evidence/IMP17-T02-visual.txt:61` (`git diff --check`).
- **Condición:** tres «new blank line at EOF»; no afecta a `check-hygiene.py` (0) ni a los gates, pero ensucia el diff.
- **Evidencia:** `CORROBORATED` en `IMP17-T03-auditor-scope.txt`.
- **Impacto:** cosmético.
- **Recomendación:** `REMEDIATE` al normalizar el cierre documental.
- **Límites:** no se editaron esos archivos.
- **Trazabilidad:** `check-hygiene` no cubre esta regla; `git diff --check`.

---

## 6. Conclusión y recomendación

- **0 `CRITICAL` y 0 `HIGH`:** no hay escalada de privilegios, bypass de RBAC, inyección, secreto expuesto, dependencia nueva ni regresión de contrato. `page_size=1000` exige autenticación y está acotado; el único efecto de abuso es coste local de listado.
- **`M01` (MEDIUM):** `CA-06` no puede considerarse completo para 201–1000 seleccionados mientras export/bulk-update/bulk-delete mantengan 200. Debe remediarse, trocearse o redefinirse el alcance con decisión explícita de CTO/Lino; este Auditor **no** lo marca como riesgo aceptado ni propone `G-10`.
- **`L01`/`L02`/`L03`:** el residual de `/query` es de bajo impacto y puede ir a `P-05b`; la deriva documental conviene corregirla antes de la revisión del CTO; el N+1 debe medirse/fijarse en `P-05b`.
- **`CA-01..CA-05`:** conformes con la evidencia real; `CA-04` mantiene una desviación de offset documentada y justificada (`I01`).
- **Dictamen global:** **`READY_WITH_CONCERNS`** — el producto es seguro y las correcciones principales están bien construidas, pero `CA-06` requiere cerrar `M01` (o acotar su alcance con aprobación) y el Tester debe ampliar `S96` para que «Todos» se pruebe por encima de 200. Los `INFO` y `L02`/`L03` pueden diferirse a `P-05b` sin declarar riesgo aceptado. `temporary/` intacto, higiene 0, 0 push.

---

# 7. Reauditoría focalizada del fix `9eeb637` (2026-12-11)

- **HEAD auditado:** `9eeb637` (`fix(IMP17-T01): align bulk caps with view-all page size`), base `ee7409c`, sin remoto y sin `push`.
- **Alcance del fix:** 47 archivos: 3 de backend (`ingestion/schemas.py`, `receipts/export.py`, `receipts/schemas.py`), contratos/OpenAPI y `docs/architecture/04`, 6 pruebas de integración (3 nuevas/3 ajustadas), reporte del Developer y evidencias del Tester.
- **Método:** solo lectura + `check-hygiene`, `ruff check backend`, `mypy --strict`, `export-contracts.py --check`, cálculo de `operationId`/`maxItems` y constantes de transporte. **No** se ejecutaron Gate, suites, servidores ni `pnpm build`.
- **Dictamen de la reauditoría:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 1 `MEDIUM` (`M01-R`) / 3 `LOW` (`L01`, `L03`, `L04`) / 6 `INFO`**; `L02` **CERRADO**; 0 `RIESGO ACEPTADO`.
- **Evidencias:** `IMP17-T03-auditor-reaudit-{static,scope,m01,l02,residuals}.txt`.

## 7.1 `M01` — Topes alineados, pero el export de 1000 sigue limitado por el transporte (`M01-R`)

**Cerrado en el contrato y en la lógica:**

- `MAX_EXPORT_DOCUMENT_IDS = 1000` (`receipts/export.py:22`), `BulkUpdateRequest.document_ids` `max_length=1000` (`receipts/schemas.py:129`) y `BulkDeleteRequest.document_ids` `max_length=1000` (`ingestion/schemas.py:228`).
- Rechazo `>1000`: export → 422 `TOO_MANY_DOCUMENT_IDS`; bulk-update/bulk-delete → 422 Pydantic. Pruebas: `test_imp17_loop1_bulk_limits.py` (256 aceptados en export/update/delete; 1001 rechazados en los tres) y `test_bulk_delete.py:245-256` (1000 aceptados, 1001 rechazados). **No hay prueba de 1000 aceptados para export ni bulk-update**; solo 256.
- RBAC/CSRF intactos: los endpoints siguen con `current_user` y `require_cookie_write_origin` (`receipts/routes.py:140-146`, `ingestion/routes.py:712-725`); `bulk_update_receipts` conserva `forbidden_ids`/`not_found_ids` y la comprobación `user.role`/`uploaded_by` (`receipts/service.py:500-506`). El fix solo cambia cotas.
- `ConfirmBatchRequest.document_ids` y `replace_pairs` siguen en 200 (OpenAPI y `ingestion/schemas.py:212-214`), con la decisión documentada en `IMP17-T01-developer.md:138-140`: no pertenecen al flujo «Ver todos».
- Contratos: `export-contracts.py --check` → 0 drift; **42/42 `operationId`**; guardia 4/4 (evidencia del loop `IMP17-T01-loop1-quality.txt`: 8 passed) y solo cambian los `maxItems` de `BulkDeleteRequest`/`BulkUpdateRequest` a 1000.

**Residual `M01-R` (MEDIUM):** el export seleccionado sigue siendo un **GET con `document_ids` repetidos** (`endpoints.ts:107,123,128`; `client.ts:298-301`). Con UUIDs reales de 36 caracteres:

| Selección | Línea de petición aproximada | Límite del entorno |
|---|---:|---:|
| 256 ids | **12.841 bytes** | 16.384 (Node/Vite) · 16.384 (h11) |
| 300 ids | **15.041 bytes** | 16.384 · 16.384 |
| 1000 ids | **50.041 bytes** | **16.384 · 16.384** |

El entorno local pasa por el proxy de Vite (`vite.config.ts:33-37`, Node `http.maxHeaderSize=16384`) y por Uvicorn sin `httptools` (`uv.lock` no lo incluye), cuyo parser h11 limita `max_incomplete_event_size=16384` (`h11.Connection` default; runtime sin override en `tests/e2e/support/runtime.py:179-188`). Por tanto, **el export con 1000 UUIDs no es viable** aunque el schema acepte 1000: la petición se corta antes de llegar al handler. El `S96` del Tester solo probó 256 UUIDs (12,8 KB, por debajo del límite) y la prueba nueva de integración usa 256 ids cortos (`bulk-0000`, 9 caracteres), que tampoco representa el caso real. `bulk-update` y `bulk-delete` son POST con cuerpo JSON y sí soportan 1000.

**Impacto:** funcional, sin pérdida de datos ni escalada; la exportación de selecciones grandes falla con error de red/HTTP genérico, no con un 422 explicativo. La promesa de CA-06 sigue incompleta en el extremo superior.

**Recomendación:** `REMEDIATE` antes del cierre: (a) convertir el export seleccionado a `POST /api/v1/receipts/export.xlsx` con `document_ids` en el cuerpo, o (b) trocear en el frontend en lotes ≤250 ids y unir los libros, o (c) acotar «Todos» a un máximo seguro (~250) con mensaje explícito. Añadir una prueba real con 1000 UUIDs (no ids cortos) en Uvicorn+Vite. No se declara riesgo aceptado ni se propone `G-10`.

## 7.2 `L02` — Documentación de UI alineada — **CERRADO**

`docs/architecture/04-api-and-component-contract.md:201` ya describe `main-content-login` como `display:flex; flex-direction:column; justify-content:flex-start; padding:16px` y `justify-content:center` desde 960 px; `:203` usa `top: calc(64px + 1rem)`; `:205` describe la paginación oculta cuando `total <= pageSize` y los topes backend a 1000. El CSS real coincide (`styles.css:649-654,756-758,1323`) y la paginación real es `total > pageSize` (`LibraryView.tsx:468`, `SearchView.tsx:527`). No quedan residuos de `align-items: center`, `min-height: calc(100vh - 112px)`, `top: 1rem` ni `!allView` en §19 (`IMP17-T03-auditor-reaudit-l02.txt`).

## 7.3 `L03`, `L01` e `INFO` — sin cambios

- **`L03` (N+1 de `/documents` a 1000):** sigue igual; el fix no toca `ingestion/routes.py:695` ni `models.py:167` (`Document.receipt` sin `selectinload`). Se mantiene `DEFER` a `P-05b` con benchmark a 1000.
- **`L01` (`/query`):** sigue usando `d.document_date`/`document.document_date` (`query_service.py:46,303`), sin UI y con Evals sobre `run_search`. Se mantiene `DEFER`.
- **`INFO`:** `I01` (sticky `calc(64px + 1rem)`), `I02` (selección de Biblioteca acoplada al borrado), `I05` (scroll vertical a 360) e `I06` (líneas en blanco al EOF; ahora en `IMP17-T01-developer.md:159` y `IMP17-T03-tester-e2e-pytest.txt:109`) siguen vigentes. `I03`/`I04` se atendieron parcialmente en el árbol de trabajo (S96 con 256 y export real), pero **no están en `HEAD`** (ver `L04`).

## 7.4 `L04` — Trazabilidad del cierre: extensión E2E sin commitear y Tester pre-fix

- **Ubicación:** `git status` muestra `M tests/e2e/battery.py` (+70/-3) y un archivo no versionado `reports/implementation/IMP17/evidence/IMP17-T03-e2e-loop1-pytest.txt`; `HEAD 9eeb637` no los incluye. El cambio extiende `S96` a 256 documentos, exporta realmente 256, edita 256 y borra 256.
- **Condición:** la única verificación E2E de >200 vive en el árbol de trabajo, no en `HEAD`; el reporte `IMP17-T03-tester.md` incluido en el fix sigue con base `ee7409c` y dictamen **`NO-PASSED`** (pre-fix). No hay un veredicto Tester post-fix versionado.
- **Evidencia:** `IMP17-T03-auditor-reaudit-scope.txt`.
- **Impacto:** trazabilidad y cierre documental; no altera el producto. El fix sí tiene TDD de integración a 256/1001 y contratos en `HEAD`.
- **Recomendación:** `REMEDIATE` el cierre: commitear (o revertir) la extensión E2E, reejecutar el Tester post-fix y actualizar su dictamen antes de la revisión del CTO. Sin `G-10`.
- **Límites:** no se leyó ni modificó el archivo no versionado; solo se comprobó su estado.

## 7.5 Checks de la reauditoría

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings sobre `HEAD`/tracked** (`P4 = 0`); 1 finding transitorio en el archivo **no versionado** `reports/implementation/IMP17/evidence/IMP17-T03-e2e-loop1-pytest.txt` (Gate en curso, ajeno al fix; ver `L04`) |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | 0 drift |
| `operationId` / `maxItems` | **42/42 únicos**; BulkDelete/BulkUpdate 1000; ConfirmBatch 200/200 |
| Alcance | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, Docker o CI |
| Árbol | `M tests/e2e/battery.py` + `.pi/` + evidencias no versionadas; ver `L04` |

## 7.6 Dictamen final de la reauditoría

**`READY_WITH_CONCERNS`** — el fix cierra correctamente los topes de export/bulk-update/bulk-delete en contrato, RBAC/CSRF, pruebas de 256/1001 y contratos; `L02` queda cerrado. Sin embargo, **`M01` no está completamente cerrado para el export de 1000** por el límite de línea de petición del GET (Node/Vite y Uvicorn h11, 16.384 bytes frente a ~50 KB con 1000 UUIDs) y porque no hay prueba real de 1000 ids. Se recomienda `REMEDIATE` `M01-R` (POST o troceo) y `L04` (commit/reejecución del Tester) antes del cierre; `L01`/`L03`/`INFO` siguen diferidos a `P-05b` sin `G-10`. **0 `CRITICAL` / 0 `HIGH`**; `temporary/` intacto, higiene 0 en `HEAD`/tracked (el único finding está en un archivo no versionado de un Gate en curso, ver `L04`), 0 push.

---

# 8. Reauditoría focalizada de `M01-R` sobre `0a698dc` (2026-12-11)

- **HEAD auditado:** `0a698dc` (`fix(IMP17-T02): export selected receipts via POST for large selections`), base `9eeb637`; incluye `ecd8521` (`test(IMP17-T03): verify bulk actions above 200 with view all`). Sin remoto ni `push`.
- **Método:** solo lectura + `check-hygiene`, `ruff check backend`, `mypy --strict`, `export-contracts.py --check`, cálculo de `operationId`/`maxItems` y lectura de pruebas/evidencias. **No** Gate, suites, servidores ni `pnpm build`.
- **Dictamen de la reauditoría 2:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM` / 3 `LOW` (`L01`, `L03`, `L04`) / 6 `INFO`**; **`M01-R` CERRADO**; 0 `RIESGO ACEPTADO`.
- **Evidencias:** `IMP17-T03-auditor-reaudit2-{m01r,client,contracts,l04,scope}.txt`.

## 8.1 `M01-R` — **CERRADO**

**Backend (`POST /api/v1/receipts/export.xlsx`):**

- `ExportSelectionRequest` (`receipts/schemas.py:133-138`): `model_config = ConfigDict(extra="forbid")`, `document_ids: list[str] = Field(min_length=1, max_length=1000)`.
- Handler `export_selected_receipts_xlsx` (`receipts/routes.py:144-167`): `Depends(current_user)`, `require_cookie_write_origin`, `normalize_document_ids(payload.document_ids)` con 422 (`INVALID_DOCUMENT_IDS`/`TOO_MANY_DOCUMENT_IDS`), y `query_receipts(session, document_ids=selected_ids)`. `query_receipts` exige `Document.review_status == "confirmed"` (`export.py:184`), por lo que no exporta borradores ni ids ajenos al filtro.
- Respuesta compartida `_xlsx_response` (`routes.py:85-95`): `media_type=XLSX_MEDIA_TYPE`, `Content-Disposition: attachment; ...xlsx` y `X-Content-Type-Options: nosniff`; el POST usa exactamente la misma que el GET.
- **GET global intacto:** el handler GET conserva `receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max`, `q` y `document_ids` opcional (`routes.py:98-141`); el test `test_get_export_keeps_working_for_global_and_selected_export` verifica selección por query y export global.
- **Pruebas nuevas** (`test_imp17_loop2_export_post.py`, 6): 256 UUID → 200 con 256 filas y solo las seleccionadas; **1000 UUID → 200 con 1000 filas**; 1001 → 422; sin auth → 401; cookie sin Origin → 403 `ORIGIN_NOT_ALLOWED` y con Origin permitido → 200; GET global/seleccionado intacto. RED real: 6 failed/0 passed (405); GREEN: 18 passed/0 failed. Cabeceras `nosniff` y `.xlsx` afirmadas.
- **Contratos:** nuevo schema y operación POST; `export-contracts.py --check` 0 drift, **43/43 `operationId`** únicos, guardia 4/4 (evidencia `IMP17-T01-loop2-quality.txt`: 8 passed), `ExportSelectionRequest.additionalProperties=false`, `minItems=1`, `maxItems=1000`.

**Cliente:**

- `requestBlob` acepta `RequestBlobOptions { signal?, method?, body? }`, conserva el `AbortSignal` posicional (`isAbortSignal`) y serializa `body` como JSON con `Content-Type: application/json`, `credentials: include` y la misma semántica de error (`client.ts:299-341`). Los llamadores existentes (`DocumentView`, `ImportReviewView`, backup) siguen pasando un `AbortSignal` y funcionan.
- `endpoints.exportReceiptsXlsx` **nunca** serializa `document_ids` (solo filtros); `endpoints.exportReceiptsSelected()` expone la misma ruta (`endpoints.ts:110-130`).
- `useExportReceiptsXlsx` (`hooks.ts:689-705`): con ids no vacíos hace **POST** con `{ document_ids }`; sin ids hace **GET** por filtros. No construye URLs gigantes.
- Pruebas frontend 11/11 (`imp17-t02-loop2-export.test.tsx`): GET por defecto, POST con body exacto, 1000 ids en cuerpo con URL <64 caracteres, GET global sin `document_ids`, fallback con ids vacíos y 422 sin descarga. Evidencia de suite: **83 archivos / 670 pruebas** (con una corrida intermitente 1/669 no reproducida en 4 corridas posteriores, declarada por el implementador).

**Conclusión `M01-R`:** el límite de ~50 KB de la línea de petición del GET deja de aplicar porque la selección viaja en el cuerpo JSON del POST; 1000 UUID se aceptan y exportan en la prueba de integración. El GET global y el GET seleccionado siguen disponibles por compatibilidad. **CERRADO**.

## 8.2 `L04` — **ABIERTO** (trazabilidad del cierre)

- **Tester pre-fix:** `reports/implementation/IMP17/IMP17-T03-tester.md:5,9` sigue declarando base `ee7409c` y dictamen **`NO-PASSED`** por `M01`; el commit del fix `0a698dc` no actualiza ese reporte ni sus evidencias (`git show --name-only 0a698dc` no incluye `IMP17-T03-tester.md`).
- **Árbol:** `git status` muestra `M tests/e2e/battery.py` (+95/-9) sin commitear. Esa extensión ya verifica en `S96` que el export seleccionado es **POST**, que la URL no contiene `document_ids` y que el export global es **GET** con `receipt_type`; pero **no está en `HEAD`** y no hay evidencia final de Gate posterior a `0a698dc` (`0` archivos `IMP17-T03-*final*`). Al cierre de esta lectura hay un `IMP17-T03-e2e-loop2-pytest.txt` **no versionado** (Gate final en curso), que además introduce el único finding transitorio de `check-hygiene`.
- **Impacto:** el producto y los contratos están corregidos en `HEAD`; falta que el Tester reejecute el Gate final, actualice su dictamen/evidencias y se commitee (o revierta) la extensión E2E. Sin `G-10`.
- **Recomendación:** `REMEDIATE` antes del cierre del CTO: commit de la extensión E2E, Gate final y reporte Tester post-fix. No se edita desde esta auditoría.

## 8.3 `L01`/`L03`/`INFO` — sin cambios

- **`L03`** (N+1 de `/documents` a 1000) sigue diferido: `ingestion/routes.py:695` y `models.py:167` no cambian en este rango.
- **`L01`** (`/query` con `document.document_date`) sigue diferido: `query_service.py:46,303` intactos; sin UI y Evals usan `run_search`.
- **`INFO`:** `I01` sticky `calc(64px + 1rem)`, `I02` selección de Biblioteca acoplada al borrado, `I05` 360 con scroll vertical e `I06` líneas EOF (ahora 5 en reportes/evidencias) siguen vigentes; `I03`/`I04` quedan cubiertos por la extensión E2E no versionada (`L04`).

## 8.4 Checks de la reauditoría 2

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings sobre `HEAD`/tracked** (`P4 = 0`); 1 finding transitorio en el archivo **no versionado** `reports/implementation/IMP17/evidence/IMP17-T03-e2e-loop2-pytest.txt` (Gate final en curso, ver `L04`) |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | 0 drift |
| `operationId` / `maxItems` | **43/43 únicos**; POST export; `ExportSelectionRequest` 1..1000, `extra=forbid`; `ConfirmBatch` 200 |
| Guardia | 4/4 (evidencia del loop, no reejecutada) |
| Alcance | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, Docker o CI |
| Árbol | `M tests/e2e/battery.py` + `.pi/` + evidencias de auditoría; ver `L04` |

## 8.5 Dictamen final

**`READY_WITH_CONCERNS`** — `M01-R` **CERRADO** con POST, 1000 UUID probados, auth/CSRF, `nosniff`/`.xlsx`, GET global intacto, cliente sin URLs gigantes y contratos 0 drift/43 `operationId`/guardia 4/4. **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**; quedan `L01`/`L03` diferidos a `P-05b` y **`L04` LOW** abierto (Tester pre-fix y extensión E2E sin commitear; Gate final en curso). `temporary/` intacto, `check-hygiene = 0` en `HEAD`/tracked (el único finding está en evidencia no versionada del Gate en curso), 0 push. Se recomienda cerrar `L04` con el Gate final y el reporte Tester post-fix antes de la revisión del CTO.

---

# 9. Confirmación final de `L04` sobre `3d3b2f6` (2026-12-11)

- **HEAD:** `3d3b2f6` (`test(IMP17-T03): verify POST export for large selections`), producto `0a698dc`, base `05abd03`; sin remoto ni `push`.
- **Dictamen:** **`READY`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**; `L01`/`L03` se mantienen diferidos a `P-05b`; **`L04` CERRADO** en contenido y evidencias. **0 `RIESGO ACEPTADO`**.
- **Evidencias:** `IMP17-T03-auditor-reaudit3-{l04,hygiene}.txt`.

## 9.1 `L04` — **CERRADO**

- **`tests/e2e/battery.py` commiteado:** `3d3b2f6` incluye la extensión de `S96` (+95/-9): export seleccionado por **POST**, URL sin `document_ids`, `>200` filas exportadas y `GET` global sin ids (`git show HEAD:tests/e2e/battery.py`).
- **Tester post-fix:** `IMP17-T03-tester.md` incorpora **§15** con base `HEAD 3d3b2f6`, dictamen **`CONFORME / PASSED`** y `CA-01..CA-07` PASSED; el antiguo `NO-PASSED` queda marcado como histórico superado (`:9-10, 270-334`). `M01`/`M01-R` cerrados con 260/1000 ids; `CA-06` PASSED con 1000 filas, export POST, 1001→422 y bulk update/delete de 1000.
- **Evidencias finales normalizadas:** `IMP17-T03-tester-final-*` (17 archivos) con Gate **99/99**, backend **945+945** (+3 skipped), frontend **670/670**, `0 pageerror`/`0 HTTP 5xx`, teardown 0 y `check-hygiene = 0` en la evidencia del Tester.
- **Conclusión:** la extensión E2E está en `HEAD` y el veredicto/evidencias post-fix existen y son consistentes. `L04` **CERRADO**.

**Nota de cierre (no bloqueante):** el `§15` del Tester, las evidencias `IMP17-T03-tester-final-*`, las actualizaciones de `STATE.md`/`docs/sdd/tasks.md` y los reportes de Architect están en el **árbol de trabajo** al cierre de esta lectura; `HEAD 3d3b2f6` todavía contiene el reporte Tester histórico. El commit de cierre debe incorporarlos. No es un defecto de producto ni cambia el dictamen `READY`; si el CTO exige que `HEAD` contenga ya el §15/evidencias, el estado sería `READY_WITH_CONCERNS` solo por entrega documental.

## 9.2 Higiene, contratos y alcance

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings** (`P4 = 0`) |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app` | **0 issues, 92 archivos** |
| `export-contracts.py --check` | 0 drift |
| `operationId` | **43/43 únicos** (POST export incluido) |
| Guardia | 4/4 (evidencia Tester final: 8 passed) |
| Alcance `0a698dc..3d3b2f6` | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, Docker o CI |
| Árbol | Cierre documental pendiente de commit (`STATE.md`, `docs/sdd/tasks.md`, Tester §15/evidencias, reportes Architect); `temporary/` intacto; 0 push |

## 9.3 Dictamen final

**`READY`** — `M01`, `M01-R` y `L04` cerrados; `CA-01..CA-07` PASSED por el Tester con Gate **99/99**, backend **945+945**, frontend **670/670**, contratos 0 drift/43 `operationId`/guardia 4/4, `ruff`/`mypy` 0 e higiene 0. **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`**. `L01` (`/query`) y `L03` (N+1 de `/documents`) quedan **diferidos a `P-05b`** sin `G-10`. El único paso restante es el commit de cierre documental; `temporary/` intacto y 0 push.
