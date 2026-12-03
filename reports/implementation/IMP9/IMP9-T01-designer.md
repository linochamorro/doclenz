# IMP9-T01 — Designer (restauración de «Seleccionar archivos» con dos orígenes)

- **Bloque:** `P-05-IMP9` · **Tarea:** `IMP9-T01` (parte B) · **Rol:** `designer` · **Fecha:** `2026-12-02`
- **Base Git:** `5bd4060` (sesión de 8 h ya corregida por el Developer; sin push)
- **Alcance:** 100 % frontend (`frontend/src/features/library/`, `frontend/src/shared/i18n/`, `tests/frontend/`, contrato de componentes de UI). Sin backend, sin `tests/e2e/`, sin dependencias, sin tocar `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`.
- **Estado:** `DONE` — modal con dos orígenes bajo TDD RED→GREEN.
- **P4 = 0** · sin `git push` (`G-12`).

## 1. Decisión de diseño

Lino pidió poder cargar archivos sueltos sin el aviso nativo de Chrome («¿Estás seguro de que deseas enviar todos los archivos de …?»), que es un comportamiento del navegador para `webkitdirectory` y no se puede desactivar desde la app. La decisión es **coexistencia explícita de dos orígenes**, no sustitución:

| Origen | Control | Motivo de diseño |
|---|---|---|
| Archivos sueltos | `Seleccionar archivos` + `<input type="file" multiple accept=".pdf,.png,.jpg,.jpeg,.webp" data-testid="import-files-input">` | Un `<input type="file" multiple>` sin `webkitdirectory` no dispara el aviso de carpeta: es la vía rápida para lotes sueltos. |
| Carpeta | `Seleccionar carpeta` + `<input webkitdirectory multiple data-testid="import-folder-input">` + nota | Se conserva el flujo aprobado en `IMP6`/`IMP7` (jerarquía, subcarpetas, ruta manual) y su aviso nativo se explica en la propia UI. |

- **Orden:** carpeta primero y archivos después. La pista «Evita la confirmación del navegador» solo tiene sentido leída *después* de la nota de carpeta, así que se coloca debajo como contraste directo. Se mantiene el foco inicial en «Seleccionar carpeta» (foco atrapado ya existente) y no se reordena lo que Lino ya validó.
- **Jerarquía visual:** dos bloques `.import-origin-option` con el mismo `button-secondary`; ninguna acción se destaca como primaria para no empujar al usuario a la ruta equivocada. Cero gradientes, solo tokens semánticos.
- **Pistas:** texto discreto de 12 px (`--color-muted-foreground`, `.import-origin-note`) bajo cada botón. La nota de carpeta se conserva literal y la pista de archivos es nueva (`filesHint`).
- **Resumen por origen:** el bloque `role="group"` cambia de nombre accesible («Archivos seleccionados» / «Carpeta seleccionada»), muestra «Carpeta: {name}» solo cuando hay carpeta, y los mismos conteos `soportados/ignorados` ya validados. Los archivos sueltos **nunca** muestran «La selección no corresponde a una carpeta válida» porque `summarizeBatchSelection(files, recursive, "files")` no evalúa jerarquía.
- **Límites contextuales:** con archivos sueltos se ocultan los «5 niveles de subcarpetas» (`limits.textFiles`); con carpeta o sin selección se mantiene el texto completo (`limits.text`). Se evita prometer profundidad que no aplica.
- **Checkbox de subcarpetas:** visible por defecto y con carpeta; se retira cuando la fuente son archivos sueltos (`source === "files"`). Con ruta manual sigue disponible porque `recursive` aplica al backend.
- **Cancelación:** el evento `cancel` del input de carpeta sigue limpiando la selección; en archivos sueltos cancelar no se interpreta como error.

## 2. Cambios implementados

### `frontend/src/features/library/components/ImportFolderDialog.tsx`

- Estado `source: BatchSelectionSource | null` y `filesInputRef`, más `handleFilesChange`.
- `applySelection(files, recursive, source)` centraliza `setSource` + `setSelectedFiles` + `summarizeBatchSelection`; `handleFolderChange` fija `"folder"` y `handleFilesChange` fija `"files"`.
- `handleRecursiveChange` recalcula con el origen vigente (`source ?? "folder"`).
- Submit sin cambios de contrato: `onImportBatch({ files, recursive })` para cualquier selección válida y `onImport({ folder_path, recursive })` para la ruta manual.
- Se conservan `import-folder-input`, `import-folder-summary`, `import-progress`, `import-progress-text`, `import-folder-path`, `<details>` de ruta manual, estados de carga/éxito/error y `BatchProgressMeter`.

### `frontend/src/shared/i18n/dictionaries.ts`

| Clave | ES | EN |
|---|---|---|
| `library.importFolder.selectFiles` | `Seleccionar archivos` | `Select files` |
| `library.importFolder.filesHint` | `Evita la confirmación del navegador` | `Skips the browser confirmation` |
| `library.importFolder.limits.textFiles` | `Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote` | `Up to 200 files · 50 MB per file · 512 MB total per batch` |

Sin retirar ninguna clave existente (`folderPermissionNote`, `selection.*`, `limits.*`, `progress.*`, `summary.*`, `reason.*`, `error.*`).

### Pruebas

| Archivo | Cambio |
|---|---|
| `tests/frontend/imp9-t01-import-origins.test.tsx` | **Nuevo** (6 pruebas): atributos de ambos inputs; nota de carpeta + pista de archivos con `aria-describedby`; archivos con 2 soportados/1 ignorado, límites sin subcarpetas, sin error «no es carpeta», sin checkbox y `onImportBatch`; carpeta con nombre, conteos, límites y checkbox; ruta manual por `onImport`; inglés completo. |
| `tests/frontend/imp8-t01-import-dialog.test.tsx` | Reescrito a dos orígenes (5 pruebas): ya no exige ausencia de «Seleccionar archivos»; conserva nota, recursivo, límites, ruta manual, resumen de carpeta y añade el resumen de archivos + inglés. |
| `tests/frontend/imp8-t01-home-ui.test.tsx` | Test 3: el modal abierto desde Inicio contiene **ambos** inputs y la nota de carpeta (antes exigía ausencia del de archivos). |
| `tests/frontend/imp7-t02-ui.test.tsx` | Tests 1 y 1b verifican ambos orígenes, la nota y la pista; test 12 exige las claves nuevas y la **presencia** de `import-files-input`. Progreso, duplicados y «Guardar lote» intactos. |

## 3. TDD — RED → GREEN

- **RED:** con las pruebas nuevas/actualizadas y el producto revertido a `5bd4060` (`git stash push` solo en `ImportFolderDialog.tsx` y `dictionaries.ts`) → **4 archivos fallidos, 11 pruebas fallidas, 22 aprobadas**. Fallos por ausencia de «Seleccionar archivos», `import-files-input`, la pista y las claves i18n. Evidencia: `reports/implementation/IMP9/evidence/IMP9-T01-ui-red.txt`.
- **GREEN:** las mismas 4 suites → **4 archivos, 33/33**. Evidencia: `evidence/IMP9-T01-ui-green.txt`.
- **Suite completa:** **52 archivos, 416/416**, 0 fallos.

## 4. A11y, i18n y temas

- Los botones son controles reales con nombre accesible; los inputs siguen `aria-hidden` + `tabIndex={-1}` y se abren con el clic del botón (gesto de usuario requerido por los navegadores).
- `aria-describedby` enlaza cada botón con su pista visible: `import-folder-hint` (nota) e `import-files-hint` (pista de archivos). Así un lector de pantalla anuncia el contexto antes de elegir origen.
- El resumen conserva `role="group"` con nombre accesible por origen; errores en `role="alert"`; progreso con `aria-live="polite"`; foco inicial sin cambios.
- i18n ES/EN completo y con paridad de claves (verificado por la prueba 12 de `imp7-t02-ui` y la suite i18n existente). Pista y límites contextuales traducidos.
- Sin gradientes ni colores nuevos: la pista reutiliza `.import-origin-note` (tokens `--color-muted-foreground`), legible en Claro y Oscuro.

## 5. Verificación

| Comando | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | **416 passed / 0 failed** (52 archivos) |
| `pnpm --dir frontend typecheck` | 0 errores |
| `pnpm --dir frontend lint` | 0 errores |
| `pnpm --dir frontend build` | OK (2247 módulos; advertencia preexistente de chunk > 500 kB) |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencia estática, a11y e i18n: `reports/implementation/IMP9/evidence/IMP9-T01-ui-static.txt`.

## 6. Archivos

| Archivo | Cambio |
|---|---|
| `frontend/src/features/library/components/ImportFolderDialog.tsx` | Dos orígenes, estado `source`, `filesInputRef`, pista de archivos, resumen y límites por origen, checkbox solo con carpeta. |
| `frontend/src/shared/i18n/dictionaries.ts` | `selectFiles`, `filesHint`, `limits.textFiles` en ES/EN. |
| `docs/architecture/04-api-and-component-contract.md` | §9 actualizado a dos orígenes, §10 con nota de superación y §11 nuevo con el contrato de `IMP9-T01`. |
| `tests/frontend/imp9-t01-import-origins.test.tsx` | **Nuevo** (6 pruebas). |
| `tests/frontend/imp8-t01-import-dialog.test.tsx` | 5 pruebas de dos orígenes. |
| `tests/frontend/imp8-t01-home-ui.test.tsx` | Test 3 con ambos inputs. |
| `tests/frontend/imp7-t02-ui.test.tsx` | Tests 1/1b/12 alineados a dos orígenes. |
| `reports/implementation/IMP9/evidence/IMP9-T01-ui-*.txt` | RED, GREEN y verificación estática. |

## 7. Residuales y notas

- El aviso de Chrome al elegir carpeta es comportamiento del navegador: la UI solo lo explica y ofrece la alternativa de archivos sueltos.
- El Gate E2E (`tests/e2e/battery.py`) todavía contiene la aserción de ausencia de `import-files-input` de `IMP8`; corresponde al paso E2E de este paquete actualizarla (fuera de este rol y de este alcance).
- La comprobación visual en navegador real (1440×900 / 360×800, Claro/Oscuro) queda para el Gate E2E; aquí se cubre por DOM, tokens y ausencia de gradientes.
- Sin dependencias nuevas, sin llamadas externas, sin datos reales.

## 8. Problemas

Ninguno bloqueante. Un ajuste de higiene: la prueba de ruta manual usaba una ruta absoluta sintética; se cambió a una ruta relativa para mantener `P4 = 0`.

- Designer: `designer` (OpenCode Harness) · `2026-12-02`
