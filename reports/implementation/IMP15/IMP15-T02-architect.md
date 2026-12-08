# IMP15-T02 — Cierre del Architect — Duplicados sin redundancia y fechas sin calendario

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T02` · **Riesgo:** 2
- **Base:** `77d88a7` · **Commit:** `627decf` · **Fecha:** `2026-12-07` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01:** la alerta `Posible duplicado` queda solo con `Conservar ambos` y `Reemplazar anterior` (deshabilitado con motivo por `can_replace`); se retiraron `Cargar nuevamente` y `Eliminar del lote`, y su clave i18n. La fila conserva `Volver a cargar` y `Eliminar` (descarta el borrador). `Aceptar y guardar todo el lote` permanece bloqueado hasta decidir/eliminar cada duplicado y se desbloquea con cualquiera de ambas acciones.
- **CA-02:** `Fecha de emisión` y `Vencimiento` son `<input type="text" inputMode="numeric" placeholder="AAAA-MM-DD">` sin icono nativo; ancho suficiente para `2026-05-22`; validación estricta de fecha real (`2026-02-30`, `2026-13-01`, parciales rechazadas) con error accesible y sin PATCH; vacío → `null`; PATCH ISO.
- **TDD:** RED 8/10 → GREEN; frontend **600/600** (75 archivos); `typecheck`/`lint`/`build` 0; capturas Claro/Oscuro 1440/360; higiene 0.

## Residuales (`P-05b`)
- `I01` INFO: `inputMode="numeric"` puede dificultar el guion en teclados móviles.
- `I07` INFO: los filtros de búsqueda conservan `type="date"` (fuera de alcance).

- Architect: `architect` (OpenCode Harness) · `2026-12-07`
