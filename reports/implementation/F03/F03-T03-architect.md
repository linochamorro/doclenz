# F03-T03 — Cierre del Architect

- **Fase / tarea:** `F03` / `F03-T03` · **Riesgo:** 2 · **Estado:** `PASSED` · **Fecha:** `2026-11-22`
- **Criterios:** `CA-06 PASSED` (21 ≥ 8), `CA-07 PASSED` (10 ≥ 6)
- **Tester independiente:** `reports/implementation/F03/F03-T03-tester.md`

## 1. Revisión de Architect
- `backend/app/domain/evals.py`: CER/WER con Levenshtein sobre caracteres y tokens `\w+`, precisión/recall/F1 de campos, Recall@K, MRR y exactitud de citas reutilizando `app.domain.citations`. Sin dependencias de FastAPI/SQLAlchemy.
- `backend/app/modules/evals/routes.py`: lectura con `current_user` (`admin|user`) y `POST /runs` con `require_admin` (403 a `user`), `201` en creación. Persistencia real en `eval_runs`/`eval_case_results`.
- Corrida real documentada: 18 casos, `ocr_cer=0`, `ocr_wer=0`, `extraction_accuracy=0.880952`, `recall_at_k=0.95`, `mrr=1.0`, `citation_accuracy=0.633333`.

## 2. Aritmética y escrutinio del Tester
Re-collect propio: 31 pruebas = **CA-06 21 ≥ 8** (11 métricas + 10 harness) y **CA-07 10 ≥ 6**. Unit+integration 275/3 skipped/0; evals 31/0; contract guard 4/4; ruff 0; mypy --strict 0 (64 archivos); uv audit 0; higiene 0; teardown 0.
- `citation_accuracy=0.633333` verificado caso por caso contra 12 chunks reales: 5/5 citas válidas aceptadas y 3/3 manipuladas rechazadas, sin desajustes con el ground truth. No es un bug.
- CER/WER con trazabilidad real `render_text_image()` → `LocalOcrAdapter` → RapidOCR/PP-OCRv6 verificado por hash, **0 mocks** en `tests/evals/`; corrida reproducible con huella registrada.

## 3. Incidencia resuelta (registrada por Developer)
SQLAlchemy insertaba los casos antes que la corrida por el `server_default ... RETURNING` de `eval_runs.created_at`; corregido con `flush()` explícito del padre. Documentada con 7 campos en `F03-T03-developer.md`, sin regresión.

## 4. Commit de cierre
Commit local de `F03-T03` con corpus, harness, API, reportes y evidencias, con `check-hygiene = 0` verificado antes del commit, sin push.

**Siguiente:** `F03-T04` — adaptadores `LlmProviderPort` con `httpx.MockTransport` (CA-08 ≥12), auditoría de privacidad (CA-09) y DoD de fase (CA-10).
