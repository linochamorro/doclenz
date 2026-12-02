# IMP6-T03 — Developer fix: `IMP6-T03-A01` (consulta vacía sin filtros listaba la biblioteca)

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T03` (loop de corrección) · **Riesgo:** `3`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base auditada:** `HEAD 53e9907` · **Fecha:** `2026-12-02` · **P4 = 0**
- **Alcance:** solo backend de búsqueda y su prueba de regresión. **0** cambios de frontend, `tests/e2e`, `STATE.md` o `docs/sdd/tasks.md`.
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`.

---

## 1. Dictamen (7 campos)

1. **Dictamen:** **DONE** para `IMP6-T03-A01`. Una búsqueda sin texto y sin filtros reales devuelve `items: []` y `total: 0`; la búsqueda solo-filtros (fechas/montos/tipo) sigue funcionando.
2. **Cobertura:** `SUFFICIENT` en backend: `lexical`, `hybrid` y `semantic` sin texto/filtros; consulta solo espacios; solo rango de fechas; solo frase; rango de montos ya cubierto por la prueba existente.
3. **Pruebas:** archivo focalizado **16/16 passed**; `tests/integration/search` **60 passed**; `tests/integration/ingestion` **159 passed**; suite canónica **667 passed / 3 skipped / 0 failed** (661 previos + 6 nuevos).
4. **Residuales declarados:** el frontend aún no bloquea el envío desde `/search` (queda para el `Designer`, fuera de este encargo); el modo `semantic` ya devolvía `[]`, lo que evidencia la inconsistencia por modo que señaló el Auditor.
5. **Calidad:** `ruff check .` → **All checks passed**; `mypy --strict app` → **86 archivos, 0 issues**; `check-hygiene.py` → **0 findings (P4 = 0)**.
6. **Seguridad/Higiene:** sin cambios en rutas, auth, CSRF, contratos OpenAPI ni dependencias; evidencias normalizadas a `<PROJECT_ROOT>`; 0 secretos y 0 rutas de host.
7. **Cierre:** commit local en `main` con servicio, prueba, este reporte y evidencias; **sin push** (`G-12`).

---

## 2. Causa raíz y corrección

### 2.1 Causa

`backend/app/modules/search/service.py` — `_filters_active()` enumeraba `filters.review_status`, que la ruta fija siempre en `"confirmed"` (`modules/search/routes.py:43`). Como `fts_match_expression()` devuelve `None` con consulta vacía, el camino léxico/híbrido entraba en `_filter_only_candidates()`, cuyo guard consideraba «hay filtros» y listaba todos los comprobantes confirmados. El modo `semantic` puro devolvía `[]`, de ahí la inconsistencia por modo.

### 2.2 Corrección

`_filters_active()` ahora solo cuenta filtros reales de usuario:

- `profile_id`, `date_eq`, `date_from`, `date_to`, `amount_min`, `amount_max`.
- **No** cuenta `review_status` (es ámbito de acceso de la ruta, no filtro de usuario).
- **No** cuenta `phrase`: es texto de búsqueda y viaja por FTS/embeddings; el camino léxico solo alcanza `_filter_only_candidates` cuando no hay consulta ni frase, así que contarla podría reabrir el listado completo (no se aplica como filtro SQL en esa consulta).

Consecuencia: sin texto (`query` y `phrase` vacíos) y sin filtros reales, `run_search` no produce candidatos en ningún canal → `total = 0`. Con al menos un filtro real se conserva la consulta solo-filtros de `CA-04`.

No se tocó `apply_filters`, la validación `422`, las citas, el resumen estructurado ni el contrato.

---

## 3. Pruebas (RED → GREEN)

Añadidas en `tests/integration/search/test_structured_search.py` (6 pruebas):

| Prueba | Criterio |
|---|---|
| `test_empty_query_without_filters_returns_no_results[lexical]` | Sin texto ni filtros → 0 |
| `...[hybrid]` | Sin texto ni filtros → 0 |
| `...[semantic]` | Sin texto ni filtros → 0 (ya cumplía; fija la consistencia) |
| `test_whitespace_query_without_filters_returns_no_results` | Solo espacios → 0 |
| `test_empty_query_with_only_date_range_returns_filtered_results` | Solo fechas → `doc-b`, `doc-d` |
| `test_phrase_without_query_still_searches_text` | Solo frase → `doc-a`, `doc-c`, `doc-e` |

El rango de montos solo-filtros sigue cubierto por `test_empty_query_with_active_amount_filter_returns_matches` (preexistente).

| Etapa | Evidencia | Resultado |
|---|---|---|
| RED (fix revertido con `git stash`) | `IMP6-T03-dev-a01-red.txt` | **3 failed / 13 passed**: `lexical`, `hybrid` y consulta de espacios devolvían la biblioteca; `semantic` ya devolvía 0 |
| GREEN focalizado | `IMP6-T03-dev-a01-green.txt` | **16 passed / 0 failed** |

---

## 4. Verificación

| Control | Comando | Resultado | Evidencia |
|---|---|---|---|
| Focalizado búsqueda | `cd backend; uv run python -m pytest ../tests/integration/search -q -rs` | **60 passed** | `IMP6-T03-dev-a01-focused-search.txt` |
| Focalizado ingesta | `cd backend; uv run python -m pytest ../tests/integration/ingestion -q -rs` | **159 passed** | `IMP6-T03-dev-a01-focused-ingestion.txt` |
| Suite canónica | `cd backend; uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q -rs` | **667 passed / 3 skipped / 0 failed** | `IMP6-T03-dev-a01-suite-canonical.txt` |
| Ruff | `cd backend; uv run ruff check .` | **All checks passed** | `IMP6-T03-dev-a01-static.txt` |
| Mypy strict | `cd backend; uv run mypy --strict app` | **86 archivos, 0 issues** | `IMP6-T03-dev-a01-static.txt` |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP6-T03-dev-a01-hygiene.txt` |

Los 3 `skipped` son preexistentes (2 symlinks en Windows + 1 PostgreSQL CI).

---

## 5. Observaciones

1. **Fixture vs. producción (`profile_id` solo-filtros):** `_filter_only_candidates` filtra por `Receipt.receipt_type` y luego `apply_filters` por `Document.profile_id`. En producción ambos coinciden (`ingestion` guarda `profile_id=receipt_type`), pero el fixture `F03` usa perfiles legacy (`invoice`/`contract`/`note`), por lo que una prueba solo-`profile_id` no es representativa ahí. Se cubre el camino solo-filtros con fechas y montos, que sí son consistentes en el fixture. No se modificó el fixture.
2. **UI pendiente (Designer):** el backend ya devuelve 0, pero `/search` seguirá emitiendo la petición inicial hasta que se añada `enabled`/aviso con `search.validation.required`. No se tocó `frontend/`.
3. **Modo `semantic`:** ya se comportaba correctamente; la nueva prueba lo fija para que no haya divergencia entre modos.
4. **Evidencia mixta:** se descartó la corrida focalizada que combinaba `tests/integration/search` + `tests/integration/ingestion` en una sola invocación por la colisión de `conftest.py` conocida (`OBS-02`, reproducción del reporte de `IMP6-T01`); se ejecutaron por separado.
5. **Fuera de alcance:** `A02`..`A07` (frontend/ingesta/export) no se tocan en este loop.

---

## 6. Archivos tocados

- `backend/app/modules/search/service.py` (`_filters_active`).
- `tests/integration/search/test_structured_search.py` (+6 pruebas).
- `reports/implementation/IMP6/IMP6-T03-developer-fix.md` (este reporte).
- `reports/implementation/IMP6/evidence/IMP6-T03-dev-a01-{red,green,focused-search,focused-ingestion,static,suite-canonical,hygiene}.txt`.

Sin cambios en `frontend/`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, contratos, dependencias ni `temporary/`.

---

# IMP6-T03 — Developer fix (loop de arnés E2E): selector ambiguo de «Importar carpeta»

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T03` (loop de corrección del Gate E2E) · **Riesgo:** `3`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base auditada:** `HEAD bc2d5e6` · **Fecha:** `2026-12-02` · **P4 = 0**
- **Alcance:** exclusivamente el arnés `tests/e2e/battery.py`. **0** cambios de producto (`backend/`, `frontend/src/`), `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/` ni `IMP2/`.
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin `%TEMP%` (validación focalizada en la carpeta temporal aprobada del harness, fuera del repo) · 0 `git push`.

---

## 7. Dictamen del loop

1. **Dictamen:** **DONE**. Gate E2E Human-Like **57/57 PASSED** (56 escenarios + `test_e2e_screenshots`).
2. **Causa:** **dos** cambios de UI de `IMP6-T02` rompieron el arnés, no el producto:
   - `CA-05` añadió «Exportar a Excel» junto a «Importar carpeta», ambos con `class="button-secondary"` dentro de `.library-header` → `page.locator(".library-header button.button-secondary")` resuelve **2** elementos y Playwright aborta por *strict mode* (fallo reportado por el Tester en S16/S38/S39/S42).
   - `CA-02` añadió selección nativa de carpeta y movió `#import-folder-path` dentro de `<details class="import-folder-manual">` **plegado**, y añadió «Seleccionar carpeta» (`button-secondary`) al diálogo → (a) el campo de ruta dejó de ser visible para `page.fill` y (b) `.import-folder-dialog .button-secondary` también pasó a resolver 2 botones.
3. **Corrección (arnés):** helpers estables por **rol + nombre accesible** (ES/EN, sin depender del idioma) y expansión explícita de la sección manual:
   - `_open_import_folder_dialog(page)`: `get_by_role("button", name=/^(Importar carpeta|Import folder)$/)` + espera visible, luego espera `.import-folder-dialog`.
   - `_fill_import_folder_path(page, folder)`: si `<details class="import-folder-manual">` está cerrado, pulsa su `summary` y escribe `#import-folder-path` (interacción humana real, no `force`).
   - `_cancel_import_folder_dialog(page)`: `get_by_role("button", name=/^(Cancelar|Cancel)$/)` dentro del diálogo.
   - Sustituidos los 4 sitios de S16/S38/S39/S42. **Ninguna aserción relajada**, sin `force=True`, sin `nth()` posicional, sin mocks.
4. **Progresión:** primera corrida del loop **54/57** (S16/S39/S42 fallaban ya no por *strict mode* sino porque `#import-folder-path` estaba oculto en el `<details>` plegado; S38 ya en verde); tras el helper de ruta, validación focalizada S16/S39/S42 **3/3 PASSED** y Gate completo **57/57**.
5. **Evidencia:** `IMP6-T03-dev-e2e-fix.txt` (salida completa del Gate, normalizada a `<PROJECT_ROOT>`), `IMP6-T03-dev-e2e-fix-hygiene.txt`.
6. **Consola/red:** `IMP5-T04-e2e-console.json` → **0 `pageerror`**, **0 HTTP 5xx** (60 eventos, todos 4xx esperados: 401/415/422); teardown limpio (0 listeners en 8000/5173, workdir eliminado).
7. **Calidad/Higiene:** `check-hygiene.py` → **0 findings (P4 = 0)**; sin cambios de producto, contratos ni dependencias.
8. **Cierre:** commit local en `main` con `tests/e2e/battery.py`, este reporte y su evidencia; **sin push** (`G-12`). El Tester debe reejecutar el Gate como verificación independiente.

### 7.1 Detalle de selectores antes → después

| Escenario | Antes (frágil) | Después (estable) |
|---|---|---|
| S16, S38, S39, S42 | `.library-header button.button-secondary` (2 nodos) | `get_by_role("button", name=/^(Importar carpeta\|Import folder)$/)` |
| S16, S39, S42 | `page.fill("#import-folder-path", …)` con el `<details>` cerrado | expandir `details.import-folder-manual` + `fill` |
| S38 | `.import-folder-dialog .button-secondary` (2 nodos) | `get_by_role("button", name=/^(Cancelar\|Cancel)$/)` dentro del diálogo |

### 7.2 Verificación

| Control | Comando | Resultado | Evidencia |
|---|---|---|---|
| Gate E2E Human-Like | `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **57 passed / 0 failed** (221,94 s) | `IMP6-T03-dev-e2e-fix.txt` |
| Validación focalizada (iteración) | S16 + S39 + S42 aislados sobre entorno real | **3/3 PASSED** | no versionada (carpeta temporal aprobada del harness) |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP6-T03-dev-e2e-fix-hygiene.txt` |

Nota: la captura de pantalla del arnés reescribe `docs/images/imp-05-viewer-receipt-items-{light,dark}.png` en cada corrida; se restauraron a `HEAD` para no incluir cambios fuera de alcance y `docs/images/` queda intacto.

### 7.3 Archivos tocados en este loop

- `tests/e2e/battery.py` (3 helpers nuevos + 4 escenarios actualizados).
- `reports/implementation/IMP6/IMP6-T03-developer-fix.md` (esta sección).
- `reports/implementation/IMP6/evidence/IMP6-T03-dev-e2e-fix.txt`, `…-fix-hygiene.txt`.

Sin cambios en `backend/`, `frontend/src/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/` ni `IMP2/`.
