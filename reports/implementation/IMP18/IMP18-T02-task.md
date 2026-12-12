# IMP18-T02 — Frontend: pestañas intactas, modal 2 columnas y contador

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T02` · **Riesgo:** 2
- **Base:** `c0f21e0` · **Fecha:** `2026-12-11` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/`.
- **Skill:** `.agents/skills/impeccable/` para layout.

## 1. CA-01 pestañas del visor (`DocumentView.tsx` + `styles.css`)
- En `.viewer-tabs` y `.viewer-zoom`: `flex-shrink: 0; min-height: 2.5rem;`; botones de pestaña `display: inline-flex; align-items: center; justify-content: center; line-height: 1.2;`.
- Solo el contenedor de imagen (`viewer-image-stage`/equivalente) recibe `flex: 1 1 auto; min-height: 0; overflow: auto` (conserva zoom 50–300 y drag-to-pan). Verifica a 100/125/200/300 % que «Imagen»/«Texto OCR» y la barra de zoom siguen visibles, 1440×900 y 360×800, Claro/Oscuro.

## 2. CA-02 modal sin scroll en importación (`ImportFolderDialog.tsx` + `styles.css`)
- Escritorio `width: min(760px, 94vw)`; grilla de 2 columnas (límites + selección/resumen/progreso) y espaciado compacto para que **todo el modal, incluido «Importando...» + barra + botones**, quepa sin scroll vertical en 1366×768 y 1440×900. 360×800 en 1 columna limpia. Conserva picker/fallback y estados.

## 3. CA-04 contador en Biblioteca (`LibraryView.tsx` + i18n)
- Junto a «Filtrar por tipo», mostrar «Mostrando {total} comprobantes» (todos caben) o «Mostrando {shown} de {total}» (paginado), singular `1 comprobante`; EN equivalentes (`Showing …`). Actualiza al filtrar, cambiar `Comprobantes por vista`, borrar o refrescar; `aria-live="polite"`. Responsive 360 sin overflow.

## 4. TDD y verificación
- RED→GREEN en `tests/frontend/` para tabs a 300 %, modal sin scroll (clase/estructura) y contador en sus tres estados; actualiza pruebas sin debilitar.
- `pnpm typecheck/lint/test/build` 0, `check-hygiene.py = 0`; capturas Claro/Oscuro 1440/1366/360 del visor con zoom, modal importando y contador.
- Reporte `reports/implementation/IMP18/IMP18-T02-designer.md` + evidencias `IMP18-T02-*`. Sin commit/push.

## Prohibiciones
`backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-11`
