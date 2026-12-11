# IMP17-T02 — Designer: Login en una pantalla, modal ancho, visor sticky, «Aplicar» oculto y «Ver todos»

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T02` · **Riesgo:** 2
- **Rol:** Designer (sesión hija independiente, sin suplantación)
- **Base:** `05abd03` · **Fecha:** `2026-12-10` · **P4 = 0**
- **Alcance:** `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md` y este reporte con sus evidencias. **Sin** `backend/`, contratos, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`. Sin commit ni push. Sin autoaprobación.
- **G-11 estricto:** `temporary/` no se leyó, escribió ni borró; no se usó `Remove-Item`.

## 1. Contexto leído

`AGENTS.md`, `STATE.md`, `.agents/roles/designer.md`, `docs/sdd/packages/P-05-IMP17-ux-polish-sticky-viewer-view-all-date-filter.md`, `reports/implementation/IMP17/IMP17-T02-task.md`, `.agents/skills/impeccable/SKILL.md` + `references/{polish,craft-floor}.md`, `docs/architecture/04-api-and-component-contract.md` y el código vigente de `LoginView`, `App`, `ImportFolderDialog`, `DocumentView`, `BulkEditDialog`, `LibraryView`, `SearchView`, `ViewSizeSelector` (nuevo), `dictionaries.ts`, `hooks.ts`, `endpoints.ts` y `styles.css`.

## 2. Modo de la skill impeccable y engine

- **Modo aplicado:** `polish` (refinamiento dentro de la dirección ya aprobada: Dirección A · Mesa de trabajo Navy, cero gradientes, Claro/Oscuro WCAG AA) con el suelo de calidad de `references/craft-floor.md` (función primero, estados completos, reflow, teclado/foco, contraste y consola limpia).
- **Engine:** `scripts/impeccable.cmd engine-probe` → `impeccable: engine 0.1.5 no disponible` (exit `1`). Se declara **no disponible** y se siguió el **procedimiento manual**, sin instalar ni descargar binarios.
- **Evidencia determinista:** sonda real con Chromium headless sobre el build de producción (`vite preview`), mediciones de layout/scroll/overflow y capturas; más pruebas RTL en `tests/frontend/`.

## 3. Entregas por criterio de aceptación

### `CA-01` — Login compacto en 1 pantalla y centrado vertical

Archivos: `frontend/src/App.tsx`, `frontend/src/styles.css`, `frontend/src/features/auth/LoginView.tsx`.

- `Shell` marca el `<main id="main-content">` con `main-content main-content-login` **solo** en `/login`.
- `.main-content-login` es `display: flex; flex-direction: column; padding: 16px` y, desde `@media (min-width: 960px)`, `justify-content: center`. Como `.main-content` ya es `flex: 1` dentro de `.shell-body` (entre topbar y footer), la vista queda centrada en el alto real disponible sin alturas fijas: en la sonda, `main` mide **784 px** a 1440×900 (900 − 64 topbar − 52 footer) y **652 px** a 1366×768.
- `.login-hero-media` usa `aspect-ratio: 16/9` (móvil) y `4/3` (≥960 px) con `max-height: clamp(190px, 34vh, 290px)` y `object-fit: contain`; se retiró `max-height: none` de escritorio y la `min-height: min(560px, calc(100vh - 260px))`.
- Compactación: `.login-split` con `gap: 20px` (48 px en escritorio) y `padding: 8px 0`; `.login-hero` con `gap: 10px` (12 px en escritorio); `.login-panel-header` con `margin-bottom: 14px`; formulario con `padding: 22px` (24 px en escritorio).
- Resultado medido: **0 scroll vertical** a 1440×900 (`900/900`) y 1366×768 (`768/768`), **0 overflow horizontal** (`scrollWidth = clientWidth`) en Claro y Oscuro. En 360×800 se mantiene **1 columna** y `scrollWidth = clientWidth = 360`; el apilado conserva scroll vertical normal (ver `IMP17-T02-I02`).

### `CA-02` — Copy breve y natural del Login

Archivos: `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/features/auth/LoginView.tsx`.

- ES: eyebrow `COMPROBANTES SUNAT · BOLETAS Y FACTURAS`, titular `Organiza tus boletas y facturas en segundos.`, subtítulo `Extrae datos con OCR local, revisa lotes, encuentra comprobantes al instante y exporta a Excel — todo sin salir de tu equipo.`
- EN: `SUNAT RECEIPTS · INVOICES & SALES RECEIPTS` / `Organize your receipts and invoices in seconds.` / `Extract data with local OCR, review batches, find records instantly, and export to Excel — 100% on your machine.`
- Se elimina la lista `.login-hero-points` y las claves `auth.hero.point.{ocr,search,batch}`; no queda la palabra «buscables»/«searchable» en el hero.
- Se conserva el hero con `<img src="/login-hero.png" data-testid="login-hero-image">` y el SVG `login-hero-fallback` (conmutación por `naturalWidth > 0` / `onError`), y la tarjeta `h2` «Iniciar sesión» con `#login-username`/`#login-password`, validación y `role="alert"`.

### `CA-03` — Modal «Importar carpeta» más ancho y compacto

Archivos: `frontend/src/features/library/components/ImportFolderDialog.tsx` (sin cambios de lógica), `frontend/src/styles.css`.

- `.import-folder-dialog`: `width: min(680px, 92vw)`, `max-width: 680px`, `max-height: calc(100vh - 32px)`, `overflow-y: auto`, `padding: 18px 20px` (antes 520 px y `min(90vh, 760px)`).
- Compactación: descripción a 14 px con `margin: 0 0 10px`; `.import-limits` `margin: 0 0 12px`/`padding: 10px 12px`; `.import-origin` `gap: 8px`; `.import-folder-selection` `margin: 0 0 10px`/`padding: 10px 12px`; `.import-folder-manual` más corto; `.import-summary` en rejilla de 2 columnas (`repeat(2, minmax(0, 1fr))`, `gap: 4px 16px`) con el aviso de éxito y las listas a ancho completo; `.import-issues` con `max-height: 96px` y scroll propio.
- Sonda: 680×401 px a 1440×900 y 1366×768, **sin scroll interno** y con «Importar»/«Cancelar» dentro del viewport; 331 px (92vw) × 476 px a 360×800, sin overflow horizontal. Picker nativo, fallback `webkitdirectory`, checkbox de subcarpetas, ruta manual y estados normal/carga/éxito/error intactos.

### `CA-04` — Imagen del Visor fija (sticky) en escritorio

Archivos: `frontend/src/styles.css` (sin cambios en `DocumentView.tsx`).

- En `@media (min-width: 768px)`: `.viewer-pages { position: sticky; top: calc(64px + 1rem); align-self: start; display: flex; flex-direction: column; max-height: calc(100vh - 6rem); overflow: hidden; }` y `.viewer-pages .image-container, .viewer-pages .ocr-panel { flex: 1 1 auto; min-height: 0; overflow: auto; overscroll-behavior: contain; }`.
- `.viewer-grid` recibe `align-items: start` para que la columna no se estire.
- Zoom 50–300 %, `data-can-pan` y `drag-to-pan` no se tocan; la pestaña `Texto OCR` también scrollea dentro de la columna.
- Sonda a 1440×900: `.viewer-pages` top **225 → 80** tras `scrollTo(0, 650)` (fija), pestañas visibles bajo el topbar (bottom 64), columna derecha de 2073 px desplazándose (`top` 225 → −425), imagen visible. En 360×800: `position: static`, 1 columna, `scrollWidth = clientWidth = 360`.

### `CA-05` — «Aplicar a seleccionados» desaparece tras guardar

Archivo: `frontend/src/features/search/components/BulkEditDialog.tsx`.

- Con `result !== null` **no se renderiza** `[data-testid="bulk-apply"]` (ni deshabilitado): quedan el resumen (`bulk-result`: actualizados / sin permiso / inexistentes) y `Cerrar`, que pasa a `button-primary`.
- Sin resultado, «Aplicar a seleccionados» sigue visible y se habilita solo con `!busy` y al menos un campo marcado; `handleApply` aborta además si `result !== null`.
- Se retira el estado `applied`/`markDirty` (ya no aplica) sin tocar el snapshot `bulkDocumentIds` de `SearchView` ni la exclusividad error/resultado.

### `CA-06` — «Ver todos» en Biblioteca y Búsqueda

Archivos: `frontend/src/shared/ui/ViewSizeSelector.tsx` (nuevo), `frontend/src/features/library/LibraryView.tsx`, `frontend/src/features/search/SearchView.tsx`, `frontend/src/styles.css`, `frontend/src/shared/i18n/dictionaries.ts`.

- `ViewSizeSelector` es un `<label for>` + `<select>` accesible (`ViewSizeValue = number | "all"`) con «Todos»/«All» al final; se reutiliza en ambas vistas.
- Biblioteca: `10 / 25 / 50 / Todos` (default **10**); Búsqueda: `20 / 50 / Todos` (default **20**). Cambiar el tamaño reinicia página y selección.
- «Todos» envía **`page_size=1000`** (`ALL_PAGE_SIZE`); el tamaño que informe el backend se adopta solo si no estamos en «Todos» (se conserva el comportamiento previo de `SearchView`).
- Paginación: se muestra solo si `total > pageSize` (en «Todos» con ≤1000 registros queda oculta; si hubiera más de 1000, reaparece para no dejar filas inalcanzables).
- Scroll limpio: `.table-scroll-all` (`max-height: 64vh; overflow-y: auto; overscroll-behavior: contain`) y `.result-list-scroll` (`max-height: 62vh; overflow-y: auto`).
- Selección/export/edición en lote sobre todo lo filtrado: la selección se calcula sobre las filas cargadas (hasta 1000) y `export selected` envía sus `document_ids`; probado con 12 documentos (Biblioteca) y 25 resultados (Búsqueda).
- Filtros, export global, borrado/edición en lote y «← Atrás» se mantienen sin cambios.

## 4. TDD RED → GREEN

Se escribieron primero 3 suites nuevas y se ejecutaron contra `05abd03` sin tocar `frontend/src/`:

- RED: **3 suites fallidas · 19 fallidas | 7 aprobadas (26)** → `reports/implementation/IMP17/evidence/IMP17-T02-red.txt`.
- GREEN: **5 suites · 39/39** (las 3 nuevas + 2 suites existentes actualizadas) → `IMP17-T02-green.txt`.

| Suite | CA | Pruebas |
|---|---|---|
| `tests/frontend/imp17-t02-login.test.tsx` | `CA-01`/`CA-02` | 8 (copy ES/EN exacto, sin «buscables» ni viñetas, tarjeta y hero/fallback, centrado por flex, `clamp` + `contain`, 2 columnas/1 columna/0 gradientes) |
| `tests/frontend/imp17-t02-layout.test.tsx` | `CA-03`/`CA-04` | 6 (680×92vw sin tope 520, compactación y rejilla del resumen, picker/fallback, sticky solo ≥768 con scroll interno, no-sticky base, zoom/pan intactos) |
| `tests/frontend/imp17-t02-bulk-view-all.test.tsx` | `CA-05`/`CA-06` | 12 (sin «Aplicar» con resultado y «Cerrar» primario, exclusividad error/éxito, selectores ES/EN, `page_size=1000`, paginación oculta, scroll, selección+export de todo lo filtrado) |

### Pruebas existentes actualizadas (sin debilitar)

- `tests/frontend/imp16-t01-login-split.test.tsx`: el copy afirmado pasa al vigente del paquete y las aserciones de «3 puntos» se invierten a **0** (el requisito aprobado retira las viñetas). Se conservan hero, fallback, `naturalWidth`, tarjeta, 2 columnas, 1 columna móvil y 0 gradientes; solo se amplió la ventana del bloque CSS.
- `tests/frontend/imp16-t01-bulk-edit.test.tsx`: el caso «Aplicar deshabilitado tras éxito» se sustituye por «Aplicar ausente + Cerrar primario»; el caso de reintento conserva y refuerza el snapshot congelado (ahora verifica que un error **no** descarta la selección). Se consolidan dos casos de exclusividad en uno (6 → 5 pruebas del archivo).
- Ninguna otra prueba se relajó ni se eliminó; no se añadieron stubs innecesarios a mocks existentes.

## 5. Verificación estática y de suite

| Comprobación | Resultado | Evidencia |
|---|---|---|
| `pnpm typecheck` (`tsc --noEmit`) | 0 errores | `IMP17-T02-static.txt` |
| `pnpm lint` (`eslint src`) | 0 errores | `IMP17-T02-static.txt` |
| `pnpm build` (`tsc` + `vite build`) | 0 errores (aviso preexistente de chunk > 500 kB) | `IMP17-T02-static.txt` |
| `pnpm test` | **82 suites / 659 pruebas, 0 fallos** | `IMP17-T02-suite.txt` |
| `tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP17-T02-hygiene.txt` |
| `temporary/` (`G-11`) | **intacto**: no se leyó, escribió ni borró | `git status` sin cambios ahí |
| Commit/push | Ninguno | — |

Línea base previa: 79 suites / 634 pruebas. Delta: **+3 suites / +25 pruebas** (26 nuevas − 1 consolidada en `imp16-t01-bulk-edit`).

## 6. QA visual (impeccable · manual) y accesibilidad

Sonda real con Chromium headless sobre `pnpm build` servido con `vite preview` (`localhost:4180`, sin backend). Datos sintéticos inyectados con `page.route`. Teardown: **0 listeners** en 4180, 8000 y 5173.

| Vista | Columnas | Scroll vertical | Overflow X | Hero | Puntos | `pageerror` |
|---|---|---|---|---|---|---|
| Login ES Claro 1440×900 | 2 | **NO** (900/900) | 0 | 290 px | 0 | 0 |
| Login EN Claro 1440×900 | 2 | **NO** | 0 | 290 px | 0 | 0 |
| Login ES Oscuro 1440×900 | 2 | **NO** | 0 | 290 px | 0 | 0 |
| Login ES Claro 1366×768 | 2 | **NO** (768/768) | 0 | 261 px | 0 | 0 |
| Login ES 360×800 Claro/Oscuro | 1 | Sí (apilado) | 0 | 185 px | 0 | 0 |
| Modal carpeta 1440/1366 | — | Sin scroll interno | 0 | — | — | 0 |
| Modal carpeta 360 | — | Sin scroll interno | 0 | — | — | 0 |
| Visor sticky 1440 | 2 | Sí (datos) | 0 | fija a 80 px | — | 0 |
| Visor 360 | 1 | Sí | 0 | `static` | — | 0 |

- Capturas: `IMP17-T02-login-es-{light,dark}-1440x900.png`, `IMP17-T02-login-es-light-1366x768.png`, `IMP17-T02-login-es-{light,dark}-360x800.png`, `IMP17-T02-login-en-light-1440x900.png`, `IMP17-T02-viewer-sticky-1440-{before,after}.png`, `IMP17-T02-modal-{1440x900,1366x768,360x800}.png`.
- Contraste: no se introducen colores nuevos; el selector usa `--color-muted-foreground` (7.24:1 Claro / 9.09:1 Oscuro) sobre `--color-background`, `--color-control-surface` y `--color-control-border` (≥3:1) ya validados en `IMP12-T02`. Cero gradientes en los bloques nuevos.
- Teclado/foco: el `<select>` tiene `label for` explícito y anillo `:focus-visible` global; los diálogos conservan su focus trap; el sticky no altera el orden de tabulación.
- El hero en Oscuro deja bandas del contenedor a los lados porque la ilustración es 4:3 con `contain` (requisito del paquete); se conserva la observación de `IMP16-T01` sobre integrar la imagen en tema Oscuro.

## 7. Incidencias (append-only, 7 campos)

| ID | Fecha | Severidad | Contexto | Causa | Solución | Verificación | Límites |
|---|---|---|---|---|---|---|---|
| `IMP17-T02-I01` | 2026-12-10 | Media | `CA-04`: el paquete pide `top: 1rem` para la columna sticky | El topbar es `position: sticky` de 64 px; con `top: 1rem` las pestañas Imagen/Texto OCR y la barra de zoom quedaban ocultas bajo la barra superior al hacer scroll | Se aplica `top: calc(64px + 1rem)` conservando el 1 rem de aire y el resto del contrato (`align-self: start`, `max-height: calc(100vh - 6rem)`) | Sonda real: `tabsTop = 80` con `topbarBottom = 64`; pestañas, zoom e imagen visibles tras 650 px de scroll; prueba de layout actualizada | Desviación literal del paquete; la decisión final es de Architect/CTO/Tester (se documenta aquí, no se autoaprueba) |
| `IMP17-T02-I02` | 2026-12-10 | Info | `CA-01`: a 360×800 el Login sigue scrolleando en vertical (862/800) | El apilado móvil suma hero + copy + tarjeta; el CA solo exige 1 columna y **cero overflow horizontal** en móvil | Se compactó el hero y se dejó `justify-content: flex-start` en móvil para que el contenido alto siga siendo alcanzable | `scrollWidth = clientWidth = 360` en Claro y Oscuro; 0 scroll vertical en 1440/1366 | Si Lino quiere móvil también en una pantalla, requiere recortar copy/tarjeta: decisión de producto |
| `IMP17-T02-I03` | 2026-12-10 | Info | La copia de trabajo contiene cambios en `backend/`, `docs/architecture/openapi-v1.json`, `contracts-manifest.json` y pruebas de `IMP17-T01` | Otro subagente de la misma fase trabaja en paralelo sobre el backend (filtro de fechas y `page_size <= 1000`) | No se tocó nada de `backend/` ni los contratos desde esta tarea; el frontend solo consume `page_size=1000` | `git status` distingue rutas de backend ajenas a este reporte | Architect debe coordinar el orden de commit; `CA-06` end-to-end depende de `IMP17-T01` |
| `IMP17-T02-I04` | 2026-12-10 | Info | La sonda del modal no pudo simular una carpeta elegida | `<input webkitdirectory>` de Playwright exige una ruta de directorio real y esta tarea no puede crear scratch fuera de `temporary/` (G-11) ni en `%TEMP%` | Se midió el estado inicial del modal (680 px, sin scroll) y la compactación del resumen/incidencias queda cubierta por pruebas unitarias | Capturas y `IMP17-T02-modal-probe.json` | El Tester debe validar con una carpeta real el flujo completo (resumen + progreso + éxito) |

## 8. Límites y handoff (sin autoaprobación)

- No se ejecutó el Gate E2E ni QA con `Uvicorn` real: la verificación con backend real, `page_size=1000` efectivo (que depende de `IMP17-T01`) y una carpeta local real corresponde al Tester independiente.
- El dictamen de Auditor (a11y, i18n, temas, rendimiento de 1000 registros) y la validación manual de Lino quedan pendientes; este reporte **no aprueba** `CA-01..CA-06`.
- `docs/sdd/tasks.md`, `STATE.md`, `docs/images/` y `temporary/` no se modificaron. Sin commit ni push.
- Se actualizó `docs/architecture/04-api-and-component-contract.md` (§18 marcado como superado y nuevo §19 con los contratos de esta tarea).

## 9. Evidencias (`reports/implementation/IMP17/evidence/`)

- `IMP17-T02-red.txt` — RED de las 3 suites nuevas (19 fallidas | 7 aprobadas).
- `IMP17-T02-green.txt` — 5 suites / 39 pruebas en verde (con nombres).
- `IMP17-T02-suite.txt` — suite completa 659/659.
- `IMP17-T02-static.txt` — `typecheck`, `lint` y `build`.
- `IMP17-T02-hygiene.txt` — `check-hygiene` = 0 y nota de `temporary/`.
- `IMP17-T02-visual.txt` + `IMP17-T02-visual-probe.json` — Login y visor sticky (mediciones).
- `IMP17-T02-modal-probe.json` — modal de carpeta (mediciones).
- Capturas: `IMP17-T02-login-es-light-1440x900.png`, `IMP17-T02-login-en-light-1440x900.png`, `IMP17-T02-login-es-dark-1440x900.png`, `IMP17-T02-login-es-light-1366x768.png`, `IMP17-T02-login-es-light-360x800.png`, `IMP17-T02-login-es-dark-360x800.png`, `IMP17-T02-viewer-sticky-1440-before.png`, `IMP17-T02-viewer-sticky-1440-after.png`, `IMP17-T02-modal-1440x900.png`, `IMP17-T02-modal-1366x768.png`, `IMP17-T02-modal-360x800.png`.

## Addendum Loop 2 (Auditor `M01-R` · 2026-12-11 · HEAD `ecd8521`)

### Defecto y contrato

El export de seleccionados (`CA-06`/`CA-04`) usaba `GET receipts/export.xlsx?document_ids=…&document_ids=…`. Con «Ver todos» la selección puede llegar a **1000 ids** y la URL superaba el límite práctico de cabecera/línea de petición del navegador (fallo real al exportar lotes grandes). El Developer añade en paralelo `POST /api/v1/receipts/export.xlsx` con cuerpo JSON `ExportSelectionRequest{document_ids: string[]}` (1..1000) y conserva el GET global por filtros. Verificado en el árbol: `backend/app/modules/receipts/schemas.py` declara `document_ids: list[str] = Field(min_length=1, max_length=1000)` con `extra="forbid"`, y `routes.py` registra el `POST` en la misma ruta.

### Cambios (solo frontend + pruebas + documentación)

1. **`shared/api/client.ts`** — `requestBlob` acepta `RequestBlobOptions { signal?, method?, body? }`; el método por defecto sigue siendo `GET` y se mantiene el segundo argumento posicional `AbortSignal` (detectado por estructura, sin romper llamadas existentes). Con `body`: `Content-Type: application/json`, `JSON.stringify`, `credentials: "include"`; misma semántica de error (401 notifica `onUnauthorized`, 403 → `forbidden`, resto `http_<status>`).
2. **`shared/api/endpoints.ts`** — `exportReceiptsXlsx(params)` ya **no serializa `document_ids`** (solo filtros activos); nuevo `exportReceiptsSelected()` que expone la misma ruta para el `POST`.
3. **`shared/api/v1-planned-types.ts`** — `ExportSelectionRequest` como alias del contrato congelado (`Frozen["ExportSelectionRequest"]` de `schema.ts`, generado por el Developer) y comentario actualizado de `ExportReceiptsParams.document_ids`.
4. **`shared/api/hooks.ts`** — `useExportReceiptsXlsx` poda ids vacíos y elige transporte: **POST** con `{ document_ids }` si hay selección (1..1000) y **GET** por filtros para el export global. En ambos casos descarga con `saveBlobAs` y conserva el nombre del `Content-Disposition` (o el fallback diario).
5. **`docs/architecture/04-api-and-component-contract.md`** — bullet nuevo en §19 con el contrato del Loop 2.

No se tocó `backend/`, `schema.ts`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`.

### TDD RED → GREEN

- Suite nueva `tests/frontend/imp17-t02-loop2-export.test.tsx` (11 pruebas): `requestBlob` GET/cookie/`AbortSignal`, POST JSON con cabecera y cuerpo, 403 del POST, endpoint global sin ids (1000), endpoint POST, hook con selección (POST + descarga), hook global (GET), 1000 ids en el cuerpo con URL corta, ids vacíos → GET, 422 sin descarga.
- Actualizada `tests/frontend/imp12-t02-paseb-api.test.tsx` (caso 2): antes afirmaba ids repetidos en la URL; ahora garantiza que el GET **nunca** los serializa (incluidos 1000) y que `exportReceiptsSelected` existe. No se debilita: el envío de ids sigue verificado, en el cuerpo del POST.
- RED: **7 fallidas | 10 aprobadas (17)** → `IMP17-T02-loop2-red.txt`.
- GREEN: **39/39** en 4 suites (nueva + `imp12-t02-paseb-api` + `imp6-t02-api` + `f05-t01-download`, estas dos últimas como regresión del cliente y del hook) → `IMP17-T02-loop2-green.txt`; la suite nueva se repitió **5 veces** (11/11 en cada una).

### Post/Get, suite y estáticos

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Selección (1..1000 ids) | **POST** `receipts/export.xlsx` con `{document_ids}`; URL sin ids | pruebas 7 y 9 + verde |
| Export global por filtros | **GET** `receipts/export.xlsx?receipt_type=…`; sin `document_ids` | pruebas 5 y 8 |
| `pnpm typecheck` / `pnpm lint` / `pnpm build` | 0 errores | `IMP17-T02-loop2-static.txt` |
| `pnpm test` | **83 suites / 670 pruebas, 0 fallos** (base 659; +11) | `IMP17-T02-loop2-suite.txt`, `IMP17-T02-loop2-suite-run.txt` |
| `tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | salida en este turno |
| `temporary/` (`G-11`) | intacto: no se leyó, escribió ni borró | `git status` sin cambios ahí |

**Observación de estabilidad:** una corrida completa intermedia (00:28) reportó `1 failed | 669 passed`; el nombre del caso se perdió al recortar la salida. No se reprodujo en las 5 corridas completas posteriores (todas 670/670) ni en 5 corridas consecutivas de la suite nueva. Se deja constancia para que el Tester lo vigile; no hay señal de que provenga de este cambio.

### Límites y handoff (Loop 2)

- El POST se verificó con `fetch` simulado y el contrato real del backend ya presente en el árbol; la prueba extremo a extremo con `Uvicorn` y 1000 ids reales corresponde al Tester/Gate E2E.
- No se autoaprueba: `M01-R` y el resto del dictamen siguen en manos del Auditor independiente.
- Sin commit ni push. `temporary/` intacto.

### Evidencias del Loop 2 (`reports/implementation/IMP17/evidence/`)

- `IMP17-T02-loop2-red.txt` — RED (7 fallidas | 10 aprobadas).
- `IMP17-T02-loop2-green.txt` — 39/39 (4 suites, nombres incluidos).
- `IMP17-T02-loop2-static.txt` — `typecheck`, `lint`, `build`.
- `IMP17-T02-loop2-suite.txt` y `IMP17-T02-loop2-suite-run.txt` — suite 670/670 y corridas de estabilidad.


