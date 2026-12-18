# IMP24B-T01 — Developer: parámetro `field`, exclusión de `document_title`, título coherente, contratos y bump `1.0.6`

- **Estado:** `DONE`
- **Fecha:** `2026-12-17` · **Base:** `HEAD abbd9c2` · **Paquete:** `P-05-IMP24b` (`docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md`).
- **Gates:** `G-12` cerrado (sin remoto, sin commit, sin push); sin Docker (`G-7`); sin LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real de Lino no accedida, no leída ni ejecutada; sin scratch en `%TEMP%`; `.pi/` no tocado; `dist-releases/` no tocado.

## 1. Resumen de entrega

Se ejecutó únicamente la parte **Developer** de `IMP24B-T01` (`CA-01` backend y `CA-03` versión/contratos/README/pruebas backend) con TDD real RED → GREEN:

- **`field` en `POST api/v1/search`:** query param retrocompatible `field: Annotated[SearchField, Query()] = "all"` en `backend/app/modules/search/routes.py`; `SearchField` es un `Literal` de 7 valores en `backend/app/domain/search.py` y `SearchQuery` lo propaga con default `"all"`. El cuerpo `SearchRequest` y `SearchResponse` no cambian; el OpenAPI expone `field` como query param opcional con `enum` de 7 valores y `default: "all"`.
- **Comportamiento por combinación (servicio):**
  - `exact=True` + cualquier `field`: coincidencia literal `casefold()` sensible a tildes/diacríticos solo sobre los valores del `field` elegido, sin FTS5 ni embeddings.
  - `field="all"` + `exact=True`: solo los 6 campos reales `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number` (incluye `receipt_number`, `series`, `correlative` y `f"{series}-{correlative}"`) e `items.description`. **Excluye `Document.title`/`document_title`, `issuer_address` y `customer_address`.**
  - `exact=False` + `field != "all"`: camino estructurado sin FTS5 ni embeddings, normalizando tildes con `normalize_text` (`NFKD` sin marcas combinatorias + `casefold()`) y aislando el mismo conjunto de valores del `field`.
  - `exact=False` + `field="all"`: conserva intacto el flujo híbrido RRF actual (FTS5 + semántica) sin regresiones.
  - En todos los caminos estructurados: solo comprobantes `confirmed` con `JOIN Receipt`, `profile_id`, `date_eq`/`date_from`/`date_to` sobre `coalesce(Receipt.issue_date, Document.document_date)`, `amount_min`/`amount_max`, `phrase` con la misma regla de normalización del camino, `total` exacto, orden determinista y paginación `<= 1000`; consulta vacía conserva `_filter_only_candidates`.
- **Caso real del título:** un comprobante con `issuer_name="BOTICA PROCERES FARMA"` y `document.title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` **no** aparece con `exact=True`, `q="BOTICA PRÓCERES FARMA"`, ni con `field="all"` ni con `field="issuer_name"`; el título viejo no contamina la búsqueda exacta.
- **Título y cita coherentes:** `routes.py` deriva `SearchResult.title` de los datos actuales del `Receipt` cuando existe (`receipt_display_title`: `Boleta`/`Factura` + `receipt_number` o `series-correlative` + `issuer_name` actual, con fallback `Emisor no identificado`, truncado a 300) y usa el mismo título en la cita `format_citation(replace(hit, document_title=title))`; sin `Receipt` conserva `document.title`.
- **Versión `1.0.6`:** sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json` (solo `version`), `backend/app/core/version.py` (`_FALLBACK_VERSION`) y `tools/dist/README-INSTALACION.txt` (coherencia con `1.0.6` manteniendo referencias históricas `1.0.2`/`1.0.3`/`1.0.5`).
- **Contratos:** regenerados `docs/architecture/openapi-v1.json` y `docs/architecture/contracts-manifest.json` con `backend/.venv/Scripts/python.exe -B tools/scripts/export-contracts.py`; `frontend/src/shared/api/schema.ts` no cambió de contenido (los query params no se representan en el schema TS). `--check` = 0 drift, guardia 4/4, 49 `operationId` únicos.

## 2. Archivos tocados (ámbito exclusivo Developer)

**Backend**
- `backend/app/domain/search.py` — `SearchField` (7 valores), `SearchQuery.field = "all"` y exportación.
- `backend/app/modules/search/service.py` — `receipt_field_values`, `receipt_matches_needle(..., field=..., normalize=...)`, `run_structured_search`, `run_exact_search`, `run_search(..., field=...)`; caminos estructurados sin FTS5/semántica.
- `backend/app/modules/search/structured.py` — `receipt_display_title(receipt)` y exportación.
- `backend/app/modules/search/routes.py` — query param `field`, propagación a `SearchQuery`, título/cita derivados del `Receipt` actual.
- `backend/app/core/version.py` — `_FALLBACK_VERSION = "1.0.6"`.

**Versión, contratos y distribución**
- `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json` (solo `version`) — bump `1.0.6`.
- `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` — regenerados.
- `tools/dist/README-INSTALACION.txt` — coherencia con `1.0.6` y mención del selector «Buscar en» por campo, manteniendo referencias históricas.

**Pruebas backend**
- Nuevas: `tests/unit/search/test_imp24b_field_search_unit.py` (26 pruebas unitarias) y `tests/integration/search/test_imp24b_field_search.py` (21 pruebas de integración API, con parametrizaciones). Total nuevo: **47**.
- Adaptadas sin debilitar al nuevo contrato (exclusión de título/direcciones en exact all): `tests/unit/search/test_imp24_exact_search_unit.py` (14 pruebas) y `tests/integration/search/test_imp24_exact_search.py` (13 pruebas).
- Adaptadas al bump `1.0.6` sin debilitar: `tests/unit/test_imp20_production_mode.py` (versión canónica/fallback `1.0.6`), `tests/unit/test_imp20_updater.py` (fallback `APP_VERSION` = `1.0.6`), `tests/unit/test_imp23_scripts_and_release.py` (versión repo/README `1.0.6` manteniendo aserciones de whitelist/118-117) y `tests/integration/ingestion/test_imp23b_managed_windows.py` (par real `1.0.6 → 1.0.7`, ZIP con `--version 1.0.7 --skip-build`, mismas aserciones de centinela/`$job`/`MainWindowHandle=0`/datos intactos).

**Reportes y evidencias**
- `reports/implementation/IMP24b/IMP24B-T01-developer.md`.
- `reports/implementation/IMP24b/evidence/IMP24B-T01-developer-tdd-red-green.txt`, `IMP24B-T01-developer-suites.txt`, `IMP24B-T01-developer-static.txt`, `IMP24B-T01-developer-higiene-teardown.txt`.

**No tocado:** `frontend/src/` funcional (salvo `schema.ts`, que no cambió), `tests/frontend/`, `tests/e2e/`, `docs/architecture/04-api-and-component-contract.md`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `reports/verification/`, `dist-releases/`, `temporary/`, `.pi/`.

## 3. TDD RED → GREEN

- **RED unitario:** `tests/unit/search/test_imp24b_field_search_unit.py` falló en colección con `ImportError: cannot import name 'receipt_field_values' from 'app.modules.search.service'` (API nueva inexistente antes de implementar).
- **RED integración API:** `tests/integration/search/test_imp24b_field_search.py` dio **19 failed, 2 passed** con fallos reales de comportamiento al ignorarse `field` y al seguir incluyendo el título viejo/direcciones: el caso real devolvía `doc-old-title` junto a `doc-accented`; el aislamiento por campo devolvía resultados de otros campos; `receipt_number` no encontraba `T777-000777`; `exact=False` devolvía resultados globales.
- **GREEN focalizado:** **146 passed** (nuevas 47 + IMP24 existentes 27 + versión/contratos 72) en 65.86 s, EXIT=0. Evidencia completa en `evidence/IMP24B-T01-developer-tdd-red-green.txt`.
- **GREEN suites completas:** canónica `tests/unit tests/integration tests/evals` = **1282 passed, 5 skipped** (821.56 s), EXIT=0; invertida `tests/evals tests/integration tests/unit` = **1282 passed, 5 skipped** (827.58 s), EXIT=0 (detalle en `evidence/IMP24B-T01-developer-suites.txt`). Aritmética: base `1235` + `47` nuevas (`26` unit + `21` integración) = `1282`; los 5 skipped son preexistentes.
- **Managed real Windows aislado:** incluido en ambas suites (`tests/integration/ingestion/test_imp23b_managed_windows.py`, par `1.0.6 → 1.0.7`, 2 pruebas) en verde dentro de las suites.

## 4. Comportamiento verificado de `field` y exactitud

| Combinación | Resultado verificado |
|---|---|
| `exact=True`, `field="all"` | Coincidencia literal sensible a tildes solo en los 6 campos reales; excluye `document_title`, `issuer_address` y `customer_address`. Caso `BOTICA PROCERES FARMA` con título viejo `BOTICA PRÓCERES FARMA` excluido con `q="BOTICA PRÓCERES FARMA"`. |
| `exact=True`, `field="issuer_name"` | Solo `Receipt.issuer_name`; mismo caso real excluido; sí devuelve el comprobante con `issuer_name="BOTICA PRÓCERES FARMA"` cuando la consulta lleva tilde. |
| Aislamiento por los 6 campos | `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`, `items`: un término de otro campo no devuelve el comprobante (probado unitaria e integración, con `exact=True` y `exact=False`). |
| `field="items"` | Solo coincidencias en `ReceiptItem.description`; no mezcla `issuer_name`; `exact=True` distingue tildes y `exact=False` normaliza. |
| `field="receipt_number"` | Verifica `receipt_number`, `series`, `correlative` y `series-correlative` (también si `receipt_number` es `None` pero existen `series`/`correlative`). |
| `exact=False`, `field != "all"` | Normaliza tildes (`PROCERES` encuentra `PRÓCERES` en `issuer_name`) sin contaminar con otros campos; no invoca embeddings. |
| `exact=True`, `field != "all"` | Distingue tildes (`PROCERES` no encuentra `PRÓCERES`; `PRÓCERES` sí). |
| `exact=False`, `field="all"` | Flujo híbrido RRF/FTS5 actual intacto; un término presente solo en OCR/chunk sigue encontrándose; no llamada a embeddings en caminos estructurados verificada con adaptador espía. |
| `phrase` | Misma regla que la consulta (`casefold()` literal si `exact=True`; `normalize_text` si `exact=False`) sobre los mismos valores del `field`. |
| Filtros, total, orden y paginación | `profile_id`, `date_eq`, `date_from`/`date_to` con fallback `document_date`, `amount_min`/`amount_max`, solo `confirmed` (excluye `draft`), `total` real, orden fecha emisión desc/nulos al final → `created_at` desc → `id` desc, páginas 1/2/3 con `page_size=2`, `page_size=1000` aceptado y `1001` → 422. |
| Consulta vacía | `q.strip()==""` mantiene comportamiento de solo filtros (`_filter_only_candidates`) sin inventar coincidencias, también con `field != "all"`. |
| RBAC/errores | Sin autenticación → 401; rol `user` → 200; `field` inválido → 422; monto inválido → 422 con `INVALID_AMOUNT`. |
| Título/cita | Tras buscar el comprobante con `issuer_name="BOTICA PROCERES FARMA"` y título obsoleto con tilde, `title` y `citation` muestran `Boleta B001-00025891 — BOTICA PROCERES FARMA`; no aparece `BOTICA PRÓCERES FARMA` en título ni cita. |

## 5. Versiones `1.0.6`

| Artefacto | Valor |
|---|---|
| `VERSION` | `1.0.6` |
| `backend/pyproject.toml` (`project.version`) | `1.0.6` |
| `backend/uv.lock` (`doclenz-backend`) | `1.0.6` (`uv lock --check` OK, 76 paquetes) |
| `frontend/package.json` (`version`) | `1.0.6` |
| `backend/app/core/version.py` (`_FALLBACK_VERSION`) | `1.0.6` |
| `tools/dist/README-INSTALACION.txt` | coherencia con `1.0.6` manteniendo referencias históricas `1.0.2`/`1.0.3`/`1.0.5` |
| `dist-releases/` | no tocado; los ZIP `v1.0.6` corresponden a `IMP24B-T02` |

## 6. Contratos

- `tools/scripts/export-contracts.py` regeneró `docs/architecture/openapi-v1.json` y `docs/architecture/contracts-manifest.json`; `--check` = **0 drift**, salida `Contratos sincronizados y hashes validos`, EXIT=0.
- `tests/unit/test_contract_guard.py` = **4 passed** (guardia **4/4**), EXIT=0.
- OpenAPI: **49 `operationId` únicos** (49 totales); `api/v1/search` expone `field` como query param opcional con `enum` exacto de 7 valores y `default: "all"`, y `exact` como booleano opcional `default: false`; `SearchRequest` no contiene `field` ni `exact`; `operationId` vigente `search_api_v1_search_post`.
- `frontend/src/shared/api/schema.ts` sin cambios de contenido; `docs/architecture/04-api-and-component-contract.md` queda para Designer según el reparto del task.

## 7. Suites, estáticos e higiene

| Verificación | Resultado | Evidencia |
|---|---|---|
| Focalizado nuevo + IMP24 + versión/contratos | **146 passed** (65.86 s), EXIT=0 | `IMP24B-T01-developer-tdd-red-green.txt` |
| Suite backend canónica (`tests/unit tests/integration tests/evals`) | **1282 passed, 5 skipped** (821.56 s), EXIT=0 | `IMP24B-T01-developer-suites.txt` |
| Suite backend invertida (`tests/evals tests/integration tests/unit`) | **1282 passed, 5 skipped** (827.58 s), EXIT=0 | `IMP24B-T01-developer-suites.txt` |
| Aritmética de pruebas | Base `1235` + `47` nuevas (`26` unit + `21` integración) = **1282**; 5 skipped preexistentes | `IMP24B-T01-developer-suites.txt` |
| `ruff check .` (backend) | `All checks passed!` EXIT=0; pruebas tocadas también EXIT=0 | `IMP24B-T01-developer-static.txt` |
| `mypy --strict` (backend) | `Success: no issues found in 95 source files` EXIT=0 | `IMP24B-T01-developer-static.txt` |
| `export-contracts.py --check` | `Contratos sincronizados y hashes validos` EXIT=0 | `IMP24B-T01-developer-static.txt` |
| `tests/unit/test_contract_guard.py` | **4 passed** (guardia 4/4) EXIT=0 | `IMP24B-T01-developer-static.txt` |
| `uv lock --check` | `Resolved 76 packages` EXIT=0 | `IMP24B-T01-developer-static.txt` |
| `uv audit` | 0 vulnerabilidades conocidas (75 paquetes) EXIT=0 | `IMP24B-T01-developer-static.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** EXIT=0 | `IMP24B-T01-developer-static.txt` / `IMP24B-T01-developer-higiene-teardown.txt` |

## 8. Higiene y teardown

- `check-hygiene.py = 0 findings (P4=0)` tras cada evidencia y al cierre (evidencia final en `IMP24B-T01-developer-higiene-teardown.txt`).
- `temporary/` ausente (`False`); `tests/.tmp/` eliminado físicamente tras las suites (`False`); sin scratch en `%TEMP%`; 0 procesos/listeners de prueba propios al cierre (el puerto `8000`, PID `19252`, preexistente del usuario no fue iniciado, detenido ni tocado).
- Sin `git commit`, sin `git push` y sin configurar remoto (`G-12` cerrado); sin tocar `frontend/src/` funcional, `tests/frontend/`, `tests/e2e/`, `dist-releases/`, `STATE.md`, `docs/sdd/`, `reports/audits/`, `reports/verification/`, `temporary/`, `.pi/`; sin dependencias nuevas.

## 9. Riesgos / observaciones

1. **Reparto con Designer:** `CA-02` (selector «Buscar en:», checkbox visible, `searchState.ts`, `SafeHighlight`, i18n/estilos/pruebas frontend) y `docs/architecture/04-api-and-component-contract.md` corresponden a Designer; las pruebas frontend de versión/Footer aún fijan `1.0.5` y deben adaptarse sin debilitar a `1.0.6` en esa parte. `schema.ts` no requirió cambios.
2. **Título derivado:** cuando existe `Receipt`, el título de la tarjeta y la cita ahora usan los datos actuales del comprobante (no `Document.title`), por lo que un título histórico editado puede verse actualizado en búsqueda; es el comportamiento exigido por `CA-01`.
3. **Pruebas IMP24 adaptadas:** las pruebas previas que afirmaban coincidencia exacta sobre `issuer_address`, `customer_address` o `document.title` se actualizaron al nuevo contrato de exclusión; no se eliminó ninguna aserción de aislamiento, filtros, orden, paginación, RBAC ni no-embeddings.
4. **Paquetes `v1.0.6`:** la generación/verificación real de ZIP y limpieza de `dist-releases/` pertenece a `IMP24B-T02`; aquí solo se validaron versiones y empaquetado sintético de las pruebas existentes (118/117 entradas sin cambios).
