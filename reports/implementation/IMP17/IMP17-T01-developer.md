# IMP17-T01 — Developer: filtro de fechas COALESCE, sync `document_date` y `page_size` 1000

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T01` · **Riesgo:** 3
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `ecd8521` (producto `9eeb637`) · **Fecha:** `2026-12-11` · **P4 = 0**
- **Alcance:** `backend/app/modules/search/service.py`, `backend/app/domain/search.py`, `backend/app/modules/search/schemas.py`, `backend/app/modules/ingestion/routes.py`, `backend/app/modules/ingestion/schemas.py`, `backend/app/modules/receipts/export.py`, `backend/app/modules/receipts/schemas.py`, `backend/app/modules/receipts/routes.py`, `tests/integration/search/test_imp17_*`, `tests/integration/ingestion/test_imp17_*`, `tests/integration/ingestion/test_imp12_*`, `tests/integration/ingestion/test_bulk_delete.py`, `tests/unit/search/test_filters_and_pagination.py`, contratos generados (`docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts`, `docs/architecture/contracts-manifest.json`), este reporte y las evidencias `IMP17-T01-*` / `IMP17-T01-loop1-*` / `IMP17-T01-loop2-*`.
- **Fuera de alcance:** `frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `tests/frontend/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` y `temporary/` (`G-11`). Sin commit ni `git push`. Sin autoaprobación.
- **Estado:** `DONE` (Loop 2) bajo TDD RED → GREEN.

## 1. `CA-07` — fecha efectiva del comprobante

**Causa raíz:** la recuperación y los filtros usaban `documents.document_date` (léxico,
recall de resumen y semántico) o solo `receipts.issue_date` (camino de solo filtros). Un
comprobante con `document_date = None` o desfasado respecto a `issue_date` quedaba excluido
silenciosamente al buscar con texto + rango de fechas.

**Corrección aplicada (`backend/app/modules/search/service.py`):**

| Camino | Antes | Ahora |
|---|---|---|
| `_LEXICAL_SQL` | `d.document_date` | `COALESCE(r.issue_date, d.document_date) AS document_date` |
| `_SUMMARY_RECALL_SQL` | `d.document_date` | `COALESCE(r.issue_date, d.document_date) AS document_date` |
| `_semantic_candidates` | `document.document_date` | `Receipt.issue_date` con fallback a `document.document_date` |
| `_filter_only_candidates` | `Receipt.issue_date` en `date_eq/from/to` | `func.coalesce(Receipt.issue_date, Document.document_date)` en filtros y orden |
| Candidato de solo filtros | `document.document_date` | `receipt.issue_date or document.document_date` |

Con esto la fecha efectiva es la de emisión y la del documento es solo respaldo, en los tres
modos de recuperación (léxico, semántico e híbrido) y en el camino sin texto.

**Sincronización `receipts/service.py` (revisión, sin cambios necesarios):** los tres caminos
ya escriben `document.document_date = receipt.issue_date`:

- Ingesta: `persist_receipt` (`document.document_date = data.issue_date`).
- Edición: `apply_receipt_patch` (`document.document_date = payload.issue_date`).
- Re-extracción: `overwrite_receipt` (`document.document_date = data.issue_date`).

Además, la ingesta por carpeta reutiliza `persist_receipt`, por lo que también queda cubierta.
Se añadieron pruebas de regresión de los tres caminos. El endpoint legacy `PATCH /fields`
(edición de metadatos del documento) no forma parte de los caminos de fecha de emisión y no se
modificó.

## 2. `CA-06` backend — tope de `page_size` 1000

| Archivo | Cambio | Default |
|---|---|---|
| `backend/app/modules/ingestion/routes.py` | `Query(ge=1, le=1000)` | `50` (sin cambio) |
| `backend/app/modules/search/schemas.py` | `Field(default=20, ge=1, le=1000)` | `20` (sin cambio) |
| `backend/app/domain/search.py` | `MAX_PAGE_SIZE = 1000` y mensaje `between 1 and 1000` | — |

`1000` se acepta; `1001` responde `422` en ambos endpoints; los defaults se conservan.

## 3. Contratos regenerados

`tools/scripts/export-contracts.py` reescribió los tres artefactos. El diff de OpenAPI contiene
solo `maximum: 200 → 1000` en `SearchRequest.page_size` y en el `page_size` de
`GET /api/v1/documents`; no hay rutas ni `operationId` nuevos. Verificación:

- `export-contracts.py --check`: `0 drift`.
- `tests/unit/test_contract_guard.py`: **4/4** (dentro de `8 passed` con consistencia de rutas).
- `operationId`: **42/42 únicos**.

## 4. TDD RED → GREEN

- **RED real (evidencia `IMP17-T01-red.txt`):** `10 failed, 2 passed` en búsqueda (9 de fechas
  por comportamiento y `page_size=1000` con `422`), y `2 failed, 13 passed` en ingesta/dominio
  (`GET /documents` 1000 con `422` y `paginate(..., 1000)` con `ValueError`).
- **GREEN focalizado (evidencia `IMP17-T01-green.txt`):** `12 passed` (búsqueda) y `15 passed`
  (ingesta, sincronización y unitarios de paginación).
- **Pruebas nuevas (19):**
  - `tests/integration/search/test_imp17_date_filter.py` (9): texto + rango en léxico,
    semántico e híbrido con `document_date` ausente y desfasado; `date_eq`; solo filtros con
    `issue_date` o fallback a `document_date`; solo filtros por rango.
  - `tests/integration/search/test_imp17_page_size.py` (3): 1000 aceptado, 1001 → 422,
    default 20.
  - `tests/integration/ingestion/test_imp17_documents_page_size.py` (3): 1000 aceptado,
    1001 → 422, default 50.
  - `tests/integration/ingestion/test_imp17_document_date_sync.py` (3): ingesta, `PATCH` y
    re-extracción dejan `document_date == issue_date` en base de datos.
  - `tests/unit/search/test_filters_and_pagination.py` (+1): `paginate(page_size=1000)`
    aceptado; el rechazo existente se movió de 201 a 1001.

## 5. Suites y verificaciones

Desglose aritmético: línea base `P-05-IMP16` **914** + **19** pruebas nuevas = **933 passing**;
los **3 skipped** son preexistentes.

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Integración completa | **377 passed, 1 skipped, 0 failed** | `IMP17-T01-backend.txt` |
| Backend canónico (`unit`, `integration`, `evals`) | **933 passed, 3 skipped, 0 failed** | `IMP17-T01-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **933 passed, 3 skipped, 0 failed** | `IMP17-T01-backend.txt` |
| `ruff check` (backend) | 0 | `IMP17-T01-quality.txt` |
| `mypy --strict` (backend) | 0 en 92 archivos | `IMP17-T01-quality.txt` |
| `export-contracts.py --check` | 0 drift | `IMP17-T01-quality.txt` |
| Guardia de contratos | 4/4 | `IMP17-T01-quality.txt` |
| `operationId` únicos | 42/42 | `IMP17-T01-quality.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP17-T01-quality.txt` |

## 6. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `CA-07` | MEDIA (defecto funcional) | Un comprobante con `issue_date=2026-06-16` y `document_date=None`/desfasado no aparecía con texto + rango `2026-01-01..2026-07-31` (ni en `date_eq`). | Léxico, recall de resumen y semántico filtraban por `documents.document_date`; el camino de solo filtros usaba solo `receipts.issue_date` y el candidato conservaba la fecha del documento. | `COALESCE(receipt.issue_date, document.document_date)` en SQL léxico/resumen, `issue_date` con fallback en semántico, `func.coalesce` en filtros/orden y fecha efectiva en el candidato de solo filtros. | `test_imp17_date_filter.py` (9) y `test_imp17_document_date_sync.py` (3). | `IMP17-T01-red.txt`, `IMP17-T01-green.txt`, `IMP17-T01-backend.txt` |

Sin bloqueos, sin `NEEDS_CONTEXT` y sin riesgos residuales propios de esta tarea.

## 7. Límites y handoff (sin autoaprobación)

- Solo se tocó backend y `tests/`; `frontend/` únicamente en el `schema.ts` generado. No se
  tocaron `tests/e2e/`, `tests/frontend/`, `STATE.md`, `docs/sdd/tasks.md` ni `docs/images/`.
- `temporary/` permanece intacto (`G-11`); no se ejecutó ningún `Remove-Item` sobre él.
- Sin commit ni `git push` (`G-6`/`G-12`). Sin Docker ni LLM reales; 0 datos reales.
- **Nota de árbol compartido:** durante esta sesión otro subagente de `IMP17-T02` modificó
  `tests/frontend/imp16-t01-login-split.test.tsx` y creó `tests/frontend/imp17-t02-*`, además de
  sus evidencias `IMP17-T02-*`. No son cambios de esta tarea y no se tocaron.
- La conformidad de `IMP17-T01` corresponde al Tester/Auditor/CTO. No me autoapruebo.

## 8. Evidencias

En `reports/implementation/IMP17/evidence/`:

- `IMP17-T01-red.txt` — RED focalizado (`10 failed, 2 passed` + `2 failed, 13 passed`).
- `IMP17-T01-green.txt` — GREEN focalizado (`12 passed` + `15 passed`).
- `IMP17-T01-backend.txt` — integración, canónico e invertido (`933 passed, 3 skipped`).
- `IMP17-T01-quality.txt` — `ruff`, `mypy --strict`, contratos (0 drift, guardia 4/4, 42
  `operationId`) y `check-hygiene.py = 0`.

## 9. Addendum Loop 1 — `M01` (7 campos obligatorios, append-only)

`M01` (Auditor/Tester): con «Ver todos» la Biblioteca/Búsqueda carga hasta 1000 filas, pero
exportar, editar o borrar la selección completa seguía limitado a 200; con 256/211 seleccionados
la UI recibía `422`.

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `M01` | MEDIA | «Ver todos» carga 1000, pero export/bulk-update/bulk-delete rechazaban selecciones > 200 (`422`): export con `TOO_MANY_DOCUMENT_IDS`, bulk-update/bulk-delete por `max_length=200` de Pydantic. | El tope de `page_size` se subió a 1000 (`IMP17-T01`) sin alinear los tres topes de selección: `MAX_EXPORT_DOCUMENT_IDS = 200`, `BulkUpdateRequest.document_ids` y `BulkDeleteRequest.document_ids` en 200. | `MAX_EXPORT_DOCUMENT_IDS = 1000`; `BulkUpdateRequest.document_ids` y `BulkDeleteRequest.document_ids` con `max_length=1000` (descripciones 1..1000). Se conserva el rechazo >1000 (`422` / `TOO_MANY_DOCUMENT_IDS`), defaults, deduplicación, RBAC y CSRF. `ConfirmBatchRequest`/`replace_pairs` y `DuplicateCheckRequest` quedan en 200: no los usa el flujo «Ver todos». Contratos regenerados. | `test_imp17_loop1_bulk_limits.py` (6: 256 en export/update/delete y 1001 rechazado en los tres); límites existentes actualizados a 1000/1001 en `test_imp12_export_document_ids.py`, `test_imp12_bulk_update.py` y `test_bulk_delete.py`. | `IMP17-T01-loop1-red.txt`, `IMP17-T01-loop1-green.txt`, `IMP17-T01-loop1-backend.txt`, `IMP17-T01-loop1-quality.txt` |

**Decisión sobre `ConfirmBatchRequest`/`replace_pairs`:** no se modifican. El selector «Ver
todos» solo dispara exportación, `bulk-update` y `bulk-delete`; `confirm-batch` pertenece al
flujo de revisión de lote y `replace_pairs` al reemplazo de duplicados, no a la selección de
Biblioteca/Búsqueda. Sus topes de 200 y sus pruebas (`test_confirm_batch_validation.py`,
`test_duplicate_detection_api.py`) permanecen intactos.

**Verificación del loop:**

| Comprobación | Resultado | Evidencia |
|---|---|---|
| RED focalizado | 4 failed, 25 passed | `IMP17-T01-loop1-red.txt` |
| GREEN focalizado | 29 passed | `IMP17-T01-loop1-green.txt` |
| Backend canónico | 939 passed, 3 skipped | `IMP17-T01-loop1-backend.txt` |
| Backend invertido | 939 passed, 3 skipped | `IMP17-T01-loop1-backend.txt` |
| `ruff` / `mypy --strict` | 0 / 0 (92 archivos) | `IMP17-T01-loop1-quality.txt` |
| Contratos | 0 drift, guardia 4/4, 42/42 `operationId` | `IMP17-T01-loop1-quality.txt` |
| `check-hygiene.py` | 0 findings (P4 = 0) | `IMP17-T01-loop1-quality.txt` |

Desglose aritmético: 933 passing del cierre anterior + 6 pruebas nuevas = **939 passing**; los
3 skipped son preexistentes. Sin `frontend/` tocado, sin `tests/e2e/`, sin commit/push y con
`temporary/` intacto. No me autoapruebo: la conformidad del loop corresponde al Auditor/Tester/CTO.

## 10. Addendum Loop 2 — `M01-R` (7 campos obligatorios, append-only)

`M01-R` (Auditor): exportar 1000 ids mediante `GET /api/v1/receipts/export.xlsx?document_ids=...`
supera el límite práctico de cabecera/URL HTTP (~16 KB). `bulk-update` y `bulk-delete` usan POST
JSON y sí soportan 1000.

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `M01-R` | MEDIUM | Con «Ver todos» y 1000 seleccionados, el export por GET podía fallar por URL/cabecera demasiado larga; solo existía export por query string. | La exportación de selección se resolvía únicamente con `GET /api/v1/receipts/export.xlsx` y `document_ids` en la query (1000 UUID ≈ 37 KB de URL), sin alternativa en el cuerpo. | Nuevo `ExportSelectionRequest` (`document_ids` 1..1000, `extra="forbid"`) y `POST /api/v1/receipts/export.xlsx` con auth, `require_cookie_write_origin`, `normalize_document_ids`, `query_receipts(document_ids=...)` y `build_workbook`; respuesta binaria idéntica al GET (`nosniff` + `Content-Disposition`). El GET se conserva para export global y selecciones cortas. Contratos regenerados. | `test_imp17_loop2_export_post.py` (6: 256 y 1000 UUID → 200 y solo esas filas; 1001 → 422; sin auth → 401; sin Origin → 403; GET intacto). | `IMP17-T01-loop2-red.txt`, `IMP17-T01-loop2-green.txt`, `IMP17-T01-loop2-backend.txt`, `IMP17-T01-loop2-quality.txt` |

**Diseño:** se extrajo `_xlsx_response` y `_EXPORT_RESPONSES` para que GET y POST compartan
exactamente las mismas cabeceras y el mismo `response_class=Response`; el GET no cambia de
comportamiento (filtros, export global y `document_ids` por query siguen igual). El POST no acepta
filtros adicionales: su contrato es una selección explícita de ids.

**Verificación del loop:**

| Comprobación | Resultado | Evidencia |
|---|---|---|
| RED focalizado | 6 failed, 0 passed (5 por POST inexistente + 1 aserción de orden del test) | `IMP17-T01-loop2-red.txt` |
| GREEN focalizado | 18 passed | `IMP17-T01-loop2-green.txt` |
| Backend canónico | 945 passed, 3 skipped | `IMP17-T01-loop2-backend.txt` |
| Backend invertido | 945 passed, 3 skipped | `IMP17-T01-loop2-backend.txt` |
| `ruff` / `mypy --strict` | 0 / 0 (92 archivos) | `IMP17-T01-loop2-quality.txt` |
| Contratos | 0 drift, guardia 4/4, 43/43 `operationId` | `IMP17-T01-loop2-quality.txt` |
| `check-hygiene.py` | 0 findings (P4 = 0) | `IMP17-T01-loop2-quality.txt` |

Desglose aritmético: 939 passing del Loop 1 + 6 pruebas nuevas = **945 passing**; los 3 skipped
son preexistentes. Sin `frontend/` tocado (solo `schema.ts` generado), sin `tests/e2e/`, sin
commit/push y con `temporary/` intacto. No me autoapruebo: la conformidad del loop corresponde al
Auditor/Tester/CTO.


