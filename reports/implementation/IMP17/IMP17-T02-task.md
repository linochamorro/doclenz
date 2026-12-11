# IMP17-T02 — Frontend: Login 1 pantalla, modal ancho, visor sticky, bulk y «Ver todos»

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T02` · **Riesgo:** 2
- **Base:** `05abd03` · **Fecha:** `2026-12-10` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/`.
- **Skill:** `.agents/skills/impeccable/` para Login y ajustes de layout.

## 1. CA-01/CA-02 Login (`LoginView.tsx` + `styles.css` + i18n)
- Centrar verticalmente ambas columnas (`align-items: center`) en el alto entre topbar/footer; hero `max-height: clamp(190px, 34vh, 290px)` y `object-fit: contain`; compactar espaciados para que **todo el Login quepa sin scroll vertical en 1440×900 y 1366×768**; 360×800 en 1 columna sin overflow, Claro/Oscuro.
- Copy exacto del paquete (ES/EN): eyebrow, titular «Organiza tus boletas y facturas en segundos.» / «Organize your receipts and invoices in seconds.» y subtítulo corto; retirar «buscables» y viñetas largas. Mantener hero/fallback y la tarjeta funcional.

## 2. CA-03 modal carpeta (`ImportFolderDialog.tsx` + `styles.css`)
- Escritorio `width: min(680px, 92vw)`; compactar límites/resumen/progreso/botones para que quepan sin scroll innecesario en 1440×900 y 1366×768; responsive limpio a 360×800. Mantener picker nativo/fallback y flujo.

## 3. CA-04 visor sticky (`DocumentView.tsx` + `styles.css`)
- Solo escritorio 2 columnas: columna izquierda (pestañas, zoom, imagen) `position: sticky; top: 1rem; align-self: start; max-height: calc(100vh - 6rem)` con scroll interno del visor; conservar zoom 50–300 y drag-to-pan. En móvil 1 columna sin sticky.

## 4. CA-05 bulk-edit (`BulkEditDialog.tsx`)
- Cuando `result !== null`, **no renderizar** «Aplicar a seleccionados»; mostrar solo el resumen y el botón primario `Cerrar`. Mantener error/éxito excluyentes.

## 5. CA-06 «Ver todos» (`LibraryView.tsx` + `SearchView.tsx` + i18n)
- Biblioteca: selector `10 / 25 / 50 / Todos` (default 10); Búsqueda: `20 / 50 / Todos` (default 20). En «Todos» pedir `page_size=1000`, mostrar todos en un contenedor con scroll vertical limpio, ocultar paginación cuando no hace falta y permitir seleccionar/exportar/editar en lote sobre todo lo filtrado.
- Mantener filtros, selección, export único, edición en lote y «← Atrás»; a11y del selector; 360/1440 Claro/Oscuro sin overflow.

## 6. TDD y verificación
- RED→GREEN en `tests/frontend/` para Login sin scroll/copy, modal ancho, sticky desktop/no móvil, ocultar Aplicar tras éxito, selectores y `page_size=1000`; actualizar pruebas sin debilitar.
- `pnpm typecheck/lint/test/build` 0, `check-hygiene.py = 0`; capturas Login 1440/1366/360 y visor sticky.
- Reporte `reports/implementation/IMP17/IMP17-T02-designer.md` + evidencias `IMP17-T02-*`. Sin commit/push.

## Prohibiciones
`backend/` (salvo tipos generados), contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-10`
