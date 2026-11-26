# Auditor PRE — IMP4-T01 (P-05-IMP4)

**Tarea:** `IMP4-T01` — Backend: Estado `draft`/`confirmed`, `/preview` visual y `confirm-batch`
**Bloque:** `P-05-IMP4` (riesgo 3 — Auditor PRE/POST obligatorio)
**Harness:** Pi Harness (`agentScope: "project"`)
**Fecha:** 2026-11-26
**Dictamen PRE:** `READY_WITH_CONCERNS` (condiciones remediables, no bloqueantes)

---

## 1. Contexto y línea base verificada

Se leyó íntegramente:
- `reports/implementation/IMP4/IMP4-T01-task.md` (plan de tarea)
- `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` (paquete SDD)
- `AGENTS.md`, `STATE.md` (reglas operativas y estado)
- `.agents/roles/auditor.md` (contrato de rol)
- Código fuente en `backend/` (modelos, migraciones, rutas, servicios, dependencias)

Línea base de Git: 26 commits limpios en `main` (hasta `ea040b4`), sin remoto, sin `git push` (G-12).
`check-hygiene.py = 0 findings` (P4 = 0). Sin Docker (G-7). Sin dependencias nuevas (G-8). Sin APIs LLM reales (G-5).
Suite backend: 537 passed / 3 skipped / 0 failed en ambos órdenes (IMP3-T03 cerrado).

### 1.1 Estado actual de los elementos de alcance (antes de escribir código)

| Elemento | Estado en reposo | Hallazgo |
|---|---|---|
| `documents.review_status` columna | Ausente | No existe en `models.py` ni en ninguna migración Alembic |
| Migración Alembic `review_status` | Ausente | No hay revisión en `backend/alembic/versions/` |
| `DocumentSummaryResponse.review_status` | Ausente | No expuesto en `ingestion/schemas.py` |
| `DocumentDetailResponse.review_status` | Ausente | No expuesto en `ingestion/schemas.py` |
| `POST /api/v1/documents` campo `review_status` | Ausente | No acepta campo de formulario opcional |
| `POST /api/v1/documents/import-folder` campo `as_draft` | Ausente | `FolderImportRequest` no tiene `as_draft` |
| `GET /api/v1/documents` filtro `review_status == "confirmed"` | Ausente | `list_documents` selecciona todos los documentos (`del user`) |
| `GET /api/v1/receipts/summary` filtro `review_status == "confirmed"` | Ausente | `build_summary` no filtra por `review_status` |
| `POST /api/v1/search` filtro `review_status == "confirmed"` | Ausente | `build_filters` / `SearchFilters` no incluye `review_status` |
| `POST /api/v1/query` filtro `review_status == "confirmed"` | Ausente | `_query_filters` no incluye `review_status` |
| `PATCH /api/v1/documents/{id}/receipt` → `review_status = "confirmed"` | Ausente | `patch_document_receipt` no modifica `review_status` |
| `POST /api/v1/documents/confirm-batch` | Ausente | Endpoint no existe |
| `GET /api/v1/documents/{id}/preview` | Ausente | Endpoint no existe |
| PyMuPDF (`pymupdf`) | Presente | Ya en `pyproject.toml` dependencias (G-8 OK) |
| Pillow (`Pillow`) | Presente | Ya en `pyproject.toml` dependencias (G-8 OK) |
| Auth `current_user` | Presente | Dependencia ya implementada en `core/dependencies.py` |
| Protección de origen (cookie) | Presente | Middleware en `main.py` y `require_cookie_write_origin` |

---

## 2. Hallazgos por área de revisión

### 2.1 Migración dual `documents.review_status` (SQLite + PostgreSQL)

**Severidad:** MEDIUM · **Evidencia:** INDICATIVE · **Cobertura:** LIMITED · **Recomendación:** REMEDIATE

La columna `review_status` no existe en ninguna capa (modelo SQLAlchemy, migración Alembic, esquemas Pydantic). Debe crearse una nueva revisión Alembic en `backend/alembic/versions/` que añada la columna con:

- Tipo: `String(16)`
- Nullable: `False`
- `server_default="confirmed"`
- CHECK constraint: `review_status IN ('draft', 'confirmed')`
- Compatibilidad dual: `batch_op` para SQLite (requerido por `render_as_batch`), `op.add_column` directo para PostgreSQL

Patrón existente en la migración `a7ef2dbdf480_core_persistence_schema.py`: usa `bind.dialect.name` para bifurcar entre SQLite y PostgreSQL, y `op.batch_alter_table` para operaciones que lo requieren en SQLite. La nueva migración debe seguir ese mismo patrón.

**Condición remediable:** El Developer debe crear la migración siguiendo el patrón dialect-aware existente, añadir `review_status` al modelo `Document`, y exponer `review_status: Literal["draft", "confirmed"]` en `DocumentSummaryResponse` y `DocumentDetailResponse`. El `server_default="confirmed"` garantiza retrocompatibilidad con documentos existentes.

---

### 2.2 Control de acceso y límites anti-DoS de `GET /api/v1/documents/{document_id}/preview`

**Severidad:** HIGH · **Evidencia:** INDICATIVE · **Cobertura:** LIMITED · **Recomendación:** REMEDIATE

El endpoint `/preview` no existe. El paquete SDD especifica:

- Parámetros: `page: int = Query(1, ge=1)`, `thumbnail: bool = Query(False)`
- Auth: `Depends(current_user)` (ya disponible)
- Imagen (`image/*`: devuelve la imagen; `thumbnail=True` → redimensionada con Pillow máx. 240x240, PNG
- PDF (`application/pdf`): validar `1 <= page <= len(pdf)` → 404/422 fuera de rango; renderizar con PyMuPDF (dpi=144 normal; dpi=72 y máx 240px si `thumbnail=True`); `image/png` con `Content-Disposition: inline` y `X-Content-Type-Options: nosniff`
- Sin fuga de rutas del servidor ni memoria descontrolada

**Preocupaciones anti-DoS identificadas (pre-código):**

1. **Renderizado de página PDF sin límite de páginas:** PyMuPDF puede renderizar páginas grandes; se debe respetar el límite existente `MAX_PDF_PAGES = 100` (en `validation.py`) y limitar el dpi para evitar explosión de memoria.
2. **Imágenes sin límite de píxeles:** Pillow tiene `Image.MAX_IMAGE_PIXELS`; se debe honrar `MAX_IMAGE_PIXELS = 40_000_000` ya definido en `validation.py`.
3. **Ruta del archivo:** El documento se lee mediante `storage_rel_path` almacenado en BD (no controlado directamente por el usuario), lo que mitiga path traversal. El `document_id` se usa solo como clave de búsqueda en BD.
4. **Cabeceras de seguridad:** `X-Content-Type-Options: nosniff` y `Content-Disposition: inline` deben establecerse explícitamente en la respuesta.

**Condición remediable:** El Developer debe implementar el endpoint con validación de rango de página, límites de dpi y dimensiones de miniatura, uso de `storage_rel_path` desde BD (sin concatenar entrada de usuario en rutas de sistema), y cabeceras de seguridad. Los límites de `validation.py` (`MAX_PDF_PAGES`, `MAX_IMAGE_PIXELS`) deben reutilizarse.

---

### 2.3 Validación RBAC/integridad de `POST /api/v1/documents/confirm-batch`

**Severidad:** MEDIUM · **Evidencia:** INDICATIVE · **Cobertura:** LIMITED · **Recomendación:** REMEDIATE

El endpoint no existe. El paquete SDD especifica:

- Autenticado (`Depends(current_user)`)
- Origen protegido (`require_cookie_write_origin` o equivalente, como en `import_folder`)
- Recibe `document_ids: list[str]`
- Confirma todos en una transacción única
- Devuelve `{ confirmed: int, document_ids: list[str] }`

**Preocupaciones identificadas (pre-código):**

1. **Protección de origen:** El middleware de `main.py` ya rechaza peticiones con cookie de sesión y origen no permitido. El endpoint `confirm-batch` debe llamar explícitamente a `require_cookie_write_origin` (patrón ya usado en `import_folder` y `reextract_document`).
2. **Transacción atómica:** La confirmación de múltiples documentos debe hacerse en una sola transacción (`session.commit()` al final, con `rollback` ante error).
3. **Integridad:** Solo documentos existentes deben ser confirmados; documentos no existentes deben ignorarse o fallar (el paquete SDD no especifica comportamiento exacto; se recomienda devolver solo los confirmados exitosamente).
4. **RBAC:** Cualquier usuario autenticado (`admin` o `user`) puede confirmar documentos (sin restricción de propiedad, según el paquete SDD).

**Condición remediable:** El Developer debe crear el endpoint con auth, protección de origen, transacción única, y respuesta con el formato especificado.

---

### 2.4 Aislamiento de borradores `draft`

**Severidad:** HIGH · **Evidencia:** INDICATIVE · **Cobertura:** LIMITED · **Recomendación:** REMEDIATE

Los siguientes endpoints deben filtrar exclusivamente `review_status == "confirmed"` pero actualmente no lo hacen (porque la columna no existe):

1. **`GET /api/v1/documents` (`list_documents`):** Selecciona todos los documentos (`del user`, sin filtro de estado).
2. **`GET /api/v1/receipts/summary` (`build_summary`):** Hace join con `Document` pero no filtra por `review_status`.
3. **`POST /api/v1/search`:** `build_filters` / `SearchFilters` no incluye `review_status`; las consultas SQL de búsqueda no filtran por estado.
4. **`POST /api/v1/query`:** `_query_filters` no incluye `review_status`.

Los siguientes endpoints deben operar sobre `draft` y `confirmed` (sin filtro de estado):

1. `GET /api/v1/documents/{id}` — obtener documento individual
2. `GET /api/v1/documents/{id}/preview` — vista previa
3. `PATCH /api/v1/documents/{id}/receipt` — edición de recibo (debe SET `review_status = "confirmed"` tras éxito)
4. `POST /api/v1/documents/{id}/reextract` — re-extracción
5. `DELETE /api/v1/documents/{id}` — eliminación

**Condición remediable:** El Developer debe añadir `where(Document.review_status == "confirmed")` (o equivalente en las consultas de búsqueda) a `list_documents`, `build_summary`, `run_search` y `run_query`. Los endpoints individuales no deben filtrar por estado. `PATCH /receipt` debe establecer `document.review_status = "confirmed"` tras commit exitoso.

---

### 2.5 Datos sintéticos

**Severidad:** INFO · **Evidencia:** INDICATIVE · **Cobertura:** SUFFICIENT · **Recomendación:** DEFER

El requisito es 100 % datos sintéticos, sin datos privados reales en código/pruebas/reportes. El repositorio actual cumple este requisito (basado en el historial de auditorías previas). No se encontraron datos reales en el código revisado.

**Condición:** El Developer debe mantener 100 % datos sintéticos en las nuevas pruebas y no incluir datos privados en reportes.

---

### 2.6 Límites G-5 / G-7 / G-8 / G-11 / G-12

**Severidad:** INFO · **Evidencia:** CORROBORATED · **Cobertura:** SUFFICIENT · **Recomendación:** DEFER

| Límite | Estado | Verificación |
|---|---|---|
| G-5: No APIs LLM reales | CUMPLE | No hay llamadas a APIs LLM pagas; adaptadores opcionales detrás de `LlmProviderPort` |
| G-7: No Docker | CUMPLE | No hay `docker-compose.yml` ni Docker en el proyecto |
| G-8: No dependencias nuevas | CUMPLE | `pymupdf` y `Pillow` ya están en `pyproject.toml` |
| G-11: No borrar `temporary/` | CUMPLE | `temporary/` está intacto |
| G-12: No git push | CUMPLE | Solo commits locales en `main`, sin remoto |

---

## 3. Cobertura de Git

El escaneo de auditoría cubrió el **árbol de trabajo actual (`HEAD`)** de la rama `main` (26 commits, hasta `ea040b4`). No se escanearon refs remotos ni historial completo más allá de `HEAD` porque no existe remoto configurado (G-12: sin `git push` ni remoto).

---

## 4. Recomendaciones (RESUMEN)

| ID | Área | Severidad | Recomendación | Estado |
|---|---|---|---|---|
| PRE-01 | Migración dual `review_status` | MEDIUM | REMEDIATE: Crear revisión Alembic dialect-aware (SQLite batch + PostgreSQL), añadir columna al modelo `Document`, exponer en esquemas Pydantic | Pendiente (Developer) |
| PRE-02 | Endpoint `/preview` | HIGH | REMEDIATE: Implementar con auth, validación de página, límites PyMuPDF/Pillow, cabeceras `nosniff` + `inline`, sin fuga de rutas | Pendiente (Developer) |
| PRE-03 | Endpoint `confirm-batch` | MEDIUM | REMEDIATE: Implementar con auth, protección de origen, transacción única, respuesta `{ confirmed, document_ids }` | Pendiente (Developer) |
| PRE-04 | Aislamiento `draft` en listado/resumen/búsqueda/consulta | HIGH | REMEDIATE: Añadir filtro `review_status == "confirmed"` a `list_documents`, `build_summary`, `run_search`, `run_query` | Pendiente (Developer) |
| PRE-05 | `PATCH /receipt` → `review_status = "confirmed"` | MEDIUM | REMEDIATE: Establecer `document.review_status = "confirmed"` tras edición exitosa de recibo | Pendiente (Developer) |
| PRE-06 | Campos `review_status` en ingestión e import-folder | MEDIUM | REMEDIATE: Aceptar `review_status` opcional en `POST /documents` y `as_draft` en `FolderImportRequest` | Pendiente (Developer) |
| PRE-07 | Datos sintéticos | INFO | DEFER: Mantener 100 % sintético en pruebas y reportes | Pendiente (Developer) |
| PRE-08 | Límites G-5/G-7/G-8/G-11/G-12 | INFO | DEFER: Todos cumplidos en línea base | N/A |

---

## 5. Dictamen PRE

**Veredicto:** `READY_WITH_CONCERNS`

**Justificación:** No se identificaron hallazgos bloqueantes (`BLOCKED`). Todos los hallazgos son condiciones remediables que el Developer puede abordar durante la implementación de `IMP4-T01`. La línea base del proyecto es sólida (migraciones duales existentes, auth ya implementado, protección de origen ya presente, PyMuPDF y Pillow ya como dependencias, suites en verde en ambos órdenes).

**Condiciones previas para que el Developer comience a escribir código:**

1. Crear la migración Alembic para `documents.review_status` compatible con SQLite y PostgreSQL.
2. Añadir `review_status` al modelo `Document` y a `DocumentSummaryResponse` / `DocumentDetailResponse`.
3. Implementar `GET /api/v1/documents/{document_id}/preview` con todos los límites anti-DoS y cabeceras de seguridad.
4. Implementar `POST /api/v1/documents/confirm-batch` con auth, origen protegido y transacción atómica.
5. Añadir filtro `review_status == "confirmed"` a `list_documents`, `build_summary`, `run_search`, `run_query`.
6. Establecer `document.review_status = "confirmed"` en `PATCH /receipt` tras éxito.
7. Aceptar `review_status` opcional en `POST /documents` y `as_draft` en `import-folder`.
8. Mantener 100 % datos sintéticos en todas las pruebas nuevas.
9. Ejecutar `check-hygiene.py = 0` tras cada escritura.

**No se declara `RIESGO ACEPTADO`** en ningún hallazgo (no se requiere ID `G-10` porque no hay riesgos aceptados).

---

## 6. Ruta del reporte de auditoría

`reports/audits/IMP4/IMP4-T01-auditor.md`

---

**El Developer NO puede escribir código de producción hasta recibir este dictamen PRE no bloqueante.** Tras este dictamen, el Developer está autorizado a implementar las condiciones remediables listadas en §4.

---

# 7. Dictamen POST — IMP4-T01 (P-05-IMP4)

**Fecha POST:** 2026-11-26  
**Commit auditado:** `9871a16` (HEAD de `main`)  
**Cobertura de Git:** escaneo del árbol de trabajo en `HEAD` (commit `9871a16`), sin remoto ni refs remotos (G-12: sin `git push` ni remoto configurado).

---

## 7.1 Revisión de hallazgos PRE tras implementación

Cada hallazgo PRE se revisa post-implementación con evidencia verificada en código fuente, pruebas y ejecuciones de calidad.

### POST-01 — Migración dual `documents.review_status` (SQLite + PostgreSQL)

- **Severidad:** MEDIUM → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** REMEDIATE (aplicado)

Verificado en `backend/alembic/versions/d4e5f6a7b8c9_review_status_column.py`:
- Columna `review_status`: `String(16)`, `nullable=False`, `server_default="confirmed"`
- CHECK constraint `ck_documents_review_status`: `review_status IN ('draft', 'confirmed')`
- Patrón dialect-aware: `op.add_column` + `op.create_check_constraint` para PostgreSQL; `op.batch_alter_table` con `copy_from` para SQLite
- Índices existentes de `documents` recreados en batch (SQLite) para evitar pérdida por recreación de tabla

Verificado en `backend/app/adapters/db/models.py`:
- `Document.review_status: Mapped[str]` añadido a `__table_args__` CheckConstraint y columna mapeada con `default="confirmed"`, `server_default="confirmed"`

### POST-02 — Endpoint `GET /api/v1/documents/{document_id}/preview`

- **Severidad:** HIGH → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** REMEDIATE (aplicado)

Verificado en `backend/app/modules/ingestion/routes.py`:
- Auth: `Depends(current_user)` ✅
- Parámetros: `page: int = Query(1, ge=1)`, `thumbnail: bool = Query(False)` ✅
- Validación de página PDF: `page > MAX_PDF_PAGES` → 404; `page < 1 or page > page_count` → 404 ✅
- Renderizado PyMuPDF: dpi=144 normal; dpi=72 y máx 240px si `thumbnail=True` ✅
- Imagen: `thumbnail=True` → redimensionada con Pillow (máx 240x240, PNG) ✅
- Cabeceras de seguridad: `Content-Disposition: inline` y `X-Content-Type-Options: nosniff` en imagen y PDF ✅
- Sin fuga de rutas: lectura mediante `storage_rel_path` de BD, sin concatenar entrada de usuario ✅
- Límites anti-DoS: `MAX_PDF_PAGES` reutilizado de `validation.py` ✅

### POST-03 — Endpoint `POST /api/v1/documents/confirm-batch`

- **Severidad:** MEDIUM → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** REMEDIATE (aplicado)

Verificado en `backend/app/modules/ingestion/routes.py`:
- Auth: `Depends(current_user)` ✅
- Origen protegido: `require_cookie_write_origin(request, app_settings)` ✅
- Transacción atómica: `session.commit()` al final con `session.rollback()` ante error ✅
- Recibe `document_ids: list[str]`; ignora IDs no existentes ✅
- Devuelve `{ confirmed: int, document_ids: list[str] }` ✅

### POST-04 — Aislamiento de borradores `draft`

- **Severidad:** HIGH → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** REMEDIATE (aplicado)

Verificado:
- `GET /api/v1/documents` (`list_documents`): filtra `Document.review_status == "confirmed"` ✅
- `GET /api/v1/receipts/summary` (`build_summary`): filtra conteos, totales y recibidos recientes por `review_status == "confirmed"` ✅
- `POST /api/v1/search`: FTS5 SQL con `AND d.review_status = 'confirmed'`; candidatos semánticos con `.where(Document.review_status == "confirmed")`; `apply_filters` filtra por `filters.review_status`; `routes.py` pasa `review_status="confirmed"` ✅
- `POST /api/v1/query`: `_query_filters` pasa `review_status="confirmed"`; candidatos léxicos y semánticos filtrados por estado en BD ✅
- Endpoints individuales (`GET /{id}`, `GET /preview`, `PATCH /receipt`, `POST /reextract`, `DELETE`): operan sobre `draft` y `confirmed` (sin filtro de estado) ✅

### POST-05 — `PATCH /api/v1/documents/{id}/receipt` → `review_status = "confirmed"`

- **Severidad:** MEDIUM → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** REMEDIATE (aplicado)

Verificado en `patch_document_receipt` (`routes.py`): tras `apply_receipt_patch` exitoso, establece `document.review_status = "confirmed"` antes de `session.commit()` ✅

### POST-06 — Campos `review_status` en ingestión e import-folder

- **Severidad:** MEDIUM → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** REMEDIATE (aplicado)

Verificado:
- `POST /api/v1/documents`: campo de formulario opcional `review_status` (`"draft"` | `"confirmed"`, default `"confirmed"`); añadido al set de campos permitidos ✅
- `POST /api/v1/documents/import-folder`: `as_draft: bool = False` en `FolderImportRequest`; `run_folder_import` establece `review_status="draft"` cuando `as_draft=True` ✅
- Esquemas: `DocumentSummaryResponse.review_status` y `DocumentDetailResponse.review_status` como `Literal["draft", "confirmed"]` ✅

### POST-07 — Datos sintéticos

- **Severidad:** INFO → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** DEFER (mantenido)

Todas las pruebas nuevas usan datos 100 % sintéticos. No se encontraron datos privados en código ni reportes.

### POST-08 — Límites G-5 / G-7 / G-8 / G-11 / G-12

- **Severidad:** INFO → **Estado:** REMEDIATED
- **Evidencia:** CORROBORATED
- **Cobertura:** SUFFICIENT
- **Recomendación:** DEFER (mantenido)

| Límite | Estado |
|---|---|
| G-5: No APIs LLM reales | CUMPLE |
| G-7: No Docker | CUMPLE |
| G-8: No dependencias nuevas | CUMPLE |
| G-11: No borrar `temporary/` | CUMPLE |
| G-12: No git push | CUMPLE |

---

## 7.2 Pruebas y calidad verificadas

| Evidencia | Resultado |
|---|---|
| Pruebas CA-02 (aislamiento `draft`) | 13/13 PASSED (`test_review_status.py`) |
| Pruebas CA-03 (endpoint `/preview`) | 6/6 PASSED (`test_preview.py`) |
| Suite backend orden canónico | 556 passed, 3 skipped, 0 failed |
| Suite backend orden invertido | 556 passed, 3 skipped, 0 failed |
| `ruff check` | 0 errores |
| `mypy --strict` | 0 errores, 82 archivos |
| `uv audit` | 0 vulnerabilidades, 73/74 paquetes |
| `check-hygiene.py` | 0 findings (P4=0) |

---

## 7.3 Declaración de riesgos aceptados

**No se declara `RIESGO ACEPTADO`** en ningún hallazgo POST. No se requiere ID `G-10` porque no hay riesgos aceptados. Todas las recomendaciones PRE fueron remediadas.

---

## 7.4 Dictamen POST final

**Veredicto:** `READY`

**Justificación:** Todas las condiciones remediables del dictamen PRE (PRE-01 a PRE-08) han sido implementadas y verificadas post-implementación en el commit `9871a16`. La migración Alembic dual `review_status` está aplicada con CheckConstraint en modelo y esquema. El endpoint `/preview` implementa auth, validación de página y cabeceras seguras. El endpoint `confirm-batch` implementa auth, origen protegido y transacción atómica. El aislamiento de `draft` está presente en listado, resumen, búsqueda y consulta. `PATCH /receipt` establece `review_status = "confirmed"` tras éxito. Las pruebas TDD (19) pasan, la suite completa en ambos órdenes está en verde (556 passed, 0 failed), y `check-hygiene.py = 0`.

**Condiciones pendientes para cierre del Architect (DoD):**
1. Tester `PASSED` independiente en `IMP4-T01-tester.md` (pendiente, rol Tester).
2. Commit local en `main` tras reportes completos (pendiente, tras auditoría y tester).

---

## 8. Ruta del reporte de auditoría

`reports/audits/IMP4/IMP4-T01-auditor.md`
