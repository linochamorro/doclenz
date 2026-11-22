# F03-T01 — Consolidación Git local + búsqueda híbrida RRF local

- **Fase:** `F03` (Fase 3 — búsqueda híbrida, citas, Evals y LLM opcional) · **Harness:** `OpenCode` (exclusivo en `backend/`)
- **Paquete:** `docs/sdd/packages/P-03-search-evals-llm.md` · **Riesgo:** 2
- **Criterios:** `CA-01`, `CA-02`, `CA-03` · **Estado:** `EN CURSO — Paso 0 verificado; consolidación Git pendiente`
- **Fecha:** `2026-11-22` · **P4 = 0** (la ruta exacta del proyecto se usa solo en prompts en memoria; nunca en archivos ni reportes en disco)

---

## 1. Paso 0 — Verificación obligatoria de agentes, skills, proactividad y 3 reglas nuevas (`CA-01`)

### 1.1 Contratos leídos por el harness principal
`.agents/roles/architect.md` (actualizado `2026-11-22`), `developer.md`, `tester.md` (actualizado `2026-11-22`) y `auditor.md`, todos leídos íntegramente. También `AGENTS.md`, `STATE.md` (solo lectura inicial), `docs/sdd/{constitution,spec,plan,tasks}.md` y `docs/sdd/packages/P-03-search-evals-llm.md`.

### 1.2 Skills leídas
`security-audit`, `root-cause-diagnosis` y `performance-review` (las tres, vía `SKILL.md`), accesibles desde `.agents/skills/`.

### 1.3 Invocación real de subagentes independientes
Tres probes (Developer, Tester, Auditor) lanzados con la ruta exacta del proyecto en su prompt en memoria y la instrucción de no escribir en disco:

| Rol | Contrato | Skills verificadas | Paquete P-03 | Otro | Fallos |
|---|---|---|---|---|---|
| `Developer` | SÍ | `root-cause-diagnosis`, `performance-review` | SÍ | `frontend/src/shared/api/v1-planned-types.ts` leído | NINGUNO |
| `Tester` | SÍ | `root-cause-diagnosis` | SÍ | confirma 3 reglas nuevas | NINGUNO |
| `Auditor` | SÍ | `security-audit`, `performance-review` | SÍ | ADR-003 leído | NINGUNO |

**Dictamen Paso 0:** acceso operativo real confirmado. No se decayó a `NEEDS_CONTEXT`.

### 1.4 Proactividad y 3 reglas nuevas aplicadas desde el inicio
- **Proactividad obligatoria:** se agotan equivalentes instalados (`uv audit`, `python -m`, toolchain del `.venv`) antes de cualquier escalado; se corrigen autónomamente errores de ruta/prompt propios.
- **Desglose aritmético por criterio:** todo CA con umbral `≥ N` se desglosará y verificará aritméticamente antes de marcarse cumplido (CA-02 ≥10, CA-03 ≥10, CA-04 ≥8, CA-05 ≥4, CA-06 ≥8, CA-07 ≥6, CA-08 ≥12).
- **Normalización P4 en stack traces:** las evidencias sustituirán rutas del host por `<PROJECT_ROOT>` también en tracebacks y `WindowsPath(...)`, no solo en prosa.
- **Higiene continua:** `uv run --project backend python tools/scripts/check-hygiene.py` (= 0 findings) tras **cada** escritura de evidencia o reporte.

### 1.5 Línea base verificada
- `git log -n 6`: 6 commits locales en `main` (último `99de5fd docs: record F01 phase handoff`); sin remoto.
- `check-hygiene.py`: **0 findings (P4=0)**.
- `data/models/ocr/`: presentes los 4 archivos; los 2 sobrantes de v3 se retiran en §2.

---

## 2. Pre-paso de consolidación Git local (G-6 reanudado, sin push)

1. Retirar `data/models/ocr/latin_PP-OCRv3_rec_mobile.onnx` y `data/models/ocr/latin_dict.txt`; conservar `PP-OCRv6_rec_small.onnx` y `ppocrv6_dict.txt`. (Ignorados por Git bajo `/data/`.)
2. Commit 1 — `feat: complete F02 ingestion, OCR and profiles`: backend (deps OCR, adaptadores OCR/storage, módulos ingestion/profiles/settings), `tests/unit/ingestion/`, `tests/integration/ingestion/`, reportes F02 y `reports/verification/F02-architect.md`, docs consolidadas CTO (incluidos `AGENTS.md`, `STATE.md`, `tasks.md`, paquetes P-02/P-03/P-04 y roles actualizados).
3. Commit 2 — `feat: complete F04 React frontend UI`: `frontend/`, `tests/frontend/`, `docs/architecture/05-ui-design-direction.md`, reportes F04 y `reports/verification/F04-architect.md`.
4. Verificar `check-hygiene.py = 0` antes de cada commit; **`git push` prohibido**. Árbol limpio tras ambos commits.

### Resultado de la consolidación (`2026-11-22`)
- Retirados `data/models/ocr/latin_PP-OCRv3_rec_mobile.onnx` y `data/models/ocr/latin_dict.txt`; conservados `PP-OCRv6_rec_small.onnx` y `ppocrv6_dict.txt`.
- **Commit 1** `e56f10a feat: complete F02 ingestion, OCR and profiles` — 217 archivos, verificado `check-hygiene = 0` antes del commit.
- **Commit 2** `4799b79 feat: complete F04 React frontend UI` — 103 archivos, verificado `check-hygiene = 0` antes del commit.
- Sin `git push`, sin remoto, sin edición de `.git/` manual. `git log -n 2` confirma ambos commits en `main`; el único archivo sin seguimiento imputable a F03 es este propio `task.md`, que se versionará con el cierre de `F03-T01`.

---

## 3. Decisión técnica táctica de contrato (registrada)

El Developer detectó una discrepancia entre la descripción interna de citas de P-03 (§1.2/CA-04: `document_id, document_title, page_number, chunk_index, char_start, char_end, snippet, score`) y el DTO congelado de F04 (`v1-planned-types.ts`: `Citation {document_id, title, page, snippet, citation}`; `SearchResult {document_id, title, page, snippet, score, citation}`; `SearchRequest` con `phrase?`).

**Decisión del Architect de F03:** los **schemas Pydantic de la API v1 se diseñan 1:1 con `v1-planned-types.ts`**, tal como exige P-03 §2 («garantizar compatibilidad exacta de nombres de campo y estructuras JSON»). El modelo interno de dominio conserva los ocho campos de grounding y se encarga de (a) validar cada cita contra chunks reales en BD y (b) serializar la representación legible en el campo `citation` (p. ej. `[documento, pág. X, chunk Y, chars A-B, fragmento]`). `phrase` se acepta opcionalmente y se combina con `query` si el cliente lo envía. No se modifica ningún archivo de `frontend/` ni contrato congelado F01. Esta decisión es de alineación de DTO, no una decisión de producto; se reporta al CTO en el cierre.

---

## 4. Entregable de la tarea (F03-T01)

- `backend/app/domain/search.py`: fusión **RRF determinista (k=60)** en dominio puro; tipos de filtros, modos `hybrid|lexical|semantic` y paginación exhaustiva.
- `backend/app/adapters/embeddings/`: `EmbeddingPort`, `FastEmbedAdapter` (ONNX CPU, **lazy load**, modelo multilingüe ligero en `data/models/embeddings/` ignorado por Git) y `NullEmbeddingAdapter` (fallback léxico). Registrar nombre/licencia/tamaño exactos en ADR-002 (addendum) y `docs/runbooks/development-workflow.md`.
- `backend/app/modules/search/`: `POST /api/v1/search` (DTO 1:1) y `backend/app/modules/search/app_factory.py → create_f03_app()` combinando F01+F02+F03 sin tocar `backend/app/main.py` ni los contratos congelados; `test_contract_guard.py` siempre en verde.
- **TDD:** `≥ 10 pruebas unitarias` (CA-02) y `≥ 10 de integración` (CA-03), con RED→GREEN→REFACTOR real y evidencia en `reports/implementation/F03/evidence/`, rutas normalizadas a `<PROJECT_ROOT>` y `check-hygiene = 0` tras cada escritura.

## 5. Límites
Sin tocar `frontend/**`, `backend/app/main.py`, `openapi-v1.json`, `contracts-manifest.json`, `schema.ts`; sin RF-02b (F05-T00); sin Docker (G-7), LLM reales (G-5), push remoto, `%TEMP%`, rutas absolutas en disco, `RIESGO ACEPTADO` sin `G-10` ni commits sin reportes oficiales.
