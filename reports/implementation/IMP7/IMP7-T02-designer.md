# IMP7-T02 — Designer (UI/UX, i18n, estilos y pruebas UI)

- **Bloque:** `P-05-IMP7` · **Tarea:** `IMP7-T02` · **Rol:** Designer
- **Base Git:** `5807afa` (capa API de IMP7-T02 cerrada) · **Fecha:** `2026-12-02`
- **Cobertura:** `CA-01`, `CA-02`, `CA-03` (UI) y `CA-04`.
- **Restricciones respetadas:** sin editar `schema.ts`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md`; sin borrar `temporary/`; sin `%TEMP%`; sin datos reales; sin `git push`.

## 1. Decisiones visuales

- **Dirección A · Mesa de trabajo Navy:** superficies planas y tokens existentes (`--color-surface`, `--color-border`, `--color-warning`, `--color-accent`). Cero gradientes.
- **Dos orígenes con jerarquía clara:** «Seleccionar carpeta» conserva el foco inicial y la nota de permiso local; «Seleccionar archivos» queda como segunda acción directa. Ambos botones usan `button-secondary` y sus inputs reales son visualmente ocultos y accesibles por nombre.
- **Resumen previo honesto:** el bloque de selección muestra el origen (`Archivos seleccionados` o `Carpeta: {name}`), soportados/ignorados y los límites del lote. Con origen `files` los límites omiten la profundidad de subcarpetas; el checkbox recursivo se oculta al seleccionar archivos.
- **Progreso real sin ruido:** `<progress>` determinada + texto vivo. La barra indeterminada se conserva exclusivamente para la ruta manual (`import-folder`), que no expone avance por archivo.
- **Duplicados como alerta accionable, no modal:** badge `Posible duplicado`, detalle legible del confirmado y de los otros nombres del lote, y tres botones con estado seleccionado visible (`aria-pressed` + marca ✓ + borde de acento). «Reemplazar anterior» deshabilitado explica el motivo en texto.
- **Bloqueo explícito del lote:** aviso `Quedan {count} duplicados sin resolver` sobre el botón `Guardar lote`, que queda deshabilitado mientras exista una decisión pendiente o la consulta de duplicados esté en curso.
- **Regreso al lote sin ambigüedad:** desde `?from=import-review` la cabecera y el pie dicen `← Volver a Revisión de lote` / `Volver a Revisión de lote`; el flujo normal conserva `← Volver a Biblioteca`.

## 2. Implementación por criterio

### `CA-01` — Dos orígenes (`ImportFolderDialog.tsx` + `importFolder.ts`)

- `import-files-input`: `type="file"`, `multiple`, `accept=".pdf,.png,.jpg,.jpeg,.webp"`, sin `webkitdirectory`.
- `import-folder-input`: conserva `webkitdirectory`/`directory`, `multiple` y su `data-testid` vigente.
- `summarizeBatchSelection(files, recursive, source)`:
  - `source="files"`: todos los archivos están en alcance; no se evalúa «no es carpeta»; mensajes propios `emptyFiles`/`noSupportedFiles`.
  - `source="folder"`: regla histórica de profundidad (nivel 0 o hasta 5 con recursivo) y mensajes existentes.
- `summarizeFolderSelection` se conserva como envoltorio compatible.
- Se mantiene `<details class="import-folder-manual">` con `#import-folder-path` y el submit `button[type=submit]`.
- `ImportFolderState` admite `{ kind: "loading"; progress?: BatchProgress }`.

### `CA-02` — Progreso real (`LibraryView.tsx` + modal)

- `LibraryView.handleImportBatch` usa `useImportBatchSequential` y actualiza `importState` con cada `BatchProgress`; al cerrar guarda el resumen agregado en `doclenz.importReviewBatch` y navega a `/import-review`.
- El modal pinta `progress` con `value`, `max`, `aria-valuenow`, `aria-valuemin` y `aria-valuemax`, más un texto `aria-live="polite"`:
  - ES: `Procesando {current} de {total} ({percent} %): {name}`.
  - EN: `Processing {current} of {total} ({percent}%): {name}`.
  - Al 100 % sin nombre: mensaje de finalización. `currentName` se sanea con `safeDisplayName`.
- Un fallo individual no aborta el lote; el resumen final conserva `failed`/`skipped` y navega igualmente a la revisión.
- `importRequestErrorKey` mapea `TOO_MANY_FILES` y `BATCH_TOO_LARGE` a mensajes accionables ES/EN.

### `CA-03` — Duplicados (`ImportReviewView.tsx`)

- Estado por `document_id`: `matches`, `batch_duplicate_ids` y `decision: "keep" | "replace" | null`; nunca por índice.
- `check-duplicates` se ejecuta al montar (incluida la vuelta desde el visor), tras «Volver a cargar» y tras «Eliminar del lote». La reconciliación conserva decisiones válidas, descarta filas que dejaron de ser duplicadas y caduca `replace` si el match pierde `can_replace`.
- Fila duplicada: badge, detalle del confirmado (`número · emisor · fecha · total`) y nombres de los otros archivos del lote.
- Acciones: `Cargar nuevamente` (`keep`), `Reemplazar anterior` (`replace`, deshabilitado sin `can_replace` con motivo) y `Eliminar del lote` (reutiliza el `DELETE` real y re-evalúa el resto).
- `Guardar lote` se bloquea con aviso y, al guardar, envía `replace_pairs` con el primer match `can_replace` de cada fila `replace`.
- Se conservan miniaturas, orden `ok/warnings/skipped/failed`, acciones `Ver completo`/`Volver a cargar`/`Eliminar` y textos de `.import-review-summary`.

### `CA-04` — Regreso al lote (`DocumentView.tsx` + `ReceiptEditor.tsx`)

- `Ver completo` navega a `/documents/:id?from=import-review` conservando el lote en `sessionStorage`.
- Cabecera y pie usan `viewer.backToBatchReviewArrow` / `viewer.backToBatchReview` y navegan a `/import-review`.
- `Guardar` del borrador solo ejecuta `PATCH` del receipt (sin tocar `review_status`) y navega automáticamente a `/import-review`.
- Volver con edición sin guardar conserva el `alertdialog` «Cambios sin guardar»; «Salir sin guardar» va a `/import-review`.
- `Eliminar` borra el borrador y vuelve al lote; la revisión reconcilia el 404 al montar.
- `ReceiptEditor` acepta `backToLibraryKey?: TranslationKey` (por defecto `viewer.backToLibrary`); en borrador editable solo muestra el botón inferior cuando la clave llega desde el lote.

## 3. A11y, i18n y responsive

- `role="alert"` en errores existentes; `aria-live="polite"` en el progreso; `aria-pressed` y marca visible en decisiones; `role="group"` con nombre accesible en las acciones de duplicado.
- Foco atrapado del diálogo intacto (`useFocusTrap`), foco inicial en «Seleccionar carpeta» y cierre con Escape.
- Claves nuevas completas ES/EN: orígenes, nota de permiso, límites de archivos, progreso vivo/final, errores de límites, badge/detalle/acciones/motivo/bloqueo de duplicados y etiquetas de regreso al lote.
- Claro/Oscuro con tokens existentes; 360×800 sin overflow horizontal (acciones de fila y duplicados envueltas; botones de duplicado a ancho completo en móvil).
- Cero gradientes en `styles.css`, `ImportFolderDialog.tsx` y `DocumentView.tsx` (verificado por prueba).

## 4. TDD UI (RED → GREEN)

| Evidencia | Resultado |
|---|---|
| `reports/implementation/IMP7/evidence/IMP7-T02-ui-red.txt` | **13 failed / 1 passed** (faltaban testids, progreso, duplicados y regreso al lote) |
| `reports/implementation/IMP7/evidence/IMP7-T02-ui-green.txt` | **14 passed / 14** (`tests/frontend/imp7-t02-ui.test.tsx`) |
| `reports/implementation/IMP7/evidence/IMP7-T02-ui-suite.txt` | **363 passed / 363** (42 archivos) |
| `reports/implementation/IMP7/evidence/IMP7-T02-ui-static.txt` | `tsc --noEmit`, `eslint src` y `vite build` en 0 |
| `reports/implementation/IMP7/evidence/IMP7-T02-ui-hygiene.txt` | `check-hygiene: 0 findings (P4=0)` |

Pruebas añadidas (`tests/frontend/imp7-t02-ui.test.tsx`, 14 casos):

1. Dos orígenes, resumen de archivos sin «no es carpeta», límites, nota y ruta manual; ES/EN.
2. Progreso 2/5 con `<progress value=2 max=5 aria-valuenow=2>` y texto `Procesando 3 de 5 (40 %)`; 100 %; fallo intermedio no aborta.
3. Badge, 3 acciones, reemplazo deshabilitado con motivo, `Guardar lote` bloqueado, decisión `keep` y guardado.
4. `replace_pairs` enviado al elegir `Reemplazar anterior`.
5. `Eliminar del lote` borra solo el borrador y re-evalúa los restantes.
6. Etiquetas de lote en cabecera/pie y regreso a `/import-review`.
7. `Guardar` solo hace PATCH y vuelve al lote.
8. `Eliminar` vuelve al lote.
9. Diálogo de cambios sin guardar.
10. Flujo normal conserva «Volver a Biblioteca».
11. Reconciliación de datos editados y re-evaluación de duplicados al volver.
12. Paridad ES/EN, cero gradientes y testids estables.

> Ajuste de pruebas existentes: se añadió `useImportBatchSequential` a los mocks de `tests/frontend/{f05-t00-import-folder,imp5-t03-pagination-backup,imp6-t02-ui,t02-library,t03-profiles}.test.tsx`, porque `LibraryView` ahora consume el hook secuencial. No se cambió ningún testid ni selector del Gate.

## 5. Archivos

- `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `frontend/src/features/library/importFolder.ts`
- `frontend/src/features/library/LibraryView.tsx`
- `frontend/src/features/library/ImportReviewView.tsx`
- `frontend/src/features/viewer/DocumentView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `tests/frontend/imp7-t02-ui.test.tsx`
- `tests/frontend/{f05-t00-import-folder,imp5-t03-pagination-backup,imp6-t02-ui,t02-library,t03-profiles}.test.tsx` (solo mock del hook)
- `docs/architecture/04-api-and-component-contract.md` (§9)
- `reports/implementation/IMP7/IMP7-T02-designer.md`
- `reports/implementation/IMP7/evidence/IMP7-T02-ui-{red,green,suite,static,hygiene}.txt`

## 6. Testids nuevos

`import-files-input`, `import-progress`, `import-progress-text`, `import-duplicate-badge`, `import-duplicate-actions`, `import-save-blocked`.

Se conservan `import-folder-input`, `import-folder-path`, `.import-review-*`, `Guardar lote`, `Ver completo`, `Volver a cargar` y `Eliminar`.

## 7. Verificación

- `pnpm --dir frontend test -- --run`: **363 passed / 363**, 0 failed.
- `pnpm --dir frontend typecheck`: 0.
- `pnpm --dir frontend lint`: 0.
- `pnpm --dir frontend build`: 0.
- `uv run --project backend python tools/scripts/check-hygiene.py`: **0 findings (P4=0)**.

## 8. Residuales / notas para `IMP7-T03`

- **E2E existente `S42`:** importa `mixed-folder`, que reutiliza `factura-valida.pdf` y `boleta-valida.png` ya confirmados por `S38` en la misma corrida. Con `CA-03` esas filas aparecerán como duplicadas y `Guardar lote` quedará bloqueado hasta decidir. El arnés `tests/e2e/battery.py` no se tocó en esta tarea (prohibido); `IMP7-T03` debe resolver esas filas (`Cargar nuevamente`) antes de guardar o aislar los fixtures.
- La consulta de duplicados es de solo lectura y se re-ejecuta al montar/recargar/eliminar; si la red falla se conserva la última foto y no se inventan coincidencias.
- Sin cambios en `schema.ts`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md`.
