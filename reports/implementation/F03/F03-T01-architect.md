# F03-T01 — Cierre del Architect

- **Fase / tarea:** `F03` / `F03-T01` · **Riesgo:** 2 · **Estado:** `PASSED` · **Fecha:** `2026-11-22`
- **Criterios:** `CA-01 PASSED`, `CA-02 PASSED` (19 ≥ 10), `CA-03 PASSED` (17 ≥ 10)
- **Tester independiente:** `reports/implementation/F03/F03-T01-tester.md`

## 1. Revisión de Architect
- Inspección directa de `backend/app/domain/search.py`: RRF `score = sum(1/(k+rank))` con `k=60`, desempate determinista por `(document_id, page_number, chunk_index)`, deduplicación por ranking y `match_type='hybrid'` cuando intervenían varios canales.
- `FastEmbedAdapter`: import de `fastembed` **dentro** de `_ensure_model` (lazy load real), 384 dims coherentes con `VECTOR_DIMENSIONS`, `close()`/context manager y caché en `data/models/embeddings/` (ignorado por Git). `NullEmbeddingAdapter` degrada a léxico.
- `backend/app/modules/search/{schemas,app_factory}.py`: DTOs 1:1 con `v1-planned-types.ts` (incluido `phrase?`) y `create_f03_app()` sobre `create_f02_app()` sin tocar `main.py` ni contratos F01.
- `test_contract_guard.py` 4/4; `git diff --exit-code` de los 4 contratos congelados = 0.

## 2. Consolidación Git (CA-01)
- Modelos v3 retirados; v6 conservados en `data/models/ocr/`.
- Commits locales: `e56f10a feat: complete F02 ingestion, OCR and profiles` y `4799b79 feat: complete F04 React frontend UI`, ambos con `check-hygiene = 0` previo, en `main`, **sin push/remoto**. `git log -n 4` verificado por Tester.
- Decisiones registradas en `F03-T01-task.md §3`: DTO de F04 como autoridad JSON; grounding rico serializado en `citation`.

## 3. Aritmética verificada por Tester
`CA-02 = 8 (RRF) + 8 (filtros/paginación) + 3 (embeddings) = 19 ≥ 10` · `CA-03 = 17 ≥ 10` · suite `251 passed, 3 skipped, 0 failed` · ruff 0 · mypy --strict 0 (54 archivos) · uv audit 0 · check-hygiene 0 tras cada escritura · teardown sin residuos.

## 4. Observaciones no bloqueantes
1. **OBS-01 (tooling):** ejecutar `ruff`/`mypy`/`pytest` desde la raíz sin configuración explícita produce errores preexistentes en `.agents/skills/**` e ingesta F02 (ruff), falta de objetivo (mypy) y `ModuleNotFoundError: 'app'` (pytest). Los equivalentes canónicos —`uv run --project backend ...` con workdir `backend/`, o `ruff check -c backend/pyproject.toml`— dan 0. **Aplicar en T02–T04:** usar siempre workdir `backend/` o `-c backend/pyproject.toml`. No es un defecto de F03.
2. **OBS-02:** un archivo de evidencia capturó transitoriamente `check-hygiene: 1 findings` sobre sí mismo; el estado final verificado es 0. Sin acción.

## 5. Commit de cierre
Commit local de `F03-T01` con todos sus reportes y evidencias, `check-hygiene = 0` verificado antes del commit, sin push. Cumplida la regla «sin reportes, no hay commit».

**Siguiente:** `F03-T02` — motor de citas verificables y consulta extractiva determinista (CA-04 ≥8, CA-05 ≥4 negativas).
