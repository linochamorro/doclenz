# F03-T02 — Citas verificables y consulta extractiva determinista

- **Fase:** `F03` · **Depende de:** `F03-T01` · **Rol:** Developer · **Riesgo:** 2
- **Criterios:** `CA-04` (≥8 pruebas), `CA-05` (≥4 pruebas negativas) · **Estado:** `PENDIENTE`
- **Fecha:** `2026-11-22` · **P4 = 0**, higiene continua, desglose aritmético por criterio

## 1. Objetivo
1. **Motor de citas** en `backend/app/domain/` (módulo propio, p. ej. `citations.py`): estructura rica `[document_id, document_title, page_number, chunk_index, char_start, char_end, snippet, score]` construida **exclusivamente** a partir de `DocumentChunk` persistidos en BD (`app.adapters.db.models`). Sin citas huérfanas ni snippets inventados.
2. **`POST /api/v1/query`** en `backend/app/modules/search/` (o módulo `query/` propio dentro de `modules/search/`): request `{question, filters?, mode, external_llm_consent}` y response `{answer, mode_used, provider, citations[]}` **1:1 con `v1-planned-types.ts`**. Por defecto `mode='local_extractive'`, sin LLM ni red; en modo local `external_llm_consent` se ignora y `provider=null`.
3. **Síntesis extractiva determinista**: construir `answer` concatenando los snippets recuperados con sus citas, sin llamadas externas; mismo input ⇒ mismo output.
4. **Validador de grounding** (`CA-05`): rechaza o filtra cualquier cita con `document_id`, `page_number`, `chunk_index` o rango `char_start/char_end` inexistente o que no corresponda al snippet real en BD.

## 2. Ámbito y límites
Escritura: `backend/app/domain/**` (nuevos módulos), `backend/app/modules/search/**`, `tests/unit/search/**`, `tests/integration/search/**`, `reports/implementation/F03/F03-T02-developer.md` y evidencias. Prohibido: `frontend/**`, `backend/app/main.py`, contratos congelados, `backend/app/adapters/db/**`, `STATE.md`, `tasks.md`, Git push, `%TEMP%`, rutas absolutas, LLM reales, Docker.

## 3. TDD y verificación
RED→GREEN→REFACTOR real con evidencia en `reports/implementation/F03/evidence/F03-T02-*.txt`. Desglosar aritméticamente `CA-04 = N ≥ 8` y `CA-05 = M ≥ 4` (pruebas negativas). Normalizar rutas en tracebacks a `<PROJECT_ROOT>`; ejecutar `check-hygiene.py = 0` tras cada escritura de evidencia. Checks: ruff, `mypy --strict`, pytest completo (contract guard en verde), `uv audit`. Reporte `F03-T02-developer.md` sin dictamen `PASSED`. Tester independiente emitirá el suyo.
