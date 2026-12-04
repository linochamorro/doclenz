# IMP10-T02 — Cierre del Architect — Frontend: zoom, Editado/confirmar, Re-extraer y selección

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T02` · **Riesgo:** 2
- **HEAD de producto:** `a965cdf` (API `802ad74`, visor `9cf5e26`, selección `bc40f76`, loops `5a035fa`/`91be2c2`) · **Base:** `4cd96bc` · **Fecha:** `2026-12-03` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01:** barra de zoom `-`/`+`/reset, 50–300 en pasos de 25, indicador `aria-live`, scroll interno sin overflow global, reset al cambiar documento/página y a11y ES/EN.
- **CA-02:** badge `Editado`/`Edited` y contador `Editados: N` desde `is_manually_edited`; desde `?from=import-review`, `Guardar en el lote` (`keep_draft=true`) y `Guardar y confirmar` (`keep_draft=false`, retira del `sessionStorage` y va a `/library` si era el último), con duplicados y «Cambios sin guardar» intactos.
- **CA-03:** Re-extraer con `<progress>` 10→92→100, botón deshabilitado y una sola etiqueta viva; confirmación persistente tras el refetch. La causa raíz (el refetch expulsaba de edición) se corrigió en el loop 2 con regresión real.
- **CA-05 UI:** Biblioteca con checkboxes, maestro/indeterminado, RBAC deshabilitado con motivo, contador, eliminar/limpiar y diálogo con conteo; Búsqueda con checkboxes, maestro, cola «Ver seleccionados» (sin perder la búsqueda), borrado solo `can_delete`, avisos y dialogo. 360×800/Oscuro/EN sin overflow.
- **Calidad:** 469/469 frontend; `typecheck`/`lint`/`build` 0; E2E **71/71**; higiene 0.

## Residuales (diferidos a `P-05b`, sin `G-10`)
- `A05` resumen del lote inconsistente al confirmar el último; `A06` maestro sin filas eliminables/`indeterminate`; `A07` pluralización ES/EN; `A09` formato y clave i18n sin uso.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
