# F03-T03 — Corpus sintético, métricas y API de Evals

- **Fase:** `F03` · **Depende de:** `F03-T02` · **Rol:** Developer · **Riesgo:** 2
- **Criterios:** `CA-06` (≥8 pruebas), `CA-07` (≥6 pruebas de integración) · **Estado:** `PENDIENTE`
- **Fecha:** `2026-11-22` · **P4 = 0**, higiene continua, desglose aritmético

## 1. Objetivo
1. **Corpus sintético** en `tests/evals/` (reproducible, cero datos privados reales): facturas, notas, recibos, legales y citas en ES (con tildes y `ñ`) y EN, con ground truth para OCR, extracción, recuperación y citas.
2. **Harness de métricas** en `backend/app/domain/evals.py` + `backend/app/modules/evals/`, calculando de forma real y reproducible (sin LLM):
   - **OCR:** CER/WER sobre el motor local real (`PP-OCRv6_rec_small`, ya provisionado por F02).
   - **Extracción:** precisión/recall de campos por perfil.
   - **Recuperación:** `Recall@K` y `MRR` sobre consultas léxicas exactas, por fecha y semánticas.
   - **Citas:** `Citation Grounding Accuracy` (porcentaje que resuelve a documento, página y subcadena exactos).
3. **Persistencia** en `eval_runs` y `eval_case_results` (modelos ya presentes en `app.adapters.db.models`).
4. **API**: `GET /api/v1/evals/runs`, `GET /api/v1/evals/runs/{run_id}` (lectura `admin` y `user`) y `POST /api/v1/evals/runs` (**solo admin**; `403` a `user`). DTOs 1:1 con `v1-planned-types.ts` (`EvalsRun`, `EvalsMetrics`, `EvalsRunList`, `EvalsRunCreate`).

## 2. Ámbito y límites
Escritura: `backend/app/domain/evals.py`, `backend/app/modules/evals/**`, `tests/evals/**`, `reports/implementation/F03/F03-T03-developer.md` y evidencias. Prohibido: `frontend/**`, `backend/app/main.py`, contratos congelados, `STATE.md`, `tasks.md`, Git push, `%TEMP%`, rutas absolutas, LLM reales, Docker.

## 3. TDD y verificación
RED→GREEN→REFACTOR con evidencia `F03-T03-*.txt`; incluir la **salida real de una corrida evals**. Desglose aritmético `CA-06 = N ≥ 8`, `CA-07 = M ≥ 6`. P4 en stack traces; `check-hygiene = 0` tras cada evidencia. Checks: ruff, mypy --strict, pytest completo con contract guard, uv audit. Reporte `F03-T03-developer.md`; Tester independiente dictamina.
