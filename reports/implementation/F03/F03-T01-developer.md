# F03-T01 — Developer: búsqueda híbrida RRF local

- **Estado:** `DONE` (entregable a verificación independiente; no se emite dictamen de Tester ni de Auditor).
- **Fase / tarea:** `F03` / `F03-T01` · **Criterios implementados:** `CA-02`, `CA-03`.
- **Fecha:** `2026-11-22` · **P4 = 0** (la ruta exacta del proyecto se usa solo en memoria; nunca en archivos ni reportes en disco).
- **Gates:** `G-8` (instalación de `fastembed` y modelo) y `G-4` (SQLite aislada bajo `tests/.tmp/`) ejercidos; sin Docker, sin LLM reales, sin `git push`, sin `%TEMP%` y sin `RIESGO ACEPTADO`.

---

## 1. Archivos entregados

### Código de producto (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `backend/app/domain/search.py` | Dominio puro: RRF determinista `k=60`, filtros combinables, frase exacta, modos, paginación exhaustiva, `SearchHit` enriquecido y `format_citation` con los 8 campos de grounding. Sin FastAPI ni SQLAlchemy. |
| `backend/app/adapters/embeddings/fastembed_adapter.py` | Carga diferida, modelo multilingüe 384-dim, `embed`, `available`, `close`, `__enter__`/`__exit__`. El import de terceros vive dentro de `_ensure_model`. |
| `backend/app/adapters/embeddings/null_adapter.py` | Fallback determinista sin semántica (`available() == False`). |
| `backend/app/adapters/embeddings/factory.py` | `make_embedding_adapter(semantic_enabled=...)` con degradación limpia. |
| `backend/app/adapters/embeddings/__init__.py` | Exportaciones y constantes del modelo. |
| `backend/app/modules/search/schemas.py` | DTOs Pydantic 1:1 con `v1-planned-types.ts` (`SearchRequest`, `SearchResult`, `SearchResponse`). |
| `backend/app/modules/search/service.py` | Recuperación FTS5 + coseno local, filtrado de dominio, fusión RRF y paginación. |
| `backend/app/modules/search/routes.py` | `POST /api/v1/search` con autenticación reutilizada (`admin|user`). |
| `backend/app/modules/search/app_factory.py` | `create_f03_app()` = `create_f02_app()` + router de búsqueda; no toca `app/main.py`. |
| `backend/pyproject.toml`, `backend/uv.lock` | `fastembed>=0.9.1` y cierre de dependencias. |

### Pruebas y documentación

- `tests/unit/search/{test_rrf.py,test_filters_and_pagination.py,test_embeddings.py}`.
- `tests/integration/search/{conftest.py,test_search_api.py}` con BD SQLite real, FTS5 con disparadores, vectores deterministas de 384 dims, un caso con embeddings reales del modelo provisionado, `create_f03_app()` + `TestClient` y limpieza de `tests/.tmp/`.
- `docs/decisions/ADR-002-local-ocr-and-hybrid-search.md` (addendum de embeddings) y `docs/runbooks/development-workflow.md` (§5).
- Evidencia: `reports/implementation/F03/evidence/F03-T01-{red,green,refactor,full-suite,model}.txt`.

**No se modificaron:** `frontend/**`, `app/main.py`, `app/ports/**`, `app/adapters/db/**`, `app/modules/ingestion/**`, `openapi-v1.json`, `contracts-manifest.json`, `schema.ts`, `STATE.md`, `docs/sdd/tasks.md`, reportes F01/F02/F04 ni historial Git.

---

## 2. Desglose aritmético de pruebas por criterio

| Criterio | Archivos y conteo | Suma verificada | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-02` | `test_rrf.py` = 8 + `test_filters_and_pagination.py` = 8 + `test_embeddings.py` = 3 | **8 + 8 + 3 = 19** | ≥ 10 | 19 ≥ 10 ✔ |
| `CA-03` | `test_search_api.py` = 17 | **17** | ≥ 10 | 17 ≥ 10 ✔ |
| Total `F03-T01` | 19 + 17 | **36** | — | 36 recolectadas, 36 ejecutadas, 0 fallos |

Cobertura de `CA-02`: score RRF `1/(60+rank)` y aditividad entre canales, desempate por `document_id`/`page_number`/`chunk_index`, deduplicación dentro de un ranking, `match_type` híbrido, rankings vacíos y `k` inválido; filtros de perfil, fecha exacta y rangos inclusivos, frase literal insensible a mayúsculas/tildes, combinación AND, paginación exhaustiva con totales reales, citas con los 8 campos y adaptadores lazy/null/factory.

Cobertura de `CA-03`: autenticación `401`, DTO exacto (`items/total/page/page_size`; `document_id/title/page/snippet/score/citation`), rol `user`, filtros combinados y fecha exacta, frase `"Suiza Labs"` y frase sin coincidencia, modos `lexical`/`semantic`/`hybrid`, paginación sin tope oculto de 3, determinismo, degradación con `NullEmbeddingAdapter` y con `semantic_enabled=false` en BD, fecha inválida `422`, frase combinada con `query`, resultado vacío y embeddings reales de extremo a extremo.

---

## 3. Evidencia TDD (RED → GREEN → REFACTOR)

- **RED:** `F03-T01-red.txt` — ejecución de las 36 pruebas antes del código de producto; `exit 4` por `ModuleNotFoundError: No module named 'app.adapters.embeddings'` y módulos de dominio/ruta ausentes. Rutas normalizadas a `<PROJECT_ROOT>`.
- **GREEN:** `F03-T01-green.txt` — `36 passed, 1 warning` (aviso preexistente de Starlette/`httpx` en `TestClient`), `exit 0`.
- **REFACTOR:** `F03-T01-refactor.txt` — ruff 0, mypy estricto 0, 36 pruebas focales en verde, auditoría 0 y hygiene 0 tras simplificar la fusión (una sola computations de vectores semánticos) y reforzar el teardown del fixture.
- **Suite completa:** `F03-T01-full-suite.txt` — `251 passed, 3 skipped, 1 warning, 0 failed` (`tests/unit` + `tests/integration`, incluido `test_contract_guard.py` con sus 4 pruebas).
- **Modelo:** `F03-T01-model.txt` — nombre, licencia, tamaño, ruta relativa y resultados de instalación/auditoría.

Ciclo por defecto: se escribieron primero todas las pruebas, se ejecutó el RED real, se implementó el mínimo completo y se simplificaron los puntos detectados (doble cómputo semántico, orden de imports, tipado de `__exit__` y limpieza del fixture) conservando las salidas anteriores como historia.

---

## 4. Checks finales

| Check | Comando (directorio indicado) | Resultado |
|---|---|---|
| Lint | `uv run ruff check .` desde `backend/` | `All checks passed!` (0 errores) |
| Lint de pruebas F03 | `uv run --project backend ruff check --config backend/pyproject.toml tests/unit/search tests/integration/search` | `All checks passed!` |
| Tipado | `uv run mypy --strict` desde `backend/` | `Success: no issues found in 54 source files` |
| Suite backend | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration -q --basetemp tests/.tmp/pytest-f03-t01-refactor` | 251 passed, 3 skipped, 0 failed |
| Auditoría | `uv audit --project backend` | 73 resueltos; 0 vulnerabilidades y 0 estados adversos en 72 paquetes (aviso experimental de `uv`) |
| Higiene | `python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` tras cada escritura de evidencia/reporte |
| Contrato congelado | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit/test_contract_guard.py -q --basetemp tests/.tmp/pytest-f03-t01-guard` | 4/4, sin regenerar OpenAPI ni tocar manifest/`schema.ts` |
| Teardown | `tests/.tmp/` | sin directorios `search-api-*` ni `pytest-f03-t01-*` residuales; sin procesos propios |

**Nota de invocación:** `ruff`/`mypy` se ejecutan desde `backend/` para que aplique `backend/pyproject.toml`. Lanzados desde la raíz sin `-c`, ruff analiza además árboles fuera del alcance del backend (por ejemplo `.agents/skills/`) y mypy no encuentra objetivo. Lo mismo ocurre con `uv run --project backend pytest` sin `-c`: desde la raíz no resuelve `pythonpath=[.]` y falla la recolección (14 errores, condición preexistente documentada en F01/F02, no causada por `F03`). La invocación canónica de esta tarea es `uv run --project backend python -m pytest -c backend/pyproject.toml ...`, que sí deja la suite en verde. No se modificaron los archivos ajenos responsables de esos falsos hallazgos.

---

## 5. Datos del modelo de embeddings (`G-8`)

| Dato | Valor |
|---|---|
| Nombre exacto | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| Fuente ONNX | `Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q` (catálogo nativo de `fastembed` 0.9.1) |
| Licencia | `apache-2.0` |
| Dimensiones | 384 (= `VECTOR_DIMENSIONS`) |
| Tamaño | 235.052.644 bytes el ONNX; 252.141.277 bytes la caché completa (~240 MiB) |
| Snapshot | `faf4aa4225822f3bc6376869cb1164e8e3feedd0` |
| Ruta relativa | `data/models/embeddings/` (ignorada por Git bajo `/data/`) |
| Carga | lazy (import tercero dentro de `_ensure_model`), `close()` y context manager |
| Fallback | `NullEmbeddingAdapter` si `semantic_enabled=false` o si falla la carga |

Se evaluó `intfloat/multilingual-e5-small` y se descartó: no figura en el catálogo nativo de `fastembed` 0.9.1. El modelo adoptado es la alternativa multilingüe ligera de 384 dimensiones prevista en `P-03 §3`. No se usaron PyTorch, CUDA, GPU, Docker ni llamadas a APIs externas.

---

## 6. Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| RED inicial: `ModuleNotFoundError: No module named 'app.adapters.embeddings'`. | Módulos de dominio, adaptadores y ruta aún no existían al ejecutar las pruebas. | Bloqueo esperado de la fase RED. | Escribir primero las pruebas y ejecutarlas; después implementar el mínimo completo. | `F03-T01-red.txt` (`exit 4`) → `F03-T01-green.txt` (`36 passed`). | `tests/unit/search/**`, `tests/integration/search/**` | El Tester debe repetir la verificación de forma independiente. |
| Los fixtures entregaban generadores y los tests fallaban con `AttributeError: 'generator' object has no attribute 'client'`. | Las fixtures hicieron `return _build_context(...)` en lugar de delegar con `yield from`. | 17 pruebas de integración no podían arrancar. | Usar `yield from` en las tres fixtures. | 17/17 pruebas de integración en verde. | `tests/integration/search/conftest.py` | Ninguna conocida. |
| `IntegrityError: FOREIGN KEY constraint failed` al sembrar documentos. | El flush agrupaba inserciones sin garantizar que perfiles y usuarios existieran antes que `documents` (FK sin `relationship` que ordenara el unit of work). | El fixture no arrancaba. | `session.flush()` explícito tras sembrar catálogo/cuentas y tras los documentos, antes de los chunks. | Siembra estable en las 36 pruebas. | `tests/integration/search/conftest.py` | Ninguna conocida. |
| `StatementError: embedding must contain 384 float32 values` con el adaptador nulo. | El fallback devuelve vectores vacíos y el tipo `EmbeddingVector` exige exactamente 384 componentes. | Fallaba la degradación solo-léxico. | Persistir `embedding_vector=None` cuando el vector no tiene 384 dimensiones. | Prueba `test_null_embedding_adapter_degrades_cleanly_to_lexical` en verde. | `tests/integration/search/conftest.py` | El Auditor debe revisar la degradación bajo su criterio. |
| Dos pruebas unitarias fallaban por expectativas mal formuladas: frase `atencion al nino` frente a `atencion nino`, y un presunto empate RRF cuyos puntajes no lo eran. | Error de redacción de los datos de prueba, no del producto. | Ruido en RED/GREEN. | Corregir el snippet y construir ranking simétricos con sumas RRF iguales. | 19/19 pruebas unitarias en verde. | `tests/unit/search/test_filters_and_pagination.py`, `test_rrf.py` | Ninguna conocida. |
| `mypy` rechazó `__exit__ -> bool` y ruff señaló imports y una línea de 106 caracteres. | Tipado del context manager y estilo del módulo nuevo. | Checks estáticos no llegaban a cero. | `Literal[False]` en `__exit__`, orden de imports y salto de línea en `paginate`. | `ruff` 0 y `mypy --strict` 0 (`54 source files`). | `app/adapters/embeddings/**`, `app/domain/search.py` | Ninguna conocida. |
| `ruff check .` y `mypy --strict` lanzados desde la raíz del proyecto daban 58/183 hallazgos y error de objetivo. | Sin `-c`, pytest/ruff no localizan `backend/pyproject.toml` y analizan `.agents/skills/**` y tests de otros propietarios. | Riesgo de atribuir fallos ajenos a `F03`. | Documentar el directorio canónico `backend/` en el runbook y ejecutar allí ambos checks; para pruebas F03 usar `--config backend/pyproject.toml`. | `F03-T01-refactor.txt` con `EXIT=0` en todos los checks del ámbito. | `docs/runbooks/development-workflow.md` §5 | El Tester debe usar la misma invocación para evitar falsos hallazgos. |
| Quedaron directorios `tests/.tmp/search-api-*` tras corridas fallidas del fixture. | La limpieza estaba dentro de un `try` que empezaba después de la siembra; un fallo de setup la omitía. | Residuos temporales, aunque ignorados por Git y por hygiene. | Mover todo el montaje dentro de `try` con `finally` que cierra el motor y borra la carpeta; retirar los residuos existentes. | `tests/.tmp/` sin directorios `search-api-*` ni `pytest-f03-t01-*`; hygiene 0. | `tests/integration/search/conftest.py` | Ninguna conocida. |
| `intfloat/multilingual-e5-small` no estaba disponible en el catálogo de `fastembed` 0.9.1. | El ejemplo de `P-03 §3` no corresponde a un modelo soportado nativamente por esa versión. | Imposibilidad de provisionar el modelo sugerido. | Adoptar `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384 dims, `apache-2.0`) y registrarlo en ADR-002. | `F03-T01-model.txt`; caso de integración con embeddings reales en verde. | `docs/decisions/ADR-002-...`, `app/adapters/embeddings/**` | El Auditor debe confirmar licencia/procedencia en `F03-T04`. |

---

## 7. Handoff

Entrega lista para el Tester independiente de `F03-T01`. No se emite ningún dictamen de verificación: ese juicio corresponde al Tester. No se modificó `STATE.md` ni `docs/sdd/tasks.md` y no se realizó ningún commit ni operación Git de escritura. `CA-01` (Paso 0 y consolidación Git) permanece bajo responsabilidad de Architect/Tester según `F03-T01-task.md`; este informe cubre íntegramente `CA-02` y `CA-03`.
