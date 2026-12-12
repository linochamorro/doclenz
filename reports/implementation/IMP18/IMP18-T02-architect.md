# IMP18-T02 — Cierre del Architect — Pestañas, modal y contador

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T02` · **Riesgo:** 2
- **Base:** `c0f21e0` · **Commits:** `4262ad0`, loop `a3a41f0` · **Fecha:** `2026-12-11` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01:** `.viewer-tabs` y `.viewer-zoom` con `flex-shrink: 0; min-height: 2.5rem` y botones `inline-flex` centrados; solo el contenedor de imagen absorbe el espacio con scroll interno. A 100/125/200/300 % las pestañas y la barra de zoom siguen visibles en 1440/1366/360, Claro/Oscuro; zoom y pan intactos.
- **CA-02:** modal `min(760px, 94vw)` con grilla de 2 columnas; sin scroll vertical en normal, seleccionado e **importando** a 1366×768/1440×900; 360 en una columna.
- **CA-04:** contador junto a «Filtrar por tipo» (`Mostrando N comprobantes` / `Mostrando X de Y`, singular) con `aria-live`; se actualiza al filtrar, cambiar tamaño, borrar y refrescar.
- **Loop M01:** la página se acota a `totalPages` (`currentPage` en consulta/paginación); tras borrar la última fila de la página 2 vuelve a la página válida con filas y contador correctos.
- **Loop L03:** si la limpieza del preventivo falla, `SystemTab` muestra un aviso de preventivo interno y nunca el nombre `.pre-restore-*` como respaldo descargable.
- **TDD:** frontend **684/684** (84 suites); `typecheck`/`lint`/`build` 0; higiene 0; capturas Claro/Oscuro 1440/1366/360.

## Residuales (`P-05b`)
- INFO: Login 360 conserva scroll vertical de apilado (permitido); líneas EOF/`git diff --check`.
- `pnpm audit` LOW `minimatch` (dev).

- Architect: `architect` (OpenCode Harness) · `2026-12-11`
