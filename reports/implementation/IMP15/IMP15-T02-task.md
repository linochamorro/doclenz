# IMP15-T02 — Frontend: duplicados sin botones redundantes y fechas sin calendario

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T02` · **Riesgo:** 2
- **Base:** `77d88a7` · **Fecha:** `2026-12-07` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/`.

## 1. CA-01 duplicados (`ImportReviewView.tsx` + `dictionaries.ts`)
- En la alerta `Posible duplicado`, retirar `Cargar nuevamente` y `Eliminar del lote` (sus claves i18n si quedan sin uso).
- Dejar solo `Conservar ambos` (`Keep both`) y `Reemplazar anterior` (`Replace existing`, respetando `can_replace`/deshabilitado con motivo).
- La fila conserva `Volver a cargar` (reemplaza archivo) y `Eliminar` (descarta el borrador); no duplicar acciones.
- Mantener el bloqueo de `Aceptar y guardar todo el lote` hasta resolver cada duplicado (decisión o eliminación de fila).
- Actualizar pruebas existentes y añadir RED→GREEN de: botones ausentes, decisiones presentes, bloqueo por duplicado sin decisión y desbloqueo tras decidir/eliminar.

## 2. CA-02 fechas (`ReceiptEditor.tsx` + `styles.css`)
- `Fecha de emisión` y `Vencimiento` como `<input type="text" placeholder="AAAA-MM-DD" inputMode="numeric">`, sin icono nativo de calendario; la fecha completa `2026-05-22` debe verse sin superposición en Chrome, Edge, Firefox y Safari (ancho/estilos adecuados).
- Validación estricta cliente de fecha real `YYYY-MM-DD` (rechaza `2026-02-30`, `2026-13-01`, formatos parciales) con error claro; `null` permitido en vencimiento; PATCH envía `YYYY-MM-DD` o `null`.
- Mantener a11y (`label`, `aria-invalid`, `aria-describedby`), i18n ES/EN y 0 overflow 360/1440 en Claro/Oscuro.
- TDD RED→GREEN de placeholder/inputMode/sin `type=date`, validación y payload.

## 3. Verificación
`pnpm typecheck`, `lint`, `test`, `build` 0; `check-hygiene.py = 0`. Capturas Claro/Oscuro 1440/360 de la alerta y de fechas si aportan.
Reporte `reports/implementation/IMP15/IMP15-T02-designer.md` + evidencias `IMP15-T02-*`. Sin commit/push.

## Prohibiciones
`backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-07`
