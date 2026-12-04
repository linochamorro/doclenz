# IMP10-T02 - Designer (zoom del visor, «Editado» en lote y progreso de Re-extraer)

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T02` (parte visor) · **Rol:** `designer` · **Fecha:** `2026-12-03`
- **Base Git:** `802ad74` (capa API de borrado en lote ya entregada por Developer; sin push)
- **Alcance:** solo `CA-01`, `CA-02` y `CA-03` en `frontend/src/features/viewer/`,
  `frontend/src/features/library/`, `frontend/src/shared/i18n/`, `frontend/src/styles.css`
  y `tests/frontend/`. Sin backend, sin `tests/e2e/`, sin `docs/images/`, sin `STATE.md`,
  sin `docs/sdd/tasks.md`, sin `temporary/`, sin dependencias.
- **Estado:** `DONE` — implementado bajo TDD (RED -> GREEN) y verificado.
- **P4 = 0** · sin `git push` (`G-12`).

## 1. Decisiones de diseño

| Tema | Decision | Motivo |
|---|---|---|
| Zoom | Barra compacta `−  100 %  +  Restablecer` sobre la pestaña Imagen, pasos de 25 % entre 50 y 300 | Mantiene el foco en la imagen sin competir con las pestañas; los límites se comunican con `disabled`. |
| Encaje | Imagen con `width: zoom%`; `max-width/max-height: none` solo por encima de 100 %; `100 %` recupera el encaje normal | Evita el escalado borroso del navegador en el estado base y permite leer detalles con scroll interno. |
| Reset | `100 %` al cambiar de `id` o de página | Evita heredar un zoom alto entre páginas/documentos distintos. |
| Acciones del lote | Dos botones explícitos: `Guardar en el lote` (primario) y `Guardar y confirmar` (secundario) | El primario conserva el trabajo sin cerrar el lote; confirmar es una decisión deliberada y retira la fila. |
| Marca | Badge `Editado` con token de acento + contador `Editados: N` en el resumen | Señal editorial visible y cuantificable sin alterar el orden ni los estados existentes. |
| Progreso | Barra nativa `<progress>` + texto vivo único con porcentaje | Progreso perceptible y accesible, sin duplicar mensajes de estado. |

## 2. `CA-01` — Zoom del visor de imagen

### `frontend/src/features/viewer/DocumentView.tsx`

- Estado `zoom` (por defecto `100`) y constantes `ZOOM_MIN=50`, `ZOOM_MAX=300`,
  `ZOOM_STEP=25`, `ZOOM_DEFAULT=100`.
- `changeZoom(delta)` aplica límites con `Math.min/Math.max`; botones deshabilitados en
  mínimo/máximo y `Restablecer` deshabilitado en `100`.
- Barra `role="group"` solo en la pestaña Imagen:
  - `-` (`aria-label` Alejar/Zoom out), indicador `100 %` con `aria-live="polite"`,
    `+` (Acercar/Zoom in) y `Restablecer` (`aria-label` con el 100 %).
  - Testids: `viewer-zoom-controls`, `viewer-zoom-out`, `viewer-zoom-level`,
    `viewer-zoom-in`, `viewer-zoom-reset`.
- `<img>` con `width: ${zoom}%`; `max-width/max-height: none` cuando `zoom > 100`.
- `useEffect([id, selectedPage])` devuelve el zoom a `100` al cambiar de documento o de
  página; el reset general de documento también lo fija en `100`.

### `frontend/src/styles.css`

- `.image-container`: `overflow: auto`, `max-width: 100%`, `padding` y layout de bloque para
  que la imagen ancha genere scroll interno (no global).
- `.image-container img`: `margin: 0 auto` para centrar sin recortar el borde izquierdo al
  hacer zoom; el placeholder se centra con `min-height: 276px`.
- `.viewer-zoom`: `display: flex`, `flex-wrap: wrap`, `gap: 8px`; `.viewer-zoom-level` con
  `min-width: 64px` y cifras tabulares.
- `.viewer-pages { min-width: 0 }` refuerza que la columna izquierda nunca empuja la derecha.

## 3. `CA-02` — «Editado» y acciones del lote

### `frontend/src/features/library/ImportReviewView.tsx`

- `ReviewRow` añade `edited: boolean`.
- `buildRows` hidrata `edited` desde `imported_items[].is_manually_edited`;
  `mergeDetail` y `buildReloadedRow` lo toman de `receipt.is_manually_edited` (`false` si
  no viene).
- `toSummary` persiste `is_manually_edited: row.edited` en el resumen local, de modo que
  el badge sobrevive a F5 y a las operaciones de recarga/borrado del lote.
- Resumen: nuevo contador `Editados: N` / `Edited: N` (`data-testid="import-edited-count"`).
- Fila: badge `Editado` / `Edited` (`data-testid="import-edited-badge"`) junto a los badges
  de estado; solo en filas `ok`/`warnings`.

### `frontend/src/features/library/importReviewBatch.ts` (nuevo)

- Concentra `doclenz.importReviewBatch`: `loadImportReviewBatch`,
  `saveImportReviewBatch`, `markBatchItemEdited` y `removeBatchDocument`.
- `removeBatchDocument` quita el id de `imported_documents` e `imported_items`, descuenta
  `imported` y `total_found` (mínimo 0) y devuelve cuántos pendientes quedan.
- Reutiliza `IMPORT_REVIEW_STORAGE_KEY` de `importWorkflow.ts` (una sola fuente de verdad).

### `frontend/src/features/viewer/ReceiptEditor.tsx`

- `keepDraftOnSave` sustituido por `batchActions?: boolean`; `onSaved` pasa a
  `(outcome: "draft" | "confirmed") => void`.
- Con `batchActions` la barra inferior muestra:
  1. `Guardar en el lote` → PATCH `keep_draft: true`.
  2. `Guardar y confirmar` → PATCH `keep_draft: false`.
- Se conservan validaciones por campo, descripción obligatoria de ítems, «Cambios sin
  guardar», `Volver a Revisión de lote` y el flujo de duplicados de `/import-review`.
- Fuera del lote se mantiene el `Guardar` normal (sin `keep_draft`).

### `frontend/src/features/viewer/DocumentView.tsx`

- Pasa `batchActions={fromImportReview}`.
- `onSaved("draft")`: invalida el detalle, marca el ítem en `sessionStorage` y navega a
  `/import-review`.
- `onSaved("confirmed")`: invalida, retira el documento del lote y navega a
  `/import-review`; si no quedan pendientes, a `/library`.

## 4. `CA-03` — Progreso vivo de «Re-extraer datos»

### `frontend/src/features/viewer/ReceiptEditor.tsx`

- Estado `reextractProgress` (`null` = oculto).
- Al pulsar: `flushSync` fija `10 %`; un intervalo de 250 ms suma 7 puntos hasta el tope
  `92 %` mientras responde el servidor.
- Al completar: `flushSync` fija `100 %`, se espera un frame real con `nextPaintFrame()` y
  después se limpia la barra y se muestra `Datos re-extraídos.`.
- Error: se detiene el temporizador, se oculta la barra y aparece el mensaje traducido; el
  botón se rehabilita en ambos casos.
- Botón estable `Re-extraer datos` con `disabled` + `aria-busy` durante el proceso.
- Barra `<progress value max aria-valuenow aria-valuemin aria-valuemax>`; un único
  `role="status" aria-live="polite" aria-atomic="true"` con
  `Re-extrayendo datos del comprobante… ({percent} %)` / `Re-extracting receipt data… ({percent}%)`.
- Testids: `receipt-reextract-progress`, `receipt-reextract-status`,
  `receipt-reextract-done`.
- El temporizador y el flag `mountedRef` se limpian al desmontar (sin fugas ni ticks
  posteriores).

## 5. i18n (ES/EN)

| Clave | ES | EN |
|---|---|---|
| `viewer.zoom.label` | `Zoom de la imagen` | `Image zoom` |
| `viewer.zoom.out` | `Alejar` | `Zoom out` |
| `viewer.zoom.in` | `Acercar` | `Zoom in` |
| `viewer.zoom.reset` | `Restablecer` | `Reset` |
| `viewer.zoom.resetAria` | `Restablecer zoom al 100 %` | `Reset zoom to 100%` |
| `viewer.receipt.saveToBatch` | `Guardar en el lote` | `Save to batch` |
| `viewer.receipt.saveAndConfirm` | `Guardar y confirmar` | `Save & confirm` |
| `viewer.receipt.reextractProgress` | `Re-extrayendo datos del comprobante… ({percent} %)` | `Re-extracting receipt data… ({percent}%)` |
| `view.importReview.edited.badge` | `Editado` | `Edited` |
| `view.importReview.summary.edited` | `Editados: {count}` | `Edited: {count}` |

No se retiró ninguna clave existente. Paridad ES/EN verificada por prueba
(`Object.keys(es)` = `Object.keys(en)`).

## 6. TDD — RED -> GREEN

- **RED:** `tests/frontend/imp10-t02-viewer.test.tsx` (14 pruebas) contra el producto sin
  cambios → **13 failed / 1 passed**. Fallos por testids/controles inexistentes, acciones
  únicas, ausencia de `keep_draft`, `sessionStorage` sin mutar y claves i18n faltantes.
  Evidencia: `evidence/IMP10-T02-viewer-red.txt`.
- **GREEN:** mismas 14 pruebas → **14/14**. Evidencia:
  `evidence/IMP10-T02-viewer-green.txt`.
- **Regresión de suites afectadas:** 6 archivos / **56/56** (visor y lote).
- **Suite completa:** 54 archivos / **445/445**, 0 fallos
  (`evidence/IMP10-T02-viewer-suite.txt`).

### Cobertura de las pruebas nuevas

| # | Criterio | Qué verifica |
|---|---|---|
| 1 | `CA-01` | 100 inicial, pasos de 25, 50/300, disabled, estilo del `<img>` y reset. |
| 2 | `CA-01` | Reset a 100 al cambiar de página. |
| 3 | `CA-01` | Reset a 100 al cambiar de documento. |
| 4 | `CA-01` | A11y ES/EN, `aria-live`, `overflow:auto`, `flex-wrap` y `min-width:0`. |
| 5 | `CA-02` | Badge y contador hidratados desde `sessionStorage`. |
| 6 | `CA-02` | Badge desde `receipt.is_manually_edited` al reconciliar. |
| 7 | `CA-02` | Dos botones solo desde `?from=import-review`. |
| 8 | `CA-02` | Draft: `keep_draft=true`, marca persistida y vuelta al lote. |
| 9 | `CA-02` | Confirmar: `keep_draft=false`, retiro del lote y vuelta al lote. |
| 10 | `CA-02` | Último pendiente: navegación a `/library` y contadores a 0. |
| 11 | `CA-02` | Fuera del lote se conserva `Guardar` sin `keep_draft`. |
| 12 | `CA-03` | Secuencia 10 → >10/<=92 → 100 antes de limpiar; texto único. |
| 13 | `CA-03` | Error: barra limpia, un solo `alert` y botón habilitado. |
| 14 | i18n | Paridad ES/EN y texto EN de progreso. |

## 7. Verificación

| Check | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | 54 archivos / **445/445** |
| `pnpm --dir frontend typecheck` | 0 |
| `pnpm --dir frontend lint` | 0 |
| `pnpm --dir frontend build` | 0 (aviso de chunk > 500 kB preexistente) |
| `python tools/scripts/check-hygiene.py` | **0** (P4 = 0) |
| `tests/e2e/`, `backend/`, `docs/images/` | intactos |
| `git push` | 0 |

Evidencias: `IMP10-T02-viewer-{red,green,suite,static,hygiene,a11y}.txt`.

## 8. Incidencias

Ninguna `CRITICAL`/`HIGH`. Sin cambios de contrato ni de dependencias. La prueba de
progreso usa `requestAnimationFrame` instrumentado para demostrar que el 100 % se pinta
antes de limpiar; no se alteró el comportamiento en producción.

## 9. Archivos tocados

- `frontend/src/features/viewer/DocumentView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/features/library/ImportReviewView.tsx`
- `frontend/src/features/library/importReviewBatch.ts` (nuevo)
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `tests/frontend/imp10-t02-viewer.test.tsx` (nuevo, 14 pruebas)
- `tests/frontend/imp2-t02-clean-viewer.test.tsx`, `imp7-t02-loop1.test.tsx`,
  `imp7-t02-ui.test.tsx` (etiquetas del nuevo flujo)

## 10. Testids entregados

`viewer-zoom-controls`, `viewer-zoom-out`, `viewer-zoom-level`, `viewer-zoom-in`,
`viewer-zoom-reset`, `import-edited-badge`, `import-edited-count`,
`receipt-reextract-progress`, `receipt-reextract-status`, `receipt-reextract-done`.

---

# Parte 2 — `CA-05` · Selección múltiple y acciones en conjunto (Biblioteca y Búsqueda)

- **Base Git:** `9cf5e26` (parte visor cerrada), sin `git push` (`G-12`).
- **Alcance:** `frontend/src/features/library/LibraryView.tsx`,
  `frontend/src/features/search/{SearchView.tsx,components/ResultCard.tsx}`,
  `frontend/src/features/search/components/SelectionQueue.tsx` (nuevo),
  `frontend/src/features/receipts/components/BulkDeleteDialog.tsx` (nuevo),
  `frontend/src/shared/ui/SelectionBar.tsx` (nuevo),
  `frontend/src/shared/domain/selection.ts` (nuevo, reexportado por
  `shared/api/hooks.ts`), `shared/i18n/dictionaries.ts`, `styles.css` y
  `tests/frontend/imp10-t02-selection.test.tsx`.
- **Fuera de alcance (intacto):** backend, `tests/e2e/`, `docs/images/`,
  `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, dependencias.
- **Estado:** `DONE` bajo TDD RED → GREEN.

## 11. Decisiones de diseño (`CA-05`)

| Tema | Decisión | Motivo |
|---|---|---|
| Alcance de la selección | Solo filas/tarjetas visibles; se limpia al cambiar filtro, página o búsqueda | Evita borrar comprobantes que el usuario ya no ve. |
| Permiso en Biblioteca | Checkbox ajeno `disabled` con `title` + `aria-label` | El RBAC se comunica antes de actuar, sin prometer una acción imposible. |
| Permiso en Búsqueda | Se puede marcar cualquier resultado; el borrado filtra `can_delete !== false` y avisa del resto | Permite revisar en conjunto incluso lo ajeno sin ofrecer un borrado que el backend rechazaría. |
| Confirmación | `BulkDeleteDialog` con conteo exacto, `alertdialog`, foco atrapado y error dentro del diálogo | Una acción destructiva exige contexto y salida clara. |
| Mutación | El diálogo usa `useBulkDeleteDocuments()` y se monta solo al confirmar | Aísla la mutación de las vistas y evita exigir `QueryClient` hasta que hay una acción real. |
| Regla compartida | `selectedDeletableIds` se movió a `shared/domain/selection.ts` y se reexporta desde `shared/api/hooks.ts` | La UI comparte una única regla de permiso sin duplicarla ni acoplar la vista a React Query. |
| Cola de revisión | Panel embebido con índice, lista de seleccionados, resumen, cita y `Anterior`/`Siguiente` | Satisface «ver en conjunto» sin perder la búsqueda ni navegar fuera. |

## 12. Biblioteca (`/library`)

- Primera columna con checkbox por fila (`data-testid="library-row-select"`).
- Checkbox maestro en el `thead` (`library-select-all`) con estado
  `indeterminate` cuando hay selección parcial; marca solo los ids eliminables
  de la página y los limpia al desmarcar.
- Fila ajena (`canDeleteDocument === false`): checkbox `disabled`, `title` y
  `aria-label` con el motivo.
- Barra visible con ≥ 1 seleccionado (`selection-bar`):
  contador `{count} seleccionados` (`selection-count`),
  `Eliminar seleccionados` (`selection-delete`, danger) y
  `Limpiar selección` (`selection-clear`).
- Confirmar abre el diálogo (`selection-confirm`) con el conteo exacto; al
  aceptar se envía `{document_ids}` a `bulk-delete`, se limpia la selección y
  se muestran avisos de `forbidden_ids`/`not_found_ids`. La tabla y la cuota se
  refrescan por la invalidación del hook.
- Limpieza explícita al cambiar filtro o página y poda defensiva cuando cambia
  la consulta (nunca se actúa sobre filas no visibles).

## 13. Búsqueda (`/search`)

- Checkbox por tarjeta (`search-card-select`) con nombre accesible
  `Seleccionar {número/título}`; selección agrupada por `document_id` aunque el
  documento aparezca en varios fragmentos.
- Maestro `Seleccionar todos` (`search-select-all`) sobre la lista visible.
- Barra (`search-selection-bar`) con contador, `Ver seleccionados`
  (`search-view-selected`), `Eliminar seleccionados`
  (`search-selection-delete`, deshabilitado si no queda ninguno eliminable) y
  `Limpiar selección`. Si hay ajenos, aviso `{count} seleccionados no se pueden
  eliminar por permisos.`
- `Ver seleccionados` abre `SelectionQueue` (`search-queue`) dentro de la
  misma vista: índice `X de N`, lista de todos los seleccionados, resumen del
  actual (tipo, emisor, fecha, total), enlace de cita al visor y
  `Anterior`/`Siguiente`. La tarjeta actual se resalta y se desplaza con
  `scrollIntoView`; el formulario y los resultados permanecen.
- Eliminar solo envía los `can_delete !== false`; confirmación con el conteo de
  eliminables, limpieza de selección/cola y avisos de omitidos. Los resultados
  se refrescan por invalidación del hook.
- La selección se limpia al cambiar de página y al lanzar otra búsqueda (el
  componente se remonta por `submitCount`).

## 14. i18n (ES/EN)

| Clave | ES | EN |
|---|---|---|
| `selection.selectAll` | `Seleccionar todos` | `Select all` |
| `selection.row.select` | `Seleccionar {title}` | `Select {title}` |
| `selection.noPermission` | `Sin permiso para eliminar comprobantes de otro usuario` | `No permission to delete receipts from another user` |
| `selection.selectedCount` | `{count} seleccionados` | `{count} selected` |
| `selection.deleteSelected` | `Eliminar seleccionados` | `Delete selected` |
| `selection.clear` | `Limpiar selección` | `Clear selection` |
| `selection.viewSelected` | `Ver seleccionados` | `View selected` |
| `selection.confirm.title` | `Eliminar seleccionados` | `Delete selected` |
| `selection.confirm.description` | `Comprobantes seleccionados: {count}. Esta acción no se puede deshacer.` | `Selected receipts: {count}. This action cannot be undone.` |
| `selection.deleted` | `{count} comprobantes eliminados.` | `{count} receipts deleted.` |
| `selection.forbiddenNotice` | `{count} no se pudieron eliminar por falta de permiso.` | `{count} could not be deleted due to lack of permission.` |
| `selection.notFoundNotice` | `{count} ya no existían.` | `{count} no longer existed.` |
| `selection.error` | `No se pudieron eliminar los comprobantes seleccionados.` | `The selected receipts could not be deleted.` |
| `selection.foreignWarning` | `{count} seleccionados no se pueden eliminar por permisos.` | `{count} selected results cannot be deleted due to permissions.` |
| `selection.queue.title` | `Revisión de seleccionados` | `Selected receipts review` |
| `selection.queue.position` | `{current} de {total}` | `{current} of {total}` |
| `selection.queue.prev` / `.next` | `Anterior` / `Siguiente` | `Previous` / `Next` |
| `selection.queue.close` | `Cerrar revisión de seleccionados` | `Close selected receipts review` |
| `selection.bar.label` | `Acciones sobre la selección` | `Selection actions` |

Paridad ES/EN verificada por la prueba 17 (`Object.keys(es)` = `Object.keys(en)`).

## 15. TDD RED → GREEN (`CA-05`)

| Fase | Comando | Resultado | Evidencia |
|---|---|---|---|
| RED | `pnpm --dir frontend test -- --run imp10-t02-selection` con producto revertido | **17 failed / 17** | `evidence/IMP10-T02-selection-red.txt` |
| GREEN | misma suite | **17 passed / 17** | `evidence/IMP10-T02-selection-green.txt` |
| Suite completa | `pnpm --dir frontend test -- --run` | **55 archivos / 462 passed** (445 + 17) | `evidence/IMP10-T02-selection-suite.txt` |

Pruebas legacy afectadas: ninguna requirió cambios. Las vistas siguen montando
sin `QueryClient` en las suites existentes porque el hook de borrado solo se
invoca al abrir el diálogo; `ResultCard` mantiene su render sin checkbox cuando
no se pasa `selectable`.

## 16. Verificación y testids

| Check | Resultado | Evidencia |
|---|---|---|
| `pnpm --dir frontend test -- --run` | 462/462 | `IMP10-T02-selection-suite.txt` |
| `pnpm --dir frontend typecheck` | 0 | `IMP10-T02-selection-static.txt` |
| `pnpm --dir frontend lint` | 0 | `IMP10-T02-selection-static.txt` |
| `pnpm --dir frontend build` | 0 (aviso de chunk preexistente) | `IMP10-T02-selection-static.txt` |
| `python tools/scripts/check-hygiene.py` | 0 (P4 = 0) | `IMP10-T02-selection-hygiene.txt` |
| a11y/teclado/responsive | verificado en suite + revisión CSS | `IMP10-T02-selection-a11y.txt` |
| `git push` | 0 | — |

Testids estables entregados: `library-select-all`, `library-row-select`,
`selection-bar`, `selection-count`, `selection-delete`, `selection-clear`,
`selection-confirm`, `selection-notice`; `search-select-all`,
`search-card-select`, `search-selection-bar`, `search-selection-count`,
`search-view-selected`, `search-selection-delete`, `search-selection-clear`,
`search-selection-notice`, `search-queue`.

## 17. Incidencias

- Sin `CRITICAL`/`HIGH`. Sin cambios de contrato, backend ni dependencias.
- Fallo aislado no reproducible en `imp9-t01-session-return` durante una corrida
  completa (pasó en aislamiento y en la siguiente corrida completa); ajeno a
  los archivos de esta entrega.

## Loop 1 — CA-03: la confirmación de «Re-extraer datos» no sobrevive al refetch

**Defecto real detectado por el Gate E2E (S67).** Tras pulsar «Re-extraer
datos», `reextractData()` marcaba `reextracted = true`, pero la invalidación de
React Query entregaba un nuevo `source` y el efecto `[source, mode]` ejecutaba
`resetFromSource()`, que hacía `setReextracted(false)`. La confirmación
«Datos re-extraídos.» aparecía y desaparecía en milisegundos: el formulario sí
se actualizaba con los datos nuevos, pero el mensaje no era observable.

### Causa y corrección

- **Causa:** el reseteo del formulario (necesario para reflejar el `source`
  re-extraído) compartía la limpieza de la confirmación con el estado de
  edición/guardado.
- **Fix (`frontend/src/features/viewer/ReceiptEditor.tsx`):**
  - `resetFromSource()` ya **no** borra `reextracted`; un refetch solo reinicia
    el formulario desde `source`.
  - La confirmación se limpia explícitamente al iniciar otra re-extracción, al
    cambiar de modo (entrar en edición o volver a lectura) y al editar cualquier
    campo, ítem (añadir/quitar) o el tipo de comprobante.
  - Se conservan intactos el progreso 10→92→100 (`flushSync` + frame), la
    etiqueta viva única (`receipt-reextract-status`), la confirmación
    (`receipt-reextract-done`) y la rehabilitación del botón.

Sin cambios de contrato, backend ni dependencias.

### TDD RED → GREEN

Prueba nueva: `tests/frontend/imp10-t02-reextract-confirm.test.tsx` (4 casos).

| # | Caso | Efecto esperado |
|---|---|---|
| 20 | éxito → rerender con `source` nuevo | confirmación visible y formulario actualizado |
| 21 | editar un campo tras el éxito | confirmación retirada |
| 22 | cancelar la edición | confirmación retirada |
| 23 | iniciar otra re-extracción | confirmación retirada y reaparece al completar |

| Fase | Comando | Resultado | Evidencia |
|---|---|---|---|
| RED | `pnpm --dir frontend test -- --run imp10-t02-reextract-confirm` | **2 failed / 2 passed** (20 y 21 confirmaron el defecto) | `evidence/IMP10-T02-loop1-red.txt` |
| GREEN | misma suite | **4 passed / 4** | `evidence/IMP10-T02-loop1-green.txt` |
| Suite completa | `pnpm --dir frontend test -- --run` | **56 archivos / 466 passed** | `evidence/IMP10-T02-loop1-suite.txt` |

### Verificación estática e higiene

| Check | Resultado | Evidencia |
|---|---|---|
| `pnpm --dir frontend typecheck` | 0 | `evidence/IMP10-T02-loop1-static.txt` |
| `pnpm --dir frontend lint` | 0 | `evidence/IMP10-T02-loop1-static.txt` |
| `pnpm --dir frontend build` | 0 (aviso de chunk preexistente) | `evidence/IMP10-T02-loop1-static.txt` |
| `python tools/scripts/check-hygiene.py` | 0 (P4 = 0) | `evidence/IMP10-T02-loop1-hygiene.txt` |

Evidencias normalizadas con `<PROJECT_ROOT>`; sin rutas absolutas del host.
Commit local del correctivo; sin `git push` y sin incluir los cambios de
`tests/e2e/` ni los reportes del paso E2E de otra sesión.

## Loop 2 — CA-03: el refetch no abandona la edición ni oculta la confirmación

**Defecto residual detectado por el Gate (70/71, S67).** El `POST reextract`
respondía 200 y el progreso llegaba a 100, pero el refetch del detalle disparaba
en `DocumentView` el efecto `[detail, ...]` con `setEditMode(isLegacy || isDraft)`.
En un comprobante **confirmado** eso ponía `editMode=false`: el visor volvía a
modo lectura, cambiaba `mode`, el efecto del loop 1 limpiaba `reextracted` y
`ReextractActions` dejaba de renderizarse (`visible={editable}`). La
confirmación no tenía dónde mostrarse.

### Causa y corrección

- **Causa:** el modo de edición se sincronizaba en cada llegada de `detail`, no
  solo al entrar en el documento; cualquier invalidación de React Query
  (guardar o re-extraer) expulsaba al usuario de la edición.
- **Fix (`frontend/src/features/viewer/DocumentView.tsx`):**
  - `editModeSyncRef` guarda la clave del documento/cita vigentes
    (`id|page|chunk`): el modo solo se inicializa la primera vez que llega ese
    detalle; un refetch con la misma clave conserva el modo actual.
  - Al cambiar de `id` (o de cita) la clave cambia y se reinicia según estado:
    `draft` y legacy abren en edición; confirmado abre en lectura.
  - Se conserva `onSaved` → `setEditMode(false)` (salir de edición al guardar).
  - Se mantiene el loop 1: confirmación visible tras el refetch y limpieza al
    editar, cancelar o iniciar otra re-extracción.

Sin cambios de backend, contratos ni dependencias.

### TDD RED → GREEN

Prueba nueva: `tests/frontend/imp10-t02-editmode-refetch.test.tsx` (3 casos).

| # | Caso | Efecto esperado |
|---|---|---|
| 24 | confirmado en edición + reextract → refetch mismo `id` | sigue en edición y la confirmación permanece |
| 25 | cambiar de `id` (confirmado → borrador) | reinicia a lectura / edición según estado |
| 26 | guardar y refetch posterior | sale de edición y no reabre el formulario |

| Fase | Comando | Resultado | Evidencia |
|---|---|---|---|
| RED | `pnpm --dir frontend test -- --run imp10-t02-editmode-refetch` | **1 failed / 2 passed** (24 reprodujo la pérdida de edición) | `evidence/IMP10-T02-loop2-red.txt` |
| GREEN | misma suite | **3 passed / 3** | `evidence/IMP10-T02-loop2-green.txt` |
| Suite completa | `pnpm --dir frontend test -- --run` | **57 archivos / 469 passed** | `evidence/IMP10-T02-loop2-suite.txt` |

### Verificación estática e higiene

| Check | Resultado | Evidencia |
|---|---|---|
| `pnpm --dir frontend typecheck` | 0 | `evidence/IMP10-T02-loop2-static.txt` |
| `pnpm --dir frontend lint` | 0 | `evidence/IMP10-T02-loop2-static.txt` |
| `pnpm --dir frontend build` | 0 (aviso de chunk preexistente) | `evidence/IMP10-T02-loop2-static.txt` |
| `python tools/scripts/check-hygiene.py` | 0 (P4 = 0) | `evidence/IMP10-T02-loop2-hygiene.txt` |

Evidencias normalizadas con `<PROJECT_ROOT>`. Commit local del correctivo; sin
`git push` y sin incluir los cambios de `tests/e2e/` ni los reportes E2E de la
otra sesión.
