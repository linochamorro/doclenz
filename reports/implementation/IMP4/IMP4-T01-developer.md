# IMP4-T01 — Developer Report (DONE)

**Tarea:** `IMP4-T01` — Backend: Estado `draft`/`confirmed`, `/preview` visual y `confirm-batch`
**Bloque:** `P-05-IMP4` · **Criterios:** `CA-02`, `CA-03` · **Auditor PRE:** `READY_WITH_CONCERNS`
**Fecha:** `2026-11-26` · **Estado:** `DONE`

---

## 1. Resumen de cambios

Se implementaron todas las condiciones remediables del dictamen Auditor PRE para `IMP4-T01`:

### 1.1 Migración Alembic dual `documents.review_status`

- **Nueva revisión:** `backend/alembic/versions/d4e5f6a7b8c9_review_status_column.py`
  - Columna `review_status`: `String(16)`, NOT NULL, `server_default="confirmed"`
  - CHECK constraint: `review_status IN ('draft', 'confirmed')`
  - Compatible con SQLite (`batch_alter_table` + `copy_from` para modo offline) y PostgreSQL (`op.add_column` directo)
  - Índices existentes de `documents` se recrean en batch para evitar pérdida por recreación de tabla SQLite
- **Modelo:** `backend/app/adapters/db/models.py`
  - `Document.review_status: Mapped[str]` añadido a `__table_args__` CheckConstraint y columna mapeada
  - `created_at` / `updated_at` con `default=func.now()` + `server_default=func.now()` para inserts ORM sin valores de BD

### 1.2 Esquemas Pydantic

- `backend/app/modules/ingestion/schemas.py`
  - `DocumentSummaryResponse.review_status: Literal["draft", "confirmed"] = "confirmed"`
  - `DocumentDetailResponse.review_status: Literal["draft", "confirmed"] = "confirmed"`
  - `FolderImportRequest.as_draft: bool = False`

### 1.3 Ingestión con `review_status` / `as_draft`

- `POST /api/v1/documents`: campo de formulario opcional `review_status` (`"draft"` | `"confirmed"`, default `"confirmed"`); añadido al set de campos permitidos
- `POST /api/v1/documents/import-folder`: `as_draft` en `FolderImportRequest`; `run_folder_import` establece `review_status="draft"` cuando `as_draft=True`

### 1.4 Aislamiento de borradores `draft`

- `GET /api/v1/documents`: filtra `Document.review_status == "confirmed"`; expone `review_status` en el resumen
- `GET /api/v1/receipts/summary`: `build_summary` filtra conteos, totales y recibidos recientes por `Document.review_status == "confirmed"`
- `POST /api/v1/search`: `build_filters` recibe `review_status="confirmed"`; `SearchFilters.review_status` y `RetrievalCandidate.review_status` añadidos al dominio; `apply_filters` filtra por estado
- `POST /api/v1/query`: `_query_filters` pasa `review_status="confirmed"`; candidatos léxicos y semánticos filtrados por estado en BD
- `GET /api/v1/documents/{id}`, `GET /preview`, `PATCH /receipt`, `POST /reextract`, `DELETE`: operan sobre `draft` y `confirmed` (sin filtro de estado)
- `PATCH /api/v1/documents/{id}/receipt` con éxito → `document.review_status = "confirmed"` automático

### 1.5 Endpoint `POST /api/v1/documents/confirm-batch`

- Autenticado (`Depends(current_user)`), origen protegido (`require_cookie_write_origin`)
- Recibe `document_ids: list[str]`, confirma en una transacción única, ignora IDs no existentes
- Devuelve `{ confirmed: int, document_ids: list[str] }`

### 1.6 Endpoint `GET /api/v1/documents/{document_id}/preview`

- Parámetros: `page: int = Query(1, ge=1)`, `thumbnail: bool = Query(False)`
- Autenticado (`Depends(current_user)`)
- Imagen (`image/*`): devuelve la imagen; `thumbnail=True` → redimensionada con Pillow (máx. 240x240, PNG)
- PDF (`application/pdf`): valida `1 <= page <= len(pdf)` (404 fuera de rango; 422 para `page=0`); renderiza con PyMuPDF (dpi=144 normal; dpi=72 y máx 240px si `thumbnail=True`); `image/png` con `Content-Disposition: inline` y `X-Content-Type-Options: nosniff`
- Límites anti-DoS: `MAX_PDF_PAGES` reutilizado, `storage_rel_path` desde BD sin concatenar entrada de usuario

---

## 2. Pruebas TDD añadidas (19 pruebas, 100 % sintéticas)

### CA-02 — Aislamiento de `draft` (≥ 8 requeridas, 13 implementadas)

| Prueba | Archivo |
|---|---|
| `test_list_documents_excludes_draft_until_confirmed` | `tests/integration/ingestion/test_review_status.py` |
| `test_list_documents_includes_review_status_confirmed` | `tests/integration/ingestion/test_review_status.py` |
| `test_patch_receipt_confirms_draft_and_appears_in_list` | `tests/integration/ingestion/test_review_status.py` |
| `test_get_document_operates_on_draft` | `tests/integration/ingestion/test_review_status.py` |
| `test_delete_document_operates_on_draft` | `tests/integration/ingestion/test_review_status.py` |
| `test_receipts_summary_excludes_draft` | `tests/integration/ingestion/test_review_status.py` |
| `test_search_excludes_draft_until_confirmed` | `tests/integration/ingestion/test_review_status.py` |
| `test_search_returns_confirmed_after_patch_receipt` | `tests/integration/ingestion/test_review_status.py` |
| `test_query_excludes_draft` | `tests/integration/ingestion/test_review_status.py` |
| `test_confirm_batch_confirms_drafts_in_transaction` | `tests/integration/ingestion/test_review_status.py` |
| `test_confirm_batch_ignores_unknown_ids` | `tests/integration/ingestion/test_review_status.py` |
| `test_confirm_batch_requires_auth` | `tests/integration/ingestion/test_review_status.py` |
| `test_import_folder_as_draft_creates_draft_documents` | `tests/integration/ingestion/test_review_status.py` |

### CA-03 — Endpoint `/preview` (≥ 6 requeridas, 6 implementadas)

| Prueba | Archivo |
|---|---|
| `test_preview_image_returns_png` | `tests/integration/ingestion/test_preview.py` |
| `test_preview_image_thumbnail_resized` | `tests/integration/ingestion/test_preview.py` |
| `test_preview_pdf_returns_page` | `tests/integration/ingestion/test_preview.py` |
| `test_preview_pdf_thumbnail_smaller` | `tests/integration/ingestion/test_preview.py` |
| `test_preview_pdf_invalid_page_returns_404` | `tests/integration/ingestion/test_preview.py` |
| `test_preview_requires_authentication` | `tests/integration/ingestion/test_preview.py` |

### Ajuste de prueba existente

- `tests/unit/search/test_filters_and_pagination.py`: `RetrievalCandidate` ahora requiere `review_status`; el helper `candidate` lo incluye como `"confirmed"`.

---

## 3. Evidencias

| Archivo | Contenido |
|---|---|
| `reports/implementation/IMP4/evidence/IMP4-T01-ca02-ca03-tests.txt` | 19 pruebas CA-02/CA-03, todas PASSED |
| `reports/implementation/IMP4/evidence/IMP4-T01-full-suite-canonical.txt` | Suite completa orden canónico: 556 passed, 3 skipped, 0 failed |
| `reports/implementation/IMP4/evidence/IMP4-T01-full-suite-inverted.txt` | Suite completa orden invertido: 556 passed, 3 skipped, 0 failed |
| `reports/implementation/IMP4/evidence/IMP4-T01-quality-checks.txt` | ruff 0, mypy --strict 0, uv audit 0, check-hygiene 0 |

Todas las rutas en evidencias normalizadas a `<PROJECT_ROOT>` (P4 = 0). Nada en `%TEMP%`.

---

## 4. Calidad de código

| Herramienta | Resultado |
|---|---|
| `uv run ruff check .` (desde `backend/`) | 0 errores |
| `uv run mypy --strict` (desde `backend/`) | 0 errores, 82 archivos |
| `uv audit` (desde `backend/`) | 0 vulnerabilidades, 73 paquetes |
| `python tools/scripts/check-hygiene.py` | 0 findings (P4 = 0) |

---

## 5. Suite backend en ambos órdenes

| Orden | Resultado |
|---|---|
| Canónico (`unit → integration → evals`) | 556 passed, 3 skipped, 0 failed |
| Invertido (`evals → integration → unit`) | 556 passed, 3 skipped, 0 failed |

---

## 6. Archivos modificados y pruebas añadidas

### Archivos de producción modificados

1. `backend/alembic/versions/d4e5f6a7b8c9_review_status_column.py` (nueva migración)
2. `backend/app/adapters/db/models.py` — `Document.review_status` + CheckConstraint; `created_at`/`updated_at` con `default`
3. `backend/app/modules/ingestion/schemas.py` — `review_status` en respuestas, `as_draft` en `FolderImportRequest`
4. `backend/app/modules/ingestion/routes.py` — `review_status` en upload, filtro `confirmed` en listado, `PATCH /receipt` confirma, endpoints `/preview` y `/confirm-batch`
5. `backend/app/modules/ingestion/folder_import.py` — `as_draft` → `review_status="draft"`
6. `backend/app/modules/receipts/service.py` — `build_summary` filtra `confirmed`
7. `backend/app/modules/search/service.py` — SQL FTS5 y candidatos semánticos filtran `confirmed`; `build_filters` acepta `review_status`
8. `backend/app/modules/search/routes.py` — pasa `review_status="confirmed"`
9. `backend/app/domain/search.py` — `SearchFilters.review_status`, `RetrievalCandidate.review_status`, `apply_filters` filtra por estado
10. `backend/app/modules/search/query_service.py` — candidatos y `_query_filters` filtran `confirmed`

### Pruebas nuevas

11. `tests/integration/ingestion/test_review_status.py` (nuevo, 13 pruebas CA-02)
12. `tests/integration/ingestion/test_preview.py` (nuevo, 6 pruebas CA-03)

### Pruebas existentes ajustadas

13. `tests/unit/search/test_filters_and_pagination.py` — `review_status` en `RetrievalCandidate`

---

## 7. Estado de entrega

`DONE` — Todas las condiciones del Auditor PRE atendidas, 19 pruebas TDD verdes, suite completa en ambos órdenes en verde, calidad de código en 0, higiene 0. Listo para Auditor POST y verificación del Tester independiente.
