# IMP5-T01 — Developer: embeddings en ingesta, Cookie `HttpOnly` única, cuota, citas y consistencia

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T01` · **Riesgo:** `3`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base:** `HEAD 4f29683` · **Fecha:** `2026-11-28`
- **Estado:** `DONE` — condiciones PRE bloqueantes `C-01`, `C-02`, `C-03` y `C-06` resueltas; no bloqueantes atendidas salvo las delegadas por diseño a `IMP5-T02` (token en cuerpo de login) y a decisión CTO/Lino (backfill de embeddings).
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `git push` · `temporary/` intacto.

---

## 1. Causa raíz y condiciones PRE

| Condición | Causa raíz verificada | Resolución en T01 |
|---|---|---|
| `C-01` contratos | T01 cambia DTOs (`chunk_index`, cuota, `confirm-batch`) y el guard compara bytes congelados | DTOs implementados y `openapi-v1.json`, `schema.ts` y `contracts-manifest.json` regenerados; `--check = 0` y guardia SHA-256 `4/4` |
| `C-02` fixtures/Evals | `JOIN Receipt` dejaba a 0 búsqueda, consulta y Evals sin sembrar recibos | `tests/integration/search/conftest.py` y `evals/harness.py` siembran `Receipt`; pruebas con y sin recibo |
| `C-03` vector inválido | `NullEmbeddingAdapter` devuelve tuplas vacías y el tipo SQLAlchemy lanza `ValueError`; el rollback de upload borraba el archivo | `safe_embed` valida 384 dimensiones y finitud, captura toda excepción y persiste `None`; nunca hace rollback ni borra el archivo por embeddings |
| `C-06` `confirm-batch` | Confirmaba cualquier id existente, borradores ajenos o sin `Receipt` | Exige `draft`, `Receipt`, propiedad (`user` solo propios; `admin` cualquiera), deduplica y devuelve `ignored_ids` |
| `A05b` incidental | Los chunks reextraídos usaban `page.page_number` (última página borrada) | `_replace_pages_and_chunks` construye chunks con `ocr_page.page_number`; prueba multipágina por página |

---

## 2. Implementación

### 2.1 `A06` — Embeddings en ingesta (CA-02)

- **Abstracción única:** `backend/app/modules/search/embedding_index.py`
  - `get_cached_embedding_adapter()` memoriza el adaptador real por proceso y también el fallback `Null` (`:46`).
  - `adapter_for_request()` respeta `semantic_enabled`, acepta un adaptador inyectado en `app.state.ingestion_embedding_adapter` y cae al cacheado (`:71`).
  - `safe_embed()` vectoriza por lote, valida `len == 384` y finitud, y devuelve `None` ante excepción, vector corto, NaN/Inf o número de vectores distinto (`:92`).
  - `assign_embeddings()` asigna `embedding_vector` a cada chunk (`:108`).
  - `build_page_chunks()` crea chunks con el `page_number` de su página OCR (`:124`).
  - FastEmbed sigue siendo perezoso: el módulo no importa ONNX en import.
- **Puntos de indexación:**
  - Upload individual: `ingestion/routes.py:246` calcula páginas y chunks y vectoriza **antes** de mutar la sesión (`run_in_threadpool` para OCR; vectorización fuera de la transacción).
  - Lote: `ingestion/folder_import.py` acepta `embedding_adapter`, vectoriza fuera del lock de `store_stream` y persiste.
  - Reextracción: `_replace_pages_and_chunks` recalcula vectores y conserva el resumen.
  - Edición: `apply_receipt_patch` actualiza el resumen sin vectorizarlo; los chunks OCR no cambian (decisión `C-08`: el resumen está excluido de retrieval y de citas).
- **Fallback seguro:** `NullEmbeddingAdapter`, adaptador que lanza, vector corto y vector con NaN/Inf devuelven `201`, documento/receipt/chunks persistidos y archivo presente; vectores `None` cuando corresponde.

### 2.2 `D07/D09` — Cookie `HttpOnly` única y CSRF (CA-02)

- Login mantiene cookie `HttpOnly`, `SameSite=Lax`, `path=/api/v1` y `Secure` si HTTPS; logout revoca `session_version` y elimina cookie. `access_token` se conserva en la respuesta por alcance explícito de T01; el navegador dejará de usarlo en T02.
- `require_cookie_write_origin` aplicado como defensa en profundidad en: upload, import-folder, delete, patch fields, patch receipt, reextract, confirm-batch, users create/update/delete, settings patch/backup, evals create, auth logout y preferences, y mutaciones deshabilitadas de perfiles.
- El middleware global se mantiene como primera barrera; `Bearer` sigue aceptándose para API/CLI/pruebas sin `Origin`.
- Pruebas: cookie login → `/me` sin Bearer; logout con cookie → `max-age=0` y `/me` `401`; matriz de escrituras con cookie sin `Origin`/origen inválido → `403 ORIGIN_NOT_ALLOWED` y origen exacto → no `403`; Bearer sin `Origin` sigue funcionando.

### 2.3 `A07` — Cuota para `admin` y `user` (CA-02)

- `GET /api/v1/settings/quota` (`settings/routes.py:105`) con `current_user`, sin `require_admin`.
- Esquema estrecho `QuotaResponse`: `used_bytes`, `quota_bytes`, `used_mb`, `quota_mb`, `usage_ratio`, `alert_threshold`, `blocked`; prohibidos `storage_path`, `disk_free_bytes`, `reserve_bytes`, `llm_*`.
- `domain/quota.py:38` `quota_snapshot()` usa aritmética entera (`used*100 >= quota*85`, `used >= quota`), redondeo documentado `used_mb = round(used/MiB, 1)` y `quota_mb = quota_bytes // MiB`.
- No crea la fila `system_settings` en `GET`; si faltan métricas → `503 STORAGE_METRICS_UNAVAILABLE` sin rutas internas.
- Ruta `GET /api/v1/settings/quota` sin colisión con `GET /api/v1/documents/{document_id}`.

### 2.4 `A05` + `M11` — `chunk_index` y corpus citable (CA-03)

- `SearchResult` y `Citation` exponen `chunk_index`; search/query lo rellenan desde el chunk autoritativo.
- `search/service.py` y `query_service.py` exigen `JOIN receipts` + `review_status = 'confirmed'` y excluyen `SUMMARY_CHUNK_INDEX = 1_000_000` en SQL léxico, selección semántica y `_load_chunk_rows`.
- Constante neutral en `domain/chunks.py`; `receipts/service.py` la reexporta como `_SUMMARY_CHUNK_INDEX` para compatibilidad.
- Pruebas: `chunk_index` coincide con BD; documento con `Receipt` aparece en léxico/semántico/híbrido/query; documento sin `Receipt` se excluye en los cuatro canales y del listado; el resumen nunca se devuelve ni se cita.

### 2.5 `A05b`, `M09`, `M04`, `M10`, `B08`

- **`A05b`:** chunks multipágina con `ocr_page.page_number`; prueba de 3 páginas verifica contenido por página y `page_count` actualizado tras reextraer.
- **`M09`:** `ConfirmBatchRequest` con `1..200` ids, deduplicación preservando orden, una consulta con `JOIN Receipt`, resultado tipado `{confirmed, document_ids, ignored_ids}`; `user` solo confirma propios, `admin` cualquiera.
- **`M04`:** `GET /users` conserva activos e inactivos con `is_active` (sin cambio disruptivo del DTO); el tope cuenta solo activos. Prueba: 4 activos → quinto `409`, desactivar uno → alta `201`, inactivo sigue listado.
- **`M10`:** eliminado `backend/app/modules/contracts/routes.py` y la precedencia artificial `_install_f02_delete_precedence`; único `delete_document` en `ingestion/routes.py`. Prueba: 1 `DELETE` canónico, 32 `operationId` únicos, 0 warnings de OpenAPI.
- **`B08`:** `/preview` devuelve MIME real (JPEG→`image/jpeg`, PNG/thumbnail/PDF renderizado→`image/png`); `/preview` y `/download` usan `Content-Disposition` saneado (fallback ASCII sin comillas/`;` + `filename*` UTF-8) y `nosniff`.

### 2.6 Contratos (C-01)

- Regenerados `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json` con `export-contracts.py`.
- OpenAPI documenta `bearerAuth`/`sessionCookie` en todas las operaciones autenticadas (health y login quedan públicos; logout mantiene `{}` + Bearer + cookie).
- `--check = 0`, guardia SHA-256 `4/4`, 0 warnings de `operation_id` duplicado.

---

## 3. TDD RED → GREEN

- **RED real:** pruebas nuevas ejecutadas contra la producción de `HEAD 4f29683` (stash temporal de `backend/app`, contratos y `schema.ts`), con `--continue-on-collection-errors`: **14 failed, 6 passed, 3 errors**. Evidencia: `evidence/IMP5-T01-dev-red.txt`.
- **GREEN focalizado:** unitarias nuevas **18 passed**; ingesta nueva **32 passed**; búsqueda **42 passed**; auth/RBAC **29 passed**. Evidencia: `evidence/IMP5-T01-dev-focused.txt`.
- **Nuevas pruebas:** 57 funciones en archivos nuevos + 3 pruebas nuevas en `test_auth_rbac.py` (cookie `/me`, logout con cookie, límite con inactivos).

---

## 4. Verificación

| Comprobación | Comando | Resultado |
|---|---|---|
| Suite canónica | `cd backend; uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q -rs` | **618 passed, 3 skipped, 0 failed** |
| Suite invertida | `cd backend; uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q -rs` | **618 passed, 3 skipped, 0 failed** |
| Ruff | `cd backend; uv run ruff check .` | 0 |
| Mypy | `cd backend; uv run mypy --strict` | 0 (83 archivos) |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | 0 drift |
| Guardia SHA-256 | incluida en `--check` | `4/4` |
| OpenAPI | 26 paths, 32 operaciones, 32 `operationId` únicos, 0 warnings | OK |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | 0 findings (P4 = 0) |
| Adaptador real | `FastEmbedAdapter.available()` + `embed()` | `available=True`, `model_dimensions=384`, `vector_length=384`, `finite=True` |
| Ingesta real | `pytest ... -k real_fastembed` | 1 passed (sin skip) |

Evidencias: `evidence/IMP5-T01-dev-focused.txt`, `IMP5-T01-dev-suite-canonical.txt`, `IMP5-T01-dev-suite-inverted.txt`, `IMP5-T01-dev-static.txt`, `IMP5-T01-dev-embeddings-real.txt`, `IMP5-T01-dev-red.txt`.

Los 3 skips son preexistentes y justificados: 2 symlinks no permitidos en Windows y 1 PostgreSQL/pgvector de CI.

---

## 5. Condiciones PRE

| Condición | Estado |
|---|---|
| `C-01` contratos | **RESUELTA** — artefactos regenerados, `--check=0`, guardia `4/4` |
| `C-02` fixtures/Evals | **RESUELTA** — `Receipt` sembrado en fixtures de búsqueda y harness; pruebas con/sin recibo |
| `C-03` vector inválido | **RESUELTA** — validación 384/finitud, captura total, `None`, sin rollback ni pérdida |
| `C-04` CSRF | **RESUELTA** — dependencia explícita en todas las escrituras autenticadas por cookie + prueba matricial |
| `C-05` token en login | **DIFERIDA A T02 POR DISEÑO** — la tarea prohíbe retirar `access_token` en T01; el frontend dejará de usarlo en T02 |
| `C-06` `confirm-batch` | **RESUELTA** — draft, `Receipt`, propiedad, deduplicación e `ignored_ids` |
| `C-07` cuota | **RESUELTA** — esquema estrecho, aritmética entera, sin creación en GET, sin `storage_path` |
| `C-08` resumen | **RESUELTA** — excluido de léxico/semántico/citas; no se vectoriza |
| `C-09` latencia/backfill | **PARCIAL** — vectorización por lotes fuera de transacción/lock y una llamada por documento; backfill de documentos previos queda como decisión CTO/Lino, no silenciosa |
| `C-10` `M10` | **RESUELTA** — router duplicado y precedencia eliminados |
| `C-11` `M04` | **RESUELTA** — activos/inactivos y límite probados sin cambio de DTO |
| `C-12` `B08` | **RESUELTA** — MIME real y `Content-Disposition` saneado |
| `C-13` origen | **VERIFICADA** — orígenes 5173 siguen siendo los permitidos; no se amplió a `*` |
| `C-14` adaptador real | **RESUELTA** — evidencia local con vector 384 y prueba de ingesta real sin skip |
| `C-15` seguridad OpenAPI | **RESUELTA** — todas las operaciones autenticadas documentan Bearer/cookie |
| `C-16` logout | **DOCUMENTADA** — la revocación por `session_version` invalida todos los tokens del usuario, intencional para equipo local; prueba existente de logout |

---

## 6. Archivos principales del cambio

- **Nuevos:** `backend/app/domain/chunks.py`, `backend/app/modules/search/embedding_index.py`.
- **Backend modificado:** `main.py`, `domain/quota.py`, `modules/{auth,users,settings,evals,profiles,receipts,search,ingestion}/**` (rutas, servicios, esquemas, lote, factoría).
- **Eliminado:** `backend/app/modules/contracts/routes.py` (ruta duplicada `M10`).
- **Contratos:** `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (solo regenerado).
- **Pruebas:** 9 archivos nuevos en `tests/unit`/`tests/integration` + actualización de `test_auth_rbac.py`, `test_review_status.py`, `test_ingestion_api.py`, `conftest.py` de búsqueda/ingesta y aserciones de DTO.

---

## 7. Desviaciones y riesgos

- **Token en cuerpo de login:** se conserva por instrucción explícita de T01; el navegador pasará a cookie única en T02. No se acepta riesgo ni se propone `G-10`.
- **Backfill de embeddings:** no se ejecutó; T01 indexa documentos nuevos/actualizados. La semántica sobre corpus previo requiere decisión CTO/Lino (backfill idempotente o alcance declarado). No se silencia el residual.
- **Medición de latencia de ingesta:** no se publica benchmark nuevo; se cumple el diseño de vectorizar por lotes fuera de la transacción y una llamada por documento (probado con contador de adaptador). El Tester puede medir en T04.
- **Cambio de MIME en `/preview`:** JPEG pasa a `image/jpeg`; el frontend debe seguir renderizándolo (T02/T04).
- **`C-02` en Evals:** el harness siembra `Receipt` con `receipt_type` derivado de `factura`/`boleta`; las métricas de recuperación y citas se mantienen en verde.

---

## 8. Evidencias

- `reports/implementation/IMP5/evidence/IMP5-T01-dev-red.txt`
- `reports/implementation/IMP5/evidence/IMP5-T01-dev-focused.txt`
- `reports/implementation/IMP5/evidence/IMP5-T01-dev-suite-canonical.txt`
- `reports/implementation/IMP5/evidence/IMP5-T01-dev-suite-inverted.txt`
- `reports/implementation/IMP5/evidence/IMP5-T01-dev-static.txt`
- `reports/implementation/IMP5/evidence/IMP5-T01-dev-embeddings-real.txt`
- `reports/implementation/IMP5/evidence/IMP5-T01-dev-hygiene.txt`
