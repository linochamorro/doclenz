# IMP10-T03 — Auditoría estática independiente (`P-05-IMP10`)

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T03` (auditoría) · **Rol:** `auditor`
- **Fecha:** `2026-12-03` · **Riesgo:** 3 · **Idioma:** español (tú)
- **HEAD auditado:** `4b40c52` · **Base del diff:** `d01c995` · **Raíz:** `<PROJECT_ROOT>`
- **Alcance:** revisión estática del diff `d01c995..4b40c52` (`4cd96bc` backend, `802ad74` API, `9cf5e26` visor, `bc40f76` selección, `5a035fa`/`91be2c2` loops CA-03, `4b40c52` E2E).
- **Cobertura:** `SUFFICIENT` para el código y los contratos del diff; `LIMITED` para el comportamiento en tiempo de ejecución (no se ejecutó el Gate, `pytest`, `vitest` ni Playwright; se revisaron las evidencias committed).
- **P4 = 0:** este reporte no contiene rutas absolutas del host, secretos ni datos reales. No se modificó producto, pruebas, contratos ni `STATE.md`.

---

## 1. Resumen ejecutivo

`P-05-IMP10` entrega cinco mejoras coherentes con el paquete: zoom del visor, badge/confirmación desde «Revisión de lote», progreso vivo de «Re-extraer datos», corrección del parser de emisor y selección múltiple con `bulk-delete`/`can_delete`. La implementación backend de `bulk-delete` es sólida en CSRF/Origin, cookie, límites 1..200, deduplicación, RBAC por documento, clasificación `deleted/forbidden/not_found`, commit único con rollback y borrado físico posterior tolerante. `SearchResult.can_delete` replica la fórmula de `DocumentDetailResponse` y no añade fugas relevantes (los comprobantes son compartidos por diseño). El frontend implementa los estados y acciones pedidos y las suites/E2E committed son reales, sin `page.route`, `force` ni `nth()` posicional.

**Conteo de hallazgos:** `0 CRITICAL` · `0 HIGH` · `3 MEDIUM` · `4 LOW` · `2 INFO`.

**Dictamen:** **`READY_WITH_CONCERNS`**. No hay bloqueantes de seguridad ni de contrato; las tres `MEDIUM` son: (1) una regresión acotada del parser `_issuer_name` cuando la dirección sobre el RUC no usa un prefijo reconocido, (2) el borrado físico tolerante puede dejar archivos huérfanos que siguen contando en la cuota, y (3) la cobertura E2E de `CA-05` no mide 360×800 ni Claro/Oscuro para las superficies nuevas de selección.

**Declaración de riesgos:** no se emite `RIESGO ACEPTADO`. Las recomendaciones usan `REMEDIATE` o `DEFER` (diferido a `P-05b`); cualquier aceptación explícita sin corregir requiere decisión de Lino con ID `G-10`.

---

## 2. Alcance, método y verificaciones ejecutadas

### 2.1 Commits revisados

| Commit | Contenido | Revisión |
|---|---|---|
| `4cd96bc` | `_issuer_name`, `bulk-delete`, `SearchResult.can_delete`, contratos, pruebas T01 | `git show` completo |
| `802ad74` | Capa API frontend (`BulkDelete*`, `can_delete`, hook y helper) | `git show` completo |
| `9cf5e26` | Zoom, badge/acciones del lote, progreso de Re-extraer, i18n, estilos | `git show` completo |
| `bc40f76` | Selección múltiple en Biblioteca/Búsqueda, diálogo, cola, estilos | `git show` completo |
| `5a035fa` | Loop 1 CA-03: confirmación de re-extracción tras refetch | `git show` completo |
| `91be2c2` | Loop 2 CA-03: conservar edición tras refetch | `git show` completo |
| `4b40c52` | Fixtures y escenarios E2E `S64`..`S69`, evidencias | `git show` completo |

No hay remotos Git configurados (`git remote -v` vacío); por tanto **0 `git push`** en el alcance. `temporary/`, `docs/images/`, `data/` y dependencias no aparecen en el diff.

### 2.2 Comprobaciones ejecutadas por el Auditor

| Comprobación | Comando | Resultado |
|---|---|---|
| Contratos congelados | `uv run --project backend python tools/scripts/export-contracts.py --check` | **0 drift**, hashes válidos |
| `operationId` únicos | Inspección de `docs/architecture/openapi-v1.json` | **36 operaciones / 36 únicas**; `bulk_delete_documents_api_v1_documents_bulk_delete_post` presente |
| Lint backend | `uv run ruff check .` (desde `backend/`) | **0** |
| Tipos backend | `uv run mypy --strict app` (desde `backend/`) | **0** en **87 archivos** |
| Higiene P4 | `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |
| Sonda estática del parser | `classify_receipt` con texto sintético (ver A01) | Reprodujo el defecto de dirección |
| Rutas de host/secretos | Barrido de los 86 archivos del diff | **0** rutas absolutas del host / secretos |

No se ejecutaron el Gate E2E, `pytest`, `vitest`, `tsc`, `eslint` ni `build` por el límite explícito del encargo; se revisaron las evidencias committed (`IMP10-T02-e2e-*`, `*-suite.txt`, `*-green.txt`, `*-static.txt`).

### 2.3 Evidencias revisadas

- `IMP10-T01-dev-{red-unit,red-bulk-delete,red-can-delete,green-focused,backend-canonical,backend-inverted,contracts,static-backend,hygiene}.txt`
- `IMP10-T02-api-{red,green,suite,static,build,hygiene}.txt`
- `IMP10-T02-viewer-{red,green,suite,static,a11y,hygiene}.txt`
- `IMP10-T02-selection-{red,green,suite,static,a11y,hygiene}.txt`
- `IMP10-T02-loop{1,2}-{red,green,suite,static,hygiene}.txt`
- `IMP10-T02-e2e-{results.json,results.txt,console.json,console.txt,green.txt,pytest.txt}`

---

## 3. Hallazgos

### 3.1 Tabla resumen

| ID | Severidad | Ubicación | Hallazgo | Estado |
|---|---|---|---|---|
| `A01` | **MEDIUM** | `backend/app/domain/receipts.py:449-490` | El parser puede devolver una dirección como `issuer_name` si está sobre el `RUC` y no usa prefijo reconocido | ABIERTO · `REPRODUCED` |
| `A02` | **MEDIUM** | `backend/app/modules/ingestion/routes.py:714-728`, `:1275-1291`; `backend/app/adapters/storage/local_quota.py:336-353` | Un fallo inesperado de borrado físico deja archivos huérfanos que siguen contando en la cuota, sin log ni reintento | ABIERTO · `REPRODUCED` (test con inyección) |
| `A03` | **MEDIUM** | `tests/e2e/battery.py:5178-5460` (S68/S69), `frontend/src/styles.css` bloque `IMP10-T02 (CA-05)` | La cobertura E2E de `CA-05` no mide 360×800 ni Claro/Oscuro para barra/cola/diálogo; solo hay revisión CSS estática | ABIERTO · `CORROBORATED` |
| `A04` | **LOW** | `backend/app/modules/search/schemas.py:69`; `frontend/src/shared/domain/selection.ts:26-31` | `can_delete` nace con `default=True` y se declara opcional; una respuesta parcial se interpreta como permitida | ABIERTO · `CORROBORATED` |
| `A05` | **LOW** | `frontend/src/features/library/importReviewBatch.ts:83-104`; `frontend/src/features/viewer/DocumentView.tsx:699-700` | El retorno a `/library` se decide solo con `imported_documents`; un resumen inconsistente o con `skipped/failed` puede ocultar pendientes | ABIERTO · `CORROBORATED` |
| `A06` | **LOW** | `frontend/src/features/library/LibraryView.tsx:110-114`, `:314-324` | El maestro «Seleccionar todos» queda habilitado sin filas eliminables (no-op) y el estado `indeterminate` no tiene prueba | ABIERTO · `CORROBORATED` |
| `A07` | **LOW** | `frontend/src/shared/i18n/dictionaries.ts:670,677,681` (ES) y `:1347,1354,1358` (EN) | Copy sin pluralización: «1 seleccionados», «1 comprobantes eliminados» | ABIERTO · `CORROBORATED` |
| `A08` | **INFO** | `tests/e2e/battery.py:1722`; `reports/implementation/IMP10/evidence/IMP5-T04-dev-bootstrap.*` | El escenario S29 escribe evidencia con nombre `IMP5-T04` dentro de la carpeta de IMP10; además el paquete y los `task.md` están sin versionar y `STATE.md` sigue en «IMP10-T01 en curso» | ABIERTO · `CORROBORATED` |
| `A09` | **INFO** | `frontend/src/features/viewer/DocumentView.tsx:56`, `:244`; `frontend/src/shared/i18n/dictionaries.ts:176,861` | Dos defectos de formato (`}type`, `);    setState`) y una clave i18n (`viewer.receipt.reextracting`) que quedó sin uso | ABIERTO · `CORROBORATED` |

### 3.2 Detalle por hallazgo (7 campos)

#### A01 — `MEDIUM` — dirección tomada como razón social (CA-04)

1. **Problema:** `_issuer_name_above_ruc()` recorre hacia atrás las líneas válidas sobre el primer `RUC` y, si ninguna tiene sufijo societario, devuelve la **más cercana** (`candidates[0]`, línea 490). La validación de candidatas solo excluye direcciones con prefijo conocido (`_STREET_PREFIX`: `Av.`, `Jr.`, `Calle`, `Urb.`, `Mz.`, etc.) o con 4+ dígitos.
2. **Ubicación:** `backend/app/domain/receipts.py:449-490` (`_is_issuer_name_candidate`, `_issuer_name_above_ruc`).
3. **Causa:** una dirección como `Los Olivos 321, Lima` o `Lima, Perú` no coincide con `_STREET_PREFIX`, no contiene 4+ dígitos y tiene ≥ 2 palabras, por lo que se considera candidata válida. Si está entre la razón social (sin sufijo) y el `RUC`, gana por cercanía.
4. **Impacto:** regresión funcional de `CA-04` en un subconjunto de layouts SUNAT reales (nombre sin `S.A.C./S.R.L.` + dirección sobre el `RUC`). El campo es editable, pero la extracción automática queda incorrecta y el título del comprobante puede arrastrar el error. La fixture/Test E2E cubren solo `Av. ... 123`, que sí se excluye.
5. **Evidencia (`REPRODUCED`):** sonda estática con `classify_receipt` sobre texto 100 % sintético:
   ```text
   FACTURA ELECTRONICA
   Comercial del Sur
   Los Olivos 321, Lima
   RUC: 20123456786
   ...
   → issuer_name = 'Los Olivos 321, Lima'   (esperado: 'Comercial del Sur')
   ```
   El parser anterior devolvía la primera línea con ≥ 2 palabras (`Comercial del Sur`), por lo que este caso concreto es una regresión.
6. **Remediación:** excluir de las candidatas la línea que coincide con la dirección extraída (`_issuer_address`) y/o ampliar la detección de direcciones (número + coma + ciudad, `Prolongación`, `Asoc.`, `Coop.`, etc.); añadir prueba TDD con dirección sin prefijo sobre el `RUC`. Recomendación: **`REMEDIATE`** antes de cerrar `P-05-IMP10` (o `DEFER` explícito a `P-05b`; no se marca aceptado sin `G-10`).
7. **Estado:** ABIERTO.

Nota adicional del mismo foco (no constituye hallazgo separado): la búsqueda asume que el **primer** `RUC` del documento es el del emisor (igual que `_issuer_ruc`); en layouts con el bloque del cliente por encima del emisor podría elegir el nombre del cliente. Es una limitación estructural preexistente, no una regresión del diff.

#### A02 — `MEDIUM` — archivos huérfanos y cuota tras fallo físico

1. **Problema:** `bulk_delete_documents()` confirma la BD y luego llama a `_delete_replaced_files()`. Esta función captura por archivo solo `FileNotFoundError/OSError/StoragePathError`; un error inesperado (p. ej. `RuntimeError`) aborta el bucle y el `try/except Exception` exterior de la ruta lo silencia por completo. No hay log, aviso ni reintento.
2. **Ubicación:** `backend/app/modules/ingestion/routes.py:714-728` (llamada y salvaguarda) y `:1275-1291` (`_delete_replaced_files`); impacto de cuota en `backend/app/adapters/storage/local_quota.py:336-353` (el uso se calcula recorriendo el disco).
3. **Causa:** se prioriza no revertir el borrado de BD (correcto) pero se pierde la trazabilidad y se corta el resto del lote ante el primer error no previsto.
4. **Impacto:** el comprobante desaparece de la UI/BD pero su archivo queda en disco sin ruta de limpieza; como la cuota se mide sobre archivos, el espacio sigue ocupado y puede acercar al bloqueo del 100 %. Cuanto más grande el lote, más archivos quedan sin intentar tras el primer fallo inesperado.
5. **Evidencia (`REPRODUCED` en test):** `test_bulk_delete_tolerates_file_errors_without_reverting_database` inyecta `FileNotFoundError` en el primer archivo y `RuntimeError` en el segundo; la respuesta es `200`, las filas desaparecen y **ambos archivos siguen existiendo**. El comportamiento está codificado por la prueba.
6. **Remediación:** capturar por archivo también los errores inesperados (continuando el bucle), registrar `orphan_ids`/`orphan_paths` y exponer una limpieza de mantenimiento; alternativa mínima: log estructurado `WARNING` con el `storage_rel_path` y el error. Recomendación: **`REMEDIATE`** o `DEFER` a `P-05b` con decisión explícita (`G-10` si se acepta).
7. **Estado:** ABIERTO.

#### A03 — `MEDIUM` — cobertura E2E incompleta de `CA-05` en 360×800 y temas

1. **Problema:** `CA-05` exige explícitamente «0 overflow en 1440×900 y 360×800» y soporte Claro/Oscuro. `S68` y `S69` se ejecutan en el viewport por defecto (1440×900) y no cambian de tema; `S64` sí mide 360×800 para el **visor**, pero no para la barra de selección, la cola «Ver seleccionados» ni el diálogo. La evidencia `IMP10-T02-selection-a11y.txt` es revisión CSS/estática, no una medición de navegador.
2. **Ubicación:** `tests/e2e/battery.py:5178-5460` (S68/S69); medición móvil existente solo en `:4702-4860` (S64) y `:4063-4211` (S62); estilos nuevos en `frontend/src/styles.css` (bloque `IMP10-T02 (CA-05)`).
3. **Causa:** la selección múltiple se añadió al final y el Gate se centró en la funcionalidad y el RBAC; no se replicó el patrón de contextos 360×800/Claro-Oscuro que ya usan S62/S64.
4. **Impacto:** un overflow horizontal o un contraste deficiente en móvil para los controles nuevos podría pasar sin detectarse. El riesgo real es bajo (hay `flex-wrap`, `.table-scroll` y tokens existentes), pero la aceptación declarada no queda demostrada por evidencia real.
5. **Evidencia (`CORROBORATED`):** búsqueda en `battery.py`: no hay contextos `{width: 360, height: 800}` dentro de S68/S69; los únicos 360 son S62 (direcciones) y S64 (zoom). `IMP10-T02-selection-a11y.txt` declara el objetivo «0 overflow» como pendiente del Gate.
6. **Remediación:** extender `S68` y `S69` con un contexto 360×800 (Claro/ES y Oscuro/EN) y `_measure_overflow()`, o añadir una verificación visual equivalente en el Gate de `IMP10-T03`. Recomendación: **`REMEDIATE`** en T03 (Tester) antes del cierre.
7. **Estado:** ABIERTO (cobertura), no defecto de producto confirmado.

#### A04 — `LOW` — `can_delete` con semántica fail-open en contrato

1. **Problema:** `SearchResult.can_delete` se declara `bool = True` y el helper del frontend interpreta `undefined` como permitido (`can_delete !== false`).
2. **Ubicación:** `backend/app/modules/search/schemas.py:69`; `frontend/src/shared/domain/selection.ts:26-31`; `frontend/src/shared/api/schema.ts` (`can_delete?: boolean`).
3. **Causa:** compatibilidad deliberada con respuestas antiguas/cacheadas, documentada por el Developer.
4. **Impacto:** si en el futuro una ruta omite el campo, la UI ofrecerá el borrado de un ajeno; el backend lo rechazará (`forbidden_ids`) o devolverá `403`, sin borrado real. No hay escalada de privilegios: la defensa autoritativa está en `bulk-delete`.
5. **Evidencia (`CORROBORATED`):** fórmula correcta en `backend/app/modules/search/routes.py:107-108` y equivalente a `DocumentDetailResponse` (`backend/app/modules/ingestion/routes.py:190`); el campo se envía siempre en la respuesta actual.
6. **Remediación:** declararlo requerido y/o `default=False` en el DTO (el backend siempre lo calcula) y conservar la tolerancia solo en la capa de compatibilidad del cliente, con una prueba del caso «campo ausente». Recomendación: **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

#### A05 — `LOW` — decisión de `/library` basada solo en `imported_documents`

1. **Problema:** `removeBatchDocument()` devuelve `nextDocuments.length`, pero un resumen incoherente podría tener `imported_items` con pendientes y `imported_documents` vacío; además, al confirmar el último documento de un lote con `skipped/failed`, se navega a `/library` y se ocultan esas filas.
2. **Ubicación:** `frontend/src/features/library/importReviewBatch.ts:83-104`; `frontend/src/features/viewer/DocumentView.tsx:699-700`.
3. **Causa:** el conteo de «pendientes» se limita a documentos importados, no al total de filas del lote.
4. **Impacto:** en el flujo normal (resumen generado por `toSummary`) no ocurre; solo con `sessionStorage` manipulado/corrupto o cuando el lote contiene únicamente filas omitidas/fallidas. La navegación sigue siendo recuperable volviendo a `/import-review`.
5. **Evidencia (`CORROBORATED`):** S65 valida el caso de un lote de una sola fila (`imported=0`, `total_found=0` → `/library`); no hay caso con `skipped/failed`.
6. **Remediación:** devolver un conteo que considere `imported_documents ∪ imported_items` y, si se desea, las filas `skipped/failed`; ajustar la prueba. Recomendación: **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

#### A06 — `LOW` — maestro sin filas eliminables y `indeterminate` sin prueba

1. **Problema:** el checkbox maestro de Biblioteca se pinta siempre y no se deshabilita cuando `deletableIds.length === 0` (un `user` en una página con solo comprobantes ajenos ve una acción que no hace nada). El estado `indeterminate` se implementa en un efecto, pero ninguna prueba (frontend ni E2E) lo verifica.
2. **Ubicación:** `frontend/src/features/library/LibraryView.tsx:110-114` (efecto `indeterminate`), `:314-324` (checkbox maestro).
3. **Causa:** la lógica se añadió para marcar/desmarcar y no se cubrió el caso vacío ni el estado visual parcial.
4. **Impacto:** confusión menor de UX/a11y; sin efecto en RBAC (el backend y el filtro de selección siguen protegiendo).
5. **Evidencia (`CORROBORATED`):** S68 verifica el maestro con filas eliminables y el checkbox ajeno deshabilitado, pero no el estado parcial ni el caso sin eliminables; la suite unitaria no menciona `indeterminate`.
6. **Remediación:** `disabled={deletableIds.length === 0}` (con `aria-label`/`title` coherentes) y una prueba que alterne una selección parcial para leer `indeterminate`. Recomendación: **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

#### A07 — `LOW` — pluralización ES/EN

1. **Problema:** los textos usan `{count} seleccionados` y `{count} comprobantes eliminados.` sin singular; el flujo de `user` produce «1 seleccionados no se pueden eliminar por permisos.» y «1 comprobantes eliminados.».
2. **Ubicación:** `frontend/src/shared/i18n/dictionaries.ts:670,677,681` (ES) y `:1347,1354,1358` (EN).
3. **Causa:** plantillas planas sin reglas de plural.
4. **Impacto:** defecto de copy visible; el E2E fija la cadena en plural, por lo que un futuro cambio de copy requerirá actualizar la prueba.
5. **Evidencia (`CORROBORATED`):** S69 y la prueba 11 de selección usan explícitamente el texto en plural.
6. **Remediación:** introducir variantes singular/plural (o ICU) para `selectedCount`, `deleted`, `forbiddenNotice` y `foreignWarning`. Recomendación: **`DEFER`** a `P-05b` (copy).
7. **Estado:** ABIERTO.

#### A08 — `INFO` — evidencia y trazabilidad de proceso

1. **Problema:** el escenario `S29` escribe `IMP5-T04-dev-bootstrap.{json,txt}` en `ctx.recorder.evidence_dir` (`tests/e2e/battery.py:1722`); con `DOCLENZ_E2E_EVIDENCE_DIR=.../IMP10/evidence` esos dos archivos quedaron dentro de IMP10. Además, el paquete `P-05-IMP10-*.md` y los `IMP10-T0{1,2}-task.md` están sin versionar, y `STATE.md` aún dice «IMP10-T01 EN CURSO» / «Harness P-05-IMP8».
2. **Impacto:** trazabilidad y limpieza del árbol; no afecta al producto ni a la seguridad.
3. **Evidencia (`CORROBORATED`):** `git status --short` muestra `M STATE.md`, `?? docs/sdd/packages/P-05-IMP10-...md`, `?? reports/implementation/IMP10/IMP10-T0*-task.md`, `?? .pi/`; los dos archivos `IMP5-T04-*` están committed dentro de `IMP10/evidence`.
4. **Remediación:** renombrar la evidencia de S29 por el stem del Gate o documentar la excepción; actualizar `STATE.md` y commitear paquete/tasks al cierre. Recomendación: **`DEFER`** al cierre documental de `IMP10-T03`.
5. **Estado:** ABIERTO (proceso).

#### A09 — `INFO` — formato y clave i18n sin uso

1. **Problema:** `DocumentView.tsx:56` contiene `}type DetailWithHistory` en la misma línea y `:244` contiene `);    setSelectedPage(`; `viewer.receipt.reextracting` quedó definida en ES/EN pero ya no se usa (el botón mantiene «Re-extraer datos» y el texto vivo usa `reextractProgress`).
2. **Ubicación:** `frontend/src/features/viewer/DocumentView.tsx:56`, `:244`; `frontend/src/shared/i18n/dictionaries.ts:176,861`.
3. **Causa:** edición manual y sustitución del label del botón.
4. **Impacto:** solo legibilidad/mantenimiento; `eslint`/`tsc` pasan y no hay efecto funcional.
5. **Evidencia (`CORROBORATED`):** `IMP10-T02-*-static.txt` en 0; la clave no aparece en `frontend/src/**` fuera del diccionario.
6. **Remediación:** normalizar el formato y retirar la clave (o reutilizarla si se quiere restaurar el label de progreso en el botón). Recomendación: **`DEFER`** a `P-05b`.
7. **Estado:** ABIERTO.

---

## 4. Evaluación por foco

### Foco 1 — `CA-05` backend / `bulk-delete`

**Resultado: conforme, con A02.**

- **CSRF/Origin y cookie:** `require_cookie_write_origin(request, app_settings)` se invoca en `backend/app/modules/ingestion/routes.py:690`; `enforce_origin(..., required=True)` rechaza Origin ausente/forjado con `403 ORIGIN_NOT_ALLOWED` (`backend/app/core/dependencies.py:89-103`). La prueba con cookie `doclenz_session` cubre ausente, forjado y permitido (`tests/integration/ingestion/test_bulk_delete.py:180-208`).
- **Límites y dedup:** `BulkDeleteRequest.document_ids` exige 1..200 con `extra="forbid"` (`backend/app/modules/ingestion/schemas.py:201-206`); `unique_ids = list(dict.fromkeys(...))` preserva orden y elimina duplicados (`routes.py:691`). Tests: 200 aceptados, 0 y 201 → `422`; dedup `[ids[2], ids[0], ids[2]] → [ids[2], ids[0]]`.
- **RBAC por documento:** `admin` o `uploaded_by == user.id`; ajenos → `forbidden_ids`, inexistentes → `not_found_ids`, sin borrar (`routes.py:703-712`). Test mixto propio/ajeno/inexistente confirma que el ajeno y su archivo sobreviven.
- **Cascada y archivo físico:** `session.delete(document)` + commit único (`routes.py:714-723`); los `ondelete="CASCADE"` y las relaciones ORM de `Document`→`Receipt`/`pages`/`chunks` y `Receipt`→`items` están declarados (`backend/app/adapters/db/models.py:161-229`); SQLite activa `PRAGMA foreign_keys=ON` (`engine.py:28`). El borrado físico se hace después y tolera ausencias (`_delete_replaced_files`).
- **Atomicidad/rollback:** un fallo de commit hace `rollback` y devuelve `500 BULK_DELETE_FAILED`; la prueba confirma que la fila y el archivo permanecen.
- **Sin bypass:** el endpoint no acepta `review_status` ni owner; el RBAC se aplica por id; los ids vacíos se rechazan por validación; los duplicados se deduplican; la ruta `POST /bulk-delete` está declarada antes de `GET /{document_id}` y no se ve interceptada (prueba de detalle).
- **Residual (A02):** el borrado físico tolerante puede dejar huérfanos y cortar el resto del lote ante un error inesperado.

### Foco 2 — `SearchResult.can_delete`

**Resultado: conforme, con A04.**

- El cálculo replica la fórmula de `DocumentDetailResponse` (`routes.py:190`): `admin` o `uploaded_by == user.id` (`backend/app/modules/search/routes.py:107-108`). Coherente también con `canDeleteDocument` del frontend (`frontend/src/shared/domain/rbac.ts:24-33`).
- **Sin fuga:** solo se expone un booleano; `uploaded_by` ya era visible en Biblioteca/Detalle y los comprobantes son compartidos por diseño. Resultado sin documento: `document is None` → `false` para `user` y `true` para `admin` (sin excepción).
- **Pruebas:** 4 casos admin/user/ajeno/propio; la prueba de contrato exacto de `SearchResult` se actualizó con `can_delete`.
- **Residual (A04):** `default=True` y opcional en el contrato es fail-open para la UI; el backend sigue siendo la autoridad.

### Foco 3 — `CA-04` parser `_issuer_name`

**Resultado: conforme en los casos cubiertos, con A01.**

- Prioridad de etiqueta explícita conservada (`_ISSUER_NAME_LABEL`).
- Búsqueda hacia atrás desde el primer `RUC` con filtros de etiquetas, cabeceras de tabla, totales, direcciones con prefijo, títulos y ruido numérico; prioriza sufijo societario y, si no, la candidata más cercana (`receipts.py:449-490`).
- Fallback descendente solo si no hay candidata sobre el `RUC`; los 7 tests nuevos y los 30 focalizados pasan; el E2E `S66` valida el fixture de logo 2 líneas + eslogan y el `S34` existente sigue devolviendo `Inversiones Ñandú S.A.C.`.
- **Residual (A01):** dirección sin prefijo reconocido sobre el `RUC` puede ganar; además, una razón social con 4+ dígitos (`Grupo 2000 S.A.C.`) o un encabezado en una sola línea con `RUC` no se extraen (limitaciones de la heurística, no regresiones nuevas salvo el caso A01).

### Foco 4 — `CA-01` zoom

**Resultado: conforme.**

- Límites `50..300`, paso 25, reset `100` y deshabilitados en los extremos (`frontend/src/features/viewer/DocumentView.tsx:57-61`, `:376-380`, `:560-601`).
- Reset por documento y por página: efecto `[id, selectedPage]` (`DocumentView.tsx:262-265`) y reset general del documento (`:226`).
- Scroll interno: `.image-container { max-width:100%; overflow:auto }`, `.viewer-pages { min-width:0 }`, `viewer-zoom { flex-wrap:wrap }` (`frontend/src/styles.css:2440-2457`, `:978-980`, `:2418-2437`). `S64` mide `scrollWidth > clientWidth`, `overflowX: auto` y `overflow` global ≤ 0 en 1440×900 y 360×800, Claro/Oscuro y ES/EN.
- A11y: `role="group"` + `aria-label` traducido, `aria-live="polite"` en el nivel; botones nativos con `aria-label`. No rompe la columna derecha ni el visor (regresión E2E completa).

### Foco 5 — `CA-02` Editado / confirmar

**Resultado: conforme, con A05.**

- Badge y contador desde `is_manually_edited`: `ImportReviewView` hidrata `edited` desde el resumen local y desde el backend (`buildRows`, `mergeDetail`, `buildReloadedRow`), y `toSummary` persiste la marca; `Editados: N` se calcula sobre filas documento (`ImportReviewView.tsx:815-820`, `:997-1010`).
- Dos acciones desde `?from=import-review`: `Guardar en el lote` (`keep_draft=true`) y `Guardar y confirmar` (`keep_draft=false`) (`ReceiptEditor.tsx:571`, `:821-850`); el backend confirma solo con `not keep_draft` (`ingestion/routes.py:881-882`).
- Retiro del `sessionStorage`: `markBatchItemEdited` para draft y `removeBatchDocument` para confirmado; último pendiente → `/library` (`DocumentView.tsx:694-700`; `importReviewBatch.ts:44-104`).
- Consistencia draft/confirmed y duplicados: E2E `S65` verifica `review_status=draft` y `is_manually_edited=true` tras «Guardar en el lote», luego `confirmed`, retiro del lote y ausencia en `/import-review`; el diálogo «Cambios sin guardar» se conserva.
- **Residual (A05):** decisión de navegación basada solo en `imported_documents`.

### Foco 6 — `CA-03` Re-extraer

**Resultado: conforme.**

- Progreso 10 → 92 (paso 7, tope 92) → 100 con `flushSync` y `nextPaintFrame`, barra `<progress value max aria-valuenow/valuemin/valuemax>` y una única etiqueta viva (`ReceiptEditor.tsx:141-151`, `:425-465`, `:289-320`).
- Botón deshabilitado/`aria-busy` mientras procesa y re-habilitado al final; confirmación `Datos re-extraídos.` o error traducido; temporizador y `mountedRef` limpian al desmontar.
- Loop 1 (`5a035fa`) evitó que el refetch borrara la confirmación; loop 2 (`91be2c2`) conservó el modo edición por `editModeSyncKey = id|page|chunk` sin reabrir el formulario tras guardar. Las pruebas 20–26 y `S67` verifican los efectos, no solo la llamada.
- `S67` exige texto exacto, `aria-valuenow == value`, una sola barra/etiqueta y ausencia de duplicados; no se relajó la aserción.

### Foco 7 — `CA-05` UI de selección

**Resultado: conforme en funcionalidad, con A03/A06/A07.**

- **Biblioteca:** checkbox por fila, maestro que marca solo ids eliminables, `indeterminate` en selección parcial, checkbox ajeno deshabilitado con `title`/`aria-label` claro, barra con contador, eliminar con confirmación exacta, limpiar, limpieza al cambiar filtro/página y poda defensiva (`LibraryView.tsx:90-127`, `:276-292`, `:310-360`, `:387-416`).
- **Búsqueda:** checkbox por tarjeta agrupado por `document_id`, maestro, contador, «Ver seleccionados» con cola embebida (índice, anterior/siguiente, cita, sin perder la consulta), borrado solo de `can_delete !== false` con aviso de ajenos, limpieza al cambiar página o lanzar otra búsqueda (`SearchView.tsx:88-140`, `:186-316`, `:500-502`).
- **Confirmación:** `BulkDeleteDialog` con `role="alertdialog"`, `aria-modal`, foco atrapado, conteo exacto y error dentro del diálogo; `useBulkDeleteDocuments` invalida documentos, cuota, resumen y búsquedas (`BulkDeleteDialog.tsx:20-101`; `hooks.ts:341-401`).
- **E2E:** `S68` (Biblioteca, maestro, contador, limpiar, borrado, cuota, 404, ajeno deshabilitado) y `S69` (búsqueda real por token, cola 1 de 2 → 2 de 2 → 1 de 2, borrado, ajeno conservado) son reales y sin mocks de red.
- **Residuales:** A03 (sin 360/Claro-Oscuro para selección), A06 (maestro no-op/indeterminate sin prueba), A07 (pluralización).

### Foco 8 — Pruebas y calidad de aserciones

**Resultado: conforme, con las brechas A03/A06.**

- **Sin muletas:** no hay `page.route`, `context.route`, `force=True`, `.nth()` posicional ni `.only`/skip en los escenarios nuevos; la instrumentación de `S67` solo observa el DOM y envuelve `requestAnimationFrame` para muestrear el frame del 100 % (no sustituye la red ni el producto).
- **Aserciones no debilitadas:** las únicas modificaciones legacy son de etiqueta (`Guardar` → `Guardar en el lote`) y el test 8 del visor pasó de buscar «Re-extrayendo…» a exigir el `<progress>` y el texto vivo, es decir, más estricto. `S65` exige textos exactos, estado en API, `sessionStorage` limpio y navegación; `S67` exige valores monótonos, 100 final, una sola etiqueta y confirmación visible.
- **`S64`..`S69` miden de verdad:** `S64` mide zoom real y overflow; `S65` mide badge/confirmación y retiro del lote; `S66` mide el parser por API y el campo visible; `S67` mide progreso y confirmación; `S68`/`S69` miden selección, diálogo, borrado, 404, cuota y RBAC. Las brechas son de cobertura (360/tema para selección, `indeterminate`), no de autenticidad.
- **Loops CA-03:** los dos loops tienen RED real (fallo por comportamiento, no por compilación) y GREEN con prueba nueva (`imp10-t02-reextract-confirm`, `imp10-t02-editmode-refetch`); no son parches de aserción.

### Foco 9 — Contratos, seguridad e higiene

**Resultado: conforme.**

- **Contratos:** `export-contracts.py --check` → 0 drift; manifest con hashes válidos; `openapi-v1.json` con 36 `operationId` únicos; `schema.ts` incluye `BulkDeleteRequest/Response` y `can_delete`. La guardia 4/4 está evidenciada (`IMP10-T01-dev-contracts.txt`).
- **Seguridad:** cookie `HttpOnly` + CSRF `Origin`; RBAC por documento; límites 1..200; `extra="forbid"`; sin ruta nueva de administración; sin dependencias nuevas; sin LLM/Docker.
- **Higiene:** `ruff` 0, `mypy --strict` 0 (87), `check-hygiene` 0 (P4 = 0); sin rutas de host ni secretos en los 86 archivos del diff.
- **Proceso:** A08 (evidencia IMP5 dentro de IMP10, paquete/tasks sin versionar, `STATE.md` desfasado) y A09 (formato/clave i18n sin uso) son observaciones no bloqueantes.

---

## 5. Residuales y recomendaciones (sin `G-10`)

| ID | Recomendación | Destino propuesto |
|---|---|---|
| `A01` | `REMEDIATE`: excluir la dirección extraída de las candidatas y añadir TDD con dirección sin prefijo sobre el `RUC` | Antes de cerrar `P-05-IMP10` (o `P-05b` con decisión explícita) |
| `A02` | `REMEDIATE`: continuar el bucle ante errores inesperados, registrar huérfanos y permitir limpieza; o `DEFER` a `P-05b` | `P-05b` si el CTO lo difiere |
| `A03` | `REMEDIATE`: añadir 360×800/Claro-Oscuro al Gate de selección | `IMP10-T03` (Tester) / `P-05b` |
| `A04` | `DEFER`: `can_delete` requerido y/o `default=False`; conservar compatibilidad solo en el cliente | `P-05b` |
| `A05` | `DEFER`: conteo de pendientes por documentos e ítems; caso con `skipped/failed` | `P-05b` |
| `A06` | `DEFER`: deshabilitar maestro sin eliminables y probar `indeterminate` | `P-05b` |
| `A07` | `DEFER`: pluralización ES/EN | `P-05b` |
| `A08` | `DEFER`: renombrar evidencia de S29, commitear paquete/tasks y actualizar `STATE.md` | Cierre documental de `IMP10-T03` |
| `A09` | `DEFER`: formato y limpieza de clave i18n | `P-05b` |

**Ningún hallazgo se marca como `RIESGO ACEPTADO`.** Si Lino/CTO decide no corregir `A01`/`A02`/`A03` antes de `P-05b`, la aceptación debe quedar registrada con ID `G-10`; este reporte no la otorga.

---

## 6. Declaración final

- **CRITICAL:** **0**.
- **HIGH:** **0**.
- **MEDIUM:** **3** (`A01`, `A02`, `A03`).
- **LOW:** **4** (`A04`, `A05`, `A06`, `A07`).
- **INFO:** **2** (`A08`, `A09`).
- **Dictamen:** **`READY_WITH_CONCERNS`**.
- **Cobertura:** `SUFFICIENT` para el código/contratos del diff; `LIMITED` para la ejecución en vivo (revisada por evidencias, no reejecutada).
- **Condición de cierre recomendada:** corregir `A01` (o diferirlo con `G-10`), cubrir `A03` en el Gate de `IMP10-T03` y mantener `A02` en el inventario de `P-05b` con su impacto de cuota documentado. Sin `CRITICAL`/`HIGH`, el paquete cumple el criterio de salida de Auditor; la validación funcional y el Gate corresponden al Tester/Architect.

*Fin del reporte — `IMP10-T03-auditor.md` (append-only).*
