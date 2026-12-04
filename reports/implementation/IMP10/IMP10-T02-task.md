# IMP10-T02 — Encargo (Frontend: zoom, Editado/confirmar, Re-extraer y selección múltiple)

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T02` · **Riesgo:** 2
- **Base:** cierre de `IMP10-T01` · **Fecha:** `2026-12-03` · **P4 = 0** · Sin push.

## Alcance (frontend, TDD Vitest + E2E)
- **CA-01:** zoom en la pestaña Imagen (`-` 25 % mín 50 %, indicador, `+` 25 % máx 300 %, reset 100 %), scroll interno sin overflow global, reset al cambiar documento/página, a11y ES/EN.
- **CA-02:** badge `Editado`/`Edited` y contador `Editados: N` en `/import-review`; desde `?from=import-review`, `Guardar en el lote` (`keep_draft=true` → vuelve y marca) y `Guardar y confirmar` (`keep_draft=false` → confirma, retira del lote en `sessionStorage` y vuelve a `/import-review` o `/library` si era el último).
- **CA-03:** progreso vivo en `Re-extraer datos` (`progress` 10→92→100, texto `role=status` sin duplicado, botón deshabilitado, confirmación/error al final).
- **CA-05 UI:** checklists y barra de acciones en Biblioteca (seleccionar todos, contador, eliminar seleccionados con confirmación, limpiar, checkbox deshabilitado para `can_delete=false`) y Búsqueda (checklist por tarjeta, seleccionar todos, contador, `Ver seleccionados` conservando la búsqueda, eliminar solo `can_delete`, limpiar). ES/EN, teclado, Claro/Oscuro, 0 overflow 1440/360.
- **E2E:** cobertura real de `CA-01..CA-05` y regresión completa.

## Entregables
- Reportes `IMP10-T02-{developer,designer}.md` (puede dividirse en API layer, visor y selección) y evidencias `IMP10-T02-*`.
- Commits locales ordenados, sin push.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
