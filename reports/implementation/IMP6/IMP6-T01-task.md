# IMP6-T01 — Backend: import-batch, búsqueda estructurada, rango de montos y exportación Excel

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T01` · **Riesgo:** 3 (nuevo endpoint multipart, Excel y contratos)
- **Rol:** `Developer` (backend/contratos/tests) → `Auditor` y `Tester` en `IMP6-T03`.
- **Base:** HEAD `a9946a5` + paquete `docs/sdd/packages/P-05-IMP6-ux-search-folder-export.md` · **Fecha:** `2026-12-01` · **P4 = 0**.
- **Dependencia autorizada:** `openpyxl` (el paquete lo autoriza expresamente; no se añade ninguna otra).

---

## 1. Paso 0 — Verificación obligatoria

- **Contratos de rol:** `.agents/roles/{architect,developer,designer,tester,auditor}.md` existen y son legibles; cada rol mantiene su independencia.
- **Subagentes:** el harness invoca sesiones hijas reales (`Developer`, `Designer`, `Auditor`, `Tester`) sin suplantarlas. La ruta exacta se pasa solo en el prompt en memoria (`P4 = 0` en archivos).
- **Skills:** `.agents/skills/{browser-qa,impeccable,root-cause-diagnosis,security-audit,performance-review,ui-ux-pro-max}` presentes y expuestas.
- **Git:** base `a9946a5`; el único archivo nuevo es el paquete IMP6; `.pi/` no se versiona. `G-11` (no borrar `temporary/`) y `G-12` (no push) cerrados.

---

## 2. Alcance backend (`CA-02`, `CA-03`, `CA-04`, `CA-05`)

### 2.1 `CA-02` — `POST /api/v1/documents/import-batch`
- Multipart con múltiples archivos (`UploadFile` list), autenticado por cookie `HttpOnly` + `require_cookie_write_origin`.
- `as_draft=true`; reutilizar el pipeline de extracción/OCR/validación y la respuesta `ImportFolderSummary` (`imported`, `skipped`, `failed`, `imported_items`, `batch_id`/`document_ids`) para abrir `/import-review`.
- Límites: ≤200 archivos, ≤50 MB/archivo, ≤512 MB total; tipos PDF/PNG/JPG/JPEG/WEBP; mensajes claros por archivo no soportado/ilegible.
- Mantener `POST /import-folder` intacto para compatibilidad.

### 2.2 `CA-03` — Búsqueda estructurada
- Enriquecer `SearchResult` (y `Citation` si aplica) con bloque opcional `receipt` (`receipt_type`, `series`, `correlative`, `receipt_number`, `issue_date`, `issuer_ruc`, `issuer_name`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `currency`, `subtotal`, `tax_igv`, `total_amount`, `matched_items`).
- Priorizar el resumen estructurado (`SUMMARY_CHUNK_INDEX`) en léxico/semántico/híbrido y construir `snippet` limpio desde campos estructurados (no OCR crudo); el OCR queda solo para el visor.
- Al editar un comprobante (`PATCH /receipts`), el resumen y los embeddings deben reflejar los datos actualizados y la búsqueda debe encontrarlos.

### 2.3 `CA-04` — Rango de montos
- `amount_min: Decimal | None`, `amount_max: Decimal | None` en `SearchRequest`; aplicar sobre `receipts.total_amount` solo confirmed+Receipt.
- Validar negativos y `amount_min > amount_max` (422 claro), y `date_from > date_to`.
- Mantener `date_eq` opcional en backend aunque la UI lo retire.

### 2.4 `CA-05` — Exportación `.xlsx`
- Añadir `openpyxl` a `backend/pyproject.toml` con `uv lock` y `uv audit = 0`.
- `GET /api/v1/receipts/export.xlsx` autenticado por cookie, solo confirmed con `JOIN receipts`, filtros opcionales (`receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max`, `q`).
- Orden determinista: `receipt_type`, `issue_date DESC` (nulos al final), `issuer_name ASC`, `receipt_number ASC`.
- Dos hojas: **Comprobantes** e **Ítems** con las columnas del paquete, cabecera estilizada, `freeze_panes="A2"`, autofiltro, formatos `#,##0.00`/`#,##0.###` y anchos legibles.
- **Formula Injection:** sanitizar cadenas que empiecen por `=`, `+`, `-`, `@`, `\t`, `\r` (prefijo seguro) en todas las celdas de texto.
- Headers `Content-Type` XLSX, `Content-Disposition: attachment; filename="doclenz-comprobantes-YYYY-MM-DD.xlsx"`, `X-Content-Type-Options: nosniff`.

### 2.5 Contratos
- Regenerar `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json`; `export-contracts.py --check = 0`, 0 `operationId` duplicado, guardia 4/4.

---

## 3. TDD y pruebas
- RED → GREEN → REFACTOR en `tests/unit/`/`tests/integration/`.
- Cubrir: import-batch (éxito, límites, tipos, vacío, CSRF, as_draft), búsqueda estructurada (edición reflejada, snippet limpio, no OCR), amount_min/max (rangos, invertido, negativo), export.xlsx (libro válido leído con openpyxl, 2 hojas, orden, formatos, formula injection neutralizada, 401/403), contratos.
- Suite backend canónica e invertida `0 failed`; `ruff` 0; `mypy --strict` 0; `check-hygiene = 0`.

---

## 4. Propiedad y límites
`Developer`: `backend/app/modules/ingestion/`, `backend/app/modules/search/`, `backend/app/modules/receipts/`, `backend/app/domain/`, `backend/pyproject.toml`, `backend/uv.lock` (solo openpyxl), `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (regenerado), `tests/unit/`, `tests/integration/`.

Prohibido: `frontend/src/**` salvo `schema.ts`; `tests/e2e/`; `docs/images/`; `STATE.md`; `docs/sdd/tasks.md`; `temporary/` (G-11); `git push` (G-12); otras dependencias (G-8); Docker (G-7); LLM reales (G-5); `%TEMP%`; datos reales; `IMP/`/`IMP2/`.
