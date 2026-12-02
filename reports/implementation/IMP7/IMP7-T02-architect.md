# IMP7-T02 — Cierre del Architect — Frontend: modal, progreso, duplicados y regreso al lote

- **Bloque:** `P-05-IMP7` · **Tarea:** `IMP7-T02` · **Riesgo:** 2
- **HEAD de producto:** `9fbccaa` (API `5807afa`, UI `0f58fc6`, `keep_draft` `8240d30`, `flushSync` `4faa4b8`, integridad del reemplazo `9fbccaa`) · **Base:** `f3598a6` · **Fecha:** `2026-12-02` · **P4 = 0**
- **Dictamen:** **`PASSED`** (frontend de `CA-01`..`CA-04`)

## Resultado
- **CA-01:** dos orígenes (`Seleccionar archivos` y `Seleccionar carpeta` con nota de permiso), resumen previo con origen/soportados/ignorados y límites 200/50 MB/512 MB, subcarpetas solo para carpeta y ruta manual conservada.
- **CA-02:** `useImportBatchSequential` sube un archivo por petición, agrega el resumen y tolera fallos intermedios; `<progress value/max/aria-valuenow>` con texto vivo ES/EN y 100 % **pintado** antes de navegar (`flushSync` + frame).
- **CA-03:** detección al montar/volver/recargar/eliminar; badge, detalle, tres acciones (`Cargar nuevamente`, `Reemplazar anterior`, `Eliminar del lote`), `aria-pressed`, motivo por permiso/objetivo reservado/solo lote, bloqueo de `Guardar lote` (singular/plural) y `replace_pairs` deduplicados.
- **CA-04:** `Ver completo` → `?from=import-review`; cabecera y pie «Volver a Revisión de lote»; `Guardar` hace PATCH con `keep_draft=true` (sigue `draft`) y vuelve; `Eliminar` vuelve al lote; diálogo de cambios sin guardar; flujo normal intacto.
- Corrección de causa raíz en backend: `ReceiptPatchRequest.keep_draft` opcional (retrocompatible) para no confirmar el borrador antes de tiempo.
- **373/373** frontend (45 archivos); `typecheck`/`lint`/`build` 0; contratos 0 drift/guardia 4/4; higiene 0.

## Residuales (diferidos a `P-05b`, sin `G-10`)
- `A04` fail-open si falla la consulta de duplicados (se conserva la última foto y no se inventan duplicados).
- `A08` un fallo de red tras procesar un archivo puede dejar un borrador huérfano; barrido/registro en `P-05b`.
- `A10` normalización SQL `trim()` vs `.strip()` para tabuladores/saltos.

## Handoff
`IMP7-T03` valida en vivo, audita y cierra el bloque.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
