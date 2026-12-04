# IMP11-T01 — Designer (drag-to-pan, botón único «Guardar» y fecha de carga)

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T01` (§2.2) · **Rol:** `designer` · **Fecha:** `2026-12-03`
- **Base Git:** `e611c05` (`P-05-IMP10` cerrado; sin push, sin commit)
- **Alcance:** solo `frontend/` y `tests/frontend/`; además se actualizó el contrato de UI
  `docs/architecture/04-api-and-component-contract.md` (§12) antes del handoff.
- **Fuera de alcance (intacto):** `backend/`, `tests/e2e/`, `tests/unit`/`tests/integration`,
  `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, dependencias.
- **Estado:** `DONE` — implementado bajo TDD estricto (RED → GREEN) y verificado.
- **P4 = 0** · sin `git push` (`G-12`) · sin borrar `temporary/` (`G-11`).

## 1. Decisiones de interacción, a11y e i18n

| Tema | Decisión | Motivo |
|---|---|---|
| Activación del pan | Solo con `zoom > 100` (`data-can-pan="true"`); a 100 % o menos los handlers retornan antes de `preventDefault` | El scroll y los clics normales quedan intactos en el estado base. |
| Puntero | Botón primario (`event.button === 0`) y puntero no táctil (`pointerType !== "touch"`) | El arrastre es una mejora de ratón/lápiz; el tacto conserva el scroll nativo del contenedor. |
| Captura | `setPointerCapture` en `pointerdown` y liberación defensiva en `pointerup`/`pointercancel` | El arrastre sigue funcionando aunque el puntero salga del contenedor; ambos finales cierran el mismo estado. |
| Sentido | `scrollLeft = startLeft - dx` y `scrollTop = startTop - dy` | Arrastrar a la derecha mueve el contenido a la derecha y, por tanto, reduce el scroll. |
| Estado observable | `data-can-pan` y `data-dragging` en el contenedor, con `data-testid="viewer-image-container"` | Permite probar y auditar el estado sin depender de estilos computados. |
| Imagen | `draggable={false}` y `user-select: none` solo mientras `data-dragging="true"` | Evita el arrastre nativo del navegador y la selección accidental sin bloquear la selección normal en reposo. |
| Recorrido vertical | `max-height: 640px` solo cuando `data-can-pan="true"`, con `overflow: auto` y `overscroll-behavior: contain` | Sin acotar la altura el contenedor crecía con la imagen y el arrastre vertical no tenía recorrido; tampoco se propaga el scroll a la página. |
| A11y | El contenedor conserva `role="tabpanel"`, `aria-labelledby` y **no** recibe `tabIndex` | No se crea una trampa de foco ni se altera la semántica de pestañas; las barras de scroll y el teclado siguen disponibles. |
| Botón del lote | Un único primario `Guardar`/`Save` (`common.save`) que ejecuta `save("draft")` (`keep_draft=true`) | Elimina la dualidad `Guardar en el lote` / `Guardar y confirmar`; confirmar todo es una sola decisión en `/import-review`. |
| Semántica del lote | Tras guardar: invalidar detalle, `markBatchItemEdited(id)` y navegar a `/import-review` sin retirar el documento | La fila queda `Editado` y el lote permanece íntegro hasta «Guardar lote». |
| Fecha de carga | `formatUploadedAt` toma `YYYY-MM-DD HH:MM` literal del ISO, sin reinterpretar zona horaria | Evita desfases entre visor, Biblioteca y la hoja Excel; tolera ausencia/invalidez devolviendo `null`. |
| Visor | `<time dateTime={created_at}>` dentro de `data-testid="viewer-uploaded-at"`; si falta el dato no se renderiza la línea | Metadato semántico y sin placeholders falsos. |
| Biblioteca | Columna `Fecha de carga`/`Uploaded` distinta de `Fecha de emisión`/`Issue date`, celda `.cell-timestamp` | Separación explícita de ambos conceptos; `white-space: nowrap` conserva la hora completa. |

### i18n (ES/EN)

| Clave | ES | EN |
|---|---|---|
| `viewer.uploadedAt` | `Cargado el {date}` | `Uploaded on {date}` |
| `library.table.uploaded` | `Fecha de carga` | `Uploaded` |
| `library.table.date` (actualizada) | `Fecha de emisión` | `Issue date` |

Se retiraron `viewer.receipt.saveToBatch` y `viewer.receipt.saveAndConfirm` porque ya no
tienen consumidor. Paridad ES/EN verificada por `Object.keys(es)` = `Object.keys(en)` y por
las pruebas nuevas; no se añadieron claves huérfanas.

## 2. CA-01 — Drag-to-pan con zoom

### `frontend/src/features/viewer/DocumentView.tsx`

- Estado `dragging` + `panRef` con `pointerId`, origen y scroll inicial.
- `canPan = zoom > ZOOM_DEFAULT`; `handlePanStart`, `handlePanMove`, `handlePanEnd`
  atienden `pointerdown`/`pointermove`/`pointerup`/`pointercancel`.
- El reset por documento/página y el descenso a ≤ 100 % limpian `dragging` y `panRef`.
- El contenedor expone `data-can-pan`, `data-dragging` y `data-testid`; la imagen lleva
  `draggable={false}`.
- Los controles `−`/`100 %`/`+`/`Restablecer`, los límites 50–300 y el reset se conservan
  sin cambios.

### `frontend/src/styles.css`

- `.image-container[data-can-pan="true"]`: `cursor: grab`, `max-height: 640px`,
  `overscroll-behavior: contain`.
- `.image-container[data-dragging="true"]`: `cursor: grabbing` y `user-select: none`.
- A 100 % no aplica ninguna regla: cursor normal y sin intercepción.

## 3. CA-02 — Botón único «Guardar» en el lote

### `frontend/src/features/viewer/ReceiptEditor.tsx`

- Un solo botón primario `Guardar`/`Save`; en modo lote llama `save("draft")` y fuera del
  lote conserva `save()` con la confirmación implícita del backend.
- Se mantienen `Añadir ítem`, `Eliminar`, `Cancelar` (cuando aplica),
  `← Volver a Revisión de lote`, validaciones por campo y descripción obligatoria de ítems.

### `frontend/src/features/viewer/DocumentView.tsx`

- `onSaved` del lote: invalida el detalle, marca `Editado` y navega a `/import-review`;
  se retiró la rama que confirmaba y llamaba a `removeBatchDocument`.
- Sin `?from=import-review` el comportamiento permanece: guarda y permanece en el visor
  (verificado por la prueba legacy 11).

### `frontend/src/features/library/importReviewBatch.ts`

- Se elimina `removeBatchDocument` (sin consumidores tras simplificar el visor) y se
  actualiza la documentación del módulo. `markBatchItemEdited` sigue siendo la única
  mutación del visor.

### `frontend/src/features/library/ImportReviewView.tsx`

- Sin cambios: conserva badge `Editado`, contador `Editados: N` y `Guardar lote` con su
  semántica de confirmación completa, ahora cubierta por una prueba nueva.

## 4. CA-03 — Fecha de carga en Visor y Biblioteca

### `frontend/src/shared/ui/timestamp.ts` (nuevo)

- `formatUploadedAt(value)` devuelve `YYYY-MM-DD HH:MM` o `null`; acepta `T` o espacio y
  segundos/zona opcionales sin desplazar la hora.

### `frontend/src/features/viewer/DocumentView.tsx`

- Cabecera con `data-testid="viewer-uploaded-at"` y `<time dateTime={detail.created_at}>`;
  ausencia o valor no parseable ⇒ no se renderiza.

### `frontend/src/features/library/LibraryView.tsx`

- `LibraryDocument.created_at` (opcional) formateado por fila; columna entre la fecha de
  emisión y el total; `—` cuando falta; tabla dentro de `.table-scroll`.

## 5. Responsive y temas

- Biblioteca mantiene el patrón `.table-scroll` (`overflow-x: auto`) y la celda
  `.cell-timestamp` con `white-space: nowrap`; a 360 px la tabla desplaza en horizontal
  dentro del panel sin empujar la página.
- La cabecera del visor usa `.view-meta` con texto envolvente y cifras tabulares; no añade
  anchos mínimos ni `nowrap` que puedan desbordar a 360 px.
- Todos los colores son tokens semánticos existentes (`--color-muted-foreground`,
  `--color-border`, etc.); sin gradientes. Claro/Oscuro comparten las mismas reglas.
- La verificación visual en vivo (1440×900 y 360×800, ambos temas) queda para `IMP11-T02`
  (Auditor/Tester); en esta tarea se fijan las reglas CSS y el comportamiento con pruebas
  de componente.

## 6. TDD — RED → GREEN

### RED

Comando: `pnpm test -- imp11-t01-pan imp11-t01-single-save imp11-t01-upload-date imp10-t02-viewer`

- **4 archivos / 20 failed | 11 passed (31)**.
- Fallos reales: contenedor sin `data-testid`; `<img>` sin `draggable="false"`; CSS sin
  `data-can-pan`/`data-dragging`; el lote seguía mostrando dos botones; faltaban
  `viewer.uploadedAt`, `library.table.uploaded`, la columna «Fecha de carga» y
  `.cell-timestamp`.
- Evidencia: `evidence/IMP11-T01-designer-red.txt`.

### GREEN

- Pruebas enfocadas (6 archivos: nuevas + `imp10-t02-viewer` + dos legacy de `imp7`):
  **48/48** (`evidence/IMP11-T01-designer-tests.txt`).
- Suite completa: **60 archivos / 486/486** (`evidence/IMP11-T01-designer-green.txt`).
- Regresión intermedia detectada y corregida por causa raíz: `imp7-t02-loop1` y
  `imp7-t02-ui` buscaban «Guardar en el lote» (2 failed | 484 passed). Se actualizó la
  expectativa al botón único `Guardar` sin debilitar sus aserciones (`keep_draft=true`,
  sin `review_status`, vuelta a `/import-review`, `confirmBatch` no invocado).

### Cobertura nueva

| Archivo | # | Qué verifica |
|---|---|---|
| `imp11-t01-pan.test.tsx` | 1 | Imagen `draggable=false`; `tabpanel` sin `tabIndex`. |
| | 2 | A 100 % no captura puntero ni mueve scroll; zoom sigue operativo. |
| | 3 | A 125 % `data-can-pan`, captura, dirección de `scrollLeft/scrollTop` y cierre con `pointerup`. |
| | 4 | `pointercancel` detiene el arrastre; `Restablecer` vuelve al cursor normal. |
| | 5 | Cursores, `max-height`, `user-select` y `overflow:auto` en CSS. |
| `imp11-t01-single-save.test.tsx` | 1 | Un único botón primario `Guardar`; sin acciones redundantes. |
| | 2 | `keep_draft=true`, `Editado` persistido y navegación a `/import-review`. |
| | 3 | No confirma ni retira del lote aunque sea el último pendiente. |
| | 4 | EN: `Save` sin `Save to batch`/`Save & confirm`. |
| | 5 | `Guardar lote` sigue confirmando todos los `document_ids`. |
| `imp11-t01-upload-date.test.tsx` | 1–3 | Visor ES, EN y ausencia tolerada con `<time dateTime>`. |
| | 4–6 | Biblioteca ES/EN, diferencia emisión/carga y `—` sin dato. |
| | 7 | `.table-scroll` y `.cell-timestamp` sin partir la fecha. |
| | 8 | Paridad y textos exactos de las claves i18n nuevas. |

## 7. Verificación

| Check | Resultado |
|---|---|
| `pnpm typecheck` (frontend) | **0** |
| `pnpm lint` (frontend) | **0** |
| `pnpm test` (frontend) | **60 archivos / 486/486**, 0 fallos |
| `pnpm build` (frontend) | **0** (aviso de chunk > 500 kB preexistente) |
| `uv run --project backend python tools/scripts/check-hygiene.py` | **0** (`P4=0`, sin secretos) |
| `tests/e2e/`, `backend/`, `tests/unit`/`integration`, `docs/images/` | intactos por Designer |
| `STATE.md`, `docs/sdd/tasks.md` | intactos |
| `temporary/` | intacto (`G-11`) |
| `git push` / commit | 0 (`G-12`) |

Evidencias (sin rutas de host):

- `evidence/IMP11-T01-designer-red.txt`
- `evidence/IMP11-T01-designer-tests.txt`
- `evidence/IMP11-T01-designer-green.txt`
- `evidence/IMP11-T01-designer-static.txt`
- `evidence/IMP11-T01-designer-hygiene.txt`

## 8. Archivos tocados (Designer)

- `frontend/src/features/viewer/DocumentView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/features/library/LibraryView.tsx`
- `frontend/src/features/library/importReviewBatch.ts`
- `frontend/src/shared/ui/timestamp.ts` (nuevo)
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `tests/frontend/imp11-t01-pan.test.tsx` (nuevo)
- `tests/frontend/imp11-t01-single-save.test.tsx` (nuevo)
- `tests/frontend/imp11-t01-upload-date.test.tsx` (nuevo)
- `tests/frontend/imp10-t02-viewer.test.tsx` (flujo de botón único)
- `tests/frontend/imp7-t02-loop1.test.tsx` y `tests/frontend/imp7-t02-ui.test.tsx` (etiqueta)
- `docs/architecture/04-api-and-component-contract.md` (§12)

## 9. Residuales y notas

1. **E2E `tests/e2e/battery.py`:** los escenarios `S59`/`S65` siguen esperando
   «Guardar en el lote» y «Guardar y confirmar». No se tocaron por alcance; corresponde a
   `IMP11-T02` actualizarlos al botón único y cubrir drag/fecha en vivo.
2. **`viewer.receipt.save`:** clave preexistente sin consumidor (anterior a esta tarea);
   no se retiró para no ampliar el alcance. Las dos claves retiradas sí eran de este flujo.
3. **`ReceiptSaveOutcome`:** se conserva el tipo `draft | confirmed` por compatibilidad del
   `onSaved` del editor; el lote solo emite `draft` y la confirmación vive en
   `ImportReviewView`.
4. **Pan sin equivalente de teclado:** es una mejora de puntero; no se añadió `tabIndex`
   para no crear trampa de foco. Las barras de scroll y el zoom siguen siendo operables.
5. **QA visual en vivo:** no ejecutada en esta tarea (T02/Tester). Las reglas responsive y
   de tema quedan fijadas con pruebas de componente y CSS; se recomienda que el Tester
   confirme 1440×900 y 360×800 en Claro/Oscuro.

---

No me auto-apruebo: la conformidad de `CA-01`..`CA-03` corresponde al Tester independiente
y al Auditor en `IMP11-T02`.

---

# §Addendum Loop 1 — limpieza del lote tras confirmar (`IMP11-T01`)

- **Base Git:** `3a1cff9` (entrega inicial `IMP11-T01`; sin commit ni push en este loop).
- **Alcance:** `frontend/src/features/library/importReviewBatch.ts`,
  `frontend/src/features/library/ImportReviewView.tsx` y `tests/frontend/imp11-t01-single-save.test.tsx`.
- **Estado:** `DONE` bajo TDD RED → GREEN.

## A1. Defecto

Tras un «Guardar lote» exitoso, `handleSaveBatch` confirmaba en backend, invalidaba las
consultas y navegaba a `/library`, pero **no retiraba los documentos confirmados de
`sessionStorage`** (`doclenz.importReviewBatch`). Al volver a `/import-review` el lote seguía
mostrando comprobantes ya confirmados y «Guardar lote» podía reenviarlos a `confirm-batch`.

## A2. Causa raíz

La limpieza del storage vivía en `removeBatchDocument`, llamada desde el visor al usar
«Guardar y confirmar». Al retirar esa acción en `IMP11-T01` (botón único `Guardar` + 
`Guardar lote`), la función quedó sin consumidores y se eliminó, pero `handleSaveBatch`
nunca asumió la retirada. El nuevo flujo confirmaba sin actualizar el resumen local.

## A3. Reproducción

1. Guardar un lote de 2 borradores en `doclenz.importReviewBatch`.
2. Entrar a `/import-review`, esperar a que `Guardar lote` esté habilitado y pulsarlo con
   `confirmBatch` exitoso.
3. Leer `sessionStorage`: `imported` seguía en `2` e `imported_documents` conservaba ambos
   ids. Prueba nueva #6: `expected 2 to be +0`.

## A4. Fix

- `importReviewBatch.ts`: nuevo `removeBatchDocuments(documentIds: string[]): number`.
  Deduplica ids, retira solo los realmente presentes en `imported_documents` o
  `imported_items`, descuenta `imported`/`total_found` una vez por documento retirado y
  conserva `skipped`/`failed` ajenos. Devuelve los documentos restantes del lote.
- `ImportReviewView.tsx`: tras `confirmBatch.mutateAsync` exitoso se llama
  `removeBatchDocuments(documentIds)` **antes** de invalidar consultas y navegar a
  `/library`. No se alteran `Guardar lote`, duplicados, reemplazos ni el manejo de errores.

## A5. Pruebas

- `imp11-t01-single-save.test.tsx` #6: lote de 2 borradores + 1 omitido + 1 fallido;
  tras confirmar, `imported=0`, `imported_documents=[]`, `imported_items=[]`,
  `total_found=2`, y `skipped`/`failed` intactos.
- `imp11-t01-single-save.test.tsx` #7: `confirmBatch` rechazado ⇒ el storage conserva los
  2 documentos, contadores y el error visible.
- `imp11-t01-single-save.test.tsx` #8: `removeBatchDocuments` no descuenta ids duplicados
  ni ausentes y conserva `skipped`.
- **RED real:** 1 failed | 6 passed (7) por `expected 2 to be +0`.
- **GREEN:** 8/8 enfocadas y **60 archivos / 489/489** en la suite completa.

## A6. Evidencia

- `evidence/IMP11-T01-designer-loop1-red.txt`
- `evidence/IMP11-T01-designer-loop1-green.txt`
- `evidence/IMP11-T01-designer-loop1-static.txt`
- `evidence/IMP11-T01-designer-loop1-hygiene.txt`

| Check | Resultado |
|---|---|
| `pnpm typecheck` | 0 |
| `pnpm lint` | 0 |
| `pnpm test` | 60 archivos / **489/489** |
| `pnpm build` | 0 (aviso de chunk > 500 kB preexistente) |
| `check-hygiene.py` | **0** (`P4=0`) |

## A7. Residuales

1. El arnés E2E (`tests/e2e/battery.py`) sigue pendiente de `IMP11-T02`; allí debe cubrirse
   que tras `Guardar lote` el lote persistido queda vacío y no se reenvía.
2. El valor devuelto por `removeBatchDocuments` no se usa en el flujo actual; se conserva
   por simetría con el antiguo `removeBatchDocument` para futuros consumidores.
3. Sin cambios de contrato OpenAPI, dependencias, backend ni temas.

---

# §Addendum Loop 2 — zona horaria de `created_at` (`IMP11-T01`, Auditor `A01` MEDIUM)

- **Base Git:** `8c5dcc5` (sin commit ni push en este loop).
- **Alcance:** `frontend/src/shared/ui/timestamp.ts`,
  `tests/frontend/imp11-t01-upload-date.test.tsx` y ajustes de espera en pruebas
  preexistentes (`imp6-t02-ui`, `imp7-t02-loop1`, `imp7-t02-ui`).
- **Estado:** `DONE` bajo TDD RED → GREEN.

## B1. Defecto

`documents.created_at` se persiste en UTC (`func.now()`), pero `formatUploadedAt`
imprimía el ISO crudo como si ya fuera hora local. En un equipo UTC−5 una subida a las
`00:13` (Lima) se mostraba como `05:13` tanto en el visor como en la Biblioteca.

## B2. Causa raíz

`formatUploadedAt` aplicaba una regex y devolvía `YYYY-MM-DD HH:MM` directamente del texto
ISO, sin construir el instante ni convertirlo de zona. Además aceptaba valores imposibles
(`2026-13-40T99:99:99Z`) porque solo validaba la forma textual.

## B3. Reproducción

- `"2026-12-04T05:13:33Z"` con `America/Lima` → devolvía `2026-12-04 05:13`; esperado
  `2026-12-04 00:13`.
- ISO naive `"2026-12-04T05:13:33"` → mismo error al no asumirse UTC.
- `"2026-12-04T00:13:33-05:00"` → tampoco convertía al instante.
- `"2026-13-40T99:99:99Z"` → devolvía texto en vez de `null`.
- RED real: **8 failed | 6 passed (14)**; el visor y la Biblioteca mostraban la hora UTC
  cruda en el entorno `America/Lima`.

## B4. Fix

- `formatUploadedAt(value, timeZone?)`:
  - valida fecha/hora ISO completa (con o sin fracciones y zona);
  - si el valor **no** trae `Z` ni offset `±hh:mm`, lo interpreta como **UTC**;
  - construye `Date` y formatea con `Intl.DateTimeFormat("en-CA", { hourCycle: "h23",
    ... })` + `formatToParts`, usando la zona del navegador por defecto o `timeZone`;
  - devuelve `null` ante forma inválida, fecha imposible o `timeZone` inválida.
- El visor mantiene `<time dateTime={detail.created_at}>` con el ISO original como valor
  legible por máquina; solo cambia el texto visible.
- Las pruebas de integración calculan el valor esperado con `Intl` y la zona local del
  entorno (helper `localStamp`), sin asumir UTC, y la unidad fija `America/Lima`.

## B5. Pruebas

- `imp11-t01-upload-date.test.tsx` #9–#13: ISO con `Z`, naive como UTC, offset, zona local
  por defecto e inválidos (`null`).
- #3b: `created_at` inválido no renderiza la línea del visor.
- Ajustadas #1, #2, #4 y #5 para usar la hora local del entorno.
- **RED real:** 8 failed | 6 passed (14).
- **GREEN:** 14/14 enfocadas y **60 archivos / 495/495** en la suite completa (dos corridas).
- Carrera de arnés expuesta por la carga de la suite: `imp6-t02-ui` #6 y
  `imp7-t02-loop1` #1 asertaban la navegación en la misma microtarea, antes del
  `nextPaintFrame()`/`onSaved` que la produce. Se sustituyó la lectura inmediata por
  `waitFor`, manteniendo la misma aserción (no se debilitó ninguna prueba).

## B6. Evidencia

- `evidence/IMP11-T01-designer-loop2-red.txt`
- `evidence/IMP11-T01-designer-loop2-green.txt`
- `evidence/IMP11-T01-designer-loop2-static.txt`
- `evidence/IMP11-T01-designer-loop2-hygiene.txt`

| Check | Resultado |
|---|---|
| `pnpm typecheck` | 0 |
| `pnpm lint` | 0 |
| `pnpm test` | 60 archivos / **495/495** |
| `pnpm build` | 0 (aviso de chunk > 500 kB preexistente) |
| `check-hygiene.py` | **0** (`P4=0`) |

## B7. Residuales

1. **E2E fuera de alcance:** el helper `_format_uploaded_at` de `tests/e2e/battery.py`
   sigue comparando el texto crudo UTC con el visor. Debe actualizarse en `IMP11-T02`
   para calcular la hora local del navegador; no se tocó por prohibición expresa.
2. **Excel:** la columna `Fecha de carga` del Developer formatea `created_at` tal como
   está en BD (UTC). Si se exige coherencia visual con el navegador, requiere una decisión
   de contrato/zona en backend; no se modificó en este loop.
3. La zona por defecto es la del navegador; el parámetro `timeZone` queda disponible para
   pruebas deterministas y futuros selectores de zona.
4. Sin cambios de contrato OpenAPI, dependencias, backend ni temas.
