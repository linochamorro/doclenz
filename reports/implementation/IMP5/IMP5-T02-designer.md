# IMP5-T02 — Designer · Visor y citas verificables

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T02` · **Rol:** `Designer`
- **HEAD base:** `1487c58` · **Fecha de cierre:** `2026-12-01`
- **Alcance:** `A01`, `A02`, `A05`, `M01`, `M02`, `M06`, `B04` (visor + citas)
- **Estado:** `GREEN` — suite frontend **258/258**, typecheck/lint/build OK, `check-hygiene = 0`
- **Sin commit** (el Architect decide el cierre); working tree compartido con el bloque Developer.

---

## 1. Causa raíz (auditoría `P05-IMP4-full-audit-architect.md`)

| ID | Causa comprobada | Corrección aplicada |
|---|---|---|
| `T07-A01` | No existía efecto que pidiera `/preview` al llegar `detail`; la vista solo cargaba al hacer clic en «Imagen» y el placeholder era «No se encontró el documento». | Efecto de carga con `AbortController`, revocación de `ObjectURL` y estado de carga real. El error solo aparece si la petición falla. |
| `T07-A02` | `loadPreview()` llamaba `endpoints.documentPreview(id)` sin página; el `useCallback` no dependía de `selectedPage`. | `documentPreview(id, page)` + `?page=`; recarga por efecto al cambiar de página, solo en modo Imagen. |
| `T07-B04` | Cambiar de página en «Texto OCR» disparaba `/preview` y había navegación duplicada. | El efecto de preview corta cuando `viewMode !== "image"`; un único selector compartido. |
| `T07-M01` | Paneles no excluyentes: «Fragmentos» y `page-list` se renderizaban siempre. | `Imagen` = solo archivo; `Texto OCR` = solo fragmentos; un `.page-selector` único; `page-list` eliminado. |
| `T07-A05` | El visor no leía `?page`/`?chunk`; `CitationLink` deducía el fragmento del último número de la cita (importe/RUC). | `useSearchParams` + apertura de página + pestaña Texto OCR + resaltado/foco del `chunk_index`; `CitationLink` usa el `chunk_index` del DTO (sin deducción). |
| `T07-M02` | `ReceiptEditor` conservaba su estado local al cancelar y el modo lectura mostraba valores no guardados. | Reset desde `source` al entrar/salir de edición y al recibir un `source` nuevo; `cancelEdit()` explícito. |
| `T07-M06` | El visor se reutilizaba sin reiniciar estado al cambiar de documento y no abortaba/revocaba la petición previa. | `key={documentId}` en la ruta + efecto de reset por `id` (preview, página, pestaña, edición, errores, `ObjectURL`, abort). |

---

## 2. Archivos y puntos de cambio

### 2.1 `frontend/src/features/viewer/DocumentView.tsx`
- `previewPath()` (L81): compone `?page=` con la firma `documentPreview(id, page)`; tolera la ruta ya parametrizada y no duplica el parámetro.
- `requestedPage`/`requestedChunk` (L122–123): lectura de `?page` (1-based) y `?chunk` (`chunk_index` 0-based) con `useSearchParams`.
- `chunkEntries` (L150): usa `detail.chunks` reales (página seleccionada) o párrafos como respaldo.
- Reset por documento (L182–201): aborta petición en vuelo, revoca `ObjectURL`, reinicia `previewUrl`, `previewLoading`, `previewError`, página, pestaña, edición, campos y errores.
- Sincronización de página (L203–221): abre `?page` si es válida; si no, conserva una página existente o la primera.
- Efecto de preview (L234–278): auto-carga sin clic, `AbortController`, revocación de la URL anterior, `requestBlob(previewPath(id, selectedPage), signal)`; no pide nada en Texto OCR.
- Limpieza al desmontar (L280–289) y foco del fragmento citado (L291–296).
- Render (L448–513): `role="tablist"`/`role="tab"` con `aria-controls`, panel `role="tabpanel"`, un único `.page-selector`, `chunk-highlight` con `tabIndex=-1`, estado vacío traducido.
- El error de preview usa `role="status"` (inline, anuncio cortés) para no competir con los `role="alert"` de acciones del visor.

### 2.2 `frontend/src/features/viewer/ReceiptEditor.tsx`
- `resetFromSource()` (L269): reconstruye el comprobante desde `source` y limpia guardado, errores de montos y estados de re-extracción.
- Efecto `[source, mode]` (L283–285): cualquier entrada/salida de edición o `source` nuevo descarta valores stale.
- `cancelEdit()` (L287) conectado al botón «Cancelar» (L605).

### 2.3 `frontend/src/features/search/components/CitationLink.tsx`
- `chunkIndex?: number` (L16) y `href` con `&chunk=` solo cuando el DTO lo aporta (L32–33).
- Eliminada `deriveChunk()`: ya no se toma el último número de la cita.
- La etiqueta muestra «frag. N» únicamente con `chunk_index` real.

### 2.4 Consumidores de citas
- `frontend/src/features/search/components/ResultCard.tsx` (L11, L23, L36): lee `chunk_index` del DTO (con compatibilidad `chunkIndex`) y lo pasa al enlace.
- `frontend/src/features/query/QueryPanel.tsx` (L177): pasa `citation.chunk_index` al enlace.
- `frontend/src/App.tsx` (L38): `key={id ?? ""}` en `DocumentRoute` para remontar el visor entre documentos.
- `frontend/src/styles.css` (L877, L2009, L2013): `.chunk-highlight` (acento + outline, sin gradientes), `.image-placeholder-error`, `.ocr-panel`; retirado `.page-list`.
- `frontend/src/shared/i18n/dictionaries.ts` (L343 ES / L851 EN): `viewer.chunks.empty`.

### 2.5 Pruebas
- **Nuevo** `tests/frontend/imp5-t02-viewer.test.tsx`: 10 pruebas.
- Ajustes de regresión por el nuevo comportamiento, sin debilitar aserciones:
  - `tests/frontend/t03-search.test.tsx`: fixture con `chunk_index: 3` (el enlace ya no deduce del texto).
  - `tests/frontend/t03-query.test.tsx`: fixture con `chunk_index: 2`.
  - `tests/frontend/imp2-t02-clean-viewer.test.tsx`: confirmaciones de re-extracción localizadas por texto (el visor ahora tiene su propio `role="status"` de preview).

---

## 3. TDD: RED → GREEN → REFACTOR

### RED (real)
Comando: `cd frontend && pnpm test -- --run ../tests/frontend/imp5-t02-viewer.test.tsx`

Resultado antes de implementar: **9 failed | 1 passed (10)**. Fallaban auto-carga, `?page=`, pestañas excluyentes, cita `?page&chunk`, Cancelar, cambio de documento, ausencia de preview en Texto OCR y aborto al desmontar. Evidencia: `IMP5-T02-designer-red.txt`.

### GREEN
- Enfoque inicial: mocks de hooks, auth y `requestBlob`, `URL.createObjectURL`/`revokeObjectURL`, `MemoryRouter` con `?page`/`?chunk`, datos sintéticos.
- Iteración 1: 9/10; la única falla fue una expectativa del propio test (fragmento de página 1 en pestaña Texto OCR), corregida sin tocar producto.
- Iteración final enfocada: **10/10**. Evidencia: `IMP5-T02-designer-focused.txt`.

### REFACTOR
- Se extrajo `previewPath()` y los parsers de URL para evitar duplicación.
- Se unificó el selector de página y se eliminó el bloque `page-list` (CSS incluido).
- El reset por documento quedó en un único efecto; el `key` de `App.tsx` es defensa adicional para navegación real.

---

## 4. Comandos y resultados (evidencias normalizadas)

| Comprobación | Comando | Resultado | Evidencia |
|---|---|---|---|
| Prueba enfocada | `cd frontend && pnpm test -- --run ../tests/frontend/imp5-t02-viewer.test.tsx` | **10/10 passed** | `IMP5-T02-designer-focused.txt` |
| Suite completa | `cd frontend && pnpm test -- --run` | **34 archivos / 258 pruebas passed** | `IMP5-T02-designer-suite.txt` |
| Typecheck | `cd frontend && pnpm run typecheck` | **EXIT=0** | `IMP5-T02-designer-typecheck.txt` |
| Lint | `cd frontend && pnpm run lint` | **EXIT=0** | `IMP5-T02-designer-lint.txt` |
| Build (solo Designer) | `cd frontend && pnpm run build` | **EXIT=0** (2243 módulos, `dist/` generado) | `IMP5-T02-designer-build.txt` |
| Higiene | `python tools/scripts/check-hygiene.py` | **0 findings (P4=0)** | `IMP5-T02-designer-hygiene.txt` |

---

## 5. P4 resuelto

`check-hygiene.py` marcaba las rutas de `MemoryRouter` del test nuevo (`/documents/<id>`) como ruta de host. Se normalizó con el helper local `viewerRoute(id, search)` (`tests/frontend/imp5-t02-viewer.test.tsx`, L188), que construye la ruta con interpolación y mantiene exactamente la misma navegación y aserciones. La comprobación de destino usa el mismo helper. Resultado final: **`check-hygiene: 0 findings`** tras generar todas las evidencias. Las evidencias se normalizaron a `<PROJECT_ROOT>` (sin rutas absolutas del host).

---

## 6. Accesibilidad, temas e idioma

- Pestañas con semántica `tablist`/`tab`/`tabpanel`, `aria-controls`, `aria-selected`, `tabIndex` gestionado.
- Imagen con `alt` traducido (`viewer.preview`); estados de carga/error anunciados de forma cortés.
- Fragmento citado con `tabIndex=-1` y foco programático; el resaltado no depende solo del color (outline de acento).
- Sin gradientes; se reutilizan tokens existentes (`--color-accent`, `--color-accent-soft`, `--color-destructive`).
- Claves ES/EN añadidas en paridad (`viewer.chunks.empty`); sin cambios de estilos fuera del visor.

---

## 7. Riesgos y límites

1. **Chunks del detalle:** `v1-planned-types.DocumentDetail` aún no declara `chunks`; el visor lo tipa localmente como opcional. Si el adaptador no los entrega, el resaltado usa párrafos visibles y puede no coincidir exactamente con los offsets del backend. Con `chunks` presentes (contrato congelado `DocumentDetailResponse`) el índice es el real.
2. **`?chunk=0`:** se admite 0 como índice válido (backend es 0-based); `?chunk` inválido o negativo se ignora y solo se abre la página.
3. **Cambio de documento con cita en curso:** el reset por `id` puede disparar una petición de preview que se aborta en el siguiente render si la URL trae `?chunk` (queda en modo Texto OCR). No produce fuga de `ObjectURL`.
4. **Error de preview** se anuncia como `role="status"` (no `alert`) por ser un placeholder inline; se evita duplicar alertas con las acciones del visor.
5. **Working tree compartido:** los archivos del Developer (`shared/api/**`, `LibraryView.tsx`, `SystemTab.tsx`, `SettingsView.tsx`) no se tocaron. La suite completa pasó con su estado actual; un cambio posterior suyo puede requerir re-ejecución.

---

## 8. Entregables

- `frontend/src/features/viewer/DocumentView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/features/search/components/CitationLink.tsx`
- `frontend/src/features/search/components/ResultCard.tsx`
- `frontend/src/features/query/QueryPanel.tsx`
- `frontend/src/App.tsx`
- `frontend/src/styles.css`
- `frontend/src/shared/i18n/dictionaries.ts`
- `docs/architecture/04-api-and-component-contract.md` (§5.3: contrato del visor y citas)
- `tests/frontend/imp5-t02-viewer.test.tsx` (nuevo, 10 pruebas)
- Ajustes de regresión: `t03-search`, `t03-query`, `imp2-t02-clean-viewer`
- Evidencias `reports/implementation/IMP5/evidence/IMP5-T02-designer-{red,focused,suite,typecheck,lint,build,hygiene}.txt`
- **Sin commit** y sin `git add`.
