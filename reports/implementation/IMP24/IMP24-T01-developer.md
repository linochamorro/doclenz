# IMP24-T01 — Developer: `exact=true` sensible a tildes, contratos y bump `1.0.5`

- **Estado:** `DONE`
- **Fecha:** `2026-12-17` · **Base:** `HEAD d82ba97` · **Paquete:** `P-05-IMP24` (`docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md`).
- **Gates:** `G-12` cerrado (sin remoto, sin commit, sin push); sin Docker (`G-7`); sin LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real de Lino en el disco `C:` no accedida, no leída ni ejecutada; sin scratch en `%TEMP%`.

## 1. Resumen de entrega

Se entregó `CA-02` (backend) y `CA-03` (versión/contratos/pruebas adaptadas) con TDD real RED → GREEN:

- **`POST api/v1/search?exact=true`:** parámetro de query opcional `exact: Annotated[bool, Query()] = False` en `routes.py`, propagado a `run_search(..., exact=exact)`. El cuerpo `SearchRequest` y el DTO `SearchResponse` no cambian.
- **Servicio (`service.py`):** `run_exact_search(...)` + helpers puros `exact_match_needle` y `receipt_matches_needle`. Con `exact=True` y consulta no vacía se omite por completo FTS5 y el canal semántico (`adapter.embed` nunca se invoca); se consultan solo comprobantes `confirmed` con `JOIN Receipt` aplicando `profile_id`, `date_eq`/`date_from`/`date_to` sobre `coalesce(Receipt.issue_date, Document.document_date)` y `amount_min`/`amount_max` sobre `Receipt.total_amount`. La coincidencia es literal por subcadena con `needle = q.strip().casefold()` (preserva tildes) sobre `issuer_name`, `issuer_ruc`, `issuer_address`, `customer_name`, `customer_doc_number`, `customer_address`, `series`, `correlative`, `Document.title` y descripciones de `Receipt.items`; `phrase` aplica la misma regla literal en AND. Cada comprobante coincide una vez anclado a su primer `DocumentChunk` real (menor página, menor `chunk_index`, excluyendo resumen); si no tiene chunks se omite sin romper. `score = 1.0`, orden determinista (fecha de emisión descendente con nulos al final → `Document.created_at` descendente → `Document.id` descendente), `total` exacto y paginación con `page`/`page_size <= 1000`.
- **Retrocompatibilidad:** con `exact=True` y `query.strip() == ""` se conserva el camino de solo filtros (`_filter_only_candidates`); con `exact=False` (o sin parámetro) el comportamiento híbrido/léxico/semántico actual queda intacto.
- **Versión `1.0.5`:** sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json` (solo `version`) y `_FALLBACK_VERSION` de `backend/app/core/version.py`. `tools/dist/README-INSTALACION.txt` conserva las referencias históricas y añade coherencia con `1.0.4`/`1.0.5`.
- **Contratos:** `docs/architecture/openapi-v1.json` y `docs/architecture/contracts-manifest.json` regenerados; `frontend/src/shared/api/schema.ts` quedó con el mismo contenido (los query params no se representan en el schema TS). `export-contracts.py --check` = 0 drift, guardia 4/4, 49 `operationId` únicos; `exact` aparece como query param booleano opcional con `default: false` en `api/v1/search`.

## 2. Archivos tocados

**Backend y versión**
- `backend/app/modules/search/routes.py` — query param `exact` booleano opcional y propagación a `run_search`.
- `backend/app/modules/search/service.py` — `run_exact_search`, helpers puros de coincidencia exacta sensible a tildes, anclaje a primer chunk real y extracción de `_first_real_chunks`.
- `backend/app/core/version.py`, `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` (solo campo `version`) — bump `1.0.5`.

**Contratos y distribución**
- `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` — regenerados con `tools/scripts/export-contracts.py`.
- `tools/dist/README-INSTALACION.txt` — mención coherente de `1.0.5` manteniendo referencias históricas.

**Pruebas**
- Nuevas: `tests/unit/search/test_imp24_exact_search_unit.py` (14 pruebas unitarias) y `tests/integration/search/test_imp24_exact_search.py` (13 pruebas de integración API, incluyendo parametrizaciones).
- Adaptadas sin debilitar: `tests/unit/test_imp20_production_mode.py`, `tests/unit/test_imp20_updater.py`, `tests/unit/test_imp23_scripts_and_release.py` (versión del repo y README `1.0.5`; se conservan whitelist/exclusiones y conteo de archivos 118/117) y `tests/integration/ingestion/test_imp23b_managed_windows.py` (par real `1.0.5 → 1.0.6`, ZIP con `--version 1.0.6 --skip-build`, mismas aserciones de centinela/`$job`/`MainWindowHandle=0`/datos intactos). `test_imp22_managed_windows.py` y `test_imp23_launcher_windows.py` no requirieron cambios: usan versiones explícitas en roots aislados y permanecen en verde.

**Reportes y evidencias**
- `reports/implementation/IMP24/IMP24-T01-developer.md`.
- `reports/implementation/IMP24/evidence/IMP24-T01-tdd-red-green.txt`, `IMP24-T01-suites.txt`, `IMP24-T01-static.txt`.

**Nota P4 mínima en documentos de entrada (sin cambio semántico):**
- `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md`: `POST update/apply` → `POST api/v1/settings/update/apply`.
- `reports/implementation/IMP24/IMP24-T01-task.md`: `profile_id`, fechas y rango (antes con barras).
Ambos literales disparaban `check-hygiene`; solo se normalizó la notación para lograr `P4 = 0`.

## 3. TDD RED → GREEN

- **RED unitario:** al ejecutar las pruebas nuevas antes de implementar, `tests/unit/search/test_imp24_exact_search.py` falló en colección con `ImportError: cannot import name 'exact_match_needle' from 'app.modules.search.service'` (API nueva inexistente).
- **RED integración API:** `tests/integration/search/test_imp24_exact_search.py` dio **7 failed, 6 passed** con fallos reales de comportamiento al ignorarse `exact=true` (p. ej. `total` 9 en vez de 1; resultados semánticos/globales mezclados; frase con tilde sin filtrar; paginación con 12 resultados en vez de 5).
- **GREEN focalizado:** **27 passed** (14 unitarias + 13 integración API; incluye 3 modos de recuperación parametrizados y 4 errores de validación parametrizados). Evidencia completa en `evidence/IMP24-T01-tdd-red-green.txt`.
- **Nota de renombre:** el archivo unitario se renombró de `tests/unit/search/test_imp24_exact_search.py` a `tests/unit/search/test_imp24_exact_search_unit.py` al detectar colisión de basename con la prueba de integración homónima bajo pytest; el RED registrado corresponde al nombre previo con el mismo contenido de pruebas.

## 4. Resultado de `exact=true`

| Aspecto | Resultado verificado |
|---|---|
| Tildes | `"BOTICA PRÓCERES FARMA"` con `exact=true` devuelve solo el comprobante con `PRÓCERES` y excluye `"BOTICA PROCERES FARMA"`; `"botica próximos"` vs `"BOTICA PROXIMOS"` también discrimina. |
| Mayúsculas Unicode | `"PRÓCERES"` y `"próceres"` coinciden vía `casefold()`; se conserva la tilde. |
| Campos | Coincidencia literal probada en `issuer_name`, `issuer_ruc`, `issuer_address`, `customer_name`, `customer_doc_number`, `customer_address`, `series`, `correlative`, `title` y descripción de ítem; valores `None` ignorados. |
| `phrase` | Se aplica literalmente con la misma sensibilidad a tildes (prueba API: `PRÓCERES` solo devuelve el acentuado; `PROCERES` solo el no acentuado). |
| Sin FTS5/semántica | Adaptador espía con `embed()` que falla: 0 llamadas en modos `hybrid`, `semantic` y `lexical`; `exact=true` no mezcla vecinos semánticos ni stemming. |
| Filtros | `profile_id`, `date_eq`, `date_from`/`date_to` (con `issue_date` o fallback `document_date`), `amount_min`/`amount_max`, solo `confirmed` (excluye `draft`) y combinaciones verificadas en unitarias e integración. |
| Orden y paginación | Orden determinista fecha de emisión desc (nulos al final) → `created_at` desc → `id` desc; `total` real; páginas 1/2/3 con `page_size=2` sin duplicados; `page_size=1000` aceptado; `page_size=1001` → 422. |
| Errores/RBAC | Fechas/montos inválidos → 422 con códigos estables (`INVALID_DATE`, `INVALID_DATE_RANGE`, `INVALID_AMOUNT`, `INVALID_AMOUNT_RANGE`); sin autenticación → 401; rol `user` → 200. |
| Consulta vacía | `exact=true` con `q` vacío o espacios mantiene el comportamiento de solo filtros (`_filter_only_candidates`), sin inventar coincidencias literales de cadena vacía. |
| `exact=false`/ausente | Se conserva el comportamiento léxico/híbrido actual; comprobado que un término solo presente en el OCR/chunk sigue encontrándose con `exact=false` y no con `exact=true`. |
| Sin chunks | Un comprobante que coincide pero no tiene chunk real se omite sin romper; `total` refleja los resultados citables. |

## 5. Versiones `1.0.5`

| Artefacto | Valor |
|---|---|
| `VERSION` | `1.0.5` |
| `backend/pyproject.toml` (`project.version`) | `1.0.5` |
| `backend/uv.lock` (`doclenz-backend`) | `1.0.5` (`uv lock --check` OK, 76 paquetes) |
| `frontend/package.json` (`version`) | `1.0.5` |
| `backend/app/core/version.py` (`_FALLBACK_VERSION`) | `1.0.5` |
| `tools/dist/README-INSTALACION.txt` | referencias históricas `1.0.2`/`1.0.3` y coherencia con `1.0.4`/`1.0.5` |
| ZIP en `dist-releases/` | no generados en T01 (corresponde a T03); `dist-releases/` no tocado |

## 6. Contratos

- `tools/scripts/export-contracts.py` regeneró `docs/architecture/openapi-v1.json` y `docs/architecture/contracts-manifest.json`; `--check` = **0 drift**, salida `Contratos sincronizados y hashes validos`, EXIT=0.
- `tests/unit/test_contract_guard.py` = **4 passed** (guardia **4/4**), EXIT=0.
- OpenAPI: **49 `operationId` únicos**; `api/v1/search` expone `exact` como query param opcional booleano con `default: false`; `operationId` vigente `search_api_v1_search_post`; `SearchRequest` no contiene `exact` y `SearchResponse` no cambia.
- `frontend/src/shared/api/schema.ts` no cambió de contenido (los parámetros de query no forman parte del schema TS generado); por tanto no se tocó `frontend/src/` funcional.

## 7. Suites, estáticos e higiene

| Verificación | Resultado | Evidencia |
|---|---|---|
| Focalizado nuevo (`unit` exacta + `integration` API) | **27 passed** (14 unit + 13 integración) | `IMP24-T01-tdd-red-green.txt` |
| 23b managed real Windows aislado (`1.0.5 → 1.0.6`) | **2 passed** (117.40 s) | `IMP24-T01-suites.txt` / focalizado |
| Suite backend canónica (`tests/unit tests/integration tests/evals`) | **1235 passed, 5 skipped** (766.35 s), EXIT=0 | `IMP24-T01-suites.txt` |
| Suite backend invertida (`tests/evals tests/integration tests/unit`) | **1235 passed, 5 skipped** (784.39 s), EXIT=0 | `IMP24-T01-suites.txt` |
| Aritmética de pruebas | Base `1208` (IMP23b) + `27` nuevas (`14` unit + `13` integración) = **1235**; 5 skipped preexistentes | `IMP24-T01-suites.txt` |
| `ruff check .` (backend) | `All checks passed!` EXIT=0 | `IMP24-T01-static.txt` |
| `mypy --strict` (backend) | `Success: no issues found in 95 source files` EXIT=0 | `IMP24-T01-static.txt` |
| `uv lock --check` (backend) | `Resolved 76 packages` EXIT=0 | `IMP24-T01-static.txt` |
| `uv audit` (backend) | 0 vulnerabilidades conocidas (75 paquetes) EXIT=0 | `IMP24-T01-static.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** EXIT=0 | `IMP24-T01-static.txt` |

## 8. Higiene y teardown

- `check-hygiene.py = 0 findings (P4=0)` tras la última evidencia y al cierre.
- `temporary/` ausente (`Test-Path temporary == False`); `tests/.tmp/` eliminado físicamente tras las suites (`Test-Path tests/.tmp == False`); sin scratch en `%TEMP%`.
- 0 listeners y 0 procesos de prueba propios al cierre. El puerto `8000` tiene un proceso preexistente del usuario que no fue iniciado, detenido ni tocado por estas pruebas; la instalación real de Lino no fue accedida ni modificada.
- Sin `git commit`, sin `git push` y sin configurar remoto (`G-12` cerrado); sin tocar `frontend/src/`, `tests/frontend/`, `tests/e2e/`, `dist-releases/`, `STATE.md`, `docs/sdd/tasks.md`, `reports/audits/`, `reports/verification/`, `.pi/` ni Docker; sin dependencias nuevas.

## 9. Riesgos / observaciones

1. **Alcance T01 vs T02:** la barra de progreso en `SystemTab.tsx`, el checkbox «Búsqueda exacta (distingue tildes)», la persistencia en `searchState.ts`, el resaltado exacto y el fallback del `Footer` corresponden a `IMP24-T02` (Designer/Developer) y no se tocaron aquí por el ámbito exclusivo; T02 debe sincronizar el fallback visual del Footer a `1.0.5` como exige `CA-03`.
2. **Filtros disponibles:** el contrato de tarea enumera los filtros activos existentes del `SearchRequest` (`profile_id`, fechas, montos, `phrase`, `review_status` confirmado, paginación). No se añadieron campos de cuerpo nuevos (`currency`/`issuer_ruc` no existen en el DTO congelado) para no romper el contrato.
3. **`phrase` + `exact=true`:** se exige que tanto la consulta como `phrase` coincidan literalmente (cada uno puede hacerlo en cualquier campo estructurado del mismo comprobante). Es una interpretación estricta y coherente con la regla de tildes documentada.
4. **Paquetes `v1.0.5`:** la generación y verificación real de `doclenz-update-v1.0.5.zip`/instalador y el Gate E2E pertenecen a `IMP24-T03`; aquí solo se validaron versiones, contratos, pruebas backend y empaquetado sintético de las pruebas existentes (118/117 entradas sin cambios).
5. **Normalización P4 de documentos de entrada:** se modificaron mínimamente el paquete `P-05-IMP24` y el `IMP24-T01-task.md` para eliminar falsos positivos de `check-hygiene`; conviene que el Architect lo confirme al commitear.
6. **Evidencia RED histórica:** el nombre del archivo unitario en la sección RED corresponde al nombre previo al renombre por colisión de basename; se dejó nota explícita en la evidencia.
