# IMP19-T01 — Backend + contratos (`P-05-IMP19`)

- **Paquete:** `docs/sdd/packages/P-05-IMP19-login-copy-progress-dates-sort-backups.md`
- **Riesgo:** 3 · **Base:** `fb4eb68` · **Fecha:** `2026-12-12`
- **Actor:** Developer · **Ámbito exclusivo:** `backend/`, `tests/` (backend), `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` (generado).

## Criterios a cargo

### `CA-02` — `POST /api/v1/documents/import-folder/stream`
- Conservar `POST /api/v1/documents/import-folder` 100 % retrocompatible.
- Nuevo endpoint NDJSON con `operation_id` único (`import_folder_stream`):
  - Misma seguridad que `import-folder`: `current_user`, `require_cookie_write_origin`, `_load_system_settings`, `_storage_adapter`, `resolve_import_root`, cuotas, límites (200 archivos / 50 MB por archivo / 512 MB por lote / profundidad 5) y lectura `O_NOFOLLOW` (`_read_confined`).
  - Errores previos al stream: mismos códigos/estado que `import-folder` (403 `SYMLINK_ESCAPE|PROTECTED_PATH|PATH_OUTSIDE_ALLOWED_ROOT`; 422 resto; 413 cuota; 503 storage).
  - `StreamingResponse` con `media_type="application/x-ndjson"` y headers `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
  - Líneas NDJSON puras, sin rutas ni `str(exc)`:
    - `{"type":"progress","processed":0,"total":N,"current_name":"<safe_name_1 o \"\">"}`
    - tras cada archivo `i`: `{"type":"progress","processed":i,"total":N,"current_name":"<safe_name_siguiente o \"\">"}`
    - final: `{"type":"complete","summary": <FolderImportResponse JSON>}`
    - error inesperado: `{"type":"error","code":"IMPORT_STREAM_FAILED"}`.
  - **Crítico:** FastAPI cierra las dependencias `yield` antes de enviar el cuerpo del `StreamingResponse`. El generador debe abrir su propia sesión con `request.app.state.session_factory` (y revalidar el `User` por id) en lugar de usar la sesión del request. Reutilizar `_BatchProcessor`, `enumerate_candidates`, `_batch_storage` de `folder_import.py`; no duplicar OCR ni reglas.
  - Una prueba con `TestClient` demuestra ≥2 `progress` + `complete`, total correcto, ausencia de rutas del host y persistencia real; otra prueba cubre error previo 403/422 sin abrir stream.

### `CA-04` — Orden de Biblioteca
- En `list_documents` (`backend/app/modules/ingestion/routes.py`):
  `effective = func.coalesce(Receipt.issue_date, Document.document_date)`; `ORDER BY case((effective.is_(None),1), else_=0).asc(), effective.desc(), Document.created_at.desc(), Document.id.desc()`.
- Portable SQLite/PostgreSQL (sin funciones de motor). Pruebas de orden: fechas distintas, `issue_date` NULL con `document_date`, ambos NULL al final, desempate estable y paginación.

### `CA-03` — Fechas en Excel
- `backend/app/modules/receipts/export.py`: celdas de emisión/vencimiento visibles `DD-MM-AAAA` (number_format `DD-MM-YYYY` sobre fecha real) y «Fecha de carga» texto `DD-MM-AAAA HH:MM`. Mantener anti Formula Injection y orden determinista. Actualizar `tests/unit/test_imp11_export_upload_date.py` y añadir aserción del formato de fechas de emisión/vencimiento.

## Contratos
- Regenerar `docs/architecture/openapi-v1.json` + `frontend/src/shared/api/schema.ts`; `0` drift, guardia `4/4`, `operationId` único.

## Verificación exigida
- TDD RED→GREEN real; suites backend canónica e invertida en verde; `ruff`, `mypy --strict`; `check-hygiene.py = 0`; sin `temporary/`, sin `git push`, sin Docker/LLM reales.
- Reporte `reports/implementation/IMP19/IMP19-T01-developer.md` + evidencias en `reports/implementation/IMP19/evidence/`.
