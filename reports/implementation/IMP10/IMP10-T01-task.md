# IMP10-T01 — Encargo (Backend: parser de emisor, bulk-delete y can_delete)

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T01` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP10-viewer-zoom-edited-badge-reextract.md`
- **Base:** `d01c995` · **Fecha:** `2026-12-03` · **P4 = 0** · Sin push · Sin borrar `temporary/`.

## Paso 0
Roles y skills verificados; subagentes independientes; gates `G-5`/`G-7`/`G-11`/`G-12` cerrados. Sin `NEEDS_CONTEXT`.

## Alcance
1. **CA-04 — `_issuer_name`:** mantener prioridad de etiqueta explícita; localizar la línea del RUC del emisor en la cabecera y buscar hacia atrás candidatas válidas (sin etiquetas, direcciones, títulos, tablas, totales ni ruido numérico), priorizando sufijos societarios (`S.A.C.`, `S.A.`, `S.R.L.`, `E.I.R.L.`, etc.) o la candidata válida más cercana sobre el RUC; escaneo descendente solo como fallback. Pruebas 100 % sintéticas (logo 2 líneas + eslogan + razón social sobre `RUC:`; razón con `S.A.C.`; sin regresión en fixtures).
2. **CA-05 backend — `POST /api/v1/documents/bulk-delete`:** cookie/CSRF `Origin`, `{document_ids: list[str]}` 1..200, RBAC por documento (admin o propietario), respuesta `{deleted_ids, forbidden_ids, not_found_ids}`; borrado en cascada + archivo físico tolerante a `FileNotFoundError`; jamás borra ajenos. Prueba mixta de IDs propios/ajenos/inexistentes.
3. **CA-05 backend — `SearchResult.can_delete`:** calculado por servidor con el mismo RBAC; enriquecer la respuesta de búsqueda.
4. **Contratos:** regenerar OpenAPI + `schema.ts` + manifest (0 drift, guardia 4/4, `operationId` únicos).

## Entregables
- Código backend + pruebas `tests/unit/`/`tests/integration/`.
- `reports/implementation/IMP10/IMP10-T01-developer.md` + evidencias `IMP10-T01-*`.
- Commit local `feat(IMP10-T01): fix issuer extraction and add bulk delete with can_delete`.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
