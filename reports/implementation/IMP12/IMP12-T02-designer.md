# IMP12-T02 — Designer · Pase A (pulido impeccable, «Revisar»/aceptar todo y sin puntuación)

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T02` (Pase A) · **Rol:** `designer` · **Fecha:** `2026-12-05`
- **Base Git:** `e1bfcd3` (sin commit ni push)
- **Alcance ejecutado:** `CA-01` (Claro y Oscuro), `CA-03` (parte UI) y `CA-06`, con TDD RED → GREEN en `tests/frontend/`.
- **Fuera de alcance (intacto por Designer):** `backend/`, contratos OpenAPI/`schema.ts`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias, commit/push.
- **Estado:** `DONE` (Pase A). **Pase B queda pendiente** (picker nativo, export de seleccionados y edición masiva dependen de `IMP12-T01`).
- **P4 = 0** · 0 `git push` (`G-12`) · `temporary/` intacto (`G-11`).

## 1. Skill `impeccable`: modo y engine

| Campo | Valor |
|---|---|
| Modos aplicados | `audit` → `harden` → `polish` sobre `frontend/src/styles.css` y las vistas de Inicio, Biblioteca, Búsqueda, Visor, Revisión de lote, Evals, Configuración, Equipo y Login |
| `engine-probe` | **no disponible** — `.agents/skills/impeccable/scripts/impeccable.cmd engine-probe` devuelve `engine 0.1.5 no disponible` (exit 127); no se instaló ni descargó nada |
| Procedimiento | Manual: revisión de contrato visual aprobado (Dirección A Navy), inventario de tokens, cálculo WCAG reproducible, corrección y repetición de verificaciones afectadas |
| Cobertura no ejecutada | Detector automático (engine ausente); `critique` corresponde al Auditor, no al Designer |
| Límite de autoridad | La autoauditoría no aprueba la tarea: el dictamen es de Tester/Auditor en `IMP12-T03` |

Se conserva la dirección visual aprobada: Navy, `Lexend`/`Source Sans 3`, superficies planas, **cero gradientes**, mismos layout y navegación. No hubo rediseño material.

## 2. CA-01 — Pulido profesional integral (Claro y Oscuro)

### 2.1 Sistema de tokens (`frontend/src/styles.css`)

| Token | Claro | Oscuro | Uso |
|---|---|---|---|
| `--color-border` | `#CBD5E1` | `#33465F` | Divisores y separación de superficies (antes `#E2E8F0`/`#253449`, casi invisibles) |
| `--color-border-strong` | `#94A3B8` | `#3E5575` | Contenedores remarcados, «Límites del lote» |
| `--color-control-border` | `#64748B` | `#64748B` | **Borde obligatorio de controles** |
| `--color-control-border-hover` | `#475569` | `#94A3B8` | Hover de controles |
| `--color-control-surface` | `#FFFFFF` | `#0E1828` | Fondo propio de `input`/`select`/`textarea` |
| `--color-focus-ring` | `#0369A1` | `#38BDF8` | Anillo `:focus-visible` de formularios |
| `--color-tint` | `#F1F5F9` | `#16233A` | Fondo tintado de bloques informativos |
| `--shadow-raised` | sombra slate 6 % | sombra negra 45 % | Elevación plana de tarjetas/diálogos (sin gradientes) |

### 2.2 Contraste verificado (evidencia reproducible)

Motor WCAG 2.1 `(L1+0.05)/(L2+0.05)`; fuente `styles.css`; reproducible con `tests/frontend/imp12-t02-contrast.test.ts` y volcado en `evidence/IMP12-T02-contrast.txt`. Resultado: **0 pares obligatorios incumplidos**.

| Tema | Par | Ratio | Mínimo |
|---|---|---|---|
| Claro | `control-border` / superficie | **4.76:1** | 3:1 |
| Claro | `control-border` / fondo de página | **4.55:1** | 3:1 |
| Claro | `control-border-hover` / superficie | **7.58:1** | 4.5:1 |
| Claro | `focus-ring` / superficie | **5.93:1** | 3:1 |
| Claro | texto / tinte «Límites» | **16.30:1** | 4.5:1 |
| Claro | texto secundario / tinte «Límites» | **6.92:1** | 4.5:1 |
| Claro | acento (regreso) / superficie | **5.93:1** | 3:1 |
| Oscuro | `control-border` / superficie | **3.59:1** | 3:1 |
| Oscuro | `control-border` / fondo de página | **3.93:1** | 3:1 |
| Oscuro | `control-border-hover` / superficie | **6.66:1** | 4.5:1 |
| Oscuro | `focus-ring` / superficie | **7.97:1** | 3:1 |
| Oscuro | texto / tinte «Límites» | **14.35:1** | 4.5:1 |
| Oscuro | texto secundario / tinte «Límites» | **7.63:1** | 4.5:1 |
| Oscuro | acento (regreso) / superficie | **7.97:1** | 3:1 |

`--color-border-strong` (2.56:1 claro / 2.25:1 oscuro) separa superficies y no es borde de control; queda fuera del mínimo 3:1 por diseño y se documenta para no confundirlo con un control.

### 2.3 Correcciones aplicadas

- **Botones secundarios** (`.button-secondary`, paginación, `−`/`+`/`Restablecer`, segmentados, selector de página, pestañas del visor y de Configuración, `Importar carpeta`, `Exportar a Excel`, `Seleccionar carpeta`, `Cancelar`, `Revisar`, `Volver a cargar`, `Eliminar`): borde de control visible, hover con borde reforzado y fondo `--color-muted`, `:active` con tinte; `:focus-visible` global conservado.
- **Controles del shell**: menú móvil, switch de tema, selector de idioma y bloque de usuario pasan de `--color-border` a `--color-control-border`.
- **Formularios** (`.field input/select/textarea`, `.items-table input/textarea/.item-description`): borde de control, superficie propia y `:focus-visible` con `outline: 2px solid var(--color-focus-ring)` + `border-color` del anillo (Visor, Búsqueda, Configuración y Login).
- **«Límites del lote»** (`ImportFolderDialog`): regla `.import-limits` nueva — fondo `--color-tint`, borde completo `--color-border-strong`, acento lateral `4px solid var(--color-accent)`, título en `Lexend`, texto 13 px legible (≥6.9:1).
- **Superficies**: `.panel` y `.table-scroll` con borde más definido; tarjetas y diálogos con `--shadow-raised`; cabeceras de tabla `12px` mayúsculas con `letter-spacing`; hover de fila con `--color-tint` (Inicio, Biblioteca, Evals, Equipo).
- **Jerarquía**: `h1` con `letter-spacing` negativo y `text-wrap: balance`; subtítulos limitados a `72ch`; `.import-review-footer-actions` separa el pie del listado con un divisor.
- **«← Volver a Biblioteca» remarcado** con la clase `.button-back` (borde y texto de acento, hover con `accent-soft`) en Revisión de lote (arriba/abajo) y Visor (cabecera/pie).

### 2.4 Temas y viewports

- Capturas reales renderizadas con Vite + Chromium (Playwright headless) sobre API mockeada sintética: **Claro y Oscuro** en **1440×900** y **360×800**.
- Medición de overflow en cada captura (`scrollWidth ≤ innerWidth`): **0 overflow** en las 18 capturas (`evidence/IMP12-T02-ui-probe.txt`).
- **0 `pageerror`** durante las capturas.

| Pantalla | Claro | Oscuro |
|---|---|---|
| Login | 1440, 360 | 1440, 360 |
| Inicio | 1440 | 1440 |
| Biblioteca | 1440, 360 | 1440, 360 |
| Diálogo «Importar carpeta» | 1440 | 1440 |
| Revisión de lote | 1440, 360 | 1440, 360 |
| Búsqueda (resultados) | 1440 | 1440 |

Evidencias: `evidence/IMP12-T02-ui-<pantalla>-<tema>-<viewport>.png` (18 archivos, datos 100 % sintéticos).

## 3. CA-03 — «Revisar», aceptar todo el lote y regreso visible

### `ImportReviewView.tsx` (`/import-review`)

- `view.importReview.button.viewFull`: **«Ver completo» → «Revisar»** (ES) / **«Review»** (EN); el `aria-label` por fila queda `Revisar <archivo>`.
- `view.importReview.button.saveBatch`: **«Guardar lote» → «Aceptar y guardar todo el lote»** / **«Accept & save all»**.
  - Se renderiza **dos veces** con la **misma** función (`renderAcceptAll`) y el **mismo** `disabled`: lote vacío, `confirmBatch.isPending`, `duplicatesChecking`, duplicados sin decisión o sin `document_ids`.
  - Arriba: `data-testid="import-accept-all-top"` dentro de `.import-review-summary-actions`.
  - Abajo: `data-testid="import-accept-all-bottom"` en el `<nav aria-label="Acciones del lote">`.
  - Un único aviso `import-save-blocked` informa los duplicados pendientes y bloquea ambas acciones.
  - La etiqueta antigua «Guardar lote» no existe en la UI ni en las claves i18n.
- **«← Volver a Biblioteca»** (`view.importReview.backToLibraryArrow`) visible y remarcado arriba (`import-back-to-library-top`) y abajo (`import-back-to-library-bottom`), ambos con `.button-back`.

### `DocumentView.tsx` / `ReceiptEditor.tsx`

- Cabecera y pie muestran siempre el regreso: `← Volver a Biblioteca` (`viewer.backToLibraryArrow`) en uso individual y **`← Volver a Revisión de lote`** (`viewer.backToBatchReviewArrow`) cuando `?from=import-review`; ambos con `.button-back`.
- Se conserva el regreso contextual al lote (incluido el diálogo de cambios sin guardar); el pie ya no depende de `backToLibraryKey` para existir.

### i18n

Claves nuevas: `view.importReview.backToLibraryArrow`, `view.importReview.actions`. Valores actualizados: `view.importReview.button.viewFull`, `view.importReview.button.saveBatch`. Paridad ES/EN completa (la suite de i18n lo verifica).

## 4. CA-06 — Sin «Puntuación» en resultados

- `CitationLink.tsx`: se retira la prop `score` y el `<span class="citation-meta">Puntuación: …`; se conserva `Tipo de coincidencia`.
- `ResultCard.tsx`: deja de pasar `score` a `CitationLink`.
- `SearchResult.score` permanece intacto en el DTO (`v1-planned-types.ts`, `schema.ts`) y en Evals; no se tocó contrato ni backend.

## 5. TDD — RED → GREEN

### RED real

`tests/frontend/imp12-t02-pase-a.test.tsx` + `tests/frontend/imp12-t02-contrast.test.ts`, con la UI aún sin cambios:

- **2 archivos · 18 failed | 2 passed (20)**.
- Fallos: tokens ausentes (`--color-control-border`, `--color-focus-ring`, `--color-tint`), reglas `.import-limits`/`.button-back` inexistentes, etiquetas antiguas («Ver completo», «Guardar lote»), ausencia de los `data-testid` de aceptar todo y regreso, y `span.citation-meta` con la puntuación.
- Evidencia: `evidence/IMP12-T02-red.txt`.

### GREEN

- Enfocadas: **2 archivos / 20/20 PASSED** (`evidence/IMP12-T02-green-focused.txt`).
- Suite completa: **62 archivos / 517/517 PASSED** (`evidence/IMP12-T02-green-suite.txt` y `-pnpm.txt`); línea base era 60/497.

### Cobertura nueva

| Archivo | # | Verifica |
|---|---|---|
| `imp12-t02-contrast.test.ts` | 1–5 | Ratios ≥3:1 y ≥4.5:1 de control/hover/foco/tinte en ambos temas; el borde decorativo ya no es el de control |
| | 6–9 | `button-secondary` + hover, inputs/`:focus-visible`, `.import-limits` (tinte + borde + acento) y `.button-back` |
| | 10 | Cero gradientes |
| `imp12-t02-pase-a.test.tsx` | 1–2 | «Revisar»/«Review» por fila; sin «Ver completo», «Guardar lote», «View full» ni «Save batch» |
| | 3 | Dos acciones de aceptar todo con `data-testid` distintos, mismo handler y mismo bloqueo |
| | 4 | La acción inferior confirma todos los `document_ids` |
| | 5 | Bloqueo por duplicados anuncia una vez y deshabilita ambas |
| | 6 | «← Volver a Biblioteca» arriba/abajo con `.button-back` y navegación |
| | 7–8 | Visor con regreso al lote / a Biblioteca en cabecera y pie |
| | 9–10 | `CitationLink` y `ResultCard` no muestran puntuación |

### Pruebas existentes actualizadas (sin debilitar aserciones)

`imp3-t02`, `imp4-t03-designer`, `imp4-t05-fix-lote`, `imp5-t03-lote`, `imp6-t02-ui`, `imp7-t02-ui`, `imp7-t03-replace-guard` e `imp11-t01-single-save`: etiquetas nuevas, conteo de 2 acciones de aceptar todo y 2 regresos, y `button-back` en el visor. Se conservan todas las garantías previas (bloqueo por duplicados, `replace_pairs`, limpieza del lote, `keep_draft`, diálogo de cambios sin guardar, navegación).

## 6. Verificación estática

| Check | Resultado | Evidencia |
|---|---|---|
| `pnpm typecheck` | **0** | `IMP12-T02-static.txt` |
| `pnpm lint` | **0** | `IMP12-T02-static.txt` |
| `pnpm test` | **62 archivos / 517/517** | `IMP12-T02-green-suite-pnpm.txt` |
| `pnpm build` | **0** (aviso de chunk > 500 kB preexistente) | `IMP12-T02-static.txt` |
| `check-hygiene.py` | **2 findings externos al Pase A** (ver §7) | `IMP12-T02-hygiene.txt` |

## 7. Higiene (`P4 = 0`)

- `uv run --project backend python tools/scripts/check-hygiene.py` → 2 findings, **ninguno en archivos del Pase A**:
  1. `backend/app/modules/ingestion/routes.py: host path` — archivo modificado por el backend paralelo de `IMP12-T01` (fuera de mi alcance).
  2. `reports/implementation/IMP12/IMP12-T02-task.md: host path` — falso positivo del detector sobre las rutas de API `POST system/pick-folder` y `POST receipts/bulk-update` en el paquete de tarea (artefacto del Architect, no modificado).
- **Escaneo acotado** a los 18 archivos del Pase A (fuente, pruebas, contrato de UI y este reporte): **0 findings**.
- Evidencias redactadas con `<PROJECT_ROOT>` / rutas relativas; capturas sin rutas; 0 datos reales (API y comprobantes sintéticos).

## 8. Archivos tocados (Designer · Pase A)

- `frontend/src/styles.css`
- `frontend/src/features/library/ImportReviewView.tsx`
- `frontend/src/features/library/importWorkflow.ts` y `frontend/src/features/library/importReviewBatch.ts` (solo comentarios: nombre de la acción nueva)
- `frontend/src/features/viewer/DocumentView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/features/search/components/CitationLink.tsx`
- `frontend/src/features/search/components/ResultCard.tsx`
- `frontend/src/shared/i18n/dictionaries.ts`
- `docs/architecture/04-api-and-component-contract.md` (§14, documentación de UI)
- `tests/frontend/imp12-t02-contrast.test.ts` (nuevo)
- `tests/frontend/imp12-t02-pase-a.test.tsx` (nuevo)
- `tests/frontend/imp3-t02.test.tsx`, `imp4-t03-designer.test.tsx`, `imp4-t05-fix-lote.test.tsx`, `imp5-t03-lote.test.tsx`, `imp6-t02-ui.test.tsx`, `imp7-t02-ui.test.tsx`, `imp7-t03-replace-guard.test.tsx`, `imp11-t01-single-save.test.tsx` (etiquetas y conteos)
- `reports/implementation/IMP12/IMP12-T02-designer.md` y `reports/implementation/IMP12/evidence/IMP12-T02-*`

## 9. Residuales y handoff

1. **Pase B pendiente por diseño:** picker nativo (`CA-02`), export de seleccionados (`CA-04`) y edición masiva (`CA-05`) no se implementaron; dependen de los contratos reales de `IMP12-T01`. Incluye su TDD, estados de carga/error del modal y i18n.
2. **`tests/e2e/battery.py` (prohibido en esta tarea) sigue usando «Ver completo» y «Guardar lote»** (`_VIEW_FULL_NAME`, `_SAVE_BATCH_NAME`) y espera un único botón de guardado. `IMP12-T03` debe actualizar los selectores al nuevo copy (`Revisar`, `Aceptar y guardar todo el lote`, `import-accept-all-*`) antes del Gate E2E; de lo contrario esos escenarios fallarán por etiqueta, no por producto.
3. **Hygiene global ≠ 0 por artefactos externos** (§7): corresponde a Architect/Developer del backend corregir `routes.py`, y al Architect ajustar el texto del paquete de tarea para que el gate de cierre vuelva a 0. El escaneo acotado del Pase A es 0.
4. **Claves sin consumidor:** `viewer.backToLibrary` y `search.score` quedan definidas en ES/EN (paridad intacta); la UI ya no las usa. Se retiran o reutilizan en `Pase B`/`P-05b` si aplica.
5. **Motor `impeccable` no disponible:** la verificación visual es manual + pruebas deterministas de tokens; no se instaló el binario (requiere autorización explícita).
6. **Capturas con API mockeada sintética:** demuestran el aspecto real de la UI (CSS y componentes reales) sin backend vivo ni datos reales; la captura con datos reales y el barrido E2E corresponden a `IMP12-T03`.
7. **No me auto-apruebo:** la conformidad de `CA-01`/`CA-03`(UI)/`CA-06` queda a cargo del Tester independiente y del Auditor.
