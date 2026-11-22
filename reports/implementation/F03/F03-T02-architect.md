# F03-T02 — Cierre del Architect

- **Fase / tarea:** `F03` / `F03-T02` · **Riesgo:** 2 · **Estado:** `PASSED` · **Fecha:** `2026-11-22`
- **Criterios:** `CA-04 PASSED` (17 ≥ 8), `CA-05 PASSED` (7 ≥ 4 negativas)
- **Tester independiente:** `reports/implementation/F03/F03-T02-tester.md`

## 1. Revisión de Architect
- Inspección de `backend/app/domain/citations.py`: `GroundedCitation` con 8 campos, `build_citation` desde `AuthoritativeChunk` leído de BD, `validate_grounding` con códigos `UNKNOWN_DOCUMENT/UNKNOWN_PAGE/UNKNOWN_CHUNK*`, `citation_label` que serializa el grounding rico en el DTO `citation` y `synthesize_extractive_answer` determinista.
- `query_routes.py`: modo local por defecto, sin red, `provider=null`; `llm_assisted` devuelve `422 LLM_ASSISTED_NOT_AVAILABLE` (implementación en T04, sin G-5).
- Contratos congelados y `main.py` sin diff; ninguna llamada externa en modo local.

## 2. Aritmética verificada por Tester
`--collect-only` = 24 pruebas: `CA-04 = 7 unitarias + 10 integración = 17 ≥ 8` · `CA-05 = 7 negativas ≥ 4`. Focales 24/0; suite canónica **275 passed, 3 skipped, 0 failed**; contract guard 4/4; ruff 0; mypy --strict 0 (57 archivos); uv audit 0; higiene 0 tras cada escritura; teardown 0.

## 3. Observación no bloqueante (ajena a F03)
El orden no canónico `pytest ../tests -q` expone 2 fallos de `test_ocr_adapter.py` por estado global del motor RapidOCR en F02. El Tester lo confirmó: reproducen idénticamente **excluyendo los 3 archivos nuevos de F03-T02** (249 passed, 2 failed, 3 skipped), el módulo aislado da 17/17 y el orden canónico da 275/0. Se registra con 7 campos y **recomendación de abrir una tarea de aislamiento de estado global en F02**; no bloquea CA-10 ni se modifica F02 desde F03 (ámbito disjunto y fuera de las rutas autorizadas de F03, con el paralelismo ya cerrado).

## 4. Commit de cierre
Commit local de `F03-T02` con reportes y evidencias, `check-hygiene = 0` verificado antes del commit, sin push. Regla «sin reportes, no hay commit» cumplida.

**Siguiente:** `F03-T03` — corpus sintético `tests/evals/`, métricas reales y API de Evals (CA-06 ≥8, CA-07 ≥6).
