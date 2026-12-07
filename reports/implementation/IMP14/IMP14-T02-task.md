# IMP14-T02 — Frontend: sin Consulta, Evals claro, respaldo/advertencia de restore

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T02` · **Riesgo:** 2
- **Base:** `9890183` · **Fecha:** `2026-12-07` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/`.
- **Skill:** `.agents/skills/impeccable/` para el acabado de advertencia y tarjetas.

## Pase A (paralelo al backend)
1. **CA-01 retirar «Consulta / Preguntar»:** eliminar `QueryPanel` de `SearchView.tsx` (import y render). Mantener intactas búsqueda, filtros, selección, edición en lote, export único y «← Atrás». No tocar `POST /query` ni Evals.
2. **CA-02 Evals claro (ES/EN):**
   - Explicación general: prueba automática con **comprobantes sintéticos**, **no modifica ni usa comprobantes reales**.
   - Cada tarjeta/grupo con descripción clara y dirección: OCR (CER/WER, más bajo mejor), Extracción (más alto mejor), Recuperación (Recall@K/MRR, más alto mejor), Citas (más alto mejor).
   - Historial: ID `AAAAMMDD-XX` en una sola línea (`white-space: nowrap`) y fecha legible `YYYY-MM-DD HH:MM` sin truncar; conserva UUID históricos legibles.
3. **CA-03 UI (textos/diálogo):**
   - Respaldo: aclarar que incluye toda la BD operativa y originales, **sin configuraciones locales**.
   - Recuperación: diálogo de advertencia destacado (alerta visual, no solo texto) que diga que **sobrescribirá la base de datos y comprobantes actuales**, conservará configuraciones locales y creará respaldo preventivo, con pregunta directa y botones exactos **`Cancelar`** y **`Sí, sobrescribir y restaurar`**.
- TDD en `tests/frontend/`: ausencia de Consulta, textos/direcciones de Evals, ID/fecha en historial, textos de respaldo y diálogo con botones exactos; actualizar pruebas existentes sin debilitar.
- `pnpm typecheck/lint/test/build` 0, higiene 0. Capturas Claro/Oscuro 1440/360 de Evals y del diálogo.

## Pase B (tras `IMP14-T01`)
- Ajustar cualquier expectativa de respaldo/restore al comportamiento real (system_settings preservado) y verificar la UI end-to-end de textos; sin cambiar contratos.

## Entregables
`reports/implementation/IMP14/IMP14-T02-designer.md` + evidencias `IMP14-T02-*`. Sin commit/push.

## Prohibiciones
`backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-07`
