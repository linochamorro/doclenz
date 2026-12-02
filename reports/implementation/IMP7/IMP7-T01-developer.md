# IMP7-T01 — Developer: detección de duplicados y reemplazo seguro en `confirm-batch`

- **Estado:** `DONE`
- **Rol:** `Developer` · **Fase:** `P-05-IMP7` · **Tarea:** `IMP7-T01` · **Riesgo:** 3
- **Base:** `HEAD 719f644` · **Fecha:** `2026-12-02`
- **Ámbito:** backend de `CA-03` + contratos para `CA-03`/`CA-04`.
- **Dependencias nuevas:** ninguna (`backend/pyproject.toml` y `backend/uv.lock` sin cambios).

---

## 1. Causa raíz y diseño implementado

**Defecto/carencia:** el flujo de lote confirmaba siempre un comprobante nuevo sin comprobar si ya existía uno confirmado con la misma tupla SUNAT `(tipo, serie, correlativo)`, y no existía forma segura de resolver un duplicado reemplazando el anterior. Tampoco había detección de dos borradores repetidos dentro del mismo lote.

**Diseño aplicado (decidido por Architect):**

1. **Normalización pura** en `backend/app/modules/ingestion/duplicates.py` (nuevo):
   - `normalize_receipt_key(receipt_type, series, correlative)` → `(type.lower(), series.strip().upper(), correlative.strip())` o `None` si falta/queda vacío cualquiera de los tres.
   - `batch_duplicate_ids(entries)` agrupa ids por clave completa preservando el orden de entrada, deduplica ids repetidos y deja `[]` para tuplas incompletas o sin pareja.
2. **`POST /api/v1/documents/check-duplicates`** (cookie/CSRF `Origin`):
   - Body `{document_ids: [1..200]}`, deduplicado conservando orden.
   - Solo considera borradores accesibles (`admin` o propietario) con `Receipt`; omite ids inexistentes, ya confirmados, sin `Receipt` o ajenos **sin exponer ningún dato de esos ids**.
   - Por borrador devuelve `document_id`, `receipt_type`, `series`, `correlative`, `matches` y `batch_duplicate_ids`.
   - `matches`: confirmados (`documents.review_status = 'confirmed'` + `receipts`) con la misma tupla, excluyendo el propio id, con `document_id`, `receipt_number`, `issuer_name`, `issue_date`, `total_amount` y `can_replace` (`admin` o propietario del existente). Orden estable (`created_at DESC`, `id`).
   - La consulta normaliza en SQL (`lower/trim`, `upper/trim`, `trim`) y revalida en Python con la función pura; portable a SQLite y PostgreSQL.
3. **`POST /api/v1/documents/confirm-batch` con `replace_pairs`**:
   - `ConfirmBatchRequest` gana `replace_pairs: list[ReplacePair] = []` (máx. 200), cada par `{document_id, replace_document_id}`.
   - **Validación atómica previa a cualquier mutación**, en este orden por par:
     - `422 INVALID_REPLACE_PAIR`: nuevo fuera de `document_ids`, mismo id en ambos campos, nuevo repetido, existente repetido, nuevo inexistente/no `draft`/sin `Receipt`/ajeno a un `user`, o existente inexistente/no confirmado/sin `Receipt`.
     - `403 FORBIDDEN`: un `user` intenta reemplazar un comprobante confirmado ajeno.
   - Si todo valida: se confirman los borradores válidos, se borran en ORM los documentos anteriores (cascada de `receipts`/`receipt_items`/`document_pages`/`document_chunks`/`document_field_values` vía FK `ON DELETE CASCADE`) y se hace **un único `commit`**. Si el commit falla: `rollback` + `500 CONFIRM_BATCH_FAILED`.
   - El archivo físico del anterior se borra **después del commit** con `_storage_adapter`; `FileNotFoundError`/`OSError`/`StoragePathError` se toleran y **nunca revierten** una confirmación ya persistida.
   - Sin `replace_pairs` (campo ausente o vacío) no se toca almacenamiento ni validación nueva y la respuesta sigue siendo exactamente `{confirmed, document_ids, ignored_ids}` con el mismo orden y deduplicación.
4. **Contratos tipados** en `schemas.py`: `DuplicateCheckRequest`, `DuplicateMatch`, `DuplicateCheckItem`, `DuplicateCheckResponse`, `ReplacePair`, `ConfirmBatchRequest`/`ConfirmBatchResponse` (movidos desde `routes.py` para que el generador los documente).

---

## 2. TDD RED → GREEN

| Etapa | Evidencia | Resultado real |
|---|---|---|
| RED unit (`test_receipt_duplicates.py`) | `IMP7-T01-dev-red.txt` §1 | **1 error de colección**: `ModuleNotFoundError: app.modules.ingestion.duplicates` |
| RED integración (`check-duplicates`, `replace_pairs`, CSRF) | `IMP7-T01-dev-red.txt` §2 | **14 failed / 4 passed**: `405 Method Not Allowed` en el endpoint nuevo y `replace_pairs` ignorado (el anterior no se borraba y el 403 no existía) |
| GREEN focalizado | `IMP7-T01-dev-green.txt` | **24 passed / 0 failed** (6 unit + 7 detección + 7 reemplazo + 4 CSRF preexistentes) |
| Suite canónica | `IMP7-T01-dev-suite-canonical.txt` | **687 passed / 3 skipped / 0 failed** (307.42 s) |
| Suite invertida | `IMP7-T01-dev-suite-inverted.txt` | **687 passed / 3 skipped / 0 failed** (303.80 s) |

**Conteo:** **20 pruebas nuevas** (667 → 687), sin relajar aserciones existentes:
`test_receipt_duplicates.py` 6 · `test_duplicate_detection_api.py` 7 · `test_confirm_batch_replace.py` 7.
Además se añadió `check-duplicates` a la matriz CSRF existente (`test_csrf_cookie_writes.py`), que valida `403 ORIGIN_NOT_ALLOWED` sin `Origin` y `422` con el origen local exacto.

Casos cubiertos: coincidencia confirmada con metadatos; sin coincidencia; tupla incompleta (nunca marca); duplicado intra-lote (y deduplicación de ids); `can_replace` verdadero para `admin` y propietario, falso para `user` sobre ajeno; omisión de ajenos/confirmados/inexistentes/sin `Receipt` sin filtrar ids; reemplazo exitoso por propietario y por `admin` (fila y archivo físico del anterior desaparecen); `403` de `user` sobre ajeno sin borrar ni confirmar nada (atomicidad con otro borrador del mismo lote); `keep both` (sin `replace_pairs`) deja el anterior intacto; archivo físico ausente tolerado; pares inválidos `422` (fuera de ids, mismo id, existente no confirmado, nuevo sin `Receipt`, nuevo ajeno, existente duplicado) sin efectos colaterales.

Los 3 `skipped` son preexistentes (2 symlinks Windows + 1 PostgreSQL/pgvector en CI).

---

## 3. Verificación de tarea

| Check | Comando | Resultado | Evidencia |
|---|---|---|---|
| Ruff | `cd backend; uv run ruff check .` | **All checks passed** | `IMP7-T01-dev-static.txt` |
| Mypy strict | `cd backend; uv run mypy --strict app` | **87 archivos, 0 issues** | `IMP7-T01-dev-static.txt` |
| Contratos export | `uv run --project backend python tools/scripts/export-contracts.py` | exportados y hashes validados | `IMP7-T01-dev-contracts.txt` |
| Contratos check | `... export-contracts.py --check` | **0 drift** | `IMP7-T01-dev-contracts.txt` |
| Guardia | `... pytest tests/unit/test_contract_guard.py -q` | **4/4 passed** | `IMP7-T01-dev-contracts.txt` |
| `operationId` | conteo sobre `openapi-v1.json` | **35 operaciones, 0 duplicados** | `IMP7-T01-dev-contracts.txt` |
| Dependencias | `cd backend; uv audit` | **74 paquetes, 0 vulnerabilidades** | `IMP7-T01-dev-static.txt` |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4=0)** | `IMP7-T01-dev-hygiene.txt` |

Comandos de suite ejecutados desde `backend/` con el intérprete del proyecto (`uv run python -m pytest ...`, equivalente a la configuración `[tool.pytest.ini_options]` de `backend/pyproject.toml`).

---

## 4. Archivos tocados

**Backend (producto):**
- `backend/app/modules/ingestion/duplicates.py` (nuevo)
- `backend/app/modules/ingestion/routes.py`
- `backend/app/modules/ingestion/schemas.py`

**Pruebas:**
- `tests/unit/ingestion/test_receipt_duplicates.py` (nuevo)
- `tests/integration/ingestion/test_duplicate_detection_api.py` (nuevo)
- `tests/integration/ingestion/test_confirm_batch_replace.py` (nuevo)
- `tests/integration/ingestion/test_csrf_cookie_writes.py` (1 caso añadido a la matriz existente)

**Contratos (solo regeneración):**
- `docs/architecture/openapi-v1.json`
- `docs/architecture/contracts-manifest.json`
- `frontend/src/shared/api/schema.ts`

**Reportes:**
- `reports/implementation/IMP7/IMP7-T01-developer.md`
- `reports/implementation/IMP7/evidence/IMP7-T01-dev-{red,green,suite-canonical,suite-inverted,contracts,static,hygiene}.txt`

No se tocó `tests/e2e/`, `docs/images/`, `temporary/`, `STATE.md`, `docs/sdd/tasks.md`, `reports/` de IMP6/IMP/IMP2, ni `frontend/src/**` fuera de `schema.ts` regenerado.

---

## 5. Problemas (7 campos obligatorios)

| ID | Problema | Impacto | Causa raíz | Evidencia | Estado | Acción / responsable |
|---|---|---|---|---|---|---|
| `DEV-IMP7-T01-01` | `uv audit` falló una vez con error DNS hacia `api.osv.dev` | Ninguno en el producto; solo el check de dependencias | Red/DNS transitoria del entorno local, no reproducible en el reintento | `IMP7-T01-dev-static.txt` muestra el resultado final 0 vulnerabilidades / 74 paquetes | RESUELTO (reintento exitoso) | Ninguna; si reaparece, reintentar con red estable — `Developer` |
| `DEV-IMP7-T01-02` | La limpieza física del archivo anterior es *best-effort* tras el commit | Un fallo de disco/permisos puede dejar un archivo huérfano que ocupa cuota | Decisión de diseño: nunca revertir una confirmación ya persistida por un fallo de archivo | Código `_delete_replaced_files` + prueba de archivo ausente tolerado | ABIERTO ACEPTADO POR DISEÑO (sin `G-10`) | Barrido de huérfanos en `P-05b` — `Architect`/`Developer` |
| `DEV-IMP7-T01-03` | Normalización SQL (`trim/upper/lower`) no se ejecuta contra PostgreSQL en local | Posible diferencia de colación/espacios entre SQLite y PG | El adaptador PostgreSQL solo corre en CI (por diseño `ADR-001`) | `_confirmed_receipt_matches` + suite dual del proyecto | MITIGADO / PENDIENTE DE CI | CI Linux con `pgvector` en `IMP7-T03` — `Tester` |
| `DEV-IMP7-T01-04` | `existing.document` se carga de forma perezosa por cada coincidencia | Coste N+1 acotado al número de duplicados del lote (≤200) y 4 usuarios | Simplicidad del agregado ORM sin cambiar el modelo | Endpoint `check-duplicates` | ACEPTABLE (equipo pequeño) | Optimizar con `selectinload` solo si aparece latencia — `Developer` |
| `DEV-IMP7-T01-05` | `total_amount` viaja como string decimal (`"118.00"`) | La UI de `IMP7-T02` debe formatear, no sumar strings | Serialización Pydantic v2 de `Decimal` ya usada en contratos existentes | `DuplicateMatch.total_amount` en `schema.ts` | INFORMATIVO | Consumir como string y formatear en UI — `Designer` |
| `DEV-IMP7-T01-06` | `STATE.md` aparece modificado en el árbol de trabajo | No afecta la tarea; no se versiona en este commit | Cambio previo del `Architect` al abrir `P-05-IMP7` | `git diff -- STATE.md` (no ejecutado por este rol) | FUERA DE ALCANCE | Mantener intacto hasta el cierre de fase — `Architect` |
| `DEV-IMP7-T01-07` | `check-duplicates` es `POST` aunque no muta estado | Semántica REST discutible; sí exige CSRF como escritura | Contrato congelado del paquete (`CA-03`) | `openapi-v1.json` path | CONFORME AL CONTRATO | Ninguna — `Architect` |

Sin `RIESGO ACEPTADO` con ID `G-10`; los residuales son informativos o de fase posterior.

---

## 6. Evidencias

- `IMP7-T01-dev-red.txt` — RED real (unit + integración) con salida original.
- `IMP7-T01-dev-green.txt` — GREEN focalizado 24/24.
- `IMP7-T01-dev-suite-canonical.txt` — 687/687 + 3 skipped.
- `IMP7-T01-dev-suite-inverted.txt` — 687/687 + 3 skipped.
- `IMP7-T01-dev-contracts.txt` — export, `--check`, guardia 4/4 y `operationId`.
- `IMP7-T01-dev-static.txt` — ruff, mypy y `uv audit`.
- `IMP7-T01-dev-hygiene.txt` — `check-hygiene.py = 0`.

Rutas absolutas normalizadas a `<PROJECT_ROOT>` / `<USER_HOME>`; sin secretos ni datos reales de comprobantes.

---

## 7. Addendum (2026-12-02) — rótulo de residuales

Nota append-only para corregir la rotulación del residual `A07` (`IMP7-T03-A07`): el borrado físico *best-effort* del archivo reemplazado **no** es un riesgo aceptado. No existe `G-10`; queda **diferido a `P-05b`** el barrido/registro de huérfanos. Donde el reporte original dice «ACEPTADO POR DISEÑO», debe leerse «diferido a `P-05b` (sin `G-10`)». El diseño de no revertir una confirmación ya persistida se mantiene; lo diferido es la gestión del archivo huérfano. El detalle consolidado está en `reports/implementation/IMP7/IMP7-T03-developer.md` §9 («Residuales diferidos a P-05b»).
