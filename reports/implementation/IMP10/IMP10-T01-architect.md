# IMP10-T01 — Cierre del Architect — Backend: parser, bulk-delete y can_delete

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T01` · **Riesgo:** 3
- **HEAD:** `4cd96bc` (+ loop `a965cdf`) · **Base:** `d01c995` · **Fecha:** `2026-12-03` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-04:** `_issuer_name` mantiene la etiqueta explícita y, sin ella, busca hacia atrás desde el `RUC:` del emisor; prioriza sufijo societario y, si no, la candidata válida más cercana, con exclusiones de etiquetas/tablas/totales/direcciones/títulos/ruido. Tras el loop A01 también rechaza direcciones sin prefijo (dígitos o coma sin sufijo). Escaneo descendente solo como fallback. 10 pruebas sintéticas.
- **CA-05 backend:** `POST /api/v1/documents/bulk-delete` con cookie/CSRF, 1..200, dedup, RBAC por documento (`403` conceptual vía `forbidden_ids`), `not_found_ids`, cascada + archivo físico tolerante; commit único con rollback. Tras el loop A02 el barrido de archivos continúa ante errores inesperados sin dejar huérfanos silenciosos.
- **`SearchResult.can_delete`:** calculado en servidor con el mismo RBAC; documento ausente → false para `user`.
- **Contratos:** 36 operaciones, 0 drift, guardia 4/4, `operationId` únicos.
- **Calidad:** 20 pruebas nuevas; backend **718+718**; `ruff`/`mypy --strict` 0; `uv audit` 0; higiene 0.

## Residuales (diferidos a `P-05b`, sin `G-10`)
- `A04` fail-open de `can_delete` opcional; `A02` archivos huérfanos si el proceso cae entre commit y borrado (barrido en `P-05b`).
- Verificación PostgreSQL del nuevo endpoint en CI.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
