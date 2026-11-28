# IMP5-T01 — Backend: embeddings en ingesta, Cookie HttpOnly única, cuota, citas y consistencia

- **Bloque:** `P-05-IMP5` (remediación integral `IMP4-T07`) · **Tarea:** `IMP5-T01` · **Riesgo:** 3
- **Roles:** `Auditor` PRE/POST (obligatorio) → `Developer` (TDD) → `Tester` independiente.
- **Base:** HEAD `4f29683` · **Fecha:** `2026-11-28` · **P4 = 0** · 100 % sintético.
- **Decisiones de Lino:** `A06` Opción A (embeddings reales en ingesta); `D07/D09` Opción B (Cookie `HttpOnly` única en navegador).

---

## 1. Paso 0 — Verificación obligatoria (OpenCode Harness)

Se confirma y declara explícitamente:

- **Contratos de rol:** `.agents/roles/{architect,developer,designer,tester,auditor}.md` existen y son legibles; cada rol mantiene su independencia.
- **Subagentes independientes:** el harness invoca sesiones hijas reales (`Auditor`, `Developer`, `Designer`, `Tester`) sin suplantarlas; el Architect no implementa producto ni emite el dictamen de pruebas. La ruta exacta se pasa solo en el prompt en memoria (`P4 = 0` en archivos).
- **Skills:** `.agents/skills/{security-audit,browser-qa,ui-ux-pro-max,impeccable,root-cause-diagnosis,performance-review}` presentes y expuestas.
- **Resultado:** sin `NEEDS_CONTEXT`.

---

## 2. Alcance backend (`CA-01`, `CA-02`, `CA-03`)

### 2.1 `A06` — Embeddings reales en ingesta (Opción A)
- Indexar `DocumentChunk.embedding_vector` (384 dims, `FastEmbed` CPU local) al crear/actualizar chunks en:
  - `upload_document` (`ingestion/routes.py`),
  - `run_folder_import` (`ingestion/folder_import.py`),
  - `reextract_document` y `apply_receipt_patch` (`receipts/service.py`).
- Respetar `SystemSettings.semantic_enabled` y degradar limpiamente a `NullEmbeddingAdapter` si el modelo no está disponible (tests/CI sin caché), sin romper la ingesta.
- Añadir un helper único reutilizable (p. ej. `search/embedding_index.py`) para evitar duplicar lógica; vectorizar por lotes y no bloquear más de lo necesario.
- Prueba real: subir un documento por `POST <API>/documents` → `embedding_vector` no nulo en sus chunks → `POST <API>/search` con `mode="semantic"` y `mode="hybrid"` devuelve resultados reales.

### 2.2 `D07/D09` — Cookie `HttpOnly` única (Opción B)
- Mantener `POST <API>/auth/login` emitiendo la cookie `HttpOnly` (`SameSite=Lax`, `path=/api/v1`) y `POST <API>/auth/logout` revocando `session_version` y limpiando cookie.
- Asegurar que **todas** las rutas de escritura autenticadas por cookie validan `require_cookie_write_origin` (CSRF por `Origin`).
- El header `Authorization: Bearer` queda solo para clientes API/CLI/pruebas directas; documentarlo y no romperlo. La webapp usará solo cookie.
- Pruebas: login cookie → `/me` sin Bearer; logout revoca (cookie/旧 token 401); escritura con cookie + Origin inválido → 403; Bearer sigue funcionando para API.

### 2.3 `A07` — Cuota accesible a `admin` y `user`
- Endpoint ligero autenticado (p. ej. `GET <API>/documents/quota` o `GET <API>/settings/quota`) para `admin` y `user` con `used_bytes`, `quota_bytes`, `used_mb`, `quota_mb`, `usage_ratio`, `alert_threshold`, `blocked`.
- Sin exponer configuración sensible de `settings/system` a `user`. Pruebas de ambos roles y de umbrales 85/100 %.

### 2.4 `A05` + `M11` — `chunk_index` y consistencia de búsqueda
- Exponer `chunk_index: int` en `SearchResult` y `Citation` (`search/schemas.py`).
- `search/service.py` y `query_service.py` deben exigir `JOIN Receipt` + `review_status == "confirmed"` y excluir el chunk resumen (`_SUMMARY_CHUNK_INDEX = 1_000_000`) de citas.

### 2.5 `M04`, `M09`, `M10`, `B08`
- `M04`: `GET /users` y límite de 4 deben distinguir activos/inactivos y no bloquear altas si hay < 4 activos.
- `M09`: `confirm-batch` valida existencia, `review_status == "draft"`, `Receipt` y permisos; devuelve resumen `confirmed`/`document_ids`/`ignored_ids`.
- `M10`: eliminar el handler/ruta duplicada `delete_document` en `contracts/routes.py`; único `operation_id` canónico en `ingestion/routes.py` (0 warnings OpenAPI).
- `B08`: `/preview` con MIME real (`image/jpeg`/`image/png`) y `Content-Disposition` de `/download` saneado.

### 2.6 Resoluciones del Auditor PRE (`READY_WITH_CONCERNS`)

- **C-01 (bloqueante) — contratos:** se **regeneran en `IMP5-T01`** `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json` al cambiar DTOs (`chunk_index`, cuota, `confirm-batch`). El commit de T01 debe quedar con `export-contracts.py --check = 0` y guardia `4/4`. `IMP5-T02` re-verifica y actualiza el consumo frontend.
- **C-02 (bloqueante) — `M11` y fixtures:** actualizar `tests/integration/search/conftest.py` y `backend/app/modules/evals/harness.py` para sembrar `Receipt` en los documentos que deban ser citables; añadir pruebas con y sin `Receipt`. Sin esto, búsqueda/consulta/Evals caen a 0.
- **C-03 (bloqueante) — vector inválido:** validar longitud 384 y finitud antes de asignar `embedding_vector`; `NullEmbeddingAdapter` devuelve tuplas vacías. Cualquier error de vectorización se captura y persiste `None`; el documento y su archivo **nunca** se pierden por embeddings.
- **C-06 (bloqueante) — `confirm-batch`:** exigir `draft`, `Receipt` asociado y propiedad (`user` solo propios; `admin` cualquiera), deduplicar ids y devolver `ignored_ids`; sin confirmaciones cruzadas.
- **C-04/C-07/C-12:** aplicar `require_cookie_write_origin` como defensa en profundidad en las rutas de escritura; cuota con esquema estrecho, sin `storage_path`, ruta sin colisión con `/{document_id}`, aritmética entera para 85/100 % y sin crear settings en `GET`; MIME real y `Content-Disposition` saneado.
- **A05b (incidental confirmado por el Architect):** en `_replace_pages_and_chunks`, los chunks reextraídos usan `page.page_number` (última página borrada) en lugar de `ocr_page.page_number`; corregir con prueba multipágina, pues afecta la página que abren las citas.
- **C-14:** evidencia con adaptador real (`data/models/embeddings` está en caché) además del fallback determinista; un skip de CI no cuenta como `PASSED`.

---

## 3. Propiedad de archivos

`Developer`: `backend/app/modules/{auth,contracts,ingestion,receipts,search,settings,users}/`, `backend/app/modules/evals/harness.py` (solo para sembrar `Receipt` en fixtures de Evals, C-02), `backend/app/domain/`, `docs/architecture/{openapi-v1.json,contracts-manifest.json}`, `frontend/src/shared/api/schema.ts` (regenerado) y `tests/{unit,integration,evals}/`. No toca el resto de `frontend/` (T02/T03).

`Auditor`: solo reportes `reports/audits/IMP5/IMP5-T01-auditor.md`.

`Tester`: solo `reports/implementation/IMP5/IMP5-T01-tester.md` y evidencias.

---

## 4. Protocolo

1. **Auditor PRE** antes de escribir código: revisar diseño de cookie/CSRF, indexación/fallback, endpoint de cuota, `confirm-batch` y latencia. Emite condiciones.
2. **Developer TDD RED → GREEN → REFACTOR**, con pruebas nuevas ≥ 10 backend para CA-02 y ≥ 10 para CA-03 (re-collect real en Tester).
3. **Auditor POST** sobre la implementación y evidencias.
4. **Tester independiente:** suites backend canónica e invertida `0 failed`, contratos regenerados con `export-contracts.py --check = 0` y guardia `4/4`, `ruff`, `mypy --strict`, higiene 0, teardown 0; verifica CA-01/02/03 con aritmética real.
5. Commit local al cerrar la tarea, solo con reportes completos y `check-hygiene = 0`, sin `git push`.

---

## 5. Límites

Prohibido: datos reales; editar `tests/` desde Tester; `git push`/remoto (G-12); dependencias nuevas (G-8); Docker (G-7); LLM reales (G-5); `%TEMP%`; borrar `temporary/` (G-11); `F05-T05`; sobreescribir `IMP/`/`IMP2/`. No tocar `frontend/`, `docs/images/` ni contratos congelados en T01.
