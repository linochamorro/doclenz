# IMP6-T02 — Designer (UI/UX/a11y/i18n): visor, carpeta nativa, búsqueda, filtros y Excel

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T02` · **Riesgo:** `2`
- **Rol:** `Designer` (sesión hija independiente, OpenCode Harness)
- **Base:** `HEAD b6bd47a` (API/tipos/hooks de `IMP6-T02` ya entregados) · **Fecha:** `2026-12-01`
- **Alcance:** UI de `CA-01`..`CA-05` en `frontend/`, i18n ES/EN, estilos y pruebas en `tests/frontend/`.
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `temporary/` intacto · 0 `git push` · **P4 = 0**.

---

## 1. Dictamen (7 campos)

1. **Dictamen:** **DONE** para la fase Designer de `IMP6-T02`. Los cinco criterios de aceptación quedan implementados con TDD RED→GREEN y **0 regresiones** (suite frontend 332/332).
2. **Cobertura:** `CA-01` visor (cabecera + barra inferior + confirmación de cambios), `CA-02` selector nativo con conteos/límites/recursivo y ruta manual secundaria, `CA-03` ficha estructurada sin OCR crudo, `CA-04` tres filas de filtros con rango de montos y validaciones, `CA-05` exportación Excel en `/library` y `/search` con estados de descarga/error.
3. **Pruebas:** `tests/frontend/imp6-t02-ui.test.tsx` **22/22 passed**; suite frontend completa **40 archivos / 332 tests / 0 failed** (310 previos + 22 nuevos); `pnpm run typecheck = 0`; `pnpm run lint = 0`; `pnpm run build` correcto.
4. **Residuales declarados:** `DES-IMP6-T02-01` (conteo previo de profundidad replicado en el diálogo; el envío real sigue usando `selectBatchFiles`), `DES-IMP6-T02-02` (`webkitdirectory` no ejecutable en jsdom), `DES-IMP6-T02-03` (`date_eq` permanece en contrato/diccionario pero no en la UI), `DES-IMP6-T02-04` (normalización de evidencias para `P4 = 0`).
5. **Calidad:** `check-hygiene.py = 0 findings (P4 = 0)`; sin dependencias nuevas; sin cambios en `frontend/src/shared/api/**`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`, `temporary/`.
6. **Seguridad/Higiene:** sin secretos, sin rutas de host en código/reportes/evidencias, sin `Bearer` ni claves en `localStorage`; la descarga y la importación reutilizan la cookie `HttpOnly` de los hooks de Developer.
7. **Cierre:** commit local en `main` con UI, i18n, estilos, pruebas, contrato de componentes, este reporte y evidencias; **sin push** (`G-12`). Se detiene aquí para `IMP6-T03` (Tester/Auditor).

---

## 2. Cambios por criterio

### `CA-01` — Volver a Biblioteca (`DocumentView.tsx`, `ReceiptEditor.tsx`)
- Cabecera: botón `← Volver a Biblioteca` / `← Back to Library` como primera acción de `.document-actions` (visible en lectura y edición).
- Barra inferior del panel derecho en modo lectura: `Volver a Biblioteca` / `Back to Library` junto a Editar/Eliminar.
- En edición (`isDraft`, legacy o `editMode`), el regreso abre `alertdialog` «Cambios sin guardar» con `Salir sin guardar` y `Seguir editando`; nunca navega en silencio ni descarta el trabajo.
- El diálogo usa `useFocusTrap`, `aria-modal`, `aria-labelledby`/`aria-describedby` y foco inicial en el contenedor.
- Claves nuevas: `viewer.backToLibrary`, `viewer.backToLibraryArrow`, `viewer.unsaved.{title,description,confirm,keepEditing}`.

### `CA-02` — Selector nativo de carpeta (`ImportFolderDialog.tsx`, `importFolder.ts`)
- Flujo principal: `<input type="file" webkitdirectory multiple>` oculto accesible por el botón `Seleccionar carpeta` / `Select folder`.
- Antes de importar se muestra `Carpeta: {name}`, `Archivos soportados: {n}` y `Archivos ignorados: {n}`; los conteos se recalculan al marcar/desmarcar `Incluir subcarpetas (recursivo)`.
- Validaciones con mensaje ES/EN: selección vacía, selección que no es carpeta, sin archivos soportados (PDF/PNG/JPG/JPEG/WEBP), más de 200 archivos, archivos > 50 MB y lote > 512 MB.
- Recursivo: profundidad 0 sin subcarpetas; hasta 5 niveles con la casilla marcada. El envío real conserva `selectBatchFiles` de `useImportBatch` como fuente única; el diálogo solo anticipa el resultado.
- Ruta manual conservada como opción secundaria plegable (`<details>`) para no romper el flujo local existente.
- `LibraryView` usa `useImportBatch` y navega a `/import-review` con el resumen del lote en `sessionStorage`.
- Alineación corregida: `.field.inline-check` fuerza fila horizontal y `width:auto` en el checkbox (antes heredaba la columna de `.field`).
- Claves nuevas: `library.importFolder.{selectFolder,manual.toggle,manual.hint,selection.*}`.

### `CA-03` — Resultados estructurados (`ResultCard.tsx`)
- Con `SearchResult.receipt`: badge Boleta/Factura, serie-correlativo, emisor, RUC, fecha, moneda, subtotal, IGV y total; `matched_items` con `SafeHighlight` (React escapa el contenido, sin HTML).
- Enlace de cita al visor conservado con `page` y `chunk_index`.
- Sin ficha estructurada se mantiene el comportamiento previo: fragmento resaltado como respaldo; nunca se vuelca OCR crudo cuando hay datos estructurados.

### `CA-04` — Filtros ordenados y rango de montos (`SearchFilters.tsx`, `SearchView.tsx`, `styles.css`)
- Fila 1: `Tipo de comprobante` · `Frase exacta` · `Modo`.
- Fila 2: `Fecha desde` · `Fecha hasta` (se retira `Fecha exacta` de la UI; `date_eq` sigue opcional en el contrato del backend).
- Fila 3: `Monto mínimo` · `Monto máximo` (`type="number"`, `step="0.01"`, `min="0"`).
- Validación en vivo: fechas invertidas, monto negativo/no numérico y rango de montos invertido; mensajes `role="alert"`, `aria-invalid` y `aria-describedby`, y botón Buscar deshabilitado mientras haya error.
- Se permite buscar con texto vacío si hay al menos un filtro activo (`hasActiveFilters`); los montos viajan como `amount_min` / `amount_max`.
- Responsive: un columna por debajo de 768 px y 2/3 columnas desde 768 px; cero gradientes.

### `CA-05` — Exportar a Excel (`LibraryView.tsx`, `SearchView.tsx`)
- `/library`: botón `Exportar a Excel` junto a `Importar carpeta`, exportando con el filtro de tipo vigente (`receipt_type` o `null`).
- `/search`: botón en la barra de resultados, habilitado solo con filtros activos y enviando `receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max` y `q` de la búsqueda ejecutada.
- `useExportReceiptsXlsx`: estado `isPending` deshabilita el botón y lo rotula `Exportando…`; éxito anuncia `Excel descargado: {filename}`; error muestra `role="alert"` sin abandonar la vista.
- Claves nuevas: `export.{action,downloading,success,error}`.

### i18n, accesibilidad y theming
- Claves ES/EN añadidas en `dictionaries.ts`; la paridad está garantizada por el tipo `Record<TranslationKey, string>` y por la prueba 22.
- Etiquetas asociadas a cada control, grupos con `aria-label`, `role="status"` para conteos/resúmenes, `role="alert"` para errores y `aria-busy` en descargas.
- Solo tokens semánticos de Claro/Oscuro; verificación estática de `0` gradientes en código y `styles.css`.

---

## 3. TDD RED → GREEN → REFACTOR

| Etapa | Evidencia | Resultado |
|---|---|---|
| RED | `IMP6-T02-designer-red.txt` | **20 failed / 2 passed** de 22: faltaban botones, selector nativo, conteos, ficha estructurada, montos y exportación. |
| GREEN focalizado | `IMP6-T02-designer-green-focused.txt` | **22 passed / 0 failed** |
| Suite frontend | `IMP6-T02-designer-suite-frontend.txt` | **40 archivos / 332 passed / 0 failed** |
| TypeScript | `IMP6-T02-designer-typecheck.txt` | `tsc --noEmit` → **0 errores** |
| ESLint | `IMP6-T02-designer-lint.txt` | `eslint src` → **0 errores** |
| Build | `IMP6-T02-designer-build.txt` | `vite build` → **OK** (`2243` módulos) |
| Higiene | `IMP6-T02-designer-hygiene.txt` | **0 findings (P4 = 0)** |

Desglose de las 22 pruebas:
`CA-01` 5 · `CA-02` 7 · `CA-03` 2 · `CA-04` 4 · `CA-05` 3 · i18n 1.

REFACTOR aplicado: helpers puros `summarizeFolderSelection`/`validateFilters`/`hasActiveFilters`; una sola definición de profundidad en el envío (`selectBatchFiles`); ficha estructurada como rama explícita de `ResultCard`; `viewer.unsaved.*` compartido por cabecera y barra inferior.

---

## 4. Verificación estática

| Check | Comando | Resultado |
|---|---|---|
| Pruebas focalizadas | `cd frontend; pnpm test -- --run ../tests/frontend/imp6-t02-ui.test.tsx` | **22 passed** |
| Suite frontend | `cd frontend; pnpm test` | **332 passed / 0 failed** |
| TypeScript | `cd frontend; pnpm run typecheck` | **0 errores** |
| ESLint | `cd frontend; pnpm run lint` | **0 errores** |
| Build | `cd frontend; pnpm run build` | **OK** |
| Higiene | `uv run --project backend python tools/check-hygiene.py` | **0 findings** |

---

## 5. Autoauditoría visual (skill `impeccable`, modo `audit`)

- **Modo:** `audit` manual. `engine-probe` informa **engine no disponible** (no se instaló ni descargó nada, según la skill y `G-8`).
- **Viewports objetivo:** 1440×900 (escritorio) y 360×800 (móvil). Verificación estática: las nuevas filas de filtros colapsan a una columna por debajo de 768 px; las acciones de cabecera y de resultados usan `flex-wrap`; la ficha de resultado usa `repeat(auto-fit, minmax(min(170px, 100%), 1fr))`; el diálogo mantiene `width: min(100%, 520px)`.
- **Temas:** Claro/Oscuro heredan exclusivamente tokens (`--color-*`, `--radius`, `--font-*`); no se introducen colores ni gradientes literales.
- **Teclado/foco:** el diálogo de importación mantiene el foco inicial en `Seleccionar carpeta` y el trap de `Tab`/`Escape`; el diálogo de cambios sin guardar usa `alertdialog` modal y devuelve el foco al cerrar.
- **Contraste:** los nuevos textos usan `--color-foreground`/`--color-muted-foreground` y fondos `--color-surface`/`--color-background` ya validados en `IMP5`.
- **Limitación:** la ejecución real en navegador (pick nativo de carpetas, overflow a 360 px, capturas) corresponde al Gate E2E de `IMP6-T03`; aquí no se ejecutó Playwright.

---

## 6. Riesgos y observaciones

### 6.1 `DES-IMP6-T02-01` — Conteo previo y profundidad
`summarizeFolderSelection` replica la regla de profundidad 0/5 para informar antes de importar; el `FormData` real sigue construyéndose con `selectBatchFiles` dentro de `useImportBatch`, que es la única fuente de verdad del envío. Si `MAX_IMPORT_DEPTH` cambia en backend, ambos puntos deben actualizarse.

### 6.2 `DES-IMP6-T02-02` — `webkitdirectory` no ejecutable en jsdom
Las pruebas simulan `input.files` y `webkitRelativePath` sobre `File` sintéticos. El comportamiento real del explorador nativo (cancelar, carpeta vacía, permisos del sistema) queda para `IMP6-T03`.

### 6.3 `DES-IMP6-T02-03` — `Fecha exacta` retirada solo de la UI
`search.filter.dateEq` y `SearchRequest.date_eq` se conservan por compatibilidad con el contrato/backend; `SearchView` ya no los envía.

### 6.4 `DES-IMP6-T02-04` — Normalización de evidencias
Vitest imprime la raíz del proyecto y volcados DOM con la ruta del visor. Las evidencias se normalizaron a `<PROJECT_ROOT>` y `<VIEWER_ROUTE>`; no se alteró ningún resultado (`failed`/`passed`) ni el contenido de las pruebas.

### 6.5 Pruebas existentes actualizadas por cambio de producto
- `f05-t00-import-folder.test.tsx` y `f05-t01-a11y.test.tsx`: foco inicial pasa de la ruta manual al selector nativo (nuevo flujo principal).
- `imp-t03-receipts-ui.test.tsx`, `t03-search.test.tsx`: `Fecha exacta` desaparece de la UI y se añaden fechas/montos nuevos.
- `t02-library.test.tsx`, `t03-profiles.test.tsx`, `imp5-t03-pagination-backup.test.tsx`, `f05-t00-import-folder.test.tsx`: mocks de `shared/api/hooks` ampliados con `useImportBatch`/`useExportReceiptsXlsx` (la Biblioteca incorpora ambas capacidades).
- Ninguna aserción se relajó: se sustituyeron expectativas obsoletas por las nuevas etiquetas y por verificación de que un valor inválido nunca llega a la petición.

### 6.6 Pendiente para `IMP6-T03`
- Verificación visual real en 1440×900 y 360×800, Claro/Oscuro y ES/EN.
- Gate E2E con importación real de carpeta y descarga `.xlsx` real.
- Dictamen de Auditor sobre Formula Injection y contrato `import-batch`.

---

## 7. Archivos tocados

**UI/estilos/i18n**
- `frontend/src/features/viewer/DocumentView.tsx`
- `frontend/src/features/viewer/ReceiptEditor.tsx`
- `frontend/src/features/library/LibraryView.tsx`
- `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `frontend/src/features/library/importFolder.ts`
- `frontend/src/features/search/SearchView.tsx`
- `frontend/src/features/search/components/SearchFilters.tsx`
- `frontend/src/features/search/components/ResultCard.tsx`
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `docs/architecture/04-api-and-component-contract.md` (§8)

**Pruebas**
- `tests/frontend/imp6-t02-ui.test.tsx` (nuevo, 22 pruebas)
- `tests/frontend/f05-t00-import-folder.test.tsx`
- `tests/frontend/f05-t01-a11y.test.tsx`
- `tests/frontend/imp-t03-receipts-ui.test.tsx`
- `tests/frontend/imp5-t03-pagination-backup.test.tsx`
- `tests/frontend/t02-library.test.tsx`
- `tests/frontend/t03-profiles.test.tsx`
- `tests/frontend/t03-search.test.tsx`

**Reporte y evidencias**
- `reports/implementation/IMP6/IMP6-T02-designer.md`
- `reports/implementation/IMP6/IMP6-T02-designer-{red,green-focused,suite-frontend,typecheck,lint,build,hygiene}.txt`

Sin cambios en `frontend/src/shared/api/**`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/` ni `temporary/`. Sin dependencias nuevas.

---

## 8. Loop de corrección `IMP6-T03` — A01/A02/A03 (2026-12-02)

- **Base:** `HEAD 7a1e45f` (backend A01 ya corregido: consulta vacía sin filtros devuelve 0).
- **Alcance:** solo UI de `A01` (MEDIUM), `A02` y `A03` (LOW). `A04`–`A07` quedan diferidos para `P-05b` sin cambios.
- **P4 = 0**, sin dependencias nuevas, sin tocar `frontend/src/shared/api/**`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/` ni `temporary/`.

### 8.1 `A01` — No consultar sin texto ni filtros

- `SearchView.tsx` separa la ejecución en un componente hijo `SearchResults`, que es el único que invoca `useSearch`. Mientras no exista un envío válido no se monta y no hay petición: la carga inicial muestra el nuevo estado `search.initial.{title,description}` en lugar de la biblioteca.
- `SearchFilters.tsx` expone `hasSearchInput(query, filters)` y recibe `formError`; «Buscar» vacío muestra `search.validation.required` (ES/EN), no envía y no pinta resultados.
- Sigue permitido buscar solo con filtros (tipo, fechas, montos, frase) y solo con texto libre. El aviso se limpia al teclear o cambiar un filtro.
- La exportación mantiene su condición actual (`hasActiveFilters`) porque `A04` está diferido.

### 8.2 `A02` — Aviso de selección vacía alcanzable

- `ImportFolderDialog.tsx` conserva siempre el resumen de selección (`summarizeFolderSelection(files, recursive)` incluso con 0 archivos), de modo que `library.importFolder.selection.empty` se renderiza y «Importar» queda deshabilitado.
- Se escucha el evento nativo `cancel` del `<input type=file>`: cancelar el explorador limpia la selección y muestra el mismo aviso (el navegador no dispara `change` al cancelar).

### 8.3 `A03` — Contexto de coincidencia solo-OCR

- `ResultCard.tsx` muestra `search.matchContext` con `result.snippet` cuando hay `receipt` pero `matched_items` está vacío. El extracto se normaliza a una línea y se acota a 220 caracteres, con `SafeHighlight`; nunca se vuelca el bloque OCR completo.
- Con `matched_items` presentes se mantiene la ficha limpia sin snippet (prueba 13 existente).

### 8.4 TDD del loop

| Etapa | Evidencia | Resultado |
|---|---|---|
| RED | `IMP6-T02-designer-loop1-red.txt` | **3 failed / 2 passed** (27 tests, filtro `A01|A02|A03`): A01 sin aviso ni bloqueo, A02 sin aviso de vacío, A03 sin extracto. |
| GREEN focalizado | `IMP6-T02-designer-loop1-green-focused.txt` | **27/27 passed** (`imp6-t02-ui.test.tsx`) |
| Suite frontend | `IMP6-T02-designer-loop1-suite-frontend.txt` | **40 archivos / 337 tests / 0 failed** |
| Typecheck | `IMP6-T02-designer-loop1-typecheck.txt` | **0 errores** |
| Lint | `IMP6-T02-designer-loop1-lint.txt` | **0 errores** |
| Build | `IMP6-T02-designer-loop1-build.txt` | **OK** (`2243` módulos) |
| Higiene | `IMP6-T02-designer-loop1-hygiene.txt` | **0 findings (P4 = 0)** |

Pruebas nuevas: `23` (montaje sin consulta + submit vacío con aviso), `24` (filtro de tipo con texto vacío), `25` (solo fecha/monto), `12b` (selección vacía y cancelación del explorador), `14b` (extracto OCR acotado y resaltado).

### 8.5 Ajustes en pruebas existentes

- `t03-search.test.tsx`: paginación, cita y estados ahora envían una búsqueda válida antes de esperar resultados (cambio de producto de `A01`); no se relajó ninguna aserción.
- `imp6-t02-ui.test.tsx`: prueba 22 amplía la paridad ES/EN con `search.initial.*` y `search.matchContext`.

### 8.6 Archivos del loop

- `frontend/src/features/search/SearchView.tsx`
- `frontend/src/features/search/components/SearchFilters.tsx`
- `frontend/src/features/search/components/ResultCard.tsx`
- `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `frontend/src/shared/i18n/dictionaries.ts`
- `frontend/src/styles.css`
- `tests/frontend/imp6-t02-ui.test.tsx`
- `tests/frontend/t03-search.test.tsx`
- `reports/implementation/IMP6/IMP6-T02-designer.md` y `IMP6-T02-designer-loop1-*.txt`

### 8.7 Riesgos y pendientes

- El evento `cancel` de `<input type=file>` requiere navegadores recientes; si no existe, el aviso sigue siendo alcanzable con una selección de 0 archivos vía `change`.
- `A04` (frase ignorada en export y búsqueda solo-texto sin export), `A05` (413 todo-o-nada), `A06` (profundidad/cupos duplicados) y `A07` (desplazamiento del extracto OCR) quedan documentados para `P-05b`.
- La verificación E2E real de los tres puntos corresponde a `IMP6-T03` (Tester).
