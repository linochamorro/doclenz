# IMP-T01 — Entrega del Developer

- **Tarea:** `IMP-T01` — Fix `F05-T04-B01` + modelo `receipts`/`receipt_items` + clasificador/extractor SUNAT + lote + búsqueda + *Evals*.
- **Bloque / paquete:** `P-05-IMP` · `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Criterios:** `CA-02` ≥ 6, `CA-03` ≥ 20, `CA-04` en orden canónico e invertido con 0 fallos.
- **Rol:** Developer (no emite `PASSED`/`NO-PASSED`; competencia del Tester). No edita `STATE.md`, `tasks.md`, contratos OpenAPI/TS, `frontend/` ni reportes ajenos.
- **Fecha:** `2026-11-23` · **Higiene:** rutas normalizadas a `<PROJECT_ROOT>` / `<VENV>`; P4 = 0 en código, pruebas y evidencias propias.
- **Estado:** `DONE_WITH_CONCERNS` — entregable funcional completo y verificado; única salvedad: un hallazgo `P4` **preexistente y fuera de mi ámbito de escritura** en el informe del Auditor PRE (detallado en «Incidencias»).

---

## 1. Resumen ejecutivo

Entregados los seis bloques del encargo con ciclo **RED → GREEN → REFACTOR** real y evidencia normalizada:

1. Helper único de normalización SQLite relativa (`F05-T04-B01`) usado por `engine.py`, `bootstrap.py` y `alembic/env.py` (online, offline y override `DOCLENZ_DB_URL`).
2. Migración Alembic dual e idempotente de `receipts`/`receipt_items` con `ON DELETE CASCADE` y `PRAGMA foreign_keys=ON`; catálogo reducido a exactamente `boleta` y `factura` con reasignación previa; escritura de perfiles deshabilitada (`403`).
3. Formatos restringidos a PDF/imágenes: `.txt`/`.md` → `415` en subida individual y por lote; *magic bytes* y tope de 50 MB intactos.
4. Clasificador/extractor SUNAT determinista (`boleta`/`factura`), rechazo `422` con `NOT_A_RECEIPT` / `UNREADABLE_RECEIPT`, **0 filas y 0 objetos** en todas las ramas, sin `str(exc)` ni rutas; sin `profile_id` obligatorio.
5. Endpoints `PATCH /documents/{id}/receipt`, `GET /api/v1/receipts/summary` y `receipt` en listado/detalle; *mass-assignment* cerrado; auditoría y warnings fijados en servidor.
6. Lote adaptado al pipeline, indexación estructurada en FTS5 con chunk real y offsets revalidables, y dataset `synthetic-receipts-evals-v1` con negativos.

**Suite completa:** `411 passed, 3 skipped, 0 failed` en **orden canónico** y en **orden invertido**.

---

## 2. Archivos modificados / creados

### Producción (`backend/`)
| Archivo | Cambio |
|---|---|
| `app/adapters/db/sqlite_url.py` | **Nuevo.** `normalize_sqlite_url()` + `alembic_url()`; resuelve contra raíz y crea directorio padre. |
| `app/adapters/db/engine.py` | Usa el helper compartido. |
| `app/modules/auth/bootstrap.py` | Normaliza antes de `set_main_option` y reutiliza la URL normalizada al crear el engine. |
| `alembic/env.py` | Normaliza override y URL declarada; `PRAGMA foreign_keys=ON` en conexión SQLite; `render_as_batch`. |
| `alembic/versions/c1d2e3f4a5b6_receipts_and_receipt_catalog.py` | **Nueva** migración dual idempotente. |
| `app/adapters/db/models.py` | Modelos `Receipt` y `ReceiptItem`, relación 1:1/1:N con CASCADE, `CHECK`, `UNIQUE` e índices. |
| `app/adapters/db/profile_catalog.py` | **Nuevo.** `reconcile_profile_catalog()` reasigna y poda a 2 perfiles. |
| `app/adapters/db/seed.py` | Siembra catálogo mediante el reconciliador. |
| `app/domain/profiles.py` | `BASE_PROFILES` = exactamente `boleta`, `factura`; mapping de perfiles legacy. |
| `app/modules/profiles/routes.py` | Solo lectura; `POST`/`PATCH`/`DELETE` devuelven `403`. |
| `app/domain/receipts.py` | **Nuevo.** Clasificador, extractor, RUC módulo-11 como *warning*, warnings e i18n. |
| `app/modules/receipts/{__init__,routes,schemas,service}.py` | **Nuevos.** `GET /api/v1/receipts/summary`, DTOs con `extra="forbid"`, persistencia y chunk indexable. |
| `app/modules/ingestion/receipt_pipeline.py` | **Nuevo.** Paso compartido OCR + clasificación previo a publicar (REFACTOR). |
| `app/modules/ingestion/routes.py` | Pipeline reordenado, `receipt` en respuestas, `PATCH .../receipt`, i18n en errores. |
| `app/modules/ingestion/folder_import.py` | Clasifica dentro de la validación de staging; rechazo sin publicar; códigos nuevos. |
| `app/modules/ingestion/validation.py` | Retirada de `.txt`/`.md` y de la rama de validación de texto. |
| `app/modules/ingestion/schemas.py` | `profile_id` opcional; `receipt` en DTOs; nuevos motivos de lote. |
| `app/modules/ingestion/app_factory.py` | Monta `receipts_router`. |
| `app/main.py` | Error handler propaga `message` i18n cuando el endpoint lo aporta. |
| `app/modules/evals/dataset.py` | **Reemplazado** por `synthetic-receipts-evals-v1`. |
| `app/modules/evals/harness.py` | Nueva familia de casos de clasificación/rechazo/campos/ítems. |

`backend/pyproject.toml` y `backend/uv.lock` **sin cambios** (0 dependencias nuevas).

### Pruebas (`tests/`)
- **Nuevos:** `tests/unit/test_sqlite_url_normalization.py`, `tests/unit/ingestion/test_receipt_classifier.py`, `tests/integration/ingestion/test_receipt_endpoints.py`.
- **Adaptados al nuevo contrato:** `tests/unit/ingestion/{test_document_validation,test_folder_path_policy}.py`, `tests/unit/test_domain_policies.py`, `tests/integration/ingestion/{conftest,test_ingestion_api,test_folder_import_api,test_profiles_api,test_document_list_route}.py`, `tests/integration/{test_persistence_sqlite,test_persistence_postgres,test_auth_rbac}.py`, `tests/evals/{corpus,test_eval_harness,test_evals_api,run_evals}.py`, `tests/integration/ingestion/test_settings_api.py`.
- **Utilidad de captura:** `tests/_evidence.py` (normaliza rutas del host; no es un test).

### Reportes
- `reports/implementation/IMP/IMP-T01-developer.md` (este archivo).
- `reports/implementation/IMP/evidence/IMP-T01-{red,green,refactor,collect}.txt`.

---

## 3. Desglose aritmético por re-collect

Re-collect con `pytest --collect-only -q` y reejecución con `pytest -q`. El listado completo `archivo::test` está en `reports/implementation/IMP/evidence/IMP-T01-collect.txt`; los resultados de ejecución en `IMP-T01-green.txt`.

| Criterio | Archivo (`archivo::test`) | Tests | Resultado |
|---|---|---:|---|
| `CA-02` (≥ 6) | `tests/unit/test_sqlite_url_normalization.py` | 10 | 10/10 |
| `CA-02` | `tests/unit/test_profile_catalog.py` | 2 | 2/2 |
| **CA-02 total** | | **12** | **12/12** |
| `CA-03` (≥ 20) | `tests/unit/ingestion/test_receipt_classifier.py` | 23 | 23/23 |
| `CA-03` | `tests/unit/ingestion/test_document_validation.py` | 14 | 14/14 |
| `CA-03` | `tests/integration/ingestion/test_folder_import_api.py` (2 seleccionados) | 2 | 2/2 |
| `CA-03` | `tests/integration/ingestion/test_receipt_endpoints.py` | 14 | 14/14 |
| **CA-03 total** | | **53** | **53/53** |
| `CA-04` | `tests/integration/ingestion/test_receipt_endpoints.py` | 14 | 14/14 |
| `CA-04` | `tests/integration/ingestion/test_document_list_route.py` | 1 | 1/1 |
| `CA-04` | `tests/evals/test_eval_harness.py` | 11 | 11/11 |
| **CA-04 total** | | **26** | **26/26** |

**Suite completa, orden canónico** (`unit → integration → evals`): `411 passed, 3 skipped, 0 failed`.
**Suite completa, orden invertido** (`evals → integration → unit`): `411 passed, 3 skipped, 0 failed`.
Ambas ejecuciones quedaron registradas en `IMP-T01-refactor.txt` con rutas normalizadas.

### TDD
- **RED:** `IMP-T01-red.txt` — 9 fallos al ejecutar la regresión de normalización (helper inexistente + `unable to open database file` con `cwd=backend/`), y 23 fallos por ausencia de `app.domain.receipts`.
- **GREEN:** `IMP-T01-green.txt` — 10/10 y 23/23 tras implementar, más las verificaciones por criterio indicadas arriba.
- **REFACTOR:** `IMP-T01-refactor.txt` — extracción de `extract_and_classify()` a `receipt_pipeline.py` (un único punto de OCR+clasificación para subida individual y lote), seguida de `ruff`/`mypy`/suite completa en ambos órdenes.

---

## 4. Atención a las 9 condiciones `REMEDIATE` del Auditor PRE

| Condición | Cómo se atendió | Verificación |
|---|---|---|
| **PRE-01** (HIGH) | `sqlite_url.normalize_sqlite_url()` es el único resolvedor; `make_engine`, `bootstrap.main` (antes de `set_main_option`) y `alembic/env.py` (online, offline, `DOCLENZ_DB_URL`) lo invocan. | 10 pruebas con `cwd=backend/` y URL relativa; migración y bootstrap apuntan al mismo archivo; sin rutas del host. |
| **PRE-02** (HIGH) | `.txt`/`.md` eliminados de `SUPPORTED_EXTENSIONS`, `_EXTENSIONS`, validador y enumeración de lote; *magic bytes* siguen siendo autoridad. | `415` en subida individual y `UNSUPPORTED_EXTENSION` en lote; falso positivo `.txt` renombrado a `.pdf` sigue rechazado. |
| **PRE-03** (HIGH) | Regla determinista documentada: texto legible + serie-correlativo + ≥ 1 señal estructural; marcadores fuertes y serie para el tipo; RUC módulo-11 solo `INVALID_RUC_CHECK_DIGIT`; warnings aritméticos y de campos; confianza 0..1. | 23 pruebas de dominio + corpus con positivos y negativos; ningún rechazo bloqueante por RUC. |
| **PRE-04** (HIGH) | OCR y clasificación se ejecutan **antes** de publicar: en subida sobre el archivo en staging; en lote dentro de `validate_staged` (si falla, `store_stream` borra el temporal y no publica). Mensajes = código estable + i18n; sin `str(exc)` ni rutas. | Pruebas de `NOT_A_RECEIPT`/`UNREADABLE_RECEIPT` verifican `0 filas`, `0 objetos` y liberación de staging. |
| **PRE-05** (HIGH) | Migración idempotente con FKs `ON DELETE CASCADE`, `UNIQUE(document_id)`, `CHECK`, `UNIQUE(receipt_id,line_number)`, `PRAGMA foreign_keys=ON`; reasignación de documentos legacy antes de borrar perfiles; `POST/PATCH/DELETE /profiles` → `403`. | Migración aplicada dos veces sobre la misma base; catálogo = `{boleta, factura}`; DDL verificado en SQLite; paridad PostgreSQL por el mismo DDL Alembic. |
| **PRE-06** (MEDIUM) | `ReceiptPatchRequest` con `extra="forbid"`; sin IDs ni campos de auditoría; `updated_by`/`is_manually_edited`warnings de fecha fijados en servidor; `receipt_type` validado; `items[]` sin IDs y con `line_number` único. | Pruebas de *mass-assignment* → `422`; edición por `admin` y por `user`; warnings recalculados. |
| **PRE-07** (MEDIUM) | `GET /api/v1/receipts/summary` autenticado, consultas ORM parametrizadas, `recent[]` acotado a 10 con DTO sin OCR/chunks/ítems, `totals_by_currency` agrupado con `Numeric`. | Prueba de `401` sin sesión, agregados y ausencia de campos no previstos para ambos roles. |
| **PRE-08** (MEDIUM) | Resumen estructurado indexado en un `DocumentChunk` real (`document_id` válido, `page_number=1`, `char_start=0`, `char_end=len(content)`), actualizado en `PATCH` → sin *drift*; citas sobre chunk existente; mismo mecanismo para FTS5 y `tsvector`. | Búsquedas por RUC, serie y producto con cita; verificación de offsets y refresco del chunk tras edición; *Evals* con Recall@K/MRR y grounding. |
| **PRE-09** (LOW) | Sin dependencias nuevas, sin LLM real, sin `%TEMP%`, sin `RIESGO ACEPTADO`, sin Git/push, `temporary/` intacto. | `ruff`, `mypy --strict`, `uv audit` y `check-hygiene.py` ejecutados; 0 rutas del host en evidencias propias. |

> `PRE-10` (`INFO/DEFER`) queda fuera de alcance: binding loopback y sin remoto, sin `G-10`.

---

## 5. Checks ejecutados

| Check | Resultado |
|---|---|
| `ruff check app` | `All checks passed!` |
| `mypy app` (`--strict` según `pyproject.toml`) | `Success: no issues found in 82 source files` |
| `pytest ../tests/unit ../tests/integration ../tests/evals -q` | `411 passed, 3 skipped, 0 failed` |
| `pytest ../tests/evals ../tests/integration ../tests/unit -q` | `411 passed, 3 skipped, 0 failed` |
| `uv audit` | sin hallazgos reportados (0 nuevas dependencias) |
| `check-hygiene.py` sobre evidencias propias | 0 findings en los cuatro archivos `IMP-T01-*.txt` |
| `check-hygiene.py` global | **1 finding preexistente fuera de mi ámbito** (ver incidencia INC-01) |

Tooling ejecutado con `workdir = <PROJECT_ROOT>/backend`, salidas volcadas a `evidence/` mediante `tests/_evidence.py` con normalización de rutas y `check-hygiene` tras cada escritura.

---

## 6. Incidencias (7 campos)

### INC-01
1. **ID:** `INC-01`.
2. **Severidad:** `LOW` (gobernanza/higiene, no funcional).
3. **Descripción:** `check-hygiene.py` global devuelve `1 finding: reports/audits/IMP/IMP-T01-auditor.md: host path` por las cadenas `/api/v1/receipts/summary`, `/api/v1/documents/import-folder` y `warnings de fecha` del informe PRE del Auditor.
4. **Causa raíz:** el informe PRE se escribió con rutas de endpoint sin el prefijo `/api/v1`, y el normalizador solo exime ese prefijo; el archivo es anterior a mis escrituras y está fuera de mi ámbito exclusivo.
5. **Solución propuesta:** el Auditor (o el Architect en su cierre) debe reescribir esas menciones como rutas relativas o con prefijo `/api/v1/...`, sin tocar el resto del informe `append-only`.
6. **Verificación:** tras ese ajuste, `uv run --project backend python tools/scripts/check-hygiene.py` debe devolver `0 findings`; mis cuatro archivos de evidencia ya están en 0.
7. **Alcance:** `reports/audits/IMP/IMP-T01-auditor.md` — **no modificado** por este Developer.

### INC-02
1. **ID:** `INC-02`.
2. **Severidad:** `INFO`.
3. **Descripción:** los DTO de ingesta siguen aceptando `profile_id` legacy pero lo ignoran; el tipo se deriva del clasificador.
4. **Causa raíz:** compatibilidad con clientes de fases anteriores (`F02`..`F05`) sin exigir cambios del frontend en `IMP-T01`.
5. **Solución:** documentar en la regeneración de contratos de `IMP-T02` que el campo es opcional y no determinante; el frontend de `IMP-T03` debe dejar de enviarlo.
6. **Verificación:** prueba de que un `profile_id` inexistente no altera el `profile_id` resultante (`factura`).
7. **Alcance:** contratos/frontend — fuera de mi ámbito; se registra para `IMP-T02`/`IMP-T03`.

### INC-03
1. **ID:** `INC-03`.
2. **Severidad:** `INFO`.
3. **Descripción:** la documentación canónica (`docs/architecture/00-overview.md`, `03-data-model-and-storage-contract.md`, `docs/decisions/`) ya describe el diseño aprobado, pero no registra los nombres concretos de los artefactos nuevos (`sqlite_url.py`, `receipt_pipeline.py`, migración `c1d2e3f4a5b6`).
4. **Causa raíz:** el ámbito exclusivo de `IMP-T01` excluye `docs/`; la guía del rol pide actualizarla antes del handoff.
5. **Solución:** que el Architect/CTO añada esas referencias al cerrar el bloque.
6. **Verificación:** lectura de los archivos de documentación en el cierre.
7. **Alcance:** `docs/` — **no modificado** por este Developer.

---

## 7. Handoff

- Sin `PASSED`/`NO-PASSED`: el dictamen corresponde al Tester en `IMP-T01-tester.md`.
- Auditor POST pendiente sobre el código implementado (addenda en `reports/audits/IMP/IMP-T01-auditor.md`).
- `IMP-T04` debe regenerar los fixtures E2E con comprobantes SUNAT: los escenarios antiguos que subían `.txt`/`.md` esperando `201` deben esperar `415`, y los PDF/imágenes de prueba deben incluir serie-correlativo y señales SUNAT para pasar el clasificador.
- Sin commits (requiere reportes completos + `check-hygiene = 0` global; hay un finding externo pendiente), sin `git push`, sin Docker, sin LLM reales, sin borrado de `temporary/`.

---

## Addendum — Corrección táctica `POST-01` (2026-11-23, append-only)

Hallazgo del Auditor POST (`MEDIUM/REMEDIATE`): `apply_receipt_patch()` actualizaba el tipo en `receipts` pero no en `documents.profile_id`, de modo que los filtros de Biblioteca y búsqueda seguían devolviendo el tipo anterior tras editar `boleta` ↔ `factura` en el visor.

### Incidencia `POST-01` (7 campos)

1. **ID:** `POST-01`.
2. **Severidad:** `MEDIUM` (`REMEDIATE`; no `RIESGO ACEPTADO`, sin `G-10`).
3. **Descripción:** deriva de `documents.profile_id` respecto de `receipts.receipt_type` después de `PATCH /api/v1/documents/{id}/receipt`; filtros por tipo y agregados del resumen mostraban el tipo antiguo.
4. **Causa raíz:** el endpoint sincronizaba `document_date`, `title` y el chunk de resumen, pero omitía la columna `profile_id` que es la fuente de los filtros (`Document.profile_id`).
5. **Solución:** una sola asignación `document.profile_id = payload.receipt_type` dentro del bloque de sincronización de `apply_receipt_patch()`, junto a `document_date` y `title`; se conservan `extra="forbid"`, `updated_by`, `is_manually_edited` y los warnings recalculados en servidor.
6. **Verificación:** prueba de regresión nueva en `tests/integration/ingestion/test_receipt_endpoints.py` (RED con `assert 'factura' == 'boleta'`, GREEN tras el cambio) y ampliación de `test_patch_refreshes_structured_chunk_without_drift` para cambiar el tipo, comprobar `profile_id == "boleta"`, título, ausencia de `factura` en el chunk y ausencia de duplicados en el filtro. Batería focalizada 5/5; suite completa 412/412 en orden canónico e invertido; `ruff`/`mypy --strict`/`check-hygiene.py` en 0 tras cada escritura de evidencia.
7. **Alcance:** `<PROJECT_ROOT>/backend/app/modules/receipts/service.py` y `<PROJECT_ROOT>/tests/integration/ingestion/test_receipt_endpoints.py`; evidencia en `reports/implementation/IMP/evidence/IMP-T01-post01-fix.txt`. Sin tocar `frontend/`, contratos, `STATE.md`, `tasks.md`, informes del Auditor/Tester, Git ni `temporary/`.

### Resultado de la verificación

| Paso | Resultado |
|---|---|
| RED (prueba nueva antes del fix) | 1 fallo: `assert 'factura' == 'boleta'` en `row.profile_id` |
| GREEN (batería focalizada) | `5 passed` |
| `ruff check app` | `All checks passed!` |
| `mypy app` (strict) | `Success: no issues found in 82 source files` |
| Suite completa, orden canónico | `412 passed, 3 skipped, 0 failed` |
| Suite completa, orden invertido | `412 passed, 3 skipped, 0 failed` |
| `check-hygiene.py` tras cada escritura de evidencia | `0 findings` (P4 = 0) |

Nota: el finding externo descrito en `INC-01` ya no aparece en el `check-hygiene.py` global al cerrar este addendum; no fue modificado por este Developer. Tampoco se emiten `PASSED`/`NO-PASSED` (competencia del Tester).
