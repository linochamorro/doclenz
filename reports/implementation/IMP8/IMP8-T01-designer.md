# IMP8-T01 — Designer (UI/UX, i18n, estilos y pruebas de `CA-01`..`CA-04`)

- **Bloque:** `P-05-IMP8` · **Tarea:** `IMP8-T01` · **Rol:** `designer` · **Fecha:** `2026-12-02`
- **Base Git:** `562f2d1` (hooks ya extraídos; sin push)
- **Alcance:** 100 % frontend (`frontend/`, `tests/frontend/`, contrato de componentes UI). Sin cambios de contrato backend, sin dependencias nuevas.
- **Estado:** `DONE` — `CA-01`..`CA-04` implementados con TDD RED→GREEN.
- **P4 = 0** · sin `git push` (`G-12`) · sin tocar `tests/e2e/`, `backend/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md` ni `temporary/`.

## 1. Decisiones visuales y de UI

### `CA-01` — Accesos rápidos reales (`HomeView.tsx`)

| Acción | Implementación | Motivo de diseño |
|---|---|---|
| `Subir comprobante` | `<button type="button" class="quick-link">` que abre sincrónicamente `<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" data-testid="home-upload-input" class="visually-hidden-file">` y consume `useReceiptUpload` | El gesto del usuario debe contener la apertura del selector nativo (restricción de navegadores). Se reutiliza el hook del Developer: validación, progreso por fases y navegación quedan en una sola implementación. |
| Progreso en Inicio | `UploadProgressMeter` compartido (`data-testid="home-upload-progress"`) + error `role="alert"` dentro del panel de accesos | Mismo lenguaje visual que Biblioteca (barra plana, texto vivo). Una sola fuente del progreso: Inicio no duplica el estado de Biblioteca. |
| `Importar carpeta` | `<button class="quick-link">` → `useFolderImportWorkflow().openImport()`; el mismo `ImportFolderDialog` se renderiza en Inicio | El usuario no abandona Inicio; se conserva progreso real por archivo, duplicados y `/import-review`. Solo visible con `canImportFolder(user)`, coherente con Biblioteca. |
| `Buscar` | `<Link class="quick-link" to="/search?focus=query">` | La navegación es semánticamente un enlace (teclado, abrir en pestaña). El foco se resuelve al montar `SearchView`. |

- `.quick-link` conserva la apariencia de Dirección A; se añade un reset para `button.quick-link` (`width: 100%`, `font: inherit`, `text-align: left`, `cursor: pointer`) sin gradientes.
- `SearchView` usa `useSearchParams`: enfoca `#search-query` **solo** con `?focus=query`. Una visita normal a `/search` no roba el foco (cubierto por prueba).
- El estado vacío de Inicio mantiene su enlace accionable a Biblioteca (sin cambios).

### `CA-02` — Progreso individual (`DropZone.tsx` + `UploadProgressMeter.tsx` + `LibraryView.tsx`)

- Se extrae `features/library/components/UploadProgressMeter.tsx`: `<progress role="progressbar" aria-valuenow aria-valuemin aria-valuemax value max={100}>` + una única etiqueta `role="status" aria-live="polite"`.
- Fases (ES/EN):
  - `uploading`: `Subiendo {name}: {percent} %…` (0–35).
  - `processing`: `Procesando OCR y extrayendo datos… {percent} %` (35–92). La barra pulsa de forma plana (`@keyframes upload-progress-pulse`, opacidad 1→0.45) y respeta `prefers-reduced-motion`; cero gradientes.
  - `completed`: `Completado: {name} (100 %)`.
- Nombre saneado con `safeDisplayName` (sin rutas, máx. 120 caracteres). Si no hay nombre se usan variantes `uploadingNoName` / `completedNoName`.
- `LibraryView` deja de pintar el `<p class="state-loading">` externo: **una sola** etiqueta viva.
- Claves i18n: `library.upload.uploading`, `.uploadingNoName`, `.processing`, `.completed`, `.completedNoName` (ES/EN).

### `CA-03` — Campos completos (`ReceiptEditor.tsx` + `styles.css`)

- `FieldDef` amplía `layout?: "full" | "twoThirds"` y `multiline?: boolean`.
- Emisor: `issuer_ruc` compacto; `issuer_name` `twoThirds` (2/3 en ≥1024 px, fila completa por debajo); `issuer_address` `full` + `multiline`.
- Cliente: `customer_doc_type` y `customer_doc_number` en fila; `customer_name` `full`; `customer_address` `full` + `multiline`.
- Cabecera y montos conservan su grilla (sin reorganizar lo ya validado).
- Edición: `<textarea rows={2} class="field-textarea">` para direcciones; `<textarea rows={2} class="item-description">` para la descripción del ítem.
- Lectura: `<span class="readonly-value readonly-value-multiline">` con `white-space: pre-wrap; overflow-wrap: anywhere;`.
- CSS: `.receipt-field-grid .field-full { grid-column: 1 / -1 }`; `.field-two-thirds` ocupa la fila completa y `span 2` en ≥1024 px; `.field` con `min-width: 0`; textareas `width: 100%` + `resize: vertical`; `.item-description-cell { min-width: 260px }` dentro de `.table-scroll` (el scroll interno evita desplazar la página).

### `CA-04` — Modal solo carpetas (`ImportFolderDialog.tsx`)

- Se retiran el botón `Seleccionar archivos`, su input (`data-testid="import-files-input"`), el estado `source`, `filesInputRef`, `handleFilesChange` y los textos de archivos sueltos.
- Se conserva: `Seleccionar carpeta` (`webkitdirectory multiple`, `data-testid="import-folder-input"`), nota de confirmación local, checkbox `Incluir subcarpetas (recursivo)`, resumen carpeta/soportados/ignorados, límites `200 / 50 MB / 512 MB` (+ 5 niveles), progreso real (`import-progress`, `import-progress-text`), `<details>` de ruta manual y `state` de éxito/error.
- `summarizeBatchSelection(files, recursive, "folder")` se mantiene como única vía del modal; la lógica pura conserva la rama `"files"` por compatibilidad, pero ya no hay ruta de UI que la active.
- Testids de `IMP7` intactos: `import-folder-input`, `import-progress`, `import-progress-text`, `import-folder-summary`, `import-duplicate-*`, `import-save-blocked`.

## 2. TDD — RED → GREEN

- **RED:** `pnpm --dir frontend exec vitest run ../tests/frontend/imp8-t01-{home-ui,progress-ui,editor-layout,import-dialog}.test.tsx` → **4 archivos fallidos, 16 pruebas fallidas, 3 aprobadas** (las 3 validaban ausencia/foco y ya eran ciertas). Evidencia: `reports/implementation/IMP8/evidence/IMP8-T01-ui-red.txt`.
- **GREEN:** las mismas 4 suites → **4 archivos, 19/19 pruebas**. Evidencia: `evidence/IMP8-T01-ui-green.txt`.
- Pruebas nuevas:
  1. `imp8-t01-home-ui.test.tsx` (6): clic abre el input oculto; `as_draft` real en `FormData` (`review_status=draft`, `profile_id=auto`); progreso vivo; error de extensión sin API; modal en Inicio sin navegar; `Buscar` navega con foco; visita normal no roba foco; cierre del modal sin navegación.
  2. `imp8-t01-progress-ui.test.tsx` (4): una sola etiqueta por fase, `aria-valuenow` correcto, pulso en `processing`, `completed` al 100 % con nombre saneado y ausencia total sin progreso.
  3. `imp8-t01-editor-layout.test.tsx` (5): textareas `rows=2` y clases `field-full`/`field-two-thirds`; lectura multilínea; descripción amplia; en lectura no hay textareas.
  4. `imp8-t01-import-dialog.test.tsx` (4): sin `import-files-input` ni botón de archivos; carpeta/nota/recursivo/límites/ruta manual; resumen de carpeta; inglés.

## 3. Ajustes a pruebas legacy (sin reducir cobertura)

| Archivo | Ajuste | Motivo |
|---|---|---|
| `imp-t02-auth-ux.test.tsx` | Test 17 espera `button` para Subir/Importar y `Link` `Buscar` → `/search?focus=query` | `CA-01`: los accesos ya no son enlaces pasivos a Biblioteca. |
| `imp4-t02-progreso-navegacion.test.tsx` | Tests 2/3 pasan `fileName` y los textos nuevos; test 10 deja de esperar 2 etiquetas y verifica 1 sola + `aria-valuenow` 35 | `CA-02`: fases explícitas y eliminación del texto duplicado. |
| `imp7-t02-ui.test.tsx` | Tests 1/1b/2/2b usan `selectFolder` (archivos con `webkitRelativePath`); test 12 retira `selectFiles`/`limits.textFiles`, añade claves de progreso y exige ausencia de `import-files-input` | `CA-04`: modal exclusivo de carpeta. Cobertura de progreso, duplicados y `/import-review` intacta. |
| `imp7-t02-loop1.test.tsx` | `makeFile` acepta ruta relativa; `selectFolder` | Igual que arriba, conservando la prueba del 100 % antes de navegar. |
| `imp7-t03-progress.test.tsx` | `makeFile` con ruta relativa; `selectFolder` | Igual que arriba, conservando la observación real de la barra. |
| `t03-search.test.tsx` | `renderSearch` envuelve `SearchView` en `MemoryRouter` | `useSearchParams` requiere contexto de router (la app real lo tiene). |
| `imp6-t02-ui.test.tsx` | Los 6 renders de `SearchView` se envuelven en `MemoryRouter` | Mismo motivo; ninguna aserción cambió. |
| `App.test.tsx`, `shell.test.tsx`, `i18n.test.tsx`, `f05-t01-a11y.test.tsx` | Los mocks de `shared/api/hooks` añaden `useUploadDocument`, `useQuota`/`useProfiles` (si faltaban), `useImportFolder` y `useImportBatchSequential` | Inicio consume los hooks compartidos de subida/importación. |

## 4. Accesibilidad, i18n y responsive

- **A11y:** `<progress role="progressbar">` con `aria-valuenow/min/max`; etiqueta `role="status" aria-live="polite"`; errores `role="alert"`; input de archivo oculto pero accionable por botón; `aria-busy` en el botón de subida; foco programático verificable; dialogo con `focus trap` existente.
- **i18n:** claves nuevas completas ES/EN; `i18n.test.tsx` y la paridad `es`/`en` siguen en verde. Se retiraron `library.importFolder.selectFiles` y `limits.textFiles`.
- **Temas:** solo tokens semánticos (`--color-*`), cero gradientes (test `no-gradients` en verde), pulso por opacidad compatible con Claro/Oscuro y `prefers-reduced-motion`.
- **Responsive:** grilla de campos con `min-width: 0`; `twoThirds` colapsa a fila completa por debajo de 1024 px; textareas `width: 100%`; tabla de ítems dentro de `.table-scroll` con descripción `min-width: 260px`; accesos de Inicio en `repeat(auto-fit, minmax(min(160px, 100%), 1fr))`. La comprobación de 0 overflow en navegador real (1440×900 y 360×800) se revalida en el Gate E2E de `IMP8-T02`.

## 5. Archivos

| Archivo | Cambio |
|---|---|
| `frontend/src/features/home/HomeView.tsx` | Accesos rápidos reales, input oculto, progreso/error y modal en Inicio. |
| `frontend/src/features/library/components/UploadProgressMeter.tsx` | **Nuevo** medidor compartido de las 3 fases. |
| `frontend/src/features/library/components/DropZone.tsx` | Consume el medidor; `fileName` opcional; textos nuevos. |
| `frontend/src/features/library/LibraryView.tsx` | Retira el estado de progreso duplicado. |
| `frontend/src/features/library/components/ImportFolderDialog.tsx` | Modal exclusivo de carpeta. |
| `frontend/src/features/search/SearchView.tsx` | Foco con `?focus=query`. |
| `frontend/src/features/viewer/ReceiptEditor.tsx` | Layout de campos, textareas y lectura multilínea. |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves ES/EN nuevas/renombradas; retiradas las de archivos sueltos. |
| `frontend/src/styles.css` | `.field textarea`, `field-full`, `field-two-thirds`, multilínea, descripción de ítems, pulso y reset de `button.quick-link`. |
| `docs/architecture/04-api-and-component-contract.md` | §9 corregido (origen único) y §10 con los contratos de UI de `IMP8-T01`. |
| `tests/frontend/imp8-t01-*.test.tsx` | 4 archivos nuevos (19 pruebas). |
| `tests/frontend/*` legacy | Ajustes de la tabla §3. |
| `reports/implementation/IMP8/evidence/IMP8-T01-ui-*.txt` | RED, GREEN y verificación estática. |

## 6. Verificación

| Comando | Resultado |
|---|---|
| `pnpm --dir frontend test -- --run` | **400 passed / 0 failed** (50 archivos; 381 previas + 19 nuevas) |
| `pnpm --dir frontend typecheck` | 0 errores |
| `pnpm --dir frontend lint` | 0 errores |
| `pnpm --dir frontend build` | OK (2247 módulos; advertencia preexistente de chunk > 500 kB) |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

## 7. Residuales y notas

- La verificación de overflow horizontal en navegador real (1440×900 / 360×800, Claro/Oscuro, ES/EN) queda para el Gate E2E de `IMP8-T02`; aquí se cubre por clases/estructura y pruebas de DOM.
- `importFolder.ts` conserva la rama `"files"` de `summarizeBatchSelection` por compatibilidad de API interna; no existe ya ningún camino de UI que la use. No se eliminó para no ampliar el alcance del paquete.
- El medidor reutiliza las clases `.drop-zone-progress*` y añade `.upload-progress*`; no se duplicó CSS de barra.
- Sin dependencias nuevas, sin llamadas externas, sin datos reales.

## 8. Problemas

Ninguno bloqueante. Dos loops de prueba resueltos durante el desarrollo: locale por defecto en jsdom (se fija `es` en `beforeEach`) y saneamiento de una ruta de ejemplo en la prueba (ruta relativa, P4 = 0).

- Designer: `designer` (OpenCode Harness) · `2026-12-02`
