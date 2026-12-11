# IMP17-T02 — Cierre del Architect — Login, modal, sticky, bulk y «Ver todos»

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T02` · **Riesgo:** 2
- **Base:** `05abd03` · **Commits:** `08579df`, loop `0a698dc` · **Fecha:** `2026-12-11` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-01/02:** Login centrado en una pantalla, sin scroll vertical a 1440×900 y 1366×768; hero acotado (`clamp(190px,34vh,290px)`, `object-fit: contain`) y copy ES/EN exacto sin «buscables» ni viñetas; 360 en una columna.
- **CA-03:** modal «Importar carpeta» `min(680px, 92vw)`, sin scroll interno en 1440/1366; responsive 360.
- **CA-04:** columna izquierda del visor `sticky` solo en escritorio (offset `calc(64px + 1rem)` por el topbar), con scroll interno; zoom 50–300 y drag-to-pan intactos; móvil estático.
- **CA-05:** tras éxito de «Editar en lote» no se renderiza «Aplicar»; solo resumen + `Cerrar`; error/éxito excluyentes.
- **CA-06 UI:** selector `10/25/50/Todos` (Biblioteca) y `20/50/Todos` (Búsqueda); «Todos» carga 1000 con scroll y paginación oculta; selección/export/edición/borrado sobre todo lo filtrado. Export seleccionado usa **POST** (loop M01-R).
- **TDD:** frontend **670/670** (83 suites); `typecheck`/`lint`/`build` 0; capturas 1440/1366/360 y visor sticky; higiene 0.

## Residuales (`P-05b`)
- `I01` sticky con offset real por topbar; `I05` Login 360 conserva scroll vertical de apilado (permitido); INFO de `git diff --check`.
- `pnpm audit` LOW `minimatch` (dev).

- Architect: `architect` (OpenCode Harness) · `2026-12-11`
