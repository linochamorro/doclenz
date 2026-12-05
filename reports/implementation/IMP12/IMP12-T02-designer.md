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

---

# §Pase B — `CA-02`, `CA-04` y `CA-05` (picker nativo, export y edición masiva)

- **Base:** `faad639` (backend `IMP12-T01` cerrado, `aef8a8e`, con contratos generados). Sin commit ni push.
- **Alcance:** `frontend/src` + `tests/frontend/` (+ `docs/architecture/04-api-and-component-contract.md` §15). `backend/`, contratos generados, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md` y `docs/images/` intactos.
- **Estado:** `DONE`. Pase A se conserva íntegro (impeccable, «Revisar», sin puntuación).
- **Skill `impeccable`:** mismo resultado de `engine-probe` (**no disponible**, `0.1.5`, sin instalación); verificación manual + pruebas deterministas.

## B1. TDD RED → GREEN

- **RED real** (pruebas escritas antes del código): **4 archivos · 21 failed | 1 passed (22)**.
  - `endpoints.systemPickFolder is not a function`, `usePickFolder/useFolderPreview/useBulkUpdateReceipts is not a function`.
  - `[data-testid="import-folder-select"]` y `[data-testid="search-bulk-edit"]` inexistentes; falta `selection-export`/`search-selection-export`.
  - Evidencia: `evidence/IMP12-T02-paseb-red.txt`.
- **GREEN focalizado:** **4 archivos / 22/22 PASSED** (`evidence/IMP12-T02-paseb-green-focused.txt`).
- **Suite completa:** **66 archivos / 539/539 PASSED** (`evidence/IMP12-T02-paseb-green-suite.txt`); línea base del Pase A: 62/517 (+4 archivos, +22 pruebas).
- **Regresión detectada y corregida:** `imp6-t02-ui` #20 exigía deshabilitar el export global mientras `exportReceipts.isPending`; se conservó ese contrato sumando el estado local (`exportBusy = exporting !== null || exportReceipts.isPending`), sin debilitar la aserción.
- **Mocks legacy actualizados (sin debilitar aserciones):** 15 archivos que sustituyen el módulo de hooks añadieron `usePickFolder`, `useFolderPreview` y `useBulkUpdateReceipts` con stubs inofensivos; sus aserciones de producto no cambiaron.

## B2. CA-02 — Picker nativo con fallback

- **API/tipos:** `usePickFolder` (`POST system/pick-folder` → `PickFolderResponse`), `useFolderPreview` (`POST documents/import-folder/preview` → `FolderPreviewResponse`), `endpoints.systemPickFolder`, `endpoints.folderPreview`. Tipos reexportados desde el `schema.ts` generado sin tocarlo.
- **Flujo (`ImportFolderDialog`):** `Seleccionar carpeta` intenta primero el picker nativo.
  - `supported:true` + `folder_path`: **no** abre `webkitdirectory`; guarda la ruta en una `ref` y pide preview.
  - `supported:false`, error o excepción: fallback **transparente** al input actual, un solo gesto.
  - **Cancelar:** no cambia nada (ni input ni preview).
- **Preview:** `Carpeta: {nombre}`, soportados/ignorados e issues traducidos; `data-testid="import-native-preview"`, `-name`, `-supported`, `-ignored`; error estable `[data-testid="import-native-error"]` (sin rutas ni `str(exc)`).
- **E2E:** `[data-testid="import-folder-select"]`, `[data-testid="import-folder-picker"]` con `data-picker-source="none|native|input"` e `import-folder-input` permiten forzar/observar el fallback.
- **Recursivo:** con ruta nativa, «Incluir subcarpetas» recalcula el preview (misma `folder_path`, distinto `recursive`).
- **Envío:** «Importar» usa la importación por ruta existente (`onImport`), nunca `import-batch`.
- **Privacidad:** la ruta completa no aparece en el DOM (`expect(document.body.textContent).not.toContain(ruta)`).

## B3. CA-04 — Exportar seleccionados a Excel

- `ExportReceiptsParams.document_ids` + `endpoints.exportReceiptsXlsx` con parámetro **repetido** (`document_ids=a&document_ids=b`); vacío se omite.
- Biblioteca: `[data-testid="selection-export"]` en la barra de selección; envía solo los ids marcados y muestra `Excel descargado: {filename}`.
- Búsqueda: `[data-testid="search-selection-export"]`; envía **solo** resultados con comprobante confirmado (`receipt != null`).
- Estado de descarga (`Exportando seleccionados…`, `aria-busy`) y deshabilitado sin selección o con otra descarga en curso. El export global mantiene su payload sin `document_ids`.

## B4. CA-05 — Edición masiva desde Búsqueda

- `useBulkUpdateReceipts` → `POST receipts/bulk-update`; al confirmar invalida documentos, resumen y **búsquedas activas** (misma consulta y filtros).
- Botón `[data-testid="search-bulk-edit"]` («Editar en lote»/«Bulk edit»).
- `BulkEditDialog` (`role="dialog"`, `aria-modal`, `aria-labelledby`/`describedby`, focus trap, Escape, `tabIndex=-1`):
  - Conteo de seleccionados (`bulk.count`) y aviso RBAC (`bulk.foreignWarning`) cuando hay ajenos.
  - Precarga del **primer** comprobante seleccionado (RUC, razón social, moneda, tipo/doc/nombre del cliente).
  - 9 campos con checkbox `bulk-apply-<campo>` y control `bulk-field-<campo>`; `customer_doc_type` es `select` con los valores del contrato.
  - «Aplicar a seleccionados» (`bulk-apply`) envía **solo** los campos marcados (`issuer_name` + `currency` en la prueba: el resto no viaja).
  - Confirmación `bulk-result` con `updated/forbidden/not_found` y limpieza de la selección; error `bulk-error` deja el modal abierto; `bulk.applying` bloquea los botones.
  - Los campos sin dato en `SearchReceipt` (dirección y forma de pago) quedan vacíos para escribirlos al marcarlos; nunca se inventan valores.

## B5. A11y, i18n, temas y responsive

- Paridad ES/EN tipada para `bulk.*`, `export.selected*` y `library.importFolder.native.*`; el test #6 del modal verifica el idioma inglés.
- Etiquetas asociadas (`htmlFor`/`id`), `aria-label` por checkbox (`Aplicar {campo}`), `role="alert"`/`role="status"` en error/confirmación y foco atrapado (el test comprueba que el foco inicial queda dentro del diálogo).
- Capturas reales (Chromium + API mockeada sintética) en Claro/Oscuro y 1440×900 / 360×800: `IMP12-T02-paseb-picker-{light,dark}-{1440,360}.png` y `IMP12-T02-paseb-bulk-{light,dark}-{1440,360}.png`. **0 overflow** y **0 `pageerror`** (`evidence/IMP12-T02-paseb-ui-probe.txt`).
- Ajuste visual tras la primera captura: `.bulk-edit-dialog` acota `max-width: 720px` (antes el `max-width: 420px` de `.dialog` comprimía los campos) y la nota del permiso del navegador se sustituye por `native.hint` cuando la carpeta viene del SO.

## B6. Verificación

| Check | Resultado | Evidencia |
|---|---|---|
| `pnpm typecheck` | **0** | `IMP12-T02-paseb-static.txt` |
| `pnpm lint` | **0** | `IMP12-T02-paseb-static.txt` |
| `pnpm test` | **66 archivos / 539/539** | `IMP12-T02-paseb-green-suite.txt` |
| `pnpm build` | **0** (aviso de chunk > 500 kB preexistente) | `IMP12-T02-paseb-static.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** | `IMP12-T02-paseb-hygiene.txt` |

## B7. Archivos (Pase B)

- `frontend/src/shared/api/endpoints.ts`, `hooks.ts`, `v1-planned-types.ts`
- `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `frontend/src/features/library/importWorkflow.ts`
- `frontend/src/features/library/LibraryView.tsx`
- `frontend/src/features/home/HomeView.tsx`
- `frontend/src/features/search/SearchView.tsx`
- `frontend/src/features/search/components/BulkEditDialog.tsx` (nuevo)
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `docs/architecture/04-api-and-component-contract.md` (§15)
- `tests/frontend/imp12-t02-paseb-{picker,api,export,bulk-edit}.test.tsx` (nuevos)
- 15 pruebas legacy con mocks de hooks ampliados (App, shell, i18n, f05-t00, f05-t01-a11y, imp6-t02-ui, imp7-t02-loop1, imp7-t02-ui, imp7-t03-progress, imp5-t03-pagination-backup, t02-library, t03-profiles, imp8-t01-workflow, t03-search, imp10-t02-selection)
- `reports/implementation/IMP12/IMP12-T02-designer.md` y `evidence/IMP12-T02-paseb-*`

## B8. Residuales

1. **`tests/e2e/battery.py` sigue con «Ver completo»/«Guardar lote» y espera un único botón de guardado**; es zona prohibida para Designer. `IMP12-T03` debe actualizar los selectores (`Revisar`, `Aceptar y guardar todo el lote`, `import-accept-all-*`, `import-folder-select`, `import-native-preview`, `selection-export`, `search-bulk-edit`, `bulk-apply`) antes del Gate E2E.
2. **Diálogo nativo real:** no se puede abrir en headless; la cobertura de UI usa callbacks inyectados y el contrato `{supported,cancelled,folder_path}`. La apertura real en Windows queda para la validación manual/Tester con `DOCLENZ_DISABLE_NATIVE_PICKER=1` como control del fallback.
3. **`SearchReceipt` no expone `issuer_address`, `payment_method` ni `customer_address`:** el modal los precarga vacíos (se escriben al marcarlos). Si se quiere precarga completa, requiere ampliar el DTO de búsqueda en un paquete posterior.
4. **Refresco de `/search`:** se apoya en la invalidación de `keys.searchAll` del hook (probado de extremo a extremo con `fetch` real simulado: la consulta activa se repite con los mismos filtros). No se conserva la selección tras aplicar (se limpia para evitar reaplicar ids ya actualizados).
5. **Stubs en pruebas legacy:** 15 mocks añaden los tres hooks nuevos; no cambian ninguna aserción de producto, pero conviene consolidarlos si `P-05b` unifica el arnés.
6. **Motor `impeccable` no disponible** (sin instalación). No me auto-apruebo: la conformidad de `CA-02`/`CA-04`/`CA-05` corresponde al Tester independiente y al Auditor en `IMP12-T03`.
