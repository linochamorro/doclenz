# IMP17-T01 — Backend: filtro de fechas COALESCE, sync document_date y page_size 1000

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T01` · **Riesgo:** 3
- **Base:** `05abd03` · **Fecha:** `2026-12-10` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/` (ni `Remove-Item` sobre él).
- **Paquete:** `docs/sdd/packages/P-05-IMP17-ux-polish-sticky-viewer-view-all-date-filter.md`

## 1. CA-07 filtro de fechas
- En `backend/app/modules/search/service.py`:
  - `_LEXICAL_SQL` y `_SUMMARY_RECALL_SQL` deben exponer como `document_date` el valor **`COALESCE(r.issue_date, d.document_date)`** (mantén el resto de columnas/orden).
  - `_semantic_candidates` debe construir `RetrievalCandidate.document_date` con `receipt.issue_date` si existe, si no `document.document_date`.
  - `_filter_only_candidates` debe filtrar `date_eq/date_from/date_to` sobre `COALESCE(Receipt.issue_date, Document.document_date)` (SQLAlchemy `func.coalesce`).
- En `backend/app/modules/receipts/service.py`: garantizar que **todos** los caminos de edición/reextracción/ingesta sincronizan `document.document_date = receipt.issue_date` (revisa update/reextract y el flujo de ingesta; si falta alguno, añádelo).
- TDD: comprobante con `document_date=None` o desfasado y `receipt.issue_date=2026-06-16` aparece con texto + rango `2026-01-01..2026-07-31` en modos léxico, semántico e híbrido; editar `issue_date` actualiza `document_date`; filtros `date_eq` coherentes.

## 2. CA-06 backend page_size
- Subir el tope de `page_size` de 200 a **1000** en `GET /api/v1/documents` (`ingestion/routes.py`), `POST /api/v1/search` (`search/schemas.py`) y la validación de dominio (`domain/search.py` `MAX_PAGE_SIZE`/mensaje). Mantener defaults actuales (50/20) y rechazar >1000.
- Regenerar `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y manifiesto: 0 drift, guardia 4/4, `operationId` únicos.
- TDD: 1000 aceptado; 1001 → 422; defaults sin cambio.

## 3. Verificación
- Backend canónico e invertido, `ruff`, `mypy --strict`, contratos, `check-hygiene.py = 0`.
- Reporte `reports/implementation/IMP17/IMP17-T01-developer.md` + evidencias `IMP17-T01-*`. Sin commit/push.

## Prohibiciones
`frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; Docker; LLM; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-10`
