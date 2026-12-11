# IMP17-T01 — Cierre del Architect — Fechas, sync y page_size 1000

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T01` · **Riesgo:** 3
- **Base:** `05abd03` · **Commits:** `d2ca0a5`, loops `9eeb637` y `0a698dc` · **Fecha:** `2026-12-11` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-07:** `_LEXICAL_SQL`/`_SUMMARY_RECALL_SQL` exponen `COALESCE(r.issue_date, d.document_date)`; `_semantic_candidates` usa `receipt.issue_date` con fallback; `_filter_only_candidates` filtra `date_eq/from/to` con `coalesce`. Sincronización `document.document_date = receipt.issue_date` cubierta en ingesta/edición/reextracción. Un comprobante con `document_date` NULL/desfasado aparece con texto+rango en léxico/semántico/híbrido.
- **CA-06 backend:** `page_size` hasta **1000** en `/documents` y `/search`, defaults 50/20 intactos, >1000 → 422.
- **Loop M01:** export/bulk-update/bulk-delete alineados a **1000**.
- **Loop M01-R:** nuevo **`POST receipts/export.xlsx`** (`ExportSelectionRequest` 1..1000) para evitar el límite de cabeceras del GET con 1000 UUIDs; el GET global sigue intacto.
- **TDD:** 25 pruebas nuevas (19 + 6 + 6); backend **945+945** (+3 skipped); `ruff`/`mypy --strict` (92) 0; contratos 0 drift/guardia 4/4 (43 `operationId`); higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L01` LOW: `/query` conserva `documents.document_date` (sin UI desde IMP14; Evals usan `run_search`).
- `L03` LOW: posible N+1 en `/documents` a 1000 (sin `selectinload`); benchmark pendiente.

- Architect: `architect` (OpenCode Harness) · `2026-12-11`
