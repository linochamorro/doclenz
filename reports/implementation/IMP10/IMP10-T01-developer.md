# IMP10-T01 — Developer · parser de emisor, bulk-delete y `can_delete`

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T01` · **Rol:** `developer` · **Fecha:** `2026-12-03`
- **Base Git:** `d01c995` (`docs(P-05-IMP9): cierra sesion de 8h y restauracion de archivos`), sin `git push`.
- **Alcance:** CA-04 (`_issuer_name`), CA-05 backend (`POST /api/v1/documents/bulk-delete` + `SearchResult.can_delete`) y regeneración de contratos. **Sin tocar** `frontend/src/**` salvo `schema.ts` regenerado, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/` ni `IMP2/`.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM · Sin `G-10`.
- **Estado:** `DONE_WITH_CONCERNS` (una observación no bloqueante de tooling heredada, §7).

## 1. Causa raíz (CA-04)

`_issuer_name()` recorría la cabecera de arriba abajo y devolvía la primera línea con
≥ 2 palabras. En comprobantes con logotipo multilínea y eslogan, esa primera línea
(`GRUPO ANDINO`) ganaba antes de llegar a la razón social completa situada justo
encima de `RUC:`. El mismo patrón truncaba la razón social cuando el sufijo
societario estaba en la línea correcta pero existía una línea de logo previa.

Reproducción RED (100 % sintética):

| Caso | Resultado con el parser previo | Esperado |
|---|---|---|
| logo 2 líneas + eslogan + razón social + `RUC:` | `GRUPO ANDINO` | `Inversiones Andinas del Perú S.A.C.` |
| `PUNTO DE VENTA CENTRAL` sobre `Distribuidora Norteña S.A.C.` | `PUNTO DE VENTA CENTRAL` | `Distribuidora Norteña S.A.C.` |
| `GRUPO ANDINO` sobre `Distribuidora Central` | `GRUPO ANDINO` | `Distribuidora Central` |

Evidencia: `reports/implementation/IMP10/evidence/IMP10-T01-dev-red-unit.txt` (**3 failed / 4 passed**).

## 2. Cambios implementados

### 2.1 CA-04 — `_issuer_name` (`backend/app/domain/receipts.py`)

| Elemento | Cambio |
|---|---|
| `_ISSUER_NAME_LABEL` | Se conserva como **prioridad máxima** (sin cambios) |
| `_RUC_LABEL` | Etiqueta RUC reutilizable (`\bR\.?\s*U\.?\s*C\.?\b`) |
| `_CORPORATE_SUFFIX` | Sufijos societarios `S.A.C. (S.)`, `S.R.L.`, `E.I.R.L.`, `S.C.R.L.`, `S.A.S.`, `S.A.` |
| `_STREET_PREFIX` | Rechaza `Av.`, `Jr.`, `Calle`, `Urb.`, `Mz.`, `Lt.`, `Local`, etc. |
| `_is_issuer_name_candidate` | Descarta vacías, etiquetas, cabeceras de tabla, secciones de totales, direcciones, títulos (`FACTURA/BOLETA/TICKET/PASARELA`) y ruido numérico (`\d{4,}`); exige letras, longitud ≥ 6 y ≥ 2 palabras o sufijo |
| `_issuer_name_above_ruc` | Localiza la línea `RUC:` del emisor y escanea **hacia atrás**; prioriza la candidata con sufijo societario; si no hay, la válida más cercana al RUC |
| `_issuer_name` | Etiqueta explícita → búsqueda sobre el RUC → escaneo descendente **solo como fallback** (se eliminó el retorno de la primera línea arbitraria) |

### 2.2 CA-05 — `POST /api/v1/documents/bulk-delete`

| Archivo | Cambio |
|---|---|
| `backend/app/modules/ingestion/schemas.py` | `BulkDeleteRequest` (`document_ids`, `1..200`, `extra="forbid"`), `BulkDeleteResponse` (`deleted_ids`, `forbidden_ids`, `not_found_ids`) |
| `backend/app/modules/ingestion/routes.py` | `bulk_delete_documents`: `require_cookie_write_origin` → dedup preservando orden → RBAC por documento → `session.delete` en cascada → **commit único** → borrado físico tolerante |

Reglas aplicadas:

1. `unique_ids = list(dict.fromkeys(payload.document_ids))`: dedup sin alterar el orden.
2. RBAC por documento: `admin` borra cualquiera; `user` solo si `uploaded_by == user.id`.
3. Clasificación en tres listas ordenadas por entrada: `deleted_ids`, `forbidden_ids` (ajenos, intactos) y `not_found_ids` (inexistentes).
4. La BD se confirma en un único commit; si falla, `rollback` y `500 BULK_DELETE_FAILED`.
5. Los archivos físicos se eliminan **después** del commit con `_delete_replaced_files` (tolera `FileNotFoundError`/`OSError`/`StoragePathError`) y una salvaguarda final impide que un fallo del adaptador revierta o enmascare el borrado ya confirmado.
6. La ruta `POST /bulk-delete` se declara antes de `GET /{document_id}`; al ser métodos distintos no colisiona y ningún documento puede interceptarla (verificado en RED: antes de implementarla el router devolvía `405` por el `DELETE /{document_id}` parcialmente coincidente).

### 2.3 CA-05 — `SearchResult.can_delete`

| Archivo | Cambio |
|---|---|
| `backend/app/modules/search/schemas.py` | `can_delete: bool = True` |
| `backend/app/modules/search/routes.py` | Carga los `Document` de los `document_id` de la página y calcula `can_delete = user.role == "admin" or document.uploaded_by == user.id`; documento ausente ⇒ `false` para `user` |

### 2.4 Contratos

`docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y
`docs/architecture/contracts-manifest.json` regenerados con
`tools/scripts/export-contracts.py`. `operationId` nuevo y único:
`bulk_delete_documents_api_v1_documents_bulk_delete_post`.

## 3. TDD — RED → GREEN

### 3.1 RED real

| Suite | Resultado | Evidencia |
|---|---|---|
| `tests/unit/ingestion/test_receipt_issuer_name.py` | **3 failed / 4 passed** | `IMP10-T01-dev-red-unit.txt` |
| `tests/integration/ingestion/test_bulk_delete.py` | **7 failed / 1 passed** (endpoint inexistente: `405`) | `IMP10-T01-dev-red-bulk-delete.txt` |
| `tests/integration/search/test_search_can_delete.py` + DTO | **5 failed** (`KeyError: 'can_delete'`) | `IMP10-T01-dev-red-can-delete.txt` |

### 3.2 GREEN

| Suite | Resultado | Evidencia |
|---|---|---|
| Parser + clasificador existente | **30 passed** | `IMP10-T01-dev-green-focused.txt` |
| `test_bulk_delete.py` | **9 passed** | `IMP10-T01-dev-green-focused.txt` |
| `tests/integration/search` | **64 passed** | `IMP10-T01-dev-green-focused.txt` |

### 3.3 Cobertura añadida (20 pruebas nuevas)

| CA | Pruebas | Detalle |
|---|---|---|
| CA-04 | 7 (`tests/unit/ingestion/test_receipt_issuer_name.py`) | logo 2 líneas + eslogan + razón social sobre `RUC:`; sufijo societario; etiqueta explícita tiene prioridad; candidata más cercana sin sufijo; se descarta dirección; fallback descendente sin candidata sobre el RUC; etiqueta tras el RUC sin regresión |
| CA-05 bulk | 9 (`tests/integration/ingestion/test_bulk_delete.py`) | admin borra varios (BD + archivo); `user` con mezcla propios/ajenos/inexistentes; dedup ordenada; archivo físico ausente; `FileNotFoundError` + fallo inesperado de almacenamiento sin revertir BD; Origin ausente/forjado `403` y Origin permitido `200`; límites 1..200 (200 aceptados, vacío y 201 rechazados `422`); fallo de commit `500 BULK_DELETE_FAILED` con rollback; `GET /{id}` no se ve afectado |
| CA-05 búsqueda | 4 (`tests/integration/search/test_search_can_delete.py`) | admin ⇒ `true` en todos; `user` ⇒ `false` en ajenos; `user` ⇒ `true` en propio; admin ⇒ `true` en documento de un `user` |

Se actualizó una prueba existente (`test_search_dto_matches_planned_contract`) para
incluir `can_delete` en el conjunto exacto de claves del DTO.

## 4. Verificación backend

| Corrida | Comando | Resultado |
|---|---|---|
| Canónico | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration tests/evals -q --basetemp tests/.tmp/pytest-imp10-t01-canonical` | **714 passed, 3 skipped, 0 failed** (410.08 s) |
| Invertido | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/evals tests/integration tests/unit -q --basetemp tests/.tmp/pytest-imp10-t01-inverted` | **714 passed, 3 skipped, 0 failed** (408.87 s) |

Aritmética: base `694` + `20` nuevas = `714` (7 CA-04 + 9 bulk-delete + 4 `can_delete`).
Evidencias: `IMP10-T01-dev-backend-canonical.txt` e `IMP10-T01-dev-backend-inverted.txt`.

## 5. Contratos

| Comprobación | Resultado |
|---|---|
| `uv run --project backend python tools/scripts/export-contracts.py` | exportado y hashes validados |
| `... export-contracts.py --check` | **0 drift** |
| `tests/unit/test_contract_guard.py` | **4/4 passed** |
| `test_contract_guard.py` + `test_imp6_contracts.py` + `test_route_consistency.py` | **13 passed** (incluye `operationId` únicos) |

Evidencia: `IMP10-T01-dev-contracts.txt`. `schema.ts` solo fue regenerado
(`BulkDeleteRequest`, `BulkDeleteResponse`, `SearchResult.can_delete`).

## 6. Estáticos e higiene

| Comprobación | Resultado |
|---|---|
| `uv run ruff check .` (backend) | **0** |
| `uv run mypy --strict app` (backend) | **0** en 87 archivos |
| `uv audit` (backend) | **0** vulnerabilidades (74 paquetes) |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP10-T01-dev-static-backend.txt`, `IMP10-T01-dev-hygiene.txt`.
Las rutas absolutas de salida de pytest se normalizaron a `<PROJECT_ROOT>` antes de
escribir las evidencias (incluida la variante con `/`).

## 7. Problemas y decisiones (7 campos)

| # | Campo | Detalle |
|---|---|---|
| 1 | **Problema** | El escaneo descendente devolvía la primera línea de logo/eslogan en lugar de la razón social sobre `RUC:`. |
| 2 | **Causa** | `_issuer_name()` priorizaba orden de aparición, no proximidad al RUC ni sufijo societario. |
| 3 | **Solución** | Búsqueda hacia atrás desde la línea `RUC:` con filtros de candidatas y prioridad de sufijo; descendente solo como fallback. |
| 4 | **Alternativas descartadas** | (a) Tomar siempre la línea inmediatamente anterior: falla si es dirección o etiqueta; (b) heurística por tamaño de fuente: no disponible en texto OCR plano. |
| 5 | **Riesgo residual** | Un logo que contenga literalmente un sufijo societario (`... S.A.C.`) podría competir con la razón social; mitigado al exigir que sea la candidata válida y priorizar sufijo solo dentro de la cabecera del emisor. |
| 6 | **Verificación** | 714 + 714 en ambos órdenes, 30 GREEN focalizados, 0 drift/guardia 4/4, ruff/mypy/audit/higiene en 0. |
| 7 | **Observación no bloqueante** | Al mezclar `tests/integration/ingestion` y `tests/integration/search` en una sola invocación pytest, sus `conftest.py` homónimos colisionan (`OBS-02` heredada, tooling): se ejecutaron por separado; la corrida canónica completa sí pasa. |

## 8. Archivos tocados

| Archivo | Tipo |
|---|---|
| `backend/app/domain/receipts.py` | CA-04 |
| `backend/app/modules/ingestion/schemas.py` | CA-05 DTOs |
| `backend/app/modules/ingestion/routes.py` | CA-05 endpoint |
| `backend/app/modules/search/schemas.py` | CA-05 `can_delete` |
| `backend/app/modules/search/routes.py` | CA-05 cálculo RBAC |
| `docs/architecture/openapi-v1.json`, `contracts-manifest.json`, `frontend/src/shared/api/schema.ts` | Contratos regenerados |
| `tests/unit/ingestion/test_receipt_issuer_name.py` | Nuevo (CA-04) |
| `tests/integration/ingestion/test_bulk_delete.py` | Nuevo (CA-05) |
| `tests/integration/search/test_search_can_delete.py` | Nuevo (CA-05) |
| `tests/integration/search/test_search_api.py` | DTO actualizado |
| `reports/implementation/IMP10/IMP10-T01-developer.md` + `evidence/IMP10-T01-dev-*` | Este reporte y evidencias |

Sin `git push`, sin `temporary/`, sin dependencias nuevas.

## 9. Loop 1 — correctivo `IMP10-T03` (MEDIUM del Auditor)

**Base:** `4b40c52` · **Fecha:** `2026-12-03` · **Alcance:** solo `backend/app/domain/receipts.py`, `backend/app/modules/ingestion/routes.py`, dos pruebas y este reporte. Sin contratos, sin frontend, sin `tests/e2e/` ni reportes E2E, sin `STATE.md`/`tasks.md`.

### 9.1 `A01` — dirección sin prefijo capturada como razón social

- **Causa:** `_is_issuer_name_candidate` aceptaba cualquier línea sin sufijo societario con ≥ 2 palabras; `Los Olivos 321, Lima` era candidata válida y, al no haber sufijo, se devolvía como la más cercana al RUC.
- **Corrección:** si la línea **no** tiene `_CORPORATE_SUFFIX`, se rechaza cuando contiene cualquier dígito (`\d`) o coma. Se conservan los filtros de etiqueta, tabla, totales, dirección con prefijo (`_ADDRESS_LABEL`, `_CUSTOMER_ADDRESS_LABEL`, `_STREET_PREFIX`), títulos y `\d{4,}`. Las razones sociales con sufijo mantienen su prioridad y no quedan sujetas a la nueva regla.
- **RED:** `test_rejects_address_without_prefix_above_ruc` devolvía `Los Olivos 321, Lima` en lugar de `Comercial del Sur` (**1 failed / 9 passed**).
- **GREEN:** parser + clasificador + IGV **43 passed**; incluye los 3 casos nuevos:
  1. empresa sin sufijo + dirección sin prefijo → empresa;
  2. dirección con prefijo `Av.` sigue rechazada;
  3. empresa con sufijo sigue priorizada frente a la dirección sin prefijo;
  4. fixtures existentes (logo/eslogan, etiqueta explícita, fallback, BOLETA legacy) sin regresión.

### 9.2 `A02` — archivos huérfanos en `bulk-delete`

- **Causa:** `_delete_replaced_files` capturaba solo `FileNotFoundError`/`OSError`/`StoragePathError`; un `RuntimeError` inesperado de `storage.delete` salía del bucle y el `except Exception` del endpoint lo silenciaba, dejando sin intentar los archivos restantes.
- **Corrección:** `except Exception: continue` **por archivo** (el resto del lote siempre se intenta) y `except Exception: return` al resolver el adaptador. El helper ya no puede propagar; el borrado en BD confirmado nunca se revierte ni se enmascara.
- **RED:** `test_bulk_delete_continues_file_cleanup_after_unexpected_error` falló porque el segundo `delete` no se ejecutaba (**1 failed / 9 passed**).
- **GREEN:** **10 passed**; el primer `delete` lanza `RuntimeError`, el segundo se ejecuta de verdad, el endpoint responde `200`, `deleted_ids` conserva el orden y ambas filas de BD ya no existen.

### 9.3 Verificación del loop

| Comprobación | Resultado |
|---|---|
| Backend canónico (`tests/unit tests/integration tests/evals`) | **718 passed, 3 skipped, 0 failed** (393.57 s) |
| Backend invertido (`tests/evals tests/integration tests/unit`) | **718 passed, 3 skipped, 0 failed** (412.59 s) |
| `ruff check .` (backend) | **0** |
| `mypy --strict app` (backend) | **0** en 87 archivos |
| `check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP10-T03-loop1-red.txt`, `IMP10-T03-loop1-green.txt`, `IMP10-T03-loop1-suite.txt`, `IMP10-T03-loop1-static.txt`, `IMP10-T03-loop1-hygiene.txt`.
Sin cambios de contrato: `export-contracts.py --check` confirmó **0 drift** (el esquema OpenAPI no cambió al ser un correctivo de comportamiento).
