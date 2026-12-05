# IMP11-T03 — Designer (Importar carpeta solo con «Seleccionar carpeta»)

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T03` · **Rol:** `designer` · **Fecha:** `2026-12-04`
- **Base Git:** `54f0834` (sin commit ni push)
- **Alcance:** `frontend/src/features/library/components/ImportFolderDialog.tsx`,
  `frontend/src/features/library/importFolder.ts`, `frontend/src/shared/i18n/dictionaries.ts`,
  `frontend/src/styles.css`, `docs/architecture/04-api-and-component-contract.md` (§13) y
  `tests/frontend/`.
- **Fuera de alcance (intacto):** backend, `tests/e2e/`, DropZone/carga individual,
  `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias.
- **Estado:** `DONE` bajo TDD RED → GREEN.

## 1. Decisiones de UI, a11y e i18n

| Tema | Decisión | Motivo |
|---|---|---|
| Origen único | Solo `Seleccionar carpeta` con `<input webkitdirectory multiple data-testid="import-folder-input">`; se retiran botón, input, `import-files-hint` y nota de archivos | Los archivos sueltos ya se cargan desde la DropZone/carga individual; el modal deja de ofrecer dos caminos. |
| Lógica | Se elimina `source`, `BatchSelectionSource` y `summarizeBatchSelection`; el resumen usa `summarizeFolderSelection` | No queda código muerto ni estados de un origen inexistente. |
| Nota | Se conserva `folderPermissionNote` bajo el botón, enlazada con `aria-describedby="import-folder-hint"` | El aviso nativo del navegador sigue explicado y asociado al control real. |
| Límites | Siempre `library.importFolder.limits.text` («… hasta 5 niveles de subcarpetas») | El único origen es una carpeta; no aplica el límite sin jerarquía. |
| Resumen | Siempre `selection.label` («Carpeta seleccionada») y `Carpeta: {name}`; conteos soportados/ignorados | Sin variantes «Archivos seleccionados». |
| Submit | `onImportBatch({ files, recursive })` para la carpeta y `onImport({ folder_path, recursive })` para la ruta manual | Se conserva el contrato existente; `useImportBatchSequential` sigue filtrando profundidad/límites. |
| A11y | Foco inicial en «Seleccionar carpeta», foco atrapado en el diálogo, `aria-describedby` de carpeta, estados `role="status"`/`role="alert"` intactos | Sin cambios de semántica ni trampas de foco nuevas. |
| Copy | `library.importFolder.description` pasa a «Importa una carpeta local del equipo con sus comprobantes.» / «Import a local folder from this machine with its receipts.» | La descripción anterior nombraba «comprobantes sueltos», ya fuera del modal. |

### i18n retirado (ES/EN)

- `library.importFolder.selectFiles`
- `library.importFolder.filesHint`
- `library.importFolder.limits.textFiles`
- `library.importFolder.selection.labelFiles`
- `library.importFolder.selection.files`
- `library.importFolder.selection.emptyFiles`
- `library.importFolder.selection.noSupportedFiles`

No se tocaron claves compartidas (`folderPermissionNote`, `limits.text`, `selection.label`,
`selection.folder`, `selection.supported`, `selection.ignored`, `selection.empty`,
`selection.notAFolder`, `selection.noSupported`, progreso, resumen, errores ni ruta manual).

## 2. Implementación

### `frontend/src/features/library/components/ImportFolderDialog.tsx`

- Un solo bloque `.import-origin`: picker de carpeta + nota.
- Estados `folderFiles`, `selection`, `recursive` y `folderPath`; sin `source` ni input de archivos.
- `applySelection(files, recursive)` usa `summarizeFolderSelection`.
- `handleRecursiveChange` recalcula el resumen con los mismos `File` de la carpeta.
- Se conservan progreso real, estado indeterminado de la ruta manual, éxito con resumen,
  errores, Cancelar y `onClose`.

### `frontend/src/features/library/importFolder.ts`

- `FolderSelectionSummary` ya no lleva `source`.
- `summarizeFolderSelection(files, recursive)` conserva la regla de profundidad (nivel 0 o
  hasta 5 con recursivo), extensión, tamaño, cuota de lote y mensajes de error.
- Se retiran `BatchSelectionSource` y `summarizeBatchSelection` (sin consumidores externos).

### `frontend/src/styles.css`

- `.import-origin` mantiene una columna; se retira `.import-origin-option`.
- En el breakpoint móvil, `.import-origin .import-folder-picker` pasa a columna y el botón a
  ancho completo; sin overflow a 360 px.
- Sin gradientes; tokens semánticos para Claro/Oscuro.

## 3. TDD — RED → GREEN

- Pruebas actualizadas: `imp6-t02-ui`, `imp7-t02-ui`, `imp8-t01-import-dialog`,
  `imp8-t01-home-ui` e `imp9-t01-import-origins`.
- **RED real** (5 archivos): **10 failed | 52 passed (62)**. Fallos por presencia de
  «Seleccionar archivos», `import-files-input`, pista de archivos, descripción antigua y
  ausencia de las nuevas aserciones de origen único.
- Ajuste de arnés durante GREEN: en `imp6-t02-ui` la LibraryView conserva el input de la
  DropZone fuera del diálogo, así que el conteo de `input[type=file]` se acotó con
  `within(dialog)`; no es un defecto de producto ni debilita la prueba.
- **GREEN:** 5 archivos / **62/62** enfocadas; suite completa **60 archivos / 497/497**.

### Cobertura añadida

| Archivo | Qué exige |
|---|---|
| `imp9-t01-import-origins` | Un solo botón/input de carpeta; ausencia de botón/input/hint de archivos; nota asociada; 2 soportados + 1 ignorado; recursivo hasta 5 niveles; submit por `onImportBatch`; ruta manual por `onImport`; cancelar sin peticiones; paridad EN. |
| `imp8-t01-import-dialog` | Único input `webkitdirectory`; nota, recursivo, límites con 5 niveles y ruta manual; selección 2+1; rechazo sin jerarquía; EN sin pista de archivos. |
| `imp8-t01-home-ui` | El modal de Inicio abre con la nueva descripción, input de carpeta, ausencia de archivos y sin navegar de `/`. |
| `imp7-t02-ui` | Único origen, nota, límites, 2+1, recursivo/ruta manual; EN sin pista; claves retiradas ausentes y fuente sin `import-files-input`/`import-files-hint`. |
| `imp6-t02-ui` | Flujo real de Biblioteca: ausencia de archivos dentro del diálogo, input único, nota, límites con 5 niveles, 2+1 y submit real. |

## 4. Verificación

| Check | Resultado |
|---|---|
| `pnpm typecheck` (frontend) | **0** |
| `pnpm lint` (frontend) | **0** |
| `pnpm test` (frontend) | **60 archivos / 497/497** |
| `pnpm build` (frontend) | **0** (aviso de chunk > 500 kB preexistente) |
| `uv run --project backend python tools/scripts/check-hygiene.py` | **0** (`P4=0`) |

Evidencias:

- `evidence/IMP11-T03-designer-red.txt`
- `evidence/IMP11-T03-designer-green.txt`
- `evidence/IMP11-T03-designer-static.txt`
- `evidence/IMP11-T03-designer-hygiene.txt`

## 5. Archivos tocados

- `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `frontend/src/features/library/importFolder.ts`
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `docs/architecture/04-api-and-component-contract.md` (§13)
- `tests/frontend/imp6-t02-ui.test.tsx`
- `tests/frontend/imp7-t02-ui.test.tsx`
- `tests/frontend/imp8-t01-import-dialog.test.tsx`
- `tests/frontend/imp8-t01-home-ui.test.tsx`
- `tests/frontend/imp9-t01-import-origins.test.tsx`

## 6. Residuales

1. **E2E (`tests/e2e/battery.py`, `S56`):** fuera de alcance; debe reescribirse en la tarea
   separada para exigir ausencia de «Seleccionar archivos»/`import-files-input`, el submit
   real de carpeta y la cancelación sin peticiones.
2. **DropZone/carga individual:** intactas por requisito; su input de archivos sigue fuera
   del modal (las pruebas de Biblioteca lo excluyen acotando al diálogo).
3. **Copy:** la descripción del modal se ajustó para no nombrar archivos sueltos; el título
   «Importar carpeta» se mantiene.
4. Sin cambios de backend, contrato OpenAPI, dependencias ni temas; sin `git push`.
5. QA visual en vivo (1440×900 / 360×800, Claro/Oscuro) queda para el Tester/Auditor de
   `IMP11-T03`; en esta tarea se fijan layout, tokens y reglas responsive.

---

No me auto-apruebo: la conformidad de `IMP11-T03` corresponde al Tester independiente y al
Auditor.
