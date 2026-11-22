# F03-T02 — Tester: verificación independiente

- **DICTAMEN: `PASSED`**
- **Fase / tarea:** `F03` / `F03-T02` · **Criterios:** `CA-04`, `CA-05`
- **Fecha:** `2026-11-22` · **Riesgo:** 2
- **P4 = 0** (la ruta exacta del proyecto se usa solo en memoria; nunca en archivos ni reportes en disco)
- **Higiene continua:** `check-hygiene.py = 0 findings` tras cada escritura de evidencia y tras este reporte
- **Evidencias propias (append-only):** `F03-T02-tester-reruns.txt`, `F03-T02-tester-ordering.txt`, `F03-T02-tester-checks.txt`

---

## 1. Entrada e independencia

Leídos íntegramente: contrato local `.agents/roles/tester.md` (2026-11-22), paquete `docs/sdd/packages/P-03-search-evals-llm.md` (CA-04/CA-05), `F03-T02-task.md`, `F03-T02-developer.md`, las 7 evidencias del Developer (incluida `F03-T02-ordering-concern.txt`), `F03-T01-architect.md`, `AGENTS.md`, `STATE.md`, el DTO congelado `frontend/src/shared/api/v1-planned-types.ts` y el código/pruebas del alcance.

No se editó código, pruebas, snapshots ni reportes ajenos. No se hicieron operaciones Git de escritura, no se usó `%TEMP%`, Docker, red externa ni APIs LLM. Todos los comandos se ejecutaron con workdir `backend/` (`uv run ...`) o con `--project backend` desde la raíz, según OBS-01 de `F03-T01`.

## 2. Desglose aritmético verificado (conteo recolectado y ejecutado)

`--collect-only -q` de los 3 archivos del alcance devolvió **24 elementos**: 7 + 7 + 10. Ejecutados los 24, **24 passed, 0 failed**.

| Criterio | Archivos y conteo | Suma | Umbral | Recolectadas | Ejecutadas | Fallos | Resultado |
|---|---|---:|---:|---:|---:|---:|---|
| `CA-04` | `test_citations.py` = 7 + `test_query_api.py` = 10 | **17** | ≥ 8 | 17 | 17 | 0 | **PASSED** |
| `CA-05` (negativas) | `test_citation_grounding.py` = 7 | **7** | ≥ 4 | 7 | 7 | 0 | **PASSED** |
| Total `F03-T02` | 7 + 7 + 10 | **24** | — | 24 | 24 | 0 | — |

La declaración del Developer (17 + 7 = 24) coincide con el recuento independiente. Ningún criterio se marca satisfecho sin suma comprobada.

## 3. Verificación de criterios

### CA-04 — Consulta extractiva local y citas verificables — `PASSED`
- **Modo por defecto:** `QueryRequest.mode = "local_extractive"` (`schemas.py`), confirmado por HTTP (`test_query_defaults_to_local_extractive_without_provider`): `mode_used = local_extractive`, `provider = None`.
- **Sin LLM ni red:** inspección estática de `backend/app/modules/search/**`: solo aparece el campo `external_llm_consent` (que se ignora en local, verificado por `test_query_external_consent_is_ignored_in_local_mode`) y la guarda `mode == "llm_assisted"` que lanza `QueryProcessingError`. No hay imports de `httpx`/`requests`/`urllib`/`socket` ni de adaptadores LLM en la ruta `/query`. `provider=None` se fija en `QueryResult`. Los fixtures inyectan `DeterministicEmbeddingAdapter`/`NullEmbeddingAdapter`; el modelo de embeddings está provisionado localmente (9 archivos en `data/models/embeddings/`), sin descargas.
- **Determinismo:** `test_query_answer_is_deterministic_across_calls` (mismo input ⇒ mismo JSON) y `test_synthesize_extractive_answer_is_deterministic`.
- **Grounding 100 % real:** `test_query_citations_resolve_to_real_persisted_chunks` consulta `DocumentChunk`/`Document` directamente en BD y comprueba, para cada cita, clave `(document_id, page, chunk_index)`, título, snippet y `char_start/char_end` idénticos a los persistidos. 0 citas huérfanas.
- **DTO 1:1 con `v1-planned-types.ts`:** `QueryRequest{question, filters?, mode, external_llm_consent}`, `QueryResponse{answer, mode_used, provider, citations}` y `Citation{document_id, title, page, snippet, citation}`; `test_query_dto_matches_planned_contract` verifica los conjuntos exactos de claves. Los 8 campos de grounding viven en dominio (`GroundedCitation`, `GROUNDING_FIELDS`) y se serializan en `Citation.citation` según la decisión registrada por el Architect en `F03-T01`.
- **`llm_assisted`:** devuelve `422` con `{"error":{"code":"LLM_ASSISTED_NOT_AVAILABLE"}}`, sin red ni LLM; corresponde a `F03-T04`. Verificado por código y por `test_query_llm_assisted_mode_returns_clear_error`.
- **Autorización:** `401` sin auth, `200` para rol `user` (ambos verificados).
- **Evidencia TDD:** `red` (3 errores de recolección por módulo ausente) → `green` (24 passed) → `refactor` (24 passed), cronológicamente coherente y con P4 normalizado en tracebacks.

### CA-05 — Validador de grounding (pruebas negativas) — `PASSED`
7 pruebas negativas, 0 fallos: `document_id` inexistente (`UNKNOWN_DOCUMENT`), `page_number` inexistente (`UNKNOWN_PAGE`), `chunk_index` inexistente (`UNKNOWN_CHUNK`), desajuste de rango (`CHAR_RANGE_MISMATCH`), snippet distinto del persistido (`SNIPPET_MISMATCH`), combinación de identidad manipulada (3 códigos) y combinación de rango+snippet (2 códigos). En todos los casos `valid == False` y `citation is None`. Umbral ≥ 4 ampliamente cubierto.

## 4. Verificación transversal

| Comprobación | Resultado |
|---|---|
| Suite focal F03-T02 (24) | `24 passed, 0 failed` ✔ |
| Suite canónica `../tests/unit ../tests/integration` | `275 passed, 3 skipped, 0 failed` ✔ |
| Suite configurada (`uv run python -m pytest`) | `169 passed, 2 skipped, 0 failed` ✔ |
| `test_contract_guard.py` | `4 passed` ✔ |
| `ruff check .` (backend) | `All checks passed!` ✔ |
| `mypy --strict` (backend) | 0 issues en 57 archivos ✔ |
| `uv audit --project backend` | 0 vulnerabilidades, 0 estados adversos (72 paquetes) ✔ |
| Contratos congelados + `app/main.py` (`git diff --exit-code`) | exit 0, sin diff ✔ |
| `tests/.tmp/` | 0 directorios `search-api-*` residuales ✔ |
| Teardown | 0 listeners propios en 8000/5173/5174/3000/5432; 0 procesos `python.exe` propios ✔ |
| `check-hygiene.py` | `0 findings (P4=0)` tras cada escritura ✔ |

## 5. Incidencia de orden — valoración solicitada

Reejecuté **todas** las corridas, no me limité a leer la evidencia del Developer:

| Corrida (workdir `backend/`) | Resultado |
|---|---|
| `pytest ../tests -q` (no canónico) | `2 failed, 273 passed, 3 skipped` |
| `pytest ../tests -q` + `--ignore` de los 3 archivos nuevos de F03-T02 | `2 failed, 249 passed, 3 skipped` — **reproducen los mismos 2 fallos** |
| `pytest ../tests/unit/ingestion/test_ocr_adapter.py -q` (aislado) | `17 passed` |
| `pytest ../tests/unit ../tests/integration -q` (canónico) | `275 passed, 3 skipped, 0 failed` |

Los 2 fallos son `test_ocr_import_does_not_load_rapidocr_model` y `test_pdf_digital_extracts_multiple_pages_without_ocr` (ambos en `tests/unit/ingestion/test_ocr_adapter.py`). Reproducen **idénticamente sin ningún archivo de F03-T02** (249 = línea base previa a T02 menos 2 fallos y 3 skips) y el módulo aislado pasa 17/17.

**Valoración: OBSERVACIÓN NO BLOQUEANTE, ajena a F03-T02.** La causa es estado global compartido de F02 (`sys.modules` con `rapidocr_onnxruntime` y `LocalOcrAdapter._shared_engine`) cargado por la integración antes que las dos pruebas unitarias que asumen estado inicial limpio. **No bloquea CA-10**: la suite canónica definida en el paquete está en verde y el contract guard 4/4; no hay regresión ni defecto imputable a esta tarea. Se recomienda al Architect registrar una tarea de mantenimiento de F02 para hacer esas 2 pruebas independientes (fixture que reinicie `sys.modules`/`_shared_engine`). No se modificó nada de F02.

## 6. Hallazgos registrados (7 campos, append-only)

| # | Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|---|
| OBS-01 | `pytest ../tests -q` → 2 failed (`test_ocr_import_does_not_load_rapidocr_model`, `test_pdf_digital_extracts_multiple_pages_without_ocr`); reaparecen con `--ignore` de los 3 archivos de T02 (249 passed, 2 failed, 3 skipped). | Estado global de F02: integración carga `rapidocr_onnxruntime` en `sys.modules` y `LocalOcrAdapter._shared_engine` antes de las pruebas unitarias que afirman estado inicial limpio. | Riesgo de atribuir a F03-T02 un rojo ajeno; ningún efecto en la suite canónica ni en CA-04/CA-05. | No modificar F02 desde T02; documentar el orden canónico (`unit` → `integration`) y recomendar al Architect una tarea de aislamiento de esas 2 pruebas en F02. | Reproducción con y sin archivos T02; módulo aislado 17 passed; canónico 275/0 failed (evidencia `F03-T02-tester-ordering.txt`). | `tests/unit/ingestion/test_ocr_adapter.py` (fuera del alcance T02). | Si el Architect decide corregir la fragilidad en F02 o aceptarla como orden-canónico obligatorio. |

No se registran defectos funcionales ni regresiones dentro de `CA-04`/`CA-05`.

## 7. Nota menor (no bloqueante, sin acción)

El campo `score` forma parte de la estructura rica de dominio (`GroundedCitation`, 8 campos) pero no se expone en el DTO HTTP `Citation`, porque el DTO de `v1-planned-types.ts` está congelado y no lo contempla; la decisión de serializar el grounding en `Citation.citation` fue registrada por el Architect en `F03-T01`. Los 6 campos exigidos por `CA-04` sí están verificados (document_id como campo propio; página, chunk y rango dentro de `citation`; snippet como campo propio). Sin impacto en el criterio.

## 8. Límites y handoff

- Se emite **únicamente** el dictamen de Tester: `PASSED` para `CA-04` y `CA-05`. Corresponde al Architect consolidar el cierre de la tarea.
- `llm_assisted` y la revisión de Auditor sobre privacidad/grounding quedan para `F03-T04` (`CA-08`..`CA-09`).
- OBS-01 se entrega al Architect como observación de fase, sin bloqueo.
- Sin llamadas a APIs LLM, sin red externa, sin Docker, sin secretos, sin `%TEMP%`, sin rutas absolutas en disco y sin operaciones Git de escritura.
