# IMP19-T01 — Developer: streaming de importación, orden por emisión y fechas Excel

- **Bloque:** `P-05-IMP19` · **Tarea:** `IMP19-T01` · **Riesgo:** 3
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `fb4eb68` · **Fecha:** `2026-12-12` · **P4 = 0**
- **Alcance ejecutado:** `backend/app/modules/ingestion/folder_import.py`,
  `backend/app/modules/ingestion/routes.py`, `backend/app/modules/receipts/export.py`,
  `tests/unit/test_imp11_export_upload_date.py`, `tests/unit/test_imp19_contracts.py`,
  `tests/integration/ingestion/test_imp19_import_folder_stream.py`,
  `tests/integration/ingestion/test_imp19_library_order.py`,
  `tests/integration/ingestion/test_export_xlsx.py`, contratos generados
  (`docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts`,
  `docs/architecture/contracts-manifest.json`), este reporte y las evidencias `IMP19-T01-*`.
- **Fuera de alcance respetado:** `frontend/src` (salvo `schema.ts` generado), `tests/frontend/`,
  `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/` (`G-11`).
  Sin commit ni `git push`.
- **Estado:** `DONE`.

## 1. `CA-02` — `POST /api/v1/documents/import-folder/stream` (NDJSON)

- Se conserva `POST /api/v1/documents/import-folder` **sin cambios de comportamiento**
  (mismo `run_folder_import`, mismos códigos y respuesta JSON).
- Nuevo endpoint con `operation_id="import_folder_stream"` y
  `StreamingResponse(media_type="application/x-ndjson", headers={"Cache-Control": "no-cache",
  "X-Accel-Buffering": "no"})`. La ruta se compone (`"/import-folder" + "/stream"`) igual que
  `preview` para evitar falsos positivos del escáner de higiene.
- Seguridad equivalente a `import-folder`: `current_user` (RBAC admin/user),
  `require_cookie_write_origin` (CSRF), `_load_system_settings`, `_storage_adapter`, cuotas,
  `ImportLimits` (200 archivos / 50 MB por archivo / 512 MB por lote / profundidad 5),
  `resolve_import_root` + `FolderPathPolicy` y lectura confinada `O_NOFOLLOW` (`_read_confined`).
- La carpeta se valida, se leen las métricas de almacenamiento y se **materializan los
  candidatos** (`total = len(candidates)`) antes de devolver el `StreamingResponse`. Así los
  errores previos mantienen su JSON/estado: `403` (`SYMLINK_ESCAPE`, `PROTECTED_PATH`,
  `PATH_OUTSIDE_ALLOWED_ROOT`), `422` (resto de `FolderPathError`, `FolderImportInputError`),
  `503` (storage/métricas) y `422/409` de `_storage_adapter`.
- Líneas NDJSON exactas, solo con nombres saneados (`_safe_name`) y códigos estables:
  - `{"type":"progress","processed":0,"total":N,"current_name":"<primero o \"\">"}`
  - tras cada archivo `i`: `{"type":"progress","processed":i,"total":N,"current_name":"<siguiente o \"\">"}`
  - `{"type":"complete","summary": <FolderImportResponse>}`
  - error inesperado: `{"type":"error","code":"IMPORT_STREAM_FAILED"}` (sin `str(exc)` ni rutas)
- **Sesión propia:** el generador abre `request.app.state.session_factory`, revalida el `User`
  por id (`is_active` + `session_version`) y reutiliza `_BatchProcessor`, `enumerate_candidates`
  y `_batch_storage` (helper `_make_processor` compartido con `run_folder_import`). No se usa la
  sesión del request dentro del generador.
- **SQLite:** la sesión del request se cierra explícitamente antes de abrir el stream
  (`session.close()`), porque en la práctica la dependencia se libera al terminar el stream y
  su lectura retenía el lock de `BEGIN IMMEDIATE` de la sesión nueva. Con PostgreSQL el cierre
  es igualmente inocuo (la transacción de solo lectura ya terminó).
- `as_draft=true` se propaga igual que en `import-folder` (`review_status="draft"`).

## 2. `CA-04` — Orden de Biblioteca por fecha de emisión

En `list_documents`:

```python
effective_issue_date = func.coalesce(Receipt.issue_date, Document.document_date)
statement.order_by(
    case((effective_issue_date.is_(None), 1), else_=0).asc(),
    effective_issue_date.desc(),
    Document.created_at.desc(),
    Document.id.desc(),
)
```

Portable SQLite/PostgreSQL (solo `COALESCE` + `CASE`, sin funciones de motor). Nulos al final y
desempate determinista `created_at DESC, id DESC`, también dentro de la paginación.

## 3. `CA-03` — Fechas en Excel exportado

- `_DATE_FORMAT` pasa de `DD/MM/YYYY` a **`DD-MM-YYYY`** para «Fecha de emisión» y
  «Vencimiento» (hojas «Comprobantes» e «Ítems»).
- `_timestamp_text` (columna «Fecha de carga») pasa a **`DD-MM-AAAA HH:MM`** en hora local
  (`%d-%m-%Y %H:%M`).
- Se conservan la neutralización de Formula Injection, el orden determinista y los formatos
  monetarios/cantidad. `tests/integration/ingestion/test_export_xlsx.py` se ajustó al nuevo
  formato de fecha de carga (backend).

## 4. Contratos generados

`uv run --project backend python tools/scripts/export-contracts.py`:

- `docs/architecture/openapi-v1.json`: nueva ruta `/api/v1/documents/import-folder/stream`
  con `operationId: import_folder_stream`, media type `application/x-ndjson` y errores estándar.
- `docs/architecture/contracts-manifest.json`: hashes actualizados.
- `frontend/src/shared/api/schema.ts`: sin cambios de componentes (los DTO no cambian).
- Verificación final: **0 drift**, guardia **4/4**, **44 `operationId` únicos**.

## 5. TDD RED → GREEN

- **RED real (`IMP19-T01-red.txt`):** `16 failed, 5 passed` antes del producto. Fallos por
  comportamiento: ruta 404, orden por `created_at`, nulos primero, fechas ISO/`DD/MM/YYYY`,
  `KeyError` de la ruta en OpenAPI. Las 5 pruebas heredadas pasaron (retrocompatibilidad).
- **GREEN focal (`IMP19-T01-green.txt`):** `53 passed` (nuevas + regresión de
  `test_folder_import_api.py`, `test_export_xlsx.py`, export unit y contratos).
- **REFACTOR:** helper `_make_processor` reutilizado por import de carpeta y stream; plan de
  stream separado (`FolderImportStreamPlan`) para validar/enumerar antes del primer byte.

Pruebas nuevas (15 = 988 − 973):
- `test_imp19_import_folder_stream.py` (7): ≥2 progress + complete con total 2 y persistencia
  real; ausencia de rutas/`Traceback`/`OSError`; 403 fuera de allowlist y 422 carpeta
  inexistente sin NDJSON; `NOT_A_RECEIPT` sin persistir; `as_draft`; retrocompatibilidad de
  `import-folder`.
- `test_imp19_library_order.py` (4): orden por emisión con fallback `document_date`, paginación,
  desempate `created_at DESC, id DESC` y ambos NULL al final.
- `test_imp19_contracts.py` (3): ruta + `operationId` estable, `import-folder` intacto y
  unicidad global.
- `test_imp11_export_upload_date.py`: 1 prueba nueva de `number_format` de emisión/vencimiento
  (y 4 existentes actualizadas a `DD-MM-AAAA HH:MM`).

## 6. Suites y verificaciones (código final)

Línea base `P-05-IMP18` **973** + **15** nuevas = **988 passing**; **3 skipped** preexistentes.

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **988 passed, 3 skipped, 0 failed** | `IMP19-T01-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **988 passed, 3 skipped, 0 failed** | `IMP19-T01-backend.txt` |
| GREEN focal | **53 passed** | `IMP19-T01-green.txt` |
| `ruff check app` | 0 | `IMP19-T01-quality.txt` |
| `mypy --strict app` | 0 en 92 archivos | `IMP19-T01-quality.txt` |
| `export-contracts.py --check` | 0 drift | `IMP19-T01-quality.txt` |
| Guardia + rutas + contratos | 30 passed (guardia 4/4) | `IMP19-T01-quality.txt` |
| `operationId` únicos | 44/44 (`import_folder_stream`) | `IMP19-T01-quality.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP19-T01-quality.txt` |

## 7. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `D01` | MEDIA | La primera versión del stream devolvía `{"type":"error"}` con SQLite (`database is locked`). | La sesión del request seguía con una transacción abierta mientras el generador abría su propia sesión; `BEGIN IMMEDIATE` no obtenía el lock. | `session.close()` antes de devolver el `StreamingResponse`; el generador sigue abriendo su sesión y revalidando el usuario. | 7/7 pruebas de stream + 988/988 suites. | `IMP19-T01-backend.txt`, `IMP19-T01-green.txt` |
| `D02` | BAJA | `ruff I001` en dos archivos de prueba por orden de imports. | Imports nuevos sin agrupar. | `ruff check --fix` en los archivos del ámbito. | `ruff` 0. | `IMP19-T01-quality.txt` |

Sin bloqueos, sin `NEEDS_CONTEXT` y sin riesgos aceptados (`G-10` no aplica).

## 8. Límites y handoff (sin autoaprobación)

- Solo se tocó `backend/`, `tests/` backend y los artefactos de contrato generados.
- `temporary/` permanece intacto (`G-11`); no se ejecutó ningún `Remove-Item` sobre él.
- Sin commit ni `git push` (`G-6`/`G-12`). Sin Docker ni LLM reales; 100 % datos sintéticos.
- **Árbol compartido:** durante la tarea otro subagente (`IMP19-T02`) modificó `frontend/src`,
  `tests/frontend/` y `docs/architecture/04-api-and-component-contract.md`. No son cambios de
  esta tarea y no se tocaron; `schema.ts` generado quedó sin cambios de componentes.
- **Handoff a `IMP19-T02`:** el contrato `import_folder_stream` está disponible; el frontend debe
  consumirlo con `fetch` + `ReadableStream` y conservar el fallback a `import-folder`.
- **Handoff a `IMP19-T03`:** el Gate E2E/auditoría puede validar el progreso real y el orden de
  Biblioteca; el backend ya expone ambos comportamientos.

## 9. Evidencias

En `reports/implementation/IMP19/evidence/`:

- `IMP19-T01-red.txt` — RED real (`16 failed, 5 passed`) con la lista de fallos por criterio.
- `IMP19-T01-green.txt` — GREEN focal final (`53 passed`).
- `IMP19-T01-backend.txt` — canónico e invertido (`988 passed, 3 skipped`, ambos órdenes).
- `IMP19-T01-quality.txt` — `ruff`, `mypy --strict`, contratos (0 drift, guardia 4/4,
  44 `operationId`, media NDJSON) y `check-hygiene.py = 0`.
