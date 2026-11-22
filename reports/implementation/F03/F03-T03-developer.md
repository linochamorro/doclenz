# F03-T03 — Developer: corpus sintético, métricas reales y API de Evals

- **Estado:** `DONE` (entregable a verificación independiente; no se emite dictamen de Tester ni de Auditor).
- **Fase / tarea:** `F03` / `F03-T03` · **Criterios implementados:** `CA-06`, `CA-07`.
- **Fecha:** `2026-11-22` · **P4 = 0** (la ruta exacta del proyecto se usa solo en memoria; nunca en archivos ni reportes en disco).
- **Gates:** `G-4` (SQLite aislada en `tests/.tmp/` para la API y SQLite en memoria para el harness, sin ficheros efímeros fuera de la raíz) ejercido; OCR 100 % local con `PP-OCRv6_rec_small` ya provisionado; sin LLM ni red externa (`G-5`), sin Docker (`G-7`), sin `git push`, sin `%TEMP%`, sin `RIESGO ACEPTADO` ni `G-10`.

---

## 1. Archivos entregados

### Código de producto (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `backend/app/domain/evals.py` (nuevo) | Dominio puro de métricas: `levenshtein`, `character_error_rate` (CER), `word_error_rate` (WER), `normalize_ocr_text`, `precision_recall` (precisión/recall/F1 de campos), `recall_at_k`, `mrr`, `citation_accuracy` (reutiliza `validate_grounding`), `EvalCase`, `EvalsMetrics.as_dict()` y `aggregate_metrics`. Sin FastAPI ni SQLAlchemy. |
| `backend/app/modules/evals/__init__.py` (nuevo) | Exporta `evals_router`. |
| `backend/app/modules/evals/dataset.py` (nuevo) | Corpus sintético canónico `synthetic-evals-v1`: 8 documentos (facturas, notas, recibos, legales y cita) en ES con tildes/`ñ` y EN, 4 muestras OCR, 7 de extracción sobre 5 perfiles, 5 consultas de recuperación (léxica, fecha exacta, rango y semántica ES/EN) y 2 casos de citas con candidatos válidos y manipulados. |
| `backend/app/modules/evals/harness.py` (nuevo) | `render_text_image` (Pillow, fuente resuelta por nombre, sin rutas literales del host), `extract_fields` (extracción determinista por patrones), `SyntheticEmbeddingAdapter` (384 dims), siembra en SQLite en memoria con FTS5 + vectores, y `run_harness`: OCR real vía `LocalOcrAdapter`, precisión/recall, `Recall@K`/`MRR` reutilizando `run_search` de `app.domain.search`, y grounding reutilizando `app.domain.citations`. |

(continuación)

| Archivo | Contenido |
|---|---|
| `backend/app/modules/evals/service.py` (nuevo) | `execute_eval_run`: ejecuta el harness y persiste `EvalRun` con `metrics_json` más un `EvalCaseResult` por caso en `eval_runs` / `eval_case_results` (modelos ya existentes, sin tocar `app/adapters/db/**`). |
| `backend/app/modules/evals/schemas.py` (nuevo) | DTOs 1:1 con `v1-planned-types.ts`: `EvalsMetrics`, `EvalsRun`, `EvalsRunCreate`, `EvalsRunList` (`finished_at` ← `completed_at` de la BD). |
| `backend/app/modules/evals/routes.py` (nuevo) | `GET /api/v1/evals/runs` y `GET /api/v1/evals/runs/{run_id}` con `current_user` (`admin` y `user` leen); `POST /api/v1/evals/runs` con `require_admin` (**403** a `user`), `201` con la corrida creada. |
| `backend/app/modules/search/app_factory.py` (ampliar) | `create_f03_app()` incluye además `evals_router`. **Único cambio** en este archivo: dos líneas (import + `include_router`); sin tocar `backend/app/main.py` ni contratos congelados. |

### Pruebas y corpus (`tests/evals/`)

- `corpus.py`: acceso al corpus, huella SHA-256 determinista y *ground truth* de las cuatro familias. Documenta que los datos canónicos viven en un único módulo de producto para que la API ejecute exactamente el mismo conjunto que verifican las pruebas (evita dependencia de `tests/` desde producto).
- `eval_context.py` + `conftest.py`: contexto HTTP aislado con `create_f03_app()`, BD SQLite temporal en `tests/.tmp/evals-api-<uuid>/`, usuarios `admin-evals`/`user-evals` y limpieza con aserción de borrado al terminar.
- `run_evals.py`: corrida real imprimible del harness (workdir `backend/`).
- `test_eval_metrics.py` (11 pruebas), `test_eval_harness.py` (10), `test_evals_api.py` (10).
- `reports/implementation/F03/evidence/F03-T03-{red,green,refactor,run-output,full-suite,collect,contract-guard,audit,checks}.txt`.

**No se modificaron:** `frontend/**`, `backend/app/main.py`, `backend/app/ports/**`, `backend/app/adapters/**`, `backend/app/domain/search.py`, `backend/app/domain/citations.py`, `backend/app/modules/search/{routes,schemas,service,query_routes,query_service}.py`, `tests/integration/search/conftest.py`, `openapi-v1.json`, `contracts-manifest.json`, `schema.ts`, `STATE.md`, `docs/sdd/tasks.md`, reportes ajenos ni historial Git.

---

## 2. Desglose aritmético de pruebas por criterio

| Criterio | Archivos y conteo | Suma verificada | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-06` | `test_eval_metrics.py` = 11 + `test_eval_harness.py` = 10 | **11 + 10 = 21** | ≥ 8 | 21 ≥ 8 ✔ |
| `CA-07` (integración HTTP) | `test_evals_api.py` = 10 | **10** | ≥ 6 | 10 ≥ 6 ✔ |
| Total `F03-T03` | 21 + 10 | **31** | — | 31 recolectadas, 31 ejecutadas, 0 fallos |

Verificado con `pytest --collect-only -q` (`31 tests collected`) y con las tres corridas cronológicas (`red`/`green`/`refactor`). Ningún criterio se marca atendido sin la suma comprobada.

Cobertura de `CA-06`: CER/WER (identidad, sustitución, palabras vacías, normalización), precisión/recall/F1 (caso perfecto y con falsos positivos/negativos), `Recall@K`, `MRR`, exactitud de citas con el validador real y agregación de seis métricas; integridad del corpus (4 familias, 5 perfiles, ES con `ñ`/tildes y EN, huella reproducible); render PNG con Pillow; **uso real del motor `PP-OCRv6_rec_small`** (`ocr_engine_loaded=True`, `ocr_used=True`) con CER/WER en `[0,1]`; extracción por los 5 perfiles; recuperación léxica/fecha/semántica; exactitud de citas igual al *ground truth* y reproducción idéntica entre corridas.

Cobertura de `CA-07`: listado vacío, creación por `admin` con las seis métricas en `[0,1]`, persistencia de 18 `eval_case_results` con las cuatro familias y `metrics_json`, listado y detalle con DTO exacto, lectura por `user`, `403` a `user` en `POST`, `401` sin autenticación, `404` para id inexistente y conformidad 1:1 de los DTO con `v1-planned-types.ts`.

---

## 3. Evidencia TDD (RED → GREEN → REFACTOR)

- **RED:** `F03-T03-red.txt` — 2 errores de recolección (`ModuleNotFoundError: No module named 'app.domain.evals'` y `'app.modules.evals'`) al ejecutar las pruebas antes del código de producto. Tracebacks normalizados (`<PROJECT_ROOT>`, `<UV_PYTHON_LIB>`).
- **GREEN:** `F03-T03-green.txt` — `31 passed, 1 warning`, exit 0. Durante la transición se corrigieron tres expectativas/causas propias: `match.group("1")` → `match.group(1)` en el extractor, un campo en CHF para que la extracción tuviera pérdida real, y el conteo exacto de 18 casos del corpus en la prueba de persistencia.
- **REFACTOR:** `F03-T03-refactor.txt` — `31 passed`; se sustituyó el diccionario indexado por texto al sembrar chunks por una tupla `(documento, página, índice, texto)` zippeada con sus vectores (asociación explícita), se extrajo `_ranked_document_ids()` para el ranking deduplicado y se simplificó `citation_accuracy` usando directamente el predicado `.valid`.
- **Salida real de una corrida:** `F03-T03-run-output.txt` — `cases=18`, `ocr_engine_loaded=True ocr_used=True`, huella `0f9b4ef2…`; resumen real: `ocr_cer=0.000000`, `ocr_wer=0.000000`, `extraction_accuracy=0.880952`, `recall_at_k=0.950000`, `mrr=1.000000`, `citation_accuracy=0.633333` (idéntico al *ground truth* `0.633333`).
- **Suite canónica:** `F03-T03-full-suite.txt` — `306 passed, 3 skipped, 1 warning, 0 failed` (`../tests/unit ../tests/integration ../tests/evals`, orden canónico, incluido `test_contract_guard.py`).
- **Higiene:** `check-hygiene.py = 0 findings` tras cada escritura de evidencia y tras el reporte final.

Ciclo por defecto: se escribieron primero las 31 pruebas, se ejecutó el RED real, se implementó el mínimo completo y se simplificaron los puntos detectados, conservando las tres salidas como historia cronológica.

---

## 4. Checks finales

| Check | Comando (workdir `backend/`) | Resultado |
|---|---|---|
| Lint | `uv run ruff check .` | `All checks passed!` |
| Tipado | `uv run mypy --strict` | `Success: no issues found in 64 source files` |
| Suite backend | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | `306 passed, 3 skipped, 0 failed` |
| Contrato congelado | `uv run python -m pytest ../tests/unit/test_contract_guard.py -q` | `4 passed` |
| Auditoría | `uv audit` | 73 resueltos; 0 vulnerabilidades y 0 estados adversos en 72 paquetes (aviso experimental de `uv`) |
| Higiene | `uv run python ../tools/scripts/check-hygiene.py` | `0 findings (P4=0)` tras cada escritura |
| Teardown | `tests/.tmp/` | sin directorios `evals-api-*` residuales; sin procesos propios |

**Nota de invocación (OBS-01):** todos los comandos se ejecutaron con workdir `backend/` (`uv run ...`), nunca sueltos desde la raíz. El orden canónico de la suite es `unit` → `integration` → `evals`; la corrida de Evals carga el motor OCR compartido, por lo que debe ejecutarse después de las unitarias (misma precaución ya documentada en `F03-T02`).

---

## 5. Decisiones técnicas registradas

1. **Un solo corpus, dos consumidores:** los datos canónicos están en `app.modules.evals.dataset` (producto) y `tests/evals/corpus.py` los expone con su huella y *ground truth*. Así `POST /api/v1/evals/runs` ejecuta exactamente el conjunto verificado sin que producto dependa de `tests/`.
2. **Aislamiento del harness:** el cálculo usa SQLite en memoria con FTS5 y vectores deterministas de 384 dimensiones; no escribe ficheros, no usa red y no contamina la BD de aplicación. La API persiste únicamente resumen y resultados por caso en `eval_runs`/`eval_case_results`.
3. **OCR real:** el texto sintético se renderiza a PNG con Pillow y se pasa a `LocalOcrAdapter`, que usa el modelo aprobado `PP-OCRv6_rec_small` verificado por hash. La fuente se resuelve por nombre (`arial`, `segoeui`, `DejaVuSans`, …) sin rutas absolutas; las cuatro muestras dieron CER/WER = 0 en esta ejecución.
4. **Métricas no triviales:** el corpus incluye campos que el extractor determinista no consigue (CHF, `jurisdiction`) y citas manipuladas, de modo que la exactitud de extracción (0.880952), `Recall@K` (0.95) y grounding (0.633333) no son artificialmente perfectos. `extraction_accuracy` del DTO es el F1 medio (precisión y recall se conservan en `metrics_json` de cada caso).
5. **Sin cambios en la app congelada:** el router se monta solo en `create_f03_app()`; `main.py`, OpenAPI v1, manifiesto de contratos y `schema.ts` quedan intactos para la regeneración única de `F05-T01`.

---

## 6. Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| RED inicial: 2 errores de recolección, `ModuleNotFoundError` de `app.domain.evals` y `app.modules.evals`. | Módulos nuevos aún no existían al ejecutar las pruebas. | Bloqueo esperado de la fase RED. | Escribir primero las 31 pruebas, ejecutar RED y después implementar el mínimo completo. | `F03-T03-red.txt` → `F03-T03-green.txt` (31 passed). | `tests/evals/**` | El Tester debe repetir la verificación de forma independiente. |
| `IndexError: no such group` en `_field("1")` al calcular extracción. | `re.Match.group()` interpretó `"1"` como grupo con nombre, no como índice. | 13 pruebas fallaban en el primer GREEN. | Cambiar el helper a `_field(group: int)` y pasar `1`. | 31/31 en verde. | `app/modules/evals/harness.py` | Ninguna conocida. |
| `test_extraction_and_retrieval_metrics_are_not_trivially_perfect` esperaba `recall < 1` en `inv-en-01`. | El patrón de `total` aceptaba `USD`, así que el campo sí se extraía. | Expectativa de prueba incorrecta, no defecto del producto. | Cambiar la divisa del caso a `CHF` para crear una pérdida real. | `recall=0.5` en ese caso; 31/31. | `app/modules/evals/dataset.py` | Ninguna conocida. |
| `sqlite3.IntegrityError: FOREIGN KEY constraint failed` al insertar `eval_case_results`. | `eval_runs.created_at` tiene `server_default` con `RETURNING`; SQLAlchemy 2.0 clasifica esa inserción como *postfetch* y la ejecuta **después** de los casos, aunque exista la FK. Esto se reproduce con un script mínimo sin la app. | Bloqueo total de `POST /api/v1/evals/runs`. | `session.flush()` explícito tras añadir la corrida y antes de los casos. | 6 pruebas HTTP de creación/persistencia en verde; 18 casos persistidos. | `app/modules/evals/service.py` | El Auditor puede revisar si prefiere asignar `created_at` explícitamente en lugar del flush. |
| `count >= 20` falló con 18 casos reales. | Expectativa propia mal calculada (4 OCR + 7 extracción + 5 recuperación + 2 citas). | Ruido en el GREEN, sin impacto funcional. | Igualar la aserción a la suma de tamaños del corpus. | 31/31 en verde. | `tests/evals/test_evals_api.py` | Ninguna conocida. |
| `python ../tests/evals/run_evals.py` fallaba con `ModuleNotFoundError: No module named 'app'`. | El `pythonpath` de `backend/pyproject.toml` no se aplica al ejecutar un script directamente (OBS-01). | Falso bloqueo de la evidencia de corrida real. | El script inserta en `sys.path` la ruta `backend/` derivada de `Path(__file__)`, sin literal de ruta del host. | `RUN_EXIT=0` y salida real capturada. | `tests/evals/run_evals.py` | Ninguna conocida. |
| Dos `I001` y un `E501` en ruff tras el REFACTOR. | Orden de imports y una línea larga al aliasar `EvalsRun as EvalsRunDto`. | Lint roto por archivos de este alcance. | `ruff check . --fix` y confirmación con `ruff check .` limpio. | `All checks passed!`; mypy 0 en 64 archivos. | `app/modules/evals/{harness,routes}.py` | Ninguna conocida. |

---

## 7. Límites y handoff

- No se emite ningún dictamen `PASSED`/`NO-PASSED`; corresponde al Tester independiente de `F03-T03`.
- `llm_assisted` sigue sin implementar (devuelve `422` clara desde `F03-T02`); corresponde a `F03-T04` junto con la revisión de Auditor.
- No se modificó `STATE.md` ni `docs/sdd/tasks.md`; no se realizó ninguna operación Git de escritura ni commit.
- Sin llamadas a APIs LLM, sin red externa, sin Docker, sin secretos, sin rutas absolutas en disco y sin uso de `%TEMP%`.
- Entrega lista para el Tester; el desglose aritmético y la salida real de la corrida quedan registrados en `evidence/`.
