# F03-T02 — Developer: citas verificables y consulta extractiva determinista

- **Estado:** `DONE` (entregable a verificación independiente; no se emite dictamen de Tester ni de Auditor).
- **Fase / tarea:** `F03` / `F03-T02` · **Criterios implementados:** `CA-04`, `CA-05`.
- **Fecha:** `2026-11-22` · **P4 = 0** (la ruta exacta del proyecto se usa solo en memoria; nunca en archivos ni reportes en disco).
- **Gates:** `G-4` (SQLite aislada en `tests/.tmp/`, limpiada al terminar) ejercido; sin LLM reales (`G-5`), sin Docker (`G-7`), sin `git push`, sin `%TEMP%`, sin `RIESGO ACEPTADO` ni `G-10`.

---

## 1. Archivos entregados

### Código de producto (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `backend/app/domain/citations.py` (nuevo) | Dominio puro del motor de citas: `GroundedCitation` con los 8 campos de grounding en orden canónico, `AuthoritativeChunk` (verdad leída de BD), `GroundingIssue`/`GroundingResult`, `validate_grounding`, `filter_grounded_citations`, `citation_label`, `synthesize_extractive_answer` determinista y `QueryMode`. Sin FastAPI ni SQLAlchemy. |
| `backend/app/modules/search/query_service.py` (nuevo) | Recuperación híbrida para preguntas (léxica FTS5 con OR, semántica coseno local con umbral > 0, fusión RRF), carga de chunks autoritativos, validación de grounding y síntesis. Define `QueryResult` y `QueryProcessingError`. |
| `backend/app/modules/search/query_routes.py` (nuevo) | `POST /api/v1/query` con autenticación reutilizada (`admin|user`); traduce `QueryProcessingError` a `422` con el sobre de errores de la app. |
| `backend/app/modules/search/schemas.py` (ampliar) | Añade `QueryFilters`, `QueryRequest`, `Citation` y `QueryResponse` 1:1 con `v1-planned-types.ts`; `mode` por defecto `local_extractive` y `external_llm_consent` por defecto `false`. |
| `backend/app/modules/search/app_factory.py` (ampliar) | `create_f03_app()` incluye además el router de consulta, sin tocar `app/main.py` ni contratos F01. |

### Pruebas y evidencia

- `tests/unit/search/test_citations.py` (7 pruebas), `tests/unit/search/test_citation_grounding.py` (7 pruebas negativas).
- `tests/integration/search/test_query_api.py` (10 pruebas HTTP con BD SQLite real y verificación de las 8 tuplas de grounding contra `DocumentChunk`/`Document`).
- `reports/implementation/F03/evidence/F03-T02-{red,green,refactor,full-suite,audit,checks,ordering-concern}.txt`.

**No se modificaron:** `frontend/**`, `backend/app/main.py`, `backend/app/ports/**`, `backend/app/adapters/db/**`, `backend/app/domain/search.py`, `tests/integration/search/conftest.py`, `openapi-v1.json`, `contracts-manifest.json`, `schema.ts`, `STATE.md`, `docs/sdd/tasks.md`, reportes ajenos ni historial Git. (`STATE.md` aparece modificado en el árbol por trabajo previo del Architect; esta tarea solo lo leyó.)

---

## 2. Desglose aritmético de pruebas por criterio

| Criterio | Archivos y conteo | Suma verificada | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-04` | `test_citations.py` = 7 + `test_query_api.py` = 10 | **7 + 10 = 17** | ≥ 8 | 17 ≥ 8 ✔ |
| `CA-05` (negativas) | `test_citation_grounding.py` = 7 | **7** | ≥ 4 | 7 ≥ 4 ✔ |
| Total `F03-T02` | 17 + 7 | **24** | — | 24 recolectadas, 24 ejecutadas, 0 fallos |

Verificado con `--collect-only -q` (24 elementos) y con las tres corridas cronológicas (`red`/`green`/`refactor`, 24 cada una). Ningún criterio se marca atendido sin la suma comprobada.

Cobertura de `CA-04`: los 8 campos de grounding y su orden, etiqueta legible con todos ellos, síntesis determinista e Invariante de ordenamiento, mensaje estable sin coincidencias, filtrado de citas manipuladas, cita construida desde chunk autoritativo; DTO exacto de request/response/cita, modo local por defecto con `provider=null`, resolución del 100 % de las citas a chunks reales (id, página, chunk, `char_start/char_end`, snippet y título), determinismo entre llamadas, filtros de perfil/fecha, resultado vacío, autenticación `401`, rol `user`, consentimiento externo ignorado en local y error claro para `llm_assisted` (aún no implementado, queda para `F03-T04`).

Cobertura de `CA-05`: rechazo de `document_id`, `page_number` y `chunk_index` inexistentes; desajuste de rango `char_start/char_end`; snippet distinto del contenido persistido; combinación de campos de identidad manipulados; combinación de rango y snippet manipulados. En todos los casos `valid == False`, `citation is None` y el código de incidencia esperado.

---

## 3. Evidencia TDD (RED → GREEN → REFACTOR)

- **RED:** `F03-T02-red.txt` — 3 errores de recolección por `ModuleNotFoundError: No module named 'app.domain.citations'` al ejecutar las 24 pruebas antes del código de producto. Tracebacks normalizados (`<PROJECT_ROOT>`, `<UV_PYTHON_LIB>`).
- **GREEN:** `F03-T02-green.txt` — `24 passed, 1 warning`, `exit 0`. Durante el GREEN se corrigieron dos expectativas propias: `build_citation` acepta `score` posicional o nominal, y el sobre de errores de la app es `{"error": {"code": ...}}` (no `detail`).
- **REFACTOR:** `F03-T02-refactor.txt` — `24 passed`; se extrajo `_load_chunk_rows()` para no cargar dos veces los pares `DocumentChunk`/`Document` en la ruta semántica y en la verdad de grounding, y se eliminaron entradas duplicadas de `_STOPWORDS`.
- **Suite completa:** `F03-T02-full-suite.txt` — `275 passed, 3 skipped, 1 warning, 0 failed` (`tests/unit` + `tests/integration`, incluido `test_contract_guard.py` 4/4).
- **Auditoría y checks:** `F03-T02-audit.txt`, `F03-T02-checks.txt`.
- **Higiene:** `check-hygiene.py = 0 findings` tras cada escritura de evidencia y tras el reporte final.

Ciclo por defecto: se escribieron primero las 24 pruebas, se ejecutó el RED real, se implementó el mínimo completo y se simplificaron los puntos detectados, conservando las tres salidas como historia cronológica.

---

## 4. Checks finales

| Check | Comando (directorio indicado) | Resultado |
|---|---|---|
| Lint | `uv run ruff check .` desde `backend/` | `All checks passed!` |
| Tipado | `uv run mypy --strict` desde `backend/` | `Success: no issues found in 57 source files` |
| Suite backend | `uv run python -m pytest ../tests/unit ../tests/integration -q` desde `backend/` | `275 passed, 3 skipped, 0 failed` |
| Contrato congelado | `uv run python -m pytest ../tests/unit/test_contract_guard.py -q` desde `backend/` | `4 passed` |
| Auditoría | `uv audit` desde `backend/` | 73 resueltos; 0 vulnerabilidades y 0 estados adversos en 72 paquetes (aviso experimental de `uv`) |
| Higiene | `uv run python ../tools/scripts/check-hygiene.py` desde `backend/` | `0 findings (P4=0)` tras cada escritura |
| Teardown | `tests/.tmp/` | sin directorios `search-api-*` residuales; sin procesos propios |

**Nota de invocación (OBS-01 de `F03-T01`):** todos los comandos se ejecutaron con workdir `backend/` (`uv run ...`), nunca sueltos desde la raíz. El orden canónico de la suite es `unit` antes que `integration`; el orden alterno `pytest ../tests` expone una fragilidad preexistente de F02 documentada en §6.

---

## 5. Decisiones técnicas registradas

1. **Grounding con verdad de BD:** el dominio no consulta la BD; la capa de servicio inyecta `AuthoritativeChunk` leído de `DocumentChunk` + `Document`. Las citas candidatas se construyen con los valores que viajan en el `SearchHit` (no con la verdad) y se validan contra esa verdad antes de devolverse: cualquier manipulación aguas abajo se filtra.
2. **Cero citas huérfanas:** `filter_grounded_citations` solo conserva citas que resolvieron a un `(document_id, page_number, chunk_index)` real con rango y contenido idénticos a los persistidos. La prueba de integración lo comprueba consultando la BD directamente.
3. **Recuperación de preguntas:** la léxica usa `OR` entre términos con contenido (tras retirar palabras vacías ES/EN) para no exigir que una pregunta en lenguaje natural coincida palabra por palabra; la semántica exige similitud estrictamente positiva para que una pregunta sin coincidencias devuelva cero citas. Se conserva la fusión RRF de `F03-T01`.
4. **`llm_assisted`:** queda explícitamente fuera de esta tarea. Si llega, se devuelve `422` con `{"error":{"code":"LLM_ASSISTED_NOT_AVAILABLE"}}`, sin red ni LLM. `external_llm_consent` se ignora en modo local. Su implementación corresponde a `F03-T04`.
5. **DTO:** se respeta la decisión del Architect de `F03-T01`: schemas 1:1 con `v1-planned-types.ts`; el grounding rico se serializa en `Citation.citation`.

---

## 6. Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| RED inicial: 3 errores de recolección, `ModuleNotFoundError: No module named 'app.domain.citations'`. | Los módulos nuevos aún no existían al ejecutar las pruebas. | Bloqueo esperado de la fase RED. | Escribir primero las 24 pruebas, ejecutar RED y después implementar el mínimo completo. | `F03-T02-red.txt` → `F03-T02-green.txt` (24 passed). | `tests/unit/search/**`, `tests/integration/search/**` | El Tester debe repetir la verificación de forma independiente. |
| 10 pruebas fallaban en el primer GREEN con `TypeError: build_citation() takes 1 positional argument but 2 were given`. | `score` se declaró keyword-only en la primera versión del dominio, mientras las pruebas lo pasaban también posicionalmente. | Ruido en la transición RED→GREEN, sin impacto funcional. | Aceptar `score` posicional o nominal (firma sin `*`). | 24/24 en verde tras el ajuste. | `app/domain/citations.py` | Ninguna conocida. |
| `test_query_llm_assisted_mode_returns_clear_error` fallaba con `KeyError: 'detail'`. | La app tiene un manejador global que envuelve los errores como `{"error":{"code":...}}`; la prueba asumía el sobre estándar de FastAPI. | Expectativa de prueba incorrecta, no defecto del producto. | Alinear la aserción al sobre real de la app. | 10/10 pruebas HTTP en verde. | `tests/integration/search/test_query_api.py` | Ninguna conocida. |
| `test_rejects_citation_with_several_tampered_fields` esperaba 5 códigos de incidencia simultáneos. | El validador devuelve anticipadamente cuando la identidad no resuelve: sin chunk real no hay verdad contra la que comparar rango ni snippet. | Expectativa de prueba incorrecta. | Separar en dos pruebas: identidad manipulada (3 códigos) y rango+snippet manipulados con identidad válida (2 códigos). | 7/7 pruebas negativas en verde. | `tests/unit/search/test_citation_grounding.py` | El Auditor puede revisar si desea reportar todos los códigos a la vez (no exigido por `CA-05`). |
| `uv run --project backend python -m pytest ...` desde la raíz fallaba con `ModuleNotFoundError: No module named 'app'`. | `pythonpath=[.]` de `backend/pyproject.toml` se resuelve respecto al directorio de trabajo (OBS-01 de `F03-T01`). | Falso bloqueo de tooling. | Ejecutar siempre con workdir `backend/` (`uv run python -m pytest ...`). | 24/24 focales y 275/275 completas en verde. | `F03-T02-checks.txt` | El Tester debe usar la misma invocación. |
| `pytest ../tests -q` producía 2 fallos en `tests/unit/ingestion/test_ocr_adapter.py`. | Orden de recolección: los tests de integración F02 cargan `rapidocr_onnxruntime` y `LocalOcrAdapter._shared_engine` antes de las dos pruebas unitarias que afirman estado inicial "sin motor cargado". Fragilidad preexistente de F02, fuera de este ámbito. | Riesgo de atribuir a `F03-T02` un fallo ajeno. | No modificar F02: documentar el orden canónico (`unit` → `integration`) y conservar evidencia de no imputabilidad. | Con `--ignore` de los 3 archivos nuevos el fallo reaparece (249 passed, 2 failed, 3 skipped); aislado el módulo da 17 passed; en orden canónico 0 failed. | `F03-T02-ordering-concern.txt` | El Architect debe registrarlo como observación y decidir si se corrige en otra tarea. |
| Dos lecturas de `DocumentChunk`+`Document` por consulta (semántica y grounding). | Duplicación de código en la primera implementación. | Coste menor y riesgo de divergencia. | Extraer `_load_chunk_rows()` reutilizado por ambas rutas. | `F03-T02-refactor.txt`: 24 passed, ruff/mypy 0. | `app/modules/search/query_service.py` | Ninguna conocida. |

---

## 7. Límites y handoff

- No se emite ningún dictamen `PASSED`/`NO-PASSED`; corresponde al Tester independiente de `F03-T02`.
- `llm_assisted` no está implementado (devuelve error claro); corresponde a `F03-T04` junto con la revisión de Auditor.
- No se modificó `STATE.md` ni `docs/sdd/tasks.md`; no se realizó ninguna operación Git de escritura ni commit.
- Sin llamadas a APIs LLM, sin red externa, sin Docker, sin secretos, sin rutas absolutas en disco y sin uso de `%TEMP%`.
- Entrega lista para el Tester; la incidencia de orden de F02 (§6) se reporta al Architect como observación no bloqueante fuera del ámbito de esta tarea.
