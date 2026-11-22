# P-03 — Fase 3: Búsqueda híbrida RRF, citas verificables, *Evals* y adaptadores LLM opcionales (`OpenCode`)

- **Estado:** `LISTO PARA DESPACHO (AUTORIZADO POR LINO EL 2026-11-22)`
- **Fase del roadmap:** Fase 3 (`F03` en [docs/sdd/tasks.md](../tasks.md))
- **Prioridad:** `P0`
- **Harness asignado:** `OpenCode` (ejecución secuencial exclusiva en `backend/` tras cierre de `F02` y `F04`)
- **Coordinación:** Architect de `F03` (retorna al CTO) · Roles autorizados: `Developer`, `Tester`, `Auditor` (`Designer` no participa en `F03`).

---

## 0. Paso previo obligatorio — Verificación de acceso, proactividad y nuevas reglas de higiene continua (`2026-11-22`)

1. **Verificación de agentes y skills (Paso 0):** antes de `F03-T01`, confirmar y registrar en `reports/implementation/F03/F03-T01-task.md` y `STATE.md` el acceso operativo a `.agents/roles/{architect,developer,tester,auditor}.md`, invocación independiente de subagentes pasando **siempre** la ruta exacta del proyecto en memoria (`projects/portfolio/doclenz` o su ruta absoluta; `P4 = 0` aplica solo a archivos/reportes en disco), y acceso a `.agents/skills/{security-audit,root-cause-diagnosis,performance-review}/`.
2. **Protocolo de Proactividad Obligatoria (`2026-11-21`):** prohibido detenerse o escalar `NEEDS_CONTEXT` al primer `CommandNotFound` u obstáculo operativo. Agotar primero equivalentes reales ya presentes en la toolchain/workspace (`uv audit`, `python -m`, paquetes en `.venv`) sin ampliar `G-8`, corregir autónomamente errores propios de ruta/prompt y resolver ajustes tácticos de tooling/lint/P4 con el equipo.
3. **3 reglas operativas nuevas (`2026-11-22`, aprobadas por Lino antes de `F03`):**
   - **Desglose aritmético por criterio:** desglosar y verificar aritméticamente el conteo de pruebas de cada criterio `≥ N` antes de marcarlo satisfecho.
   - **Normalización P4 en volcados de error y stack traces:** sustituir rutas absolutas del host por `<PROJECT_ROOT>` también en tracebacks, `WindowsPath(...)` y salidas de error, no solo en prosa.
   - **Higiene como gate continuo:** ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` (`0 findings`) **tras cada escritura de evidencia o reporte**, no solo al cierre de fase.
4. **Limpieza Git ordenada al abrir `F03` (reanudación de `G-6` local):**
   - Como el paralelismo `F02 || F04` cerró conforme con `check-hygiene = 0`, el primer paso de `F03-T01` (antes de tocar código `F03`) consiste en consolidar **2 commits locales ordenados y limpios en `main`** (sin `git push`):
     1. Commit 1 (`feat: complete F02 ingestion, OCR and profiles` + docs CTO consolidados correspondientes a `backend/`, `tests/unit/ingestion/`, `tests/integration/ingestion/`, `reports/{implementation,audits}/F02/`, `reports/verification/F02-architect.md`, `docs/` y `AGENTS.md`/`STATE.md`).
     2. Commit 2 (`feat: complete F04 React frontend UI` correspondiente a `frontend/`, `tests/frontend/`, `docs/architecture/05-ui-design-direction.md`, `reports/{implementation,audits}/F04/`, `reports/verification/F04-architect.md`).
   - *(Limpiar también los 2 archivos sobrantes del intento fallido v3 en `data/models/ocr/latin_PP-OCRv3_rec_mobile.onnx` y `data/models/ocr/latin_dict.txt`, que están ignorados por Git y ya fueron sustituidos por `PP-OCRv6_rec_small.onnx`.)*
5. **Contratos congelados de `F01`:** mantener `backend/app/main.py`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` intactos durante `F03` (el montaje unificado y regeneración de OpenAPI v1 completo se ejecuta una sola vez en `F05-T01`), montando las rutas de `F03` mediante `backend/app/modules/search/app_factory.py` (`create_f03_app()`, combinando `F01` + `F02` + `F03` para pruebas de integración HTTP reales con `test_contract_guard.py` siempre en verde).

---

## 1. Objetivo y resultado verificable

Implementar y verificar bajo SDD + TDD toda la capa de recuperación híbrida local, citas verificables, suite/API de *Evals* y adaptadores LLM opcionales:
1. **Búsqueda híbrida RRF 100 % local (`EmbeddingPort` + `HybridSearchPort`):**
   - `FastEmbedAdapter` (ONNX CPU, carga perezosa *lazy load*, modelo multilingüe ligero provisionado en `data/models/embeddings/` ignorado por Git, con verificación/fallback limpio a `NullEmbeddingAdapter` solo-léxico).
   - Fusión determinista **Reciprocal Rank Fusion (RRF, `k = 60`)** en dominio puro combinando búsqueda léxica exacta/BM25 (`FTS5` en SQLite; soporte `tsvector` en adaptador Postgres) y similitud vectorial coseno sobre embeddings locales.
   - Filtros combinables (`profile_id`, `date_eq`, `date_from`, `date_to`), coincidencia exacta de frases (p. ej. `"Suiza Labs"`), modos `hybrid | lexical | semantic`, y paginación exhaustiva que devuelve **todas** las coincidencias pertinentes con puntaje, tipo de match y fragmentos resaltables.
2. **Citas verificables y consulta extractiva determinista (`POST /api/v1/query`):**
   - Citas estructuradas `[document_id, document_title, page_number, chunk_index, char_start, char_end, snippet, score]` validadas contra los fragmentos persistidos reales en BD (prohibido devolver citas huérfanas o inexistentes).
   - Modo `local_extractive` activo por defecto: respuesta determinista sin LLM construida exclusivamente a partir de los fragmentos recuperados y sus citas verificables.
3. **Suite y API del panel de *Evals* (`tests/evals/` + `backend/app/modules/evals/`):**
   - Corpus sintético multipropósito reproducible en `tests/evals/` (cero datos privados reales: facturas, notas, recibos, legal, citas en ES con tildes/`ñ` y EN).
   - Cálculo real y persistido en `eval_runs` / `eval_case_results` de las 4 familias de métricas:
     1. **OCR:** CER y WER sobre el motor local real (`PP-OCRv6_rec_small`).
     2. **Extracción:** precisión y recall de campos por perfil.
     3. **Recuperación:** `Recall@K` y `MRR` sobre consultas léxicas exactas, por fechas y semánticas.
     4. **Citas:** `Citation Grounding Accuracy` (porcentaje de citas que resuelven al documento, página y subcadena exacta).
   - Endpoints `GET /api/v1/evals/runs`, `GET /api/v1/evals/runs/{run_id}` (`admin` y `user`) y `POST /api/v1/evals/runs` (**solo `admin`**, `403` a `user`).
4. **Adaptadores opcionales LLM (`LlmProviderPort`, `ADR-003`):**
   - Implementaciones ligeras con `httpx` para `gemini`, `openai` y `deepseek`, más `disabled` (por defecto cuando `LLM_ENABLED=false`).
   - Política estricta de privacidad: envío **exclusivo** de los fragmentos recuperados (nunca archivos completos ni documentos ajenos), exigencia de `external_llm_consent: true` en modo `llm_assisted` (si es `false` → `400/422` o fallback claro), validación de que cualquier cita referida por el proveedor pertenece a los fragmentos recuperados, timeouts estrictos y **pruebas de contrato HTTP con transporte mock (`httpx.MockTransport`) sin llamadas externas reales (`G-5` NO autorizado)**.

---

## 2. Contrato de endpoints `F03` (alineado 1:1 con `frontend/src/shared/api/v1-planned-types.ts` de `F04`)

Revisar `frontend/src/shared/api/v1-planned-types.ts` (solo lectura) antes de diseñar los schemas Pydantic de `F03` para garantizar compatibilidad exacta de nombres de campo y estructuras JSON:
- `POST /api/v1/search` (`{query, profile_id?, date_eq?, date_from?, date_to?, mode, page, page_size}`, auth `admin|user`) → `{items[], total, page, page_size}`
- `POST /api/v1/query` (`{question, filters?, mode: 'local_extractive' | 'llm_assisted', external_llm_consent}`, auth `admin|user`) → `{answer, mode_used, provider, citations[]}`
- `GET /api/v1/evals/runs` | `GET /api/v1/evals/runs/{run_id}` (auth `admin|user`)
- `POST /api/v1/evals/runs` (auth **solo `admin`**, `403` para `user`)

---

## 3. Dependencias y gates de entrada

- **Precondiciones cerradas:** `F00`, `F01`, `F02` (215 passed) y `F04` (69 passed) aprobadas por CTO; `check-hygiene = 0`.
- **G-2 (`F03`):** `RESUELTO` (2026-11-22) en `OpenCode`.
- **G-4 (BD SQLite local):** `RESUELTO` — usar BD temporales aisladas en `tests/.tmp/` (limpiadas al terminar, nunca en `%TEMP%`).
- **G-5 (APIs LLM reales):** `NO AUTORIZADO` — **PROHIBIDO** realizar llamadas de red a Gemini, OpenAI o DeepSeek; usar `httpx.MockTransport` para pruebas de contrato.
- **G-6 (Git local):** `AUTORIZADO LOCAL EN MAIN` — consolidar commits `F02` y `F04` al abrir `F03-T01` y crear commits locales limpios por tarea cerrada cumpliendo «sin reportes, no hay commit» y `check-hygiene = 0`. **Prohibido `git push` o crear remoto.**
- **G-6b (Archivos IA en GitHub):** `ABIERTO (P4 = 0 obligatorio)`.
- **G-7 (Docker):** `NO AUTORIZADO`.
- **G-8 (`F03`):** `AUTORIZADO PARA F03` — instalar `fastembed` (ONNX CPU, sin PyTorch/CUDA) y provisionar un único modelo multilingüe ligero en `data/models/embeddings/` (ignorado por Git bajo `/data/`, ej. `intfloat/multilingual-e5-small` o `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` si está soportado nativamente en `fastembed`, registrando nombre exacto, licencia y tamaño en `ADR-002` y reportes; validar `uv audit` limpio sin `CRITICAL`/`HIGH`).

---

## 4. Ámbito exclusivo de archivos (`F03`)

| Área | Rutas de escritura exclusivas | Rol propietario | ¿Compartido? |
|---|---|---|---|
| Dominio búsqueda/evals | `backend/app/domain/search.py`, `backend/app/domain/evals.py` | Developer | No |
| Adaptadores `F03` | `backend/app/adapters/embeddings/**`, `backend/app/adapters/llm/**` | Developer | No |
| Módulos `F03` | `backend/app/modules/search/**`, `backend/app/modules/evals/**` | Developer | No |
| Dependencias backend | `backend/pyproject.toml`, `backend/uv.lock` | Developer | No |
| Pruebas y corpus `F03` | `tests/unit/search/**`, `tests/integration/search/**`, `tests/evals/**` | Developer | No |
| Documentación afectada | `docs/decisions/ADR-002-local-ocr-and-hybrid-search.md` (addendum modelo embeddings), `docs/runbooks/development-workflow.md` | Developer | No |
| Reportes y estado | `reports/implementation/F03/**`, `reports/audits/F03/**`, `reports/verification/F03-architect.md`, `docs/sdd/tasks.md`, `STATE.md` | Roles de `F03` | No |

- **No tocar en `F03`:** `frontend/**`, `backend/app/main.py`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, ni implementar `RF-02b` (va en `F05-T00`).

---

## 5. Tareas de la fase (avanza autónomamente tras cada `PASSED`)

| ID | Tarea | Depende de | Rol | Riesgo | Criterios |
|---|---|---|---|---:|---|
| `F03-T01` | Consolidación Git local ordenada (`F02` y `F04` en `main` + limpieza de los 2 archivos sobrantes v3 en `data/models/ocr/`) + búsqueda híbrida RRF 100 % local (`FastEmbedAdapter` ONNX CPU lazy-loaded + `NullEmbeddingAdapter`, dominio RRF, `POST /api/v1/search` alineado a `v1-planned-types.ts` y `create_f03_app()`) | Paso 0 | Developer | 2 | `CA-01`, `CA-02`, `CA-03` |
| `F03-T02` | Motor de citas verificables y consulta extractiva determinista local (`POST /api/v1/query` en modo `local_extractive` por defecto, validación de grounding contra chunks reales en BD, rechazo/filtrado de citas inexistentes) | `F03-T01` | Developer | 2 | `CA-04`, `CA-05` |
| `F03-T03` | Suite y API del panel de *Evals* (`tests/evals/` corpus sintético multipropósito + `backend/app/modules/evals/`): CER/WER OCR real, precisión/recall extracción, `Recall@K`/`MRR` recuperación, `Citation Grounding Accuracy`, persistencia en `eval_runs`/`eval_case_results` y endpoints `GET/POST /api/v1/evals/runs` (`admin` ejecuta, `user` lee) | `F03-T02` | Developer | 2 | `CA-06`, `CA-07` |
| `F03-T04` | Adaptadores opcionales `LlmProviderPort` (`disabled`, `gemini`, `openai`, `deepseek` con `httpx`), envío exclusivo de fragmentos recuperados, exigencia de `external_llm_consent: true`, validación de citas devueltas, pruebas de contrato con `httpx.MockTransport` (cero llamadas pagas reales) + **revisión de Auditor** (`reports/audits/F03/F03-T04-auditor.md`) | `F03-T03` | Developer + Auditor | 2 | `CA-08`, `CA-09`, `CA-10` |

---

## 6. Criterios de aceptación y verificación

> Desglosar aritméticamente el conteo de pruebas por criterio; normalizar rutas en stack traces; ejecutar `check-hygiene.py = 0` tras cada evidencia escrita.

| ID | Criterio verificable | Método | Verificador | Evidencia |
|---|---|---|---|---|
| `CA-01` | Paso 0 verificado (subagentes y skills en `OpenCode`) + 2 commits locales ordenados de `F02` y `F04` en `main` con árbol limpio y `check-hygiene.py = 0` (sin `git push`) | Documental + CLI | Architect / Tester | `F03-T01-task.md`, `git log -n 4`, `check-hygiene` |
| `CA-02` | Fusión híbrida RRF pura + `FastEmbedAdapter` (lazy load, modelo multilingüe en `data/models/embeddings/` ignorado por Git) + `NullEmbeddingAdapter` fallback solo-léxico verificados bajo `RED → GREEN → REFACTOR` (`≥ 10 pruebas unitarias, 0 fallos`) | TDD (`pytest`) | Tester | Evidencia cronológica `RED/GREEN` + `pytest` |
| `CA-03` | `POST /api/v1/search` probado en integración con SQLite+FTS5+vectores reales: filtros combinados (`profile_id`, `date_eq`, `date_from`, `date_to`), frase exacta `"Suiza Labs"`, modos `hybrid`/`lexical`/`semantic`, paginación exhaustiva sin truncar resultados y compatibilidad DTO con `v1-planned-types.ts` (`≥ 10 pruebas de integración, 0 fallos`) | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-04` | `POST /api/v1/query` en modo `local_extractive` (por defecto, sin LLM ni red) devuelve síntesis extractiva determinista con citas `[document_id, page_number, chunk_index, char_start, char_end, snippet]` que resuelven 100 % a fragmentos reales en BD (`≥ 8 pruebas, 0 fallos`) | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-05` | Validador de grounding rechaza/marca cualquier cita con `document_id`, `page_number`, `chunk_index` o rango de texto inexistente (`≥ 4 pruebas negativas, 0 fallos`) | TDD (`pytest`) | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-06` | Corpus sintético multipropósito en `tests/evals/` (sin datos privados) y harness de métricas calculando CER/WER (OCR real), precisión/recall de extracción, `Recall@K`/`MRR` y `Citation Grounding Accuracy` de forma reproducible sin LLM (`≥ 8 pruebas, 0 fallos`) | TDD + Evals | Tester | Evidencia `RED/GREEN` + salida real de corrida *evals* |
| `CA-07` | Endpoints `GET/POST /api/v1/evals/runs` y `GET /api/v1/evals/runs/{run_id}` persisten resultados en BD, permiten lectura a `admin` y `user` y rechazan `POST` de `user` con `403` (`≥ 6 pruebas de integración, 0 fallos`) | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-08` | Adaptadores `DisabledLlmAdapter`, `GeminiAdapter`, `OpenAiAdapter` y `DeepSeekAdapter` probados con `httpx.MockTransport` (0 llamadas reales): bloquean si `LLM_ENABLED=false` o `external_llm_consent=false`, envían **solo** fragmentos recuperados (verificado inspeccionando el payload enviado en el mock), validan citas devueltas y manejan errores HTTP/timeout (`≥ 12 pruebas, 0 fallos`) | TDD + Contratos HTTP | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-09` | Auditor (`reports/audits/F03/F03-T04-auditor.md`) evalúa aislamiento de privacidad LLM (`G-5`), riesgo de *prompt injection* en fragmentos, grounding de citas, licencia/procedencia del modelo de embeddings, `uv audit` sin `CRITICAL`/`HIGH` sin dictamen y `P4 = 0`, sin hallazgos bloqueantes ni `RIESGO ACEPTADO` sin `G-10` | Auditoría | Auditor | `reports/audits/F03/F03-T04-auditor.md` |
| `CA-10` | `ruff`, `mypy --strict`, suite backend completa (`F00`+`F01`+`F02`+`F03`, incluido `test_contract_guard.py` verde), `uv audit`, `check-hygiene.py = 0` (`P4 = 0`), teardown limpio (`0` procesos/puertos, `0` archivos en `%TEMP%`), commits locales limpios (sin `git push`), `tasks.md` y `STATE.md` actualizados y retorno en `reports/verification/F03-architect.md` | Higiene + DoD | Tester + Architect | `reports/verification/F03-architect.md` |

---

## 7. Condiciones de cierre de la fase (DoD)

- `F03-T01` a `F03-T04` en `PASSED` por Tester independiente (con desglose aritmético de pruebas por criterio).
- Dictamen de Auditor en `reports/audits/F03/F03-T04-auditor.md` sin hallazgos bloqueantes.
- `ruff`, `mypy --strict`, suite backend completa (`F00`..`F03` + `test_contract_guard.py`), `uv audit` y `check-hygiene.py` todos en `0`; teardown en `0`.
- `docs/sdd/tasks.md` y `STATE.md` actualizados; commits locales limpios en `main` (sin `git push`); retorno en `reports/verification/F03-architect.md`.
