# IMP6-T01 — Developer: backend import-batch, búsqueda estructurada, rango de montos y exportación Excel

- **Estado:** `DONE_WITH_CONCERNS` (1 hallazgo de higiene externo en `STATE.md`, fuera de propiedad)
- **Rol:** `Developer` · **Fase:** `P-05-IMP6` · **Tarea:** `IMP6-T01` · **Riesgo:** 3
- **Base:** `HEAD a9946a5` · **Fecha:** `2026-12-01`
- **Dependencia nueva:** `openpyxl>=3.1.5` (+ `et-xmlfile==2.0.0` transitiva), autorizada por el paquete.

---

## 1. Resumen de cambios por criterio

### CA-02 — `POST /api/v1/documents/import-batch`

- `backend/app/modules/ingestion/folder_import.py`
  - `BATCH_EXTENSIONS` (L236): PDF/PNG/JPG/JPEG/WEBP exclusivamente.
  - `StagedUpload` (L239) y `_BatchProcessor` (L249): el pipeline de validación, OCR, extracción, deduplicación, cuota y persistencia de `run_folder_import` se extrajo a un procesador compartido; `run_folder_import` (L462) y `run_staged_import` (L490) reutilizan exactamente la misma lógica (sin duplicación).
  - `run_staged_import` fuerza `draft`, aplica ≤200 archivos y ≤512 MB por lote, y reporta `skipped`/`failed` por archivo.
- `backend/app/modules/ingestion/multipart.py`
  - Parser multipart confinado generalizado: `max_files`, `max_total_bytes`, `FileBatchTooLarge`; escribe siempre en `.incoming` del almacenamiento (nunca `%TEMP%`).
- `backend/app/modules/ingestion/routes.py`
  - `import_batch` (L487): cookie `HttpOnly` + `require_cookie_write_origin`, contenido multipart obligatorio, campos `files`/`file`/`as_draft`, cierre/flush de temporales, ejecución del pipeline en `run_in_threadpool`, limpieza y liberación de reserva en `finally`.
  - `_vectorize_upload_chunks` (L123) calcula chunks OCR y resumen en una sola llamada al adaptador, fuera del event loop.
- `backend/app/modules/ingestion/schemas.py`
  - `ImportBatchResponse`: `imported`, `total_found`, `imported_documents`, `skipped`, `failed`, `imported_items`, `batch_id`, `document_ids`.
- `POST /import-folder` permanece intacto y cubierto por su suite existente.

### CA-03 — Búsqueda estructurada

- `backend/app/domain/search.py`
  - `SearchFilters.amount_min/amount_max`, `RetrievalCandidate.total_amount/match_text` y aplicación AND de montos y frase sobre texto estructurado.
- `backend/app/modules/search/service.py`
  - `build_filters` (L96) valida montos/fechas; `_filter_only_candidates` (L249) permite buscar solo con filtros y texto vacío; `_semantic_candidates` (L373) incluye el `SUMMARY_CHUNK_INDEX` y prioriza su similitud por documento; el recall léxico emite primero las coincidencias exclusivas del resumen y conserva las citas en chunks OCR reales.
- `backend/app/modules/search/structured.py` (nuevo)
  - `build_search_receipt` (L63) construye el bloque `receipt` con cabecera editada e `matched_items`; `clean_snippet` (L132) arma el snippet desde campos estructurados y solo añade un extracto OCR acotado cuando el término no existe en los datos del comprobante (preserva citas verificables).
- `backend/app/modules/search/routes.py`
  - Enriquece cada `SearchResult` con `receipt` y `snippet` limpio.
- `backend/app/modules/receipts/service.py`
  - `_upsert_summary_chunk` ahora vectoriza/re-vectoriza el resumen; `PATCH /documents/{id}/receipt` pasa el adaptador y la búsqueda encuentra RUC, emisor, ítem y monto editados.
- `backend/app/modules/search/schemas.py`
  - `SearchReceipt`, `SearchReceiptItem`, `SearchResult.receipt`.

### CA-04 — Rango de montos

- `SearchRequest.amount_min/amount_max` (`Decimal | None`).
- Aplicados sobre `receipts.total_amount` solo en documentos `confirmed` con `Receipt`.
- Códigos 422 claros: `INVALID_AMOUNT` (negativo/no numérico), `INVALID_AMOUNT_RANGE`, `INVALID_DATE_RANGE`; `date_eq` se conserva.
- Búsqueda con texto vacío + filtro activo soportada en backend.

### CA-05 — `GET /api/v1/receipts/export.xlsx`

- `backend/app/modules/receipts/export.py` (nuevo)
  - `query_receipts` (L129): `JOIN receipts`, solo `confirmed`, filtros tipo/fechas/montos/`q` (cabecera + ítems).
  - Orden: `receipt_type`, `issue_date DESC` con nulos al final, `issuer_name`, `receipt_number`.
  - `build_workbook` (L203): hojas **Comprobantes** e **Ítems** con las columnas del paquete, cabecera estilizada, `freeze_panes="A2"`, autofiltro, anchos, `#,##0.00` y `#,##0.###`.
  - `sanitize_text` (L90): prefijo `'` para cadenas que empiezan por `=`, `+`, `-`, `@`, `\t` o `\r` en todas las celdas de texto.
- `backend/app/modules/receipts/routes.py`
  - `export_receipts_xlsx` (L71): cookie/rol vía `current_user`, validación de filtros, `Content-Type` XLSX, `Content-Disposition: attachment; filename="doclenz-comprobantes-YYYY-MM-DD.xlsx"` y `X-Content-Type-Options: nosniff`.

### Contratos

- Regenerados `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json` con `tools/scripts/export-contracts.py`.
- `--check = 0`, guardia SHA-256 `4/4`, 0 `operationId` duplicados (nuevos: `import_batch_api_v1_documents_import_batch_post`, `export_receipts_xlsx_api_v1_receipts_export_xlsx_get`).

---

## 2. TDD RED → GREEN → REFACTOR

| Etapa | Evidencia | Resultado |
|---|---|---|
| RED inicial (import-batch, búsqueda, contratos) | `IMP6-T01-dev-red.txt` | **22 failed** reales (rutas inexistentes, DTO sin `receipt`, filtros ausentes) |
| RED exportación | `IMP6-T01-dev-red-export.txt` | **8 failed** reales (`404` en `/api/v1/receipts/export.xlsx`) |
| GREEN focalizado ingesta | `IMP6-T01-dev-focused-ingestion.txt` | **370 passed / 2 skipped / 0 failed** |
| GREEN focalizado búsqueda/contratos | `IMP6-T01-dev-focused-search.txt` | **126 passed / 0 failed** |
| GREEN contratos y guardia | `IMP6-T01-dev-contracts.txt` | **18 passed / 0 failed** |
| Suite canónica | `IMP6-T01-dev-suite-canonical.txt` | **661 passed / 3 skipped / 0 failed** (291.52 s) |
| Suite invertida | `IMP6-T01-dev-suite-inverted.txt` | **661 passed / 3 skipped / 0 failed** (296.03 s) |

Conteo: **35 pruebas nuevas** (`626 → 661`), desglose por criterio:
`CA-02` 11 · `CA-03` 10 · `CA-04` (incluido en búsqueda) · `CA-05` 9 · contratos 5.
Los 3 `skipped` son preexistentes (2 symlinks Windows + 1 PostgreSQL CI).

Pruebas modificadas por el nuevo contrato de comportamiento:
- `tests/integration/search/test_search_api.py`: DTO incluye `receipt`.
- `tests/integration/search/test_search_citation_consistency.py`: el recall de cabecera exige snippet estructurado limpio.
- `tests/integration/ingestion/test_embeddings_ingestion.py`: el resumen ahora se vectoriza (una vez por documento) también tras `PATCH`.

---

## 3. Verificación estática y dependencias

| Check | Comando | Resultado | Evidencia |
|---|---|---|---|
| Ruff (backend completo) | `cd backend; uv run ruff check .` | **All checks passed** | `IMP6-T01-dev-static.txt` |
| Mypy strict | `cd backend; uv run mypy --strict app` | **86 archivos, 0 issues** | `IMP6-T01-dev-static.txt` |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | **sincronizados y hashes válidos** | `IMP6-T01-dev-static.txt` |
| TypeScript | `pnpm --dir frontend typecheck` | **0 errores** | ejecución en sesión |
| Auditoría de dependencias | `cd backend; uv audit` | **74 paquetes, 0 vulnerabilidades** | `IMP6-T01-dev-audit.txt` |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **1 finding externo** (`STATE.md`), ver §5 | `IMP6-T01-dev-hygiene.txt` |

`openpyxl` quedó fijado en `backend/pyproject.toml` y `backend/uv.lock` como única dependencia directa nueva.

---

## 4. Archivos tocados

Backend: `domain/search.py`, `modules/ingestion/{folder_import,multipart,routes,schemas}.py`, `modules/receipts/{routes,service}.py`, `modules/receipts/export.py`, `modules/search/{routes,schemas,service,structured}.py`, `pyproject.toml`, `uv.lock`.

Contratos: `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (solo regenerado).

Tests: 4 archivos nuevos y 4 ajustados (ver §2). No se tocó `tests/e2e/`, `docs/images/`, `frontend/src/**` (salvo `schema.ts`), `temporary/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/` ni `IMP2/`.

---

## 5. Riesgos y observaciones

1. **`DEV-IMP6-T01-01` — higiene externa (bloqueante para el gate global):** `check-hygiene.py` reporta **1 finding en `STATE.md`** (línea 15) por documentar el endpoint de lote **sin el prefijo `api/v1`**, texto introducido por la actualización del Architect en el árbol de trabajo. Todos los archivos de esta tarea dan **0 findings**. No se editó `STATE.md` por prohibición expresa; debe corregirse a la ruta completa `/api/v1/documents/import-batch` antes del cierre de fase.
2. **`DEV-IMP6-T01-02` — embeddings previos:** los documentos antiguos tienen el chunk de resumen sin vector; el recall léxico del resumen ya funciona y el semántico se completará con el backfill previsto para `P-05b`.
3. **`DEV-IMP6-T01-03` — snippet y citas:** el `snippet` es estructurado; solo cuando el término no aparece en los campos del comprobante se añade un extracto OCR acotado (máx. 180 caracteres) para no romper la verificabilidad de la cita ni el escenario E2E S45. La tarjeta de `/search` (IMP6-T02) debe renderizar el bloque `receipt`.
4. **`DEV-IMP6-T01-04` — límites de lote:** archivo >50 MB o lote >512 MB se rechazan a nivel de request (`413`); extensión no soportada o comprobante ilegible se reportan por archivo (`skipped`/`failed`), sin abortar el lote.
5. **`DEV-IMP6-T01-05` — `/query` intacto:** las citas de consulta siguen usando el snippet OCR verificable; el enriquecimiento estructurado se limita a `POST /search` según `CA-03`.
6. **Tooling preexistente:** al mezclar `tests/unit` + `tests/integration/ingestion` + `tests/integration/search` en una sola invocación focalizada se reproduce la colisión de `conftest.py` ya conocida (`OBS-02`); las corridas focalizadas se hicieron por directorio y la suite canónica/invertida completa no tiene el problema.
