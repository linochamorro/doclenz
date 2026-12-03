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
