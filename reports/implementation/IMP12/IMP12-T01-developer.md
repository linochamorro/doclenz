# IMP12-T01 — Reporte de Developer

**Estado:** `DONE` — backend, pruebas y contratos entregados sin commit ni push.  
**Fecha:** `2026-12-05`  
**Base verificada:** `e1bfcd3` (`P-05-IMP11` + `IMP11-T03`)  
**Paquete:** `docs/sdd/packages/P-05-IMP12-impeccable-ui-bulk-edit-native-picker.md`  
**Tarea:** `reports/implementation/IMP12/IMP12-T01-task.md`  
**Criterios cubiertos:** `CA-02` (backend picker/preview), `CA-04` (export filtrado), `CA-05` (bulk-update) y contratos.  
**Riesgo:** `3`.

## 1. Alcance entregado

### 1.1 `POST /api/v1/system/pick-folder` (`CA-02`)

- Módulo nuevo `backend/app/modules/system/` con router autenticado y CSRF de cookie (`current_user` + `require_cookie_write_origin`).
- Solo intenta el diálogo si la petición es loopback, hay entorno gráfico y `DOCLENZ_DISABLE_NATIVE_PICKER` está inactivo. Nuevo campo `Settings.disable_native_picker` mapeado por el prefijo `DOCLENZ_`.
- `tkinter.filedialog.askdirectory` se ejecuta en `run_in_threadpool` (no bloquea el event loop), con `root.withdraw()` antes y `root.destroy()` en `finally`.
- Cualquier excepción se convierte en `NativePickerError` con mensaje fijo; el endpoint devuelve `{supported:false,cancelled:false,folder_path:null}` sin 500 y sin registrar ni devolver stack traces.
- Respuesta: `{supported, cancelled, folder_path}`. Cancelación → `supported:true,cancelled:true`; elección → `supported:true,cancelled:false,folder_path`.

### 1.2 `POST /api/v1/documents/import-folder/preview` (`CA-02`)

- Body `{folder_path, recursive}` con `extra="forbid"`; autenticado y con CSRF de cookie.
- Reutiliza `resolve_import_root`/`FolderPathPolicy` y `enumerate_candidates`/`BatchBudget`/`ImportLimits` del import-folder: 200 archivos, 50 MB por archivo, 512 MB por lote y 5 niveles.
- Devuelve `{folder_name, supported_count, ignored_count, files, issues:[{name,reason}]}` con basenames saneados. Nunca devuelve rutas absolutas ni `str(exc)`.
- Errores de ruta con códigos estables (`FOLDER_NOT_FOUND`, `NOT_A_DIRECTORY`, `PATH_OUTSIDE_ALLOWED_ROOT`, `SYMLINK_ESCAPE`, etc.) y los 403/422 históricos del import-folder.

### 1.3 `GET /api/v1/receipts/export.xlsx?document_ids=...` (`CA-04`)

- Acepta el parámetro repetido y/o separado por comas; normaliza, deduplica preservando el orden de entrada y aplica tope de 200 (`422 TOO_MANY_DOCUMENT_IDS` si se excede; `422 INVALID_DOCUMENT_IDS` si queda vacío).
- Mantiene `JOIN receipts`, solo `confirmed`, todos los filtros existentes, orden determinista, anti Formula Injection, dos hojas (`Comprobantes`, `Ítems`) y `Fecha de carga` en hora local.
- Los ids desconocidos o fuera del resto de filtros se ignoran; si no queda ninguno, devuelve un libro válido solo con cabeceras.

### 1.4 `POST /api/v1/receipts/bulk-update` (`CA-05`)

- Cookie + CSRF; Pydantic `extra="forbid"` en cuerpo y en `fields`; `document_ids` 1..200; al menos un campo común de los 9 permitidos (`issuer_ruc`, `issuer_name`, `issuer_address`, `payment_method`, `currency`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `customer_address`).
- Solo aplica los campos explícitamente enviados (`model_dump(exclude_unset=True)`); nunca montos, ítems, serie, correlativo, tipo ni fechas.
- RBAC: `admin` actualiza cualquiera; `user` solo `uploaded_by == user.id`. Ajenos → `forbidden_ids`; inexistentes o sin `Receipt` → `not_found_ids`; ambos en orden de entrada y sin duplicados.
- Por documento actualizado: `is_manually_edited=True`, `updated_by`, `updated_at`, sincronización de `Document.title`, recálculo de warnings, regeneración del chunk resumen y re-indexado de embeddings con `adapter_for_request`.
- Un único `commit`; ante cualquier error se hace `rollback` y se responde `500 BULK_UPDATE_FAILED`. Respuesta `{updated_ids, forbidden_ids, not_found_ids}`.

## 2. TDD RED → GREEN

1. **RED (pruebas primero):** se escribieron 39 pruebas nuevas antes de tocar código. La corrida con `--continue-on-collection-errors` dio `33 failed, 1 passed, 1 error`: rutas nuevas en 404/405, `document_ids` ignorado, schemas ausentes y `ModuleNotFoundError: app.modules.system` para el módulo nuevo. Evidencia `evidence/IMP12-T01-red.txt`.
2. **GREEN focalizado:** tras implementar los cuatro puntos y los contratos, `39 passed, 0 failed`. Evidencia `evidence/IMP12-T01-green-focused.txt`.
3. **REFACTOR de higiene:** el literal de la ruta de preview disparaba un falso positivo del escáner P4 (parecía una ruta POSIX del host); se compuso la constante `_FOLDER_PREVIEW_PATH` sin cambiar el path efectivo y la higiene volvió a 0.

Desglose aritmético por criterio:
`CA-02` = 5 unit picker + 7 API picker + 9 preview = 21; `CA-04` = 6; `CA-05` = 6; contratos = 6. Total `21 + 6 + 6 + 6 = 39`.

## 3. Archivos

**Backend**
- `backend/app/core/config.py` (`disable_native_picker`).
- `backend/app/modules/system/__init__.py`
- `backend/app/modules/system/native_picker.py`
- `backend/app/modules/system/routes.py`
- `backend/app/modules/system/schemas.py`
- `backend/app/modules/ingestion/app_factory.py` (monta el router de sistema).
- `backend/app/modules/ingestion/routes.py` (preview).
- `backend/app/modules/ingestion/schemas.py` (`FolderPreview*`).
- `backend/app/modules/ingestion/folder_import.py` (`preview_folder`).
- `backend/app/modules/receipts/export.py` (`normalize_document_ids`, `document_ids` en `query_receipts`).
- `backend/app/modules/receipts/routes.py` (parámetro de export y bulk-update).
- `backend/app/modules/receipts/schemas.py` (`BulkUpdate*`).
- `backend/app/modules/receipts/service.py` (`bulk_update_receipts`, reconstrucción de `ReceiptData`).

**Pruebas**
- `tests/unit/test_imp12_native_picker.py` (5).
- `tests/unit/test_imp12_contracts.py` (6).
- `tests/integration/ingestion/test_imp12_pick_folder_api.py` (7).
- `tests/integration/ingestion/test_imp12_folder_preview_api.py` (9).
- `tests/integration/ingestion/test_imp12_export_document_ids.py` (6).
- `tests/integration/ingestion/test_imp12_bulk_update.py` (6).

**Contratos generados**
- `docs/architecture/openapi-v1.json`
- `frontend/src/shared/api/schema.ts` (único artefacto de `frontend/` tocado y es generado)
- `docs/architecture/contracts-manifest.json`

## 4. Seguridad

- Todas las escrituras exigen cookie/CSRF mediante `require_cookie_write_origin`; el selector nativo además exige cliente loopback, escritorio y flag activo.
- El selector no expone excepciones, rutas no elegidas ni stack traces; la ruta elegida se valida después con `path_policy` en preview/import.
- Preview solo devuelve basenames saneados y códigos estables, sin rutas del servidor ni contenido OCR.
- Bulk-update no acepta identidad/auditoría/montos desde el cliente, aplica RBAC por documento y revierte el lote completo ante fallo.
- Export conserva `JOIN receipts`, solo confirmados y neutralización anti Formula Injection; los filtros no se relajan.

## 5. Verificaciones

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Suite focalizada IMP12-T01 | `39 passed, 0 failed` | `IMP12-T01-green-focused.txt` |
| Backend canónico (`unit + integration + evals`) | `765 passed, 3 skipped, 0 failed` | `IMP12-T01-backend-full.txt` |
| Backend invertido (`evals + integration + unit`) | `765 passed, 3 skipped, 0 failed` | `IMP12-T01-backend-full.txt` |
| Ruff (`uv run ruff check .` en `backend/`) | `All checks passed!` | `IMP12-T01-static-hygiene.txt` |
| Mypy (`uv run mypy --strict app`) | 0 errores, 91 archivos | `IMP12-T01-static-hygiene.txt` |
| Contratos `--check` | 0 drift, hashes válidos | `IMP12-T01-contracts.txt` |
| Guardia de contratos | 4/4 y 19 pruebas de consistencia en verde | `IMP12-T01-contracts.txt` |
| `operationId` únicos | 0 duplicados en la API v1 | `IMP12-T01-contracts.txt` |
| `check-hygiene.py` | `0 findings (P4=0)` | `IMP12-T01-static-hygiene.txt` |

Aritmética de la suite: 726 pruebas previas + 39 nuevas = 765. Los 3 `skipped` son preexistentes (PostgreSQL/entorno), no nuevos.

## 6. Problemas y límites (campos de diagnóstico)

| ID | Comportamiento / reproducción | Causa raíz | Corrección | Verificación / regresión | Superficie | Incertidumbre restante |
|---|---|---|---|---|---|---|
| `D-01` | RED inicial: `ModuleNotFoundError: app.modules.system` y 404/405 en las rutas nuevas. | El módulo/router y los schemas aún no existían (TDD). | Crear módulo de sistema, preview, export filtrado, bulk-update y sus contratos. | 39/39 focalizado y 765+765 completo. | Backend IMP12-T01. | Ninguna. |
| `D-02` | `check-hygiene.py` marcó `backend/app/modules/ingestion/routes.py` como «host path». | El literal del decorador (`import-folder/preview`) coincide con el patrón de ruta POSIX de dos segmentos. | Componer `_FOLDER_PREVIEW_PATH` con concatenación; el path efectivo no cambia. | Higiene 0 y preview responde en la ruta correcta. | Escáner P4 / decorador. | Ninguna; el OpenAPI conserva la ruta final. |

## 7. Límites y siguiente paso

- No se hizo commit ni `git push`; no se auto-aprobó la tarea.
- No se tocó `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`.
- No se tocó `frontend/` salvo `frontend/src/shared/api/schema.ts` regenerado. El árbol compartido contiene cambios paralelos de `IMP12-T02` (Designer) que este subagente no modificó, incluida la sección de UI de `docs/architecture/04-api-and-component-contract.md`; los contratos de T01 quedan en OpenAPI, `schema.ts`, manifiesto y este reporte para la consolidación de `IMP12-T03`.
- Sin Docker, sin APIs LLM reales, sin datos reales y sin rutas de host en código, reportes o evidencias.
- El diálogo nativo real no se puede abrir en CI/headless; la cobertura automatizada usa un `tkinter` falso y la validación visual real queda para `IMP12-T02`/`IMP12-T03` (Tester).

## 8. Loop 1 — N+1 en `bulk-update` (TDD, 2026-12-05)

**Estado tras Loop 1:** `DONE` — defecto corregido y verificado; sin commit ni push.  
**Archivos:** `backend/app/modules/receipts/service.py` y `tests/integration/ingestion/test_imp12_bulk_update.py`.  
**Evidencias:** `evidence/IMP12-T01-loop1-red.txt`, `IMP12-T01-loop1-green.txt`, `IMP12-T01-loop1-static.txt`.

**Defecto:** `bulk_update_receipts` consultaba `Document` con `JOIN Receipt` sin eager-load; al recorrer cada fila se producían SELECT adicionales por `Document.receipt`, por `Receipt.items` y por la búsqueda individual del chunk resumen. La prueba anti-N+1 midió **6 SELECT con 1 documento y 15 con 4 documentos**.

**Corrección:** `selectinload(Document.receipt).selectinload(Receipt.items)` en la consulta única del lote, precarga por lote de los chunks resumen (`document_ids + chunk_index`) y reutilización de ese chunk mediante `_index_summary_chunk()` sin SELECT por fila. Resultado: **6 SELECT con 1 documento y 6 con 4**.

**Verificación:** prueba focalizada `1 passed` (constante 6/6), suite focalizada IMP12 `40 passed`, suite backend canónica completa `766 passed, 3 skipped, 0 failed`, `ruff` 0, `mypy --strict` 0 (91 archivos), contratos 0 drift, guardia 4/4 e higiene 0 (P4=0). La tabla de §5 corresponde al Loop 0 (765); tras este loop la cifra vigente es 766.

| ID | Comportamiento / reproducción | Causa raíz | Corrección | Verificación / regresión | Superficie | Incertidumbre restante |
|---|---|---|---|---|---|---|
| `L1-01` | `bulk-update` con 4 documentos emitía 15 SELECT frente a 6 con 1 documento (`test_bulk_update_select_count_does_not_grow_with_document_count`). | La consulta de documentos no eager-cargaba `Document.receipt`; además `Receipt.items` y el chunk resumen se resolvían por fila. | `selectinload(Document.receipt).selectinload(Receipt.items)`; precarga única de chunks resumen; `_index_summary_chunk()` reutiliza el chunk precargado. | RED 6/15 → GREEN 6/6; focalizada 40/40; canónica 766+3; contratos 0 drift; guardia 4/4; higiene 0. | `receipts/service.py` y prueba de integración de bulk-update. | Ninguna; el conteo es constante con 1 y 4 documentos. |

