# IMP5-T01 — Tester: verificación independiente (embeddings en ingesta, Cookie `HttpOnly`, cuota, citas y consistencia)

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T01` · **Riesgo:** `3`
- **Rol:** `Tester` independiente (sesión hija separada, OpenCode Harness)
- **HEAD verificado:** `64d8645` (`fix(IMP5-T01): close auditor post findings in ingestion and query`)
- **Base de la tarea:** `4f29683` · **Commits del cambio:** `d980426` + `64d8645`
- **Fecha:** `2026-11-28` · **P4 = 0** · 100 % datos sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`
- **Dictamen:** **CONFORME / PASSED** — `CA-01`, `CA-02` y `CA-03` verificados con efecto real; residuales declarados y transferidos a `T02`/`T04` sin `RIESGO ACEPTADO` ni `G-10`.

---

## 1. Alcance y método

**Leído:**

- Gobernanza y contratos: `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, `docs/sdd/packages/P-05-IMP5-full-audit-remediation.md` (`CA-01`..`CA-03`).
- Encargo y entrega: `reports/implementation/IMP5/IMP5-T01-task.md`, `reports/implementation/IMP5/IMP5-T01-developer.md`.
- Auditoría: `reports/audits/IMP5/IMP5-T01-auditor.md` — PRE (incl. `C-01`..`C-16`) + POST + `§9.1` (re-verificación Loop 2).

**Método:**

1. Verificación de `HEAD` y del alcance del diff `4f29683..64d8645` (producto, pruebas, contratos, reportes).
2. Auditoría estática de los puntos exigidos por cada CA (`archivo:línea`) para confirmar que la prueba ejerce el efecto real y no una aserción de ausencia.
3. Re-ejecución independiente de suites backend en **orden canónico e invertido**, grupo focalizado por criterio y pruebas de adaptador real local.
4. Re-colect aritmético por `archivo::test` (`pytest --collect-only -q`) sin duplicar ids, en tres recolecciones separadas (unit/search, ingestion, auth) por la colisión de `conftest` conocida `OBS-02`.
5. Comprobación de contratos congelados, guardia SHA-256, OpenAPI en vivo, `ruff`, `mypy --strict`, higiene y teardown.
6. Sin editar producto, `tests/`, contratos, `STATE.md` ni `docs/sdd`; evidencias normalizadas (`P4 = 0`).

**No ejecutado (fuera de alcance de `T01`):** servidores reales y navegador (Gate E2E es `IMP5-T04`), base de datos PostgreSQL real (CI), benchmark de latencia (`T04`), Docker y LLM pagos (`G-5`/`G-7`).

---

## 2. Veredicto por criterio

| CA | Resultado | Evidencia principal |
|---|---|---|
| `CA-01` — Auditor PRE + POST sin bloqueantes ni `RIESGO ACEPTADO` | **PASSED** | Informe PRE completo (`§1`–`§8`), POST completo (`§9.1`–`§9.8`) y re-verificación Loop 2 (`§9.1`) sobre `HEAD 64d8645`: `N-01`, `N-02`, `N-03` y `N-05` **RESUELTOS** con código y prueba; 6 `LOW` atendidos; 0 `CRITICAL`/`0 HIGH` abiertos; 0 `RIESGO ACEPTADO` (no existe `G-10`). Verificado también en código: `safe_embed`/`_validate_vector` con `try/except Exception`, vectorización del upload en `run_in_threadpool`, `summary_recall_candidates` y gate semántico único en `query`. |
| `CA-02` — `A06` embeddings en ingesta + fallback, `D07/D09` cookie/CSRF, `A07` cuota (`≥ 10` pruebas) | **PASSED** | **42 pruebas únicas** (`≥ 10`). Adaptador real local `available=True`, vector 384 finito; subida real indexa 384 y devuelve resultados en `semantic` y `hybrid` (test real **PASSED, sin skip**). Fallback `Null`, adaptador que lanza y vectores inválidos (`2 dims`, `NaN`, `Inf`, `10**400`) devuelven `201` sin perder documento ni archivo. Cookie `HttpOnly`/`Lax`/`path=/api/v1` (+`Secure` en HTTPS), `/me` con cookie sin Bearer, logout revoca y limpia, dos tokens revocados, matriz CSRF por endpoint y Bearer operativo. Cuota `admin`/`user` 200 con esquema estrecho, 401 sin sesión, 503 sin rutas internas, umbrales 85/100 con aritmética entera. |
| `CA-03` — `chunk_index`, `JOIN Receipt`+`confirmed`, resumen fuera de citas, `confirm-batch`, `M04`, `M10`, `B08`, `A05b` (`≥ 10` pruebas) | **PASSED** | **25 pruebas únicas** (`≥ 10`). `chunk_index` coincide con el chunk persistido en `search` y `query`; documento con `Receipt` aparece en léxico/semántico/híbrido y sin `Receipt` se excluye de los cuatro canales y del listado; el resumen nunca se emite y la cabecera editada se recupera por un chunk real (`page=2`, `chunk_index=0`); `confirm-batch` valida `draft`, `Receipt`, propiedad, deduplicación y límites; 4 activos → `409` y desactivar libera alta; 1 sola `DELETE` de documentos y 32 `operationId` únicos; MIME real y `Content-Disposition` saneado; páginas OCR por chunk en multipágina. |
| Contratos congelados | **PASSED** | `export-contracts.py --check` = 0 drift, hashes válidos; guardia `4/4`; OpenAPI en vivo 26 paths / 32 operaciones / 32 `operationId` únicos / 0 duplicados / 0 warnings. |
| Suites backend (canónica e invertida) | **PASSED** | **626 passed / 3 skipped / 0 failed** en ambos órdenes. |
| Calidad estática | **PASSED** | `ruff` 0; `mypy --strict` 0 (84 archivos). |
| Higiene, seguridad y teardown | **PASSED** | `check-hygiene = 0` (P4 = 0); sin `frontend/` fuera de `schema.ts`; sin `tests/e2e/`, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md` en el commit; 0 listeners 8000/5173; 0 procesos propios; `temporary/` intacto; 0 remotos/0 push. |

---

## 3. `CA-01` — Auditoría PRE/POST

| Comprobación | Resultado |
|---|---|
| Auditor PRE presente y completo | `§1`–`§8` con 16 condiciones `C-01`..`C-16`, 4 `HIGH` bloqueantes, 7 `MEDIUM`, 5 `LOW`, `READY_WITH_CONCERNS` |
| Auditor POST presente y completo | `§9.1`–`§9.8` sobre `HEAD d980426`, inventario 0 `CRITICAL` / 0 `HIGH` / 4 `MEDIUM` / 6 `LOW` / 3 `INFO` |
| Re-verificación Loop 2 | `§9.1` sobre `HEAD 64d8645`: `N-01`, `N-02`, `N-03`, `N-05` `RESUELTO`; `N-04`, `N-06`, `N-07`, `N-08`, `N-09`, `N-13` `RESUELTO` |
| Bloqueantes abiertos | **0** (las 4 condiciones `HIGH` del PRE fueron resueltas; `C-05` es `PENDIENTE` por diseño en `T02`) |
| `RIESGO ACEPTADO` sin `G-10` | **0** (todas las menciones del informe son negaciones explícitas; no existe `G-10`) |
| Contraste independiente en código | `_validate_vector` captura `Exception` y valida 384/finitud (`backend/app/modules/search/embedding_index.py:73-98`); upload vectoriza con `await run_in_threadpool` (`ingestion/routes.py:367-372`); recall de resumen resuelto a chunk real (`search/service.py:142-194`); `query` gateado por `semantic_enabled_for_session` (`query_service.py:441-442`) |

**Conclusión `CA-01`:** **PASSED**. La auditoría PRE/POST y su addendum `§9.1` están completos, los cuatro hallazgos `MEDIUM` están cerrados con código y prueba, y no queda bloqueante ni riesgo aceptado sin `G-10`.

---

## 4. `CA-02` — Embeddings en ingesta, Cookie/CSRF y cuota

### 4.1 Aritmética de pruebas (`archivo::test`, sin duplicar)

| Archivo | Pruebas |
|---|---|
| `tests/unit/search/test_embedding_index.py` | 7 |
| `tests/unit/search/test_quota_policy.py` | 9 |
| `tests/unit/test_csrf_middleware_config.py` | 1 |
| `tests/integration/ingestion/test_embeddings_ingestion.py` | 14 |
| `tests/integration/ingestion/test_csrf_cookie_writes.py` | 4 |
| `tests/integration/ingestion/test_quota_api.py` | 4 |
| `tests/integration/test_auth_rbac.py` (cookie `/me`, logout cookie, logout dos tokens) | 3 |
| **TOTAL `CA-02`** | **42** (`≥ 10`, 0 duplicados) |

Desglose completo: `evidence/IMP5-T01-tester-collect.txt`. Soporte adicional no contabilizado (preexistente, re-ejecutado): `test_login_sets_scoped_http_only_lax_cookie_and_bearer_token`, `test_https_login_marks_session_cookie_secure`, `test_cookie_auth_requires_trusted_origin_for_mutations`, `test_cookie_auth_accepts_exact_local_origin` (7/7 PASSED en el grupo auth).

### 4.2 `A06` — Embeddings con efecto real

| Verificación | Resultado |
|---|---|
| Adaptador real local (`FastEmbedAdapter`, caché existente, sin red) | `available=True`, `dimensions=384`, vector de 384 componentes finitos y 384 no nulos (`RESULT=PASSED`) |
| Upload real + búsqueda semántica/híbrida | `test_real_fastembed_ingestion_generates_semantic_hits` **PASSED sin skip**: chunks con vector 384 y `POST /search` con `mode="semantic"` y `"hybrid"` devuelve el documento |
| Upload determinista | `test_upload_indexes_384_vectors_with_deterministic_adapter`: 1 `Document`, 1 `Receipt`, todos los chunks OCR con vector 384 |
| Lote, reextracción y patch | Lote indexa vectores por documento; reextracción recalcula sin duplicar chunks; el patch de cabecera **no** vectoriza el resumen |
| Una llamada por documento | `adapter.calls == 1` y `texts == len(chunks)` (no una por chunk) |
| `semantic_enabled=false` | Sin llamadas al adaptador (`calls == 0`), documento persistido y búsqueda degrada a léxico con resultados |
| Fallback `Null` | `201`, documento/archivo presentes, vectores `None` |
| Adaptador que lanza | `201`, documento/archivo/chunks persistidos, vectores `None` (sin pérdida) |
| Vectores inválidos (`2 dims`, `NaN`, `Inf`, `10**400`) | 4/4 casos: `201`, documento y archivo presentes, vectores `None`; `OverflowError` contenido |
| Event loop | Adaptador sonda: todas las observaciones `False`; vectorización del upload fuera del event loop |

### 4.3 `D07/D09` — Cookie `HttpOnly` única, revocación y CSRF

| Verificación | Resultado |
|---|---|
| Atributos de cookie | `HttpOnly`, `SameSite=Lax`, `path=/api/v1`; `Secure` bajo HTTPS (prueba dedicada) |
| Sesión por cookie | `GET /api/v1/auth/me` sin `Authorization` → `200` |
| Logout | `204`, cookie eliminada (`max-age=0`), `/me` posterior `401`; dos tokens del mismo usuario quedan `401` |
| CSRF por `Origin` | 15 escrituras autenticadas: sin `Origin` e `Origin` inválido → `403 ORIGIN_NOT_ALLOWED`; `Origin` exacto → códigos esperados por endpoint (`201/200/204/404/422`) |
| Mutaciones deshabilitadas | `POST /profiles` con cookie: sin origen `403 ORIGIN_NOT_ALLOWED`, con origen `403 PROFILE_MUTATION_DISABLED` |
| Middleware con configuración | Prefijo `/custom` y `SESSION_COOKIE`: `403` sin `Origin`, `200` con origen permitido |
| Bearer API/CLI | Escritura con Bearer sin `Origin` → `200` |

### 4.4 `A07` — Cuota para `admin` y `user`

| Verificación | Resultado |
|---|---|
| `GET /api/v1/settings/quota` como `admin` y `user` | `200` ambos, payload idéntico y esquema estrecho exacto (`used_bytes`, `quota_bytes`, `used_mb`, `quota_mb`, `usage_ratio`, `alert_threshold`, `blocked`) |
| Sin datos sensibles | Sin `storage_path`, `disk_free_bytes`, `reserve_bytes` ni `llm_*` en la respuesta |
| Sin sesión | `401` |
| `GET` sin efectos de configuración | No crea la fila `system_settings` |
| Métricas no disponibles | `503 STORAGE_METRICS_UNAVAILABLE` sin rutas internas en el cuerpo |
| Umbrales | 0 %, 84.99 %, 85 %, 99.9 %, 100 % y >100 % con aritmética entera; `alert_threshold=0.85`; redondeo `used_mb` a un decimal; `assess_storage` y `quota_snapshot` comparten umbral |

**Conclusión `CA-02`:** **PASSED**. Residual declarado `R-01` (`access_token` sigue en el cuerpo del login; el navegador dejará de usarlo en `T02` por alcance explícito de `T01`): no es bloqueante para este criterio backend y queda transferido, sin `RIESGO ACEPTADO`.

---

## 5. `CA-03` — `chunk_index`, consistencia, `confirm-batch`, `M04`/`M10`/`B08`/`A05b`

### 5.1 Aritmética de pruebas (`archivo::test`, sin duplicar)

| Archivo | Pruebas |
|---|---|
| `tests/integration/search/test_search_citation_consistency.py` | 8 |
| `tests/integration/ingestion/test_confirm_batch_validation.py` | 5 |
| `tests/integration/ingestion/test_preview_mime.py` | 5 |
| `tests/integration/ingestion/test_reextract_multipage.py` | 2 |
| `tests/unit/test_route_consistency.py` | 4 |
| `tests/integration/test_auth_rbac.py` (límite con inactivos, `M04`) | 1 |
| **TOTAL `CA-03`** | **25** (`≥ 10`, 0 duplicados) |

### 5.2 Verificación por efecto

| Punto | Resultado |
|---|---|
| `A05` `chunk_index` en `SearchResult`/`Citation` | El valor coincide con el chunk persistido en `search` (léxico) y en `query` (`Citation`) |
| `M11` `JOIN Receipt` + `confirmed` | Documento con `Receipt` aparece en léxico, semántico, híbrido y `query`; documento confirmado **sin** `Receipt` se excluye de los cuatro canales y del listado |
| Resumen excluido de citas | Ningún hit/cita con `chunk_index == 1_000_000`; **control positivo** con el mismo texto en un chunk real (`doc-b`, p.1, chunk 0) para descartar un falso verde por resultado vacío |
| Recall de cabecera editada | Emisor `ZETA-9000` presente solo en el resumen se devuelve como **un** hit y **una** cita resueltos al chunk real (`page=2`, `chunk_index=0`, snippet OCR) |
| `M09` `confirm-batch` | Confirma solo `draft` con `Receipt` y propiedad; deduplica; `ignored_ids` para ya confirmado, sin `Receipt`, inexistente y borrador ajeno; `user` no confirma borrador de `admin` y `admin` sí; lista vacía y >200 → `422`; sin sesión → `401` |
| `M04` cuentas | 4 activos → quinto `409 USER_LIMIT_REACHED`; desactivar uno → alta `201`; inactivos siguen listados con `is_active` (sin cambio de DTO) |
| `M10` `operation_id` | 1 sola `DELETE /api/v1/documents/{document_id}`; 32 `operationId` únicos; módulo `app.modules.contracts.routes` ausente; OpenAPI en vivo sin warnings |
| `B08` MIME/disposición | JPEG → `image/jpeg`; PNG, miniatura y PDF renderizado → `image/png`; `Content-Disposition` sin comillas/`;` en el fallback, con `filename*=UTF-8''`, sin CR/LF y con `nosniff` |
| Pdf/descarga | `/download` sanea comillas y `;`; el nombre `.png` del PDF se añade de forma segura |
| `A05b` multipágina | Reextracción de 3 páginas: cada chunk queda en su propia `page_number` y contiene solo su marcador `PAGINA UNICA n`; `page_count` y páginas persistidas coinciden (2 y 3 páginas) |

**Conclusión `CA-03`:** **PASSED**.

---

## 6. Suites, contratos y calidad

| Comprobación | Comando ejecutado | Resultado |
|---|---|---|
| Suite canónica | `cd backend && uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q -rs` | **626 passed, 3 skipped, 0 failed** (460.18 s) |
| Suite invertida | `cd backend && uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q -rs` | **626 passed, 3 skipped, 0 failed** (331.04 s) |
| Skips | justificados y preexistentes | 2 symlinks no permitidos en Windows + 1 PostgreSQL/pgvector de CI; el test de FastEmbed real **NO** se saltó |
| Grupo unit/search | 6 archivos (ver §4.1/§5.1) | **33 passed, 0 failed** |
| Grupo ingesta | 6 archivos (ver §4.1/§5.1) | **34 passed, 0 failed** |
| Grupo auth | 7 nodos seleccionados | **7 passed, 0 failed** |
| Guardia SHA-256 | `pytest ../tests/unit/test_contract_guard.py -v` | **4/4 passed** |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | **0 drift**, hashes válidos |
| OpenAPI en vivo | `app.openapi()` con warnings como error | 26 paths · 32 operaciones · 32 ids únicos · 0 duplicados · 1 `DELETE` de documento · 30 operaciones con seguridad · 0 warnings |
| `ruff` | `cd backend && uv run ruff check .` | `All checks passed!` |
| `mypy --strict` | `cd backend && uv run mypy --strict` | 0 issues (84 archivos) |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` |

Evidencias: `IMP5-T01-tester-suite-canonical.txt`, `IMP5-T01-tester-suite-inverted.txt`, `IMP5-T01-tester-focused-unit-search.txt`, `IMP5-T01-tester-focused-ingestion.txt`, `IMP5-T01-tester-focused-auth.txt`, `IMP5-T01-tester-contract-guard.txt`, `IMP5-T01-tester-static.txt`, `IMP5-T01-tester-collect.txt`.

---

## 7. Seguridad y alcance

| Comprobación | Resultado |
|---|---|
| `frontend/` en el cambio | Solo `frontend/src/shared/api/schema.ts` (regenerado: `Citation.chunk_index`, `ConfirmBatchResponse`, `QuotaResponse`); 0 cambios de UI |
| `tests/e2e/`, `docs/images/` | Sin cambios |
| `STATE.md`, `docs/sdd/tasks.md` en el commit | No incluidos en `4f29683..64d8645` (siguen como cambios de gobernanza sin commitear del Architect, `R-08` del Auditor) |
| `IMP/` e `IMP2/` | Sin estado modificado (`git status` limpio en esas rutas) |
| Dependencias | Sin cambios en `backend/pyproject.toml`, `uv.lock`, `frontend/package.json` ni `pnpm-lock.yaml` |
| Secretos / datos reales | `check-hygiene = 0`; fixtures 100 % sintéticas; 0 rutas absolutas en evidencias (`P4 = 0`) |
| Evidencia real sin skip como PASSED | Adaptador real `available=True` + `test_real_fastembed_ingestion_generates_semantic_hits` PASSED (no skip) |
| Git | HEAD `64d8645`; 0 remotos, 0 refs remotas, 0 `git push` |

**Observación de tooling (no producto):** recolectar en una sola invocación archivos de `tests/integration/ingestion/` y `tests/integration/search/` colisiona por los dos `conftest.py` homónimos (`OBS-02`, preexistente). Por eso los conteos se hicieron en recolecciones separadas; la suite canónica/invertida completa corre sin problema porque pytest resuelve el `rootdir` por directorio.

---

## 8. Teardown

| Comprobación | Resultado |
|---|---|
| Listeners en 8000/5173 | **0** |
| Procesos `pytest`/`uvicorn`/`vite` residuales | **0** |
| `temporary/` | Intacto: siguen presentes `audit-qa`, `chaos-qa`, `imp-bootstrap-backup`, `imp2-backup`, `imp2-evidence-backup`, `IMP4-T04-tester`, `IMP4-T06-backup`, `e2e-pytest-run.log`; solo se añadieron scratch/logs del Tester con prefijo `imp5-t01-tester-` |
| `data/` del repo | Sin cambios rastreados (las suites usan directorios temporales propios) |
| `%TEMP%` | Sin archivos escritos por el Tester |
| Higiene final | `check-hygiene = 0` (P4 = 0) tras la última evidencia |

Evidencias: `IMP5-T01-tester-teardown.txt`, `IMP5-T01-tester-scope.txt`, `IMP5-T01-tester-hygiene.txt`.

---

## 9. Dictamen (7 campos)

1. **Dictamen:** **CONFORME / PASSED** para `IMP5-T01` (`CA-01`, `CA-02`, `CA-03`).
2. **Cobertura:** `SUFFICIENT` — suites completas en ambos órdenes, 74 pruebas focalizadas, adaptador real local, contratos/guardia/OpenAPI y verificación estática; sin navegador ni PostgreSQL real (fuera de `T01`).
3. **Pruebas por criterio:** `CA-02` = **42 ≥ 10**; `CA-03` = **25 ≥ 10**; aritmética por `archivo::test` sin duplicados.
4. **Residuales declarados (no bloqueantes, sin `G-10`):** `R-01` token en el cuerpo del login → `IMP5-T02`; backfill de embeddings → decisión CTO/Lino; medición de latencia/coste de cuota y doble adaptador → `IMP5-T04`; recall **semántico** de cabecera editada fuera de alcance (el léxico está resuelto y documentado); `L2-01`..`L2-06` como observaciones de `T02`/`T04`.
5. **Calidad:** `ruff` 0 · `mypy --strict` 0 (84 archivos) · contratos 0 drift · guardia 4/4 · 0 warnings de `operationId` duplicado.
6. **Seguridad/Higiene:** alcance respetado (solo `schema.ts` en `frontend/`; sin `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`, dependencias); `check-hygiene = 0`; P4 = 0; 0 secretos/datos reales; 0 push.
7. **Detención:** se detiene aquí. `IMP5-T01` puede cerrarse; siguiente paso autorizado del bloque es `IMP5-T02`. No borrar `temporary/` (`G-11`); no `git push` (`G-12`).
