# DocLenz — Contratos de API, puertos y componentes (`04-api-and-component-contract`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`  
*(La superficie congelada de F01 se exporta desde FastAPI y se protege con guardia SHA-256.)*

## 1. Superficie implementada y exportada en F01

El archivo `openapi-v1.json` contiene exclusivamente operaciones montadas por la aplicación FastAPI actual. No incluye rutas planificadas para fases posteriores.

### Salud
- `GET /api/v1/health` — Estado del servicio.

### Autenticación y preferencias
- `POST /api/v1/auth/login` — Inicio de sesión.
- `POST /api/v1/auth/logout` — Cierre de sesión y revocación de la sesión.
- `GET /api/v1/auth/me` — Perfil actual, rol y preferencias (`es`/`en`, `light`/`dark`).
- `PATCH /api/v1/auth/me/preferences` — Actualizar preferencias o contraseña propia.

> **Revocación de sesión (`IMP5-T01`, `C-16`):** `POST /api/v1/auth/logout` incrementa `session_version`, por lo que invalida **todos** los tokens vigentes del usuario (cookie del navegador y Bearer de CLI/pestañas). Es intencional para el equipo local; no existe denylist por `jti`.
>
> **Sesión de jornada (`IMP9-T01`):** `POST /api/v1/auth/login` emite un token con TTL de 8 h (`TOKEN_TTL_SECONDS = 28 800`), aplicado a la vez al claim `exp`, a `expires_in` y al `Max-Age` de la cookie `HttpOnly`. No hay refresco silencioso: al expirar, el `401` limpia la sesión y la ruta interrumpida se conserva para volver a ella tras el login.

### Usuarios
- `GET /api/v1/users` y `POST /api/v1/users` — Listar y crear cuentas (solo `admin`).
- `PATCH /api/v1/users/{user_id}` — Actualizar una cuenta con restricciones RBAC.
- `DELETE /api/v1/users/{user_id}` — Desactivar lógicamente una cuenta (solo `admin`), revocando sesiones y conservando la atribución histórica.

### Documentos
- `DELETE /api/v1/documents/{document_id}` — Eliminar un documento: `admin` puede eliminar cualquiera; `user` solo uno propio.

## 2. Rutas planificadas para F02/F03 (no exportadas en F01)

Las siguientes capacidades pertenecen al contrato de producto aprobado, pero no están implementadas ni aparecen en el OpenAPI congelado de F01:
- Ingesta, listado, detalle, descarga y edición de campos de documentos (incluyendo `POST /api/v1/documents/import-folder` para ingesta por lote desde carpeta local — `RF-02b`, programada en `F05-T00`).
- Gestión y consulta de perfiles documentales y reglas.
- Búsqueda híbrida y consulta con citas verificables.
- Evals y configuración del sistema, cuota, almacenamiento, proveedores LLM y respaldos.

Los endpoints concretos de estas capacidades se definirán en sus fases de implementación sin alterar retroactivamente la superficie F01.

## 3. Puertos Python (`backend/app/ports/`)

- `DocumentRepositoryPort` / `HybridSearchPort`: persistencia y recuperación documental desacopladas del adaptador.
- `OcrPort` / `EmbeddingPort`: extracción OCR y representación vectorial sin incluir implementaciones pesadas en F01.
- `StoragePort`: almacenamiento local y gestión de cuota.
- `LlmProviderPort`: proveedor opcional con consentimiento explícito; el modo determinista no depende de un LLM.

Los puertos son `Protocol` tipados y neutrales a FastAPI, SQLAlchemy y SDKs externos.

## 4. Contratos visuales y de UX (`frontend/`)

- **Dirección estética:** profesional, sobria, orientada a densidad documental legible, **cero gradientes** (`linear-gradient` / `radial-gradient` prohibidos en tokens y componentes).
- **Temas y contraste:** `light` y `dark` sobre variables CSS semánticas cumpliendo contraste WCAG AA (`>= 4.5:1` texto normal).
- **Idiomas:** `es` y `en` completos sin cadenas hardcodeadas en componentes.
- **Estados obligatorios en toda vista:** normal, vacío (*empty state* accionable), carga (*loading*), error claro y control visual de permisos (`admin` vs. `user` reflejado en botones, reforzado siempre en backend).
- **Accesibilidad:** navegación completa por teclado, foco visible, etiquetas ARIA en formularios, tablas, modales y visor de citas.
- **Seguridad en frontend:** renderizado seguro de `.md` y fragmentos resaltados (sin `dangerouslySetInnerHTML` sin sanitización estricta) y banner/modal explícito antes de usar un proveedor LLM externo.

## 5. Contratos de UI consolidados en `F05-T01` (CA-05 / CA-06)

### 5.1 Cliente HTTP y catálogo de rutas

- `frontend/src/shared/api/client.ts` es el **único** punto de acceso HTTP: `request<T>()` antepone `API_BASE = "/api/v1"`, adjunta `Authorization: Bearer <access_token>` desde la sesión almacenada y limpia la sesión ante `401`. Los 25 hooks de `hooks.ts` consumen exclusivamente `request` y las rutas relativas de `endpoints.ts`; **no existe mock ni respuesta simulada en código de producto**.
- `endpoints.documentDownload(id)` resuelve a `documents/{id}/download` relativo a `/api/v1`, coherente con el router integrado de documentos.
- **Descarga autenticada (`INFO-01`):** `requestBlob(path)` reutiliza el Bearer y la semántica de error de `request`, devuelve `{ blob, filename, contentType }` y mapea `401 → unauthorized` (con limpieza de sesión) y `403 → forbidden`. `filenameFromContentDisposition()` prioriza `filename*=UTF-8''…` sobre `filename="…"` y `sanitizeFilename()` elimina separadores de ruta y caracteres de control; `saveBlobAs()` dispara la descarga mediante URL objeto y la revoca. El visor ya no usa `<a href download>`, sino un botón con estados normal, carga (`Descargando…`, `aria-busy`) y error i18n.

### 5.2 Accesibilidad diferida de `F04`

- `frontend/src/shared/a11y/useFocusTrap.ts` centraliza el confinamiento de foco de los **cuatro** diálogos `aria-modal` vigentes del producto: confirmación de borrado del visor (`DocumentView`), respaldo (`SystemTab`), borrado de la vista de no legibles y importación por lote (`ImportFolderDialog`). El hook atrapa `Tab`/`Shift+Tab`, cierra con `Escape` y restaura el foco al disparador; conserva `aria-modal`, `aria-labelledby` y `role`. Los diálogos de `ProfilesView` desaparecieron con la retirada de Perfiles (`IMP5-T03`, `B07`).
- `frontend/src/shared/a11y/useMediaQuery.ts` detecta el breakpoint `max-width: 767px`. `Sidebar` marca el `<aside>` con `inert` **solo** cuando está en móvil y cerrado; en escritorio (donde siempre es visible) nunca se marca. Con `inert`, los `NavLink` del drawer oculto salen del orden de tabulación y del árbol de accesibilidad sin alterar la animación CSS.
- Idiomas `es`/`en` y temas Claro/Oscuro permanecen intactos: las cuatro cadenas nuevas de descarga se añadieron a ambos diccionarios tipados con paridad de claves. Cero gradientes (Dirección A · Mesa de trabajo Navy).

### 5.3 Visor de comprobantes y citas verificables (`IMP5-T02`)

- **Auto-carga (`A01`):** `DocumentView` pide la vista previa al recibir `detail` cuando la pestaña activa es Imagen, sin clic del usuario. Usa `AbortController` por petición y revoca el `ObjectURL` anterior y el del desmontaje; el estado de carga es explícito y el placeholder de error solo aparece si la petición falla.
- **Multipágina (`A02`/`B04`):** `endpoints.documentPreview(id, page)` compone `?page=<n>`; cambiar de página recarga solo en Imagen. En Texto OCR no se solicita la vista previa.
- **Pestañas (`M01`):** Imagen muestra únicamente el archivo y Texto OCR únicamente los fragmentos; existe un solo selector de página (`page-selector`) cuando `page_count > 1`, con semántica `tablist`/`tab`/`tabpanel`.
- **Citas (`A05`):** `DocumentView` lee `?page` (1-based) y `?chunk` (`chunk_index` 0-based) con `useSearchParams`, abre la página citada, activa Texto OCR y enfoca/resalta el fragmento. `CitationLink` usa `chunk_index` del DTO de búsqueda/consulta; no deduce el fragmento del texto de la cita.
- **Edición (`M02`) y navegación (`M06`):** Cancelar descarta los cambios locales de `ReceiptEditor` y vuelve a `source`; cambiar de documento reinicia preview, página, pestaña, edición, errores y `ObjectURL` (clave por `documentId` en la ruta + reset por efecto).

## 6. Evolución de contratos en `P-05-IMP` (Comprobantes Boletas/Facturas + Login/UX)

1. **Superficie de comprobantes (regenerada en `openapi-v1.json`, `schema.ts` y `contracts-manifest.json` con guardia SHA-256):**
   - `POST /api/v1/documents` y `POST /api/v1/documents/import-folder`:
     - Aceptan **solo PDF e imágenes** (`.txt` y `.md` → `415 UNSUPPORTED_MEDIA_TYPE`).
     - No requieren `profile_id` del usuario: clasifican automáticamente `boleta` o `factura` y extraen `receipt` + `items[]`.
     - Rechazan con `422` y código estructurado **`UNREADABLE_RECEIPT`** (texto vacío/ilegible, sugiriendo mayor calidad) o **`NOT_A_RECEIPT`** (no es boleta ni factura), sin persistir archivo ni fila en BD.
   - `GET /api/v1/documents`, `GET /api/v1/documents/{document_id}`: incluyen el objeto estructurado `receipt` (y `items[]` en detalle) junto al resumen/páginas/citas.
   - `PATCH /api/v1/documents/{document_id}/receipt`: permite a cualquier usuario autenticado (`admin` o `user`) editar cabecera y lista de ítems del comprobante, recalculando `validation_warnings`, sincronizando `documents.document_date` / índice de búsqueda y marcando `is_manually_edited = true`.
   - `POST /api/v1/documents/{document_id}/reextract` (`P-05-IMP2`): permite a cualquier usuario autenticado (`admin` o `user`) re-ejecutar el extractor determinista SUNAT sobre el comprobante almacenado para repoblar cabecera, ítems, título y búsqueda.
   - `GET /api/v1/receipts/summary`: devuelve métricas agregadas para la vista de **Inicio** (total de comprobantes, conteo de boletas, conteo de facturas, montos acumulados por moneda y comprobantes recientes).
   - `GET /api/v1/profiles`: queda acotado a los 2 tipos fijos de sistema (`boleta`, `factura`) de solo lectura para compatibilidad; el menú `/profiles` se retira de la UI.
2. **Contratos de sesión y layout en frontend (`P-05-IMP`):**
   - `AuthProvider`: sincroniza `isAuthenticated` con el resultado real de `/api/v1/auth/me`; ante `401` limpia sesión y estado inmediatamente, evitando estados fantasma con `user = null`.
   - `Topbar`: muestra `[👤 Login]` sin sesión (enlace a `/login`) y `[👤 Nombre del usuario]` con sesión (menú accesible con rol, enlace a Configuración y botón Cerrar sesión). Retira el selector de idioma del header.
   - `Footer`: nuevo pie de página global (presente en `/login` y en la app autenticada) que aloja el selector `Español / English`.
   - Sin sesión, cualquier ruta (incluida `/`) redirige a `/login` (vista limpia sin `Sidebar`) guardando la ruta de origen (`pathname + search`); tras el login vuelve a esa ruta. Solo se aceptan rutas internas: un origen externo (`https://…` o `//…`) cae en `/` para evitar open-redirect.

## 7. Contratos de UI consolidados en `IMP5-T03` (fase Designer)

- **Equipo (`M04`/`B03`):** el cupo de `MAX_TEAM_MEMBERS = 4` cuenta **solo cuentas activas** (`is_active`); las inactivas se listan en una sección aparte con acción «Reactivar» y no bloquean el alta. La contraseña nueva exige `>= 12` caracteres (misma regla que `NewPassword` del backend) con mensaje específico `team.password.short`. La tabla tiene una sola cabecera «Acciones» y una columna «Activo».
- **Configuración (`M03`/`B05`):** el respaldo consume el contrato generado `components["schemas"]["BackupResponse"]` (`backup_id`, `sha256`, `integrity_verified`) y muestra `backup_id` + integridad + prefijo SHA-256; nunca `undefined`. El estado del proveedor LLM traduce el literal `disabled` y los proveedores conocidos (`gemini`/`openai`/`deepseek`) en ES/EN.
- **Evals (`M12`/`M13`):** error de carga de métricas (`role="alert"`) diferenciado del estado «sin métricas»; la ejecución muestra confirmación o error posterior. Los estados de corrida se traducen por código (`completed`, `running`, `pending`, `queued`, `failed`, `cancelled`).
- **Móvil (`M05`):** `390×844`, `360×640` y `320×640` sin overflow horizontal (`scrollWidth == clientWidth`) en Inicio, Visor, Biblioteca, Equipo, Configuración, Evals y Login; la barra superior acota el nombre de usuario (`ellipsis`, icono-only por debajo de 381 px) sin ocultar el menú ni el cierre de sesión. Estrategia: `min-width: 0` en `.view`/`.panel`/grids, `grid-template-columns: minmax(0, 1fr)` en `.home-layout`, `minmax(min(<px>, 100%), 1fr)` en tarjetas y `.table-scroll { position: relative; min-width: 0; max-width: 100% }` para conservar el scroll interno de tablas largas sin desplazar la página.
- **Limpieza (`B07`/`B08`):** se retira `ProfilesView` y el selector legacy «Perfil» de `SearchFilters` (el tipo de comprobante viaja como `profile_id`); `/profiles` redirige a `/library`. Sin sidebar, `Topbar` no renderiza la hamburguesa (`showMenuButton`). `LoginRoute` respeta `isLoading` y no parpadea el formulario mientras resuelve `<API>/auth/me`.
- **Diferidos:** `D03` bloquea guardar ítems sin descripción (no se sustituye por «-»); `D06` publica `frontend/public/favicon.svg` enlazado en `index.html`; `U03` bloquea la consulta vacía con aviso explícito.
- **Pendiente fuera de propiedad:** el `aria-label` del `<nav class="pagination">` de `LibraryView.tsx` sigue usando `library.table.number` («Comprobante»); la corrección de una línea corresponde al propietario de ese archivo (ver reporte `IMP5-T03-designer`).

## 8. Contratos de UI consolidados en `IMP6-T02` (fase Designer)

- **`CA-01` Visor (`DocumentView.tsx` / `ReceiptEditor.tsx`):** acción `← Volver a Biblioteca` en la cabecera y `Volver a Biblioteca` en la barra inferior del panel derecho en modo lectura (junto a Editar/Eliminar). En edición, el regreso abre un `alertdialog` («Cambios sin guardar») con `Salir sin guardar` / `Seguir editando`; nunca navega en silencio. Claves `viewer.backToLibrary`, `viewer.backToLibraryArrow` y `viewer.unsaved.*`.
- **`CA-02` Importar carpeta (`ImportFolderDialog.tsx`):** flujo principal `<input type="file" webkitdirectory multiple>` accionado por `Seleccionar carpeta`, con nombre de carpeta y conteos «soportados/ignorados» antes de importar. Validación en cliente de extensión (PDF/PNG/JPG/JPEG/WEBP), 200 archivos, 50 MB por archivo y 512 MB totales. `Incluir subcarpetas (recursivo)` filtra profundidad 0 o hasta 5 niveles con `selectBatchFiles` en `useImportBatch`; la ruta manual queda como opción secundaria plegable (`<details>`). Navegación a `/import-review` con el resumen del lote.
- **`CA-03` Resultados (`ResultCard.tsx`):** cuando `SearchResult.receipt` existe se muestra badge Boleta/Factura, serie-correlativo, emisor/RUC, fecha, moneda, subtotal/IGV/total e `matched_items` resaltados con `SafeHighlight`; el OCR crudo solo se usa como respaldo si no hay ficha estructurada. La cita al visor conserva `page` y `chunk_index`.
- **`CA-04` Filtros (`SearchFilters.tsx`):** tres filas (tipo/frase/modo · fecha desde/hasta · monto mínimo/máximo), sin «Fecha exacta» en la UI (`date_eq` permanece opcional en el contrato). Montos `type="number"`, `step="0.01"`, `min="0"`. Mensajes `search.validation.{dateRange,amountInvalid,amountRange}` y búsqueda permitida con texto vacío si hay al menos un filtro activo.
- **`CA-05` Exportación (`LibraryView.tsx` / `SearchView.tsx`):** botón `Exportar a Excel` en `/library` (filtro de tipo vigente) y en `/search` (solo con filtros activos, enviando `receipt_type`, fechas, montos y `q`). `useExportReceiptsXlsx` se deshabilita con `isPending`, anuncia `export.downloading` y publica `export.success`/`export.error` sin abandonar la vista.

## 9. Contratos de UI consolidados en `IMP7-T02` (fase Designer)

- **`CA-01` Origenes de importación (`ImportFolderDialog.tsx`):** `Seleccionar carpeta` (`webkitdirectory multiple`, `data-testid="import-folder-input"`, nota de confirmación local y checkbox de subcarpetas) y `Seleccionar archivos` (`multiple`, `accept=".pdf,.png,.jpg,.jpeg,.webp"`, `data-testid="import-files-input"`, sin `webkitdirectory`, con la pista «Evita la confirmación del navegador»). *(El origen de archivos se retiró temporalmente en `IMP8-T01 · CA-04` y se restauró en `IMP9-T01`, ver §11.)* `summarizeBatchSelection(files, recursive, source)` aplica profundidad 0 o hasta 5 solo con `source: "folder"`; `source: "files"` nunca evalúa «no es una carpeta». El resumen muestra origen, soportados/ignorados, límites por origen y la ruta manual (`#import-folder-path`).
- **`CA-02` Progreso real (`LibraryView.tsx`):** `useImportBatchSequential` sube de uno en uno y emite `BatchProgress`; el modal pinta `<progress data-testid="import-progress" value={processed} max={total}>` con texto `aria-live="polite"` (`data-testid="import-progress-text"`): `Procesando {current} de {total} ({percent} %): {name}` y cierre al 100 %. Un fallo individual no aborta; el resumen agregado navega a `/import-review` con la misma clave de `sessionStorage`.
- **`CA-03` Duplicados (`ImportReviewView.tsx`):** estado por `document_id` con `matches`, `batch_duplicate_ids` y `decision` (`keep`/`replace`/`null`), reconciliado en cada montaje y tras recargar/eliminar. Badge `Posible duplicado` (`data-testid="import-duplicate-badge"`), detalle del confirmado y de los nombres del lote, y grupo `data-testid="import-duplicate-actions"` con `Cargar nuevamente`, `Reemplazar anterior` (deshabilitado con motivo si ningún `can_replace`) y `Eliminar del lote`; `aria-pressed` y marca visible. `Guardar lote` se bloquea con `data-testid="import-save-blocked"` mientras queden decisiones pendientes y envía `replace_pairs`.
- **`CA-04` Regreso al lote (`DocumentView.tsx` / `ReceiptEditor.tsx`):** `Ver completo` abre `/documents/:id?from=import-review`; cabecera `← Volver a Revisión de lote` y botón inferior equivalente (`viewer.backToBatchReview*`). `Guardar` hace solo `PATCH` del receipt (sin cambiar `review_status`) y vuelve al lote; `Eliminar` borra el borrador y vuelve; volver con edición sin guardar conserva el `alertdialog` de cambios sin guardar. Al volver, `/import-review` refresca los borradores y re-evalúa duplicados antes de habilitar `Guardar lote`.
- **A11y/i18n:** ES/EN completos, `role="alert"` en errores, `aria-live` en progreso, foco atrapado en el diálogo, Claro/Oscuro y 360×800 sin overflow horizontal; cero gradientes.

## 10. Contratos de UI consolidados en `IMP8-T01` (fase Designer)

- **`CA-01` Accesos rápidos reales (`HomeView.tsx`):** `Subir comprobante` es un `<button class="quick-link">` que abre sincrónicamente `<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" data-testid="home-upload-input">` y consume `useReceiptUpload` (progreso en Inicio, error `role="alert"`, navegación al visor o `/unreadable-review`). `Importar carpeta` ejecuta `useFolderImportWorkflow().openImport` y renderiza el mismo `ImportFolderDialog` en Inicio sin navegar. `Buscar` es un `Link` a `/search?focus=query`; `SearchView` enfoca `#search-query` solo cuando llega ese parámetro.
- **`CA-02` Progreso individual (`DropZone.tsx` / `UploadProgressMeter.tsx`):** una única etiqueta viva (`role="status"`, `aria-live="polite"`) con `<progress role="progressbar" aria-label aria-valuenow value max=100>` y nombre saneado: `Subiendo {name}: {percent} %…` (0–35), `Procesando OCR y extrayendo datos… {percent} %: {name}` (35–92, pulso plano por CSS) y `Completado: {name} (100 %)`. `LibraryView` ya no duplica el estado.
- **`CA-03` Campos completos (`ReceiptEditor.tsx`):** `FieldDef` admite `layout: "full" | "twoThirds"` y `multiline`. Emisor: RUC compacto, razón social `twoThirds`, dirección `full` multilínea. Cliente: tipo/número en fila, nombre y dirección `full` (dirección multilínea). En edición se usa `<textarea rows={2}>`; en lectura `readonly-value-multiline` (`white-space: pre-wrap`, `overflow-wrap: anywhere`). `Descripción` de ítems usa `<textarea rows={2} class="item-description">` con `min-width` prioritario dentro de `.table-scroll`.
- **`CA-04` Modal solo carpetas (`ImportFolderDialog.tsx`):** se retiran «Seleccionar archivos», `data-testid="import-files-input"` y los textos de archivos sueltos; permanecen carpeta/nota/recursivo/límites/progreso real (`import-progress`, `import-progress-text`)/ruta manual. Los `data-testid` de `IMP7` (`import-folder-input`, `import-duplicate-*`, `import-save-blocked`) se conservan. **Superado por `IMP9-T01` (§11):** el origen de archivos vuelve a convivir con la carpeta.
- **A11y/i18n:** ES/EN completos, `role="alert"`, `aria-live`, foco programático, Claro/Oscuro, 0 overflow en 1440×900 y 360×800; cero gradientes.

## 11. Contratos de UI consolidados en `IMP9-T01` (fase Designer)

*(Superado por `IMP11-T03` §13: el diálogo vuelve a un único origen de carpeta y se retiran «Seleccionar archivos» y sus pistas.)*

- **Dos orígenes (`ImportFolderDialog.tsx`):** estado `source: "files" | "folder" | null` y `filesInputRef`. «Seleccionar archivos» (`multiple`, `accept=".pdf,.png,.jpg,.jpeg,.webp"`, `data-testid="import-files-input"`, sin `webkitdirectory`) evita el aviso nativo de Chrome al enviar una carpeta; «Seleccionar carpeta» conserva `webkitdirectory`, su nota de confirmación local y el checkbox `Incluir subcarpetas (recursivo)`.
- **Pistas y límites por origen:** la nota de carpeta (`folderPermissionNote`) queda bajo su botón y la pista `filesHint` («Evita la confirmación del navegador» / «Skips the browser confirmation») bajo el botón de archivos, enlazadas con `aria-describedby` (`import-folder-hint` / `import-files-hint`). Con `source: "files"` los límites omiten los niveles de subcarpetas (`limits.textFiles`); con carpeta o sin selección se usa `limits.text` (incluye 5 niveles).
- **Resumen:** `role="group"` con `aria-label` «Archivos seleccionados» (`selection.labelFiles`) o «Carpeta seleccionada» (`selection.label`) según el origen, «Carpeta: {name}» solo con carpeta, y conteos `selection.supported`/`selection.ignored`. Los archivos sueltos nunca muestran `selection.notAFolder`.
- **Envío:** `applySelection(files, recursive, source)` + `summarizeBatchSelection`; el submit usa `onImportBatch` para ambas selecciones y `onImport` para la ruta manual. El evento `cancel` del input solo aplica a carpeta.
- **Testids conservados:** `import-files-input`, `import-folder-input`, `import-folder-summary`, `import-progress`, `import-progress-text`, `import-folder-path`, `import-duplicate-*`, `import-save-blocked`.
- **A11y/i18n:** ES/EN completos, inputs ocultos accionables por botón, foco inicial en «Seleccionar carpeta», cero gradientes y solo tokens semánticos.

## 12. Contratos de UI consolidados en `IMP11-T01` (fase Designer)

- **`CA-01` Drag-to-pan (`DocumentView.tsx`):** con `zoom > 100` en la pestaña Imagen el contenedor (`data-testid="viewer-image-container"`) expone `data-can-pan="true"` y `cursor: grab`; `pointerdown` con botón primario captura el puntero (`setPointerCapture`) y `pointermove` actualiza `scrollLeft`/`scrollTop` como `inicio - delta`, de modo que arrastrar a la derecha mueve el contenido a la derecha. El estado `data-dragging="true"` aplica `cursor: grabbing` y `user-select: none`; `pointerup`/`pointercancel` lo cierran. Con `zoom <= 100` (`data-can-pan="false"`) no se llama `preventDefault` ni se captura el puntero: clics y scroll normal intactos. La imagen usa `draggable={false}`; el contenedor conserva `role="tabpanel"` y no recibe `tabIndex` (sin trampa de foco). Al superar 100 % se acota `max-height: 640px` para que exista recorrido vertical sin crecer la página. Controles `−`/`100 %`/`+`/`Restablecer`, límites 50–300 y reset por documento/página sin cambios.
- **`CA-02` Botón único del lote (`ReceiptEditor.tsx` / `DocumentView.tsx`):** con `?from=import-review` el panel muestra un único botón primario `Guardar`/`Save` (`common.save`) que ejecuta `save("draft")` (`keep_draft=true`); se retiran `viewer.receipt.saveToBatch` y `viewer.receipt.saveAndConfirm`. Tras guardar, `DocumentView` invalida el detalle, marca la fila con `markBatchItemEdited` y navega a `/import-review`; nunca confirma ni retira el documento del lote. `ImportReviewView` conserva el badge `Editado`, el contador `Editados: N` y `Guardar lote`, que sigue confirmando todos los `document_ids` de una vez. Sin `?from=import-review` el botón conserva el guardado con confirmación implícita del backend y no envía `keep_draft`.
- **`CA-03` Fecha de carga en UI (`DocumentView.tsx` / `LibraryView.tsx`):** `formatUploadedAt(created_at)` (`shared/ui/timestamp.ts`) interpreta el ISO sin zona como UTC y lo convierte a **hora local** con `Intl` (`YYYY-MM-DD HH:MM`); el `<time dateTime={created_at}>` conserva el ISO original. El visor pinta `data-testid="viewer-uploaded-at"` y el texto `viewer.uploadedAt` (`Cargado el {date}` / `Uploaded on {date}`); si el dato falta o es inválido no renderiza la línea. La Biblioteca añade la columna `library.table.uploaded` (`Fecha de carga` / `Uploaded`) con celda `.cell-timestamp` (`white-space: nowrap`, cifras tabulares) dentro del `.table-scroll` existente; `library.table.date` pasa a `Fecha de emisión` / `Issue date`. Sin dato se muestra `—`.
- **A11y/i18n:** ES/EN completos, sin claves huérfanas nuevas, `role="status"` en los estados existentes, Claro/Oscuro con tokens semánticos, 0 overflow global a 1440×900 y 360×800 y cero gradientes.


## 13. Contratos de UI consolidados en `IMP11-T03` (fase Designer)

- **Origen único de carpeta (`ImportFolderDialog.tsx`):** el diálogo de `/library` e Inicio muestra solo `Seleccionar carpeta` (`webkitdirectory`, `multiple`, `data-testid="import-folder-input"`). Se retiran el botón «Seleccionar archivos», `import-files-input`, `import-files-hint`, la nota «Evita la confirmación del navegador» y la lógica `source: "files"`. La carga individual de archivos sueltos permanece exclusivamente en la `DropZone`/carga individual.
- **Contenido conservado:** nota de confirmación local (`import-folder-hint`, enlazada con `aria-describedby` al botón), checkbox `Incluir subcarpetas (recursivo)`, límites siempre de carpeta (`limits.text`, con 5 niveles), ruta manual (`onImport`), progreso real y estados normal/carga/éxito/error. El resumen usa siempre `selection.label` («Carpeta seleccionada») y `Carpeta: {name}`; el submit de carpeta envía los `File` seleccionados por `onImportBatch`.
- **i18n:** se retiran `library.importFolder.selectFiles`, `filesHint`, `limits.textFiles`, `selection.labelFiles`, `selection.files`, `selection.emptyFiles` y `selection.noSupportedFiles` en ES/EN; la descripción del diálogo queda centrada en la carpeta.
- **CSS/a11y:** `.import-origin` mantiene una sola columna (se retira `.import-origin-option`); a 360 px el picker y el botón pasan a ancho completo sin overflow, con tokens semánticos Claro/Oscuro y cero gradientes. Foco inicial en «Seleccionar carpeta»; el resto del foco sigue atrapado en el diálogo.
- **Pruebas:** `imp6-t02-ui`, `imp7-t02-ui`, `imp8-t01-import-dialog`, `imp8-t01-home-ui` e `imp9-t01-import-origins` cubren ausencia de archivos, input único, nota, 2 soportados + 1 ignorado, recursivo hasta 5 niveles, ruta manual, cancelación sin peticiones y submit real.

## 14. Contratos de UI consolidados en `IMP12-T02` (fase Designer · Pase A)

- **`CA-01` Tokens de control y superficies (`styles.css`):** `--color-border` separa superficies (`#CBD5E1` claro / `#33465F` oscuro), `--color-border-strong` remarca contenedores y `--color-control-border` (`#64748B` en ambos temas, 4.76:1 claro y 3.59:1 oscuro contra la superficie) es el borde obligatorio de todo control interactivo. `--color-control-border-hover` (`#475569` / `#94A3B8`), `--color-focus-ring` (`#0369A1` / `#38BDF8`, ≥5.9:1) y `--color-tint` (`#F1F5F9` / `#16233A`) completan el sistema. `.button-secondary`, `.pagination button`, `.segmented`, `.viewer-tabs`, `.page-selector button`, `.menu-button`, `.theme-switch`, `.language-switch`, `.user-login-link`, `.user-menu-trigger`, `.quick-link` y `.drop-zone` usan el borde de control con hover explícito; `input`/`select`/`textarea` (`.field`, `.items-table`) usan borde de control, superficie propia y `:focus-visible` con `outline: 2px solid var(--color-focus-ring)`. `.panel`, `.table-scroll`, `.dialog` y `.alertdialog` suman `--shadow-raised` (elevación plana, sin gradientes); las cabeceras de tabla son `12px` mayúsculas con `letter-spacing`.
- **`CA-01` «Límites del lote» (`ImportFolderDialog.tsx` + CSS):** `.import-limits` es un `role="note"` con fondo `--color-tint`, borde completo `--color-border-strong` y acento lateral `4px solid var(--color-accent)`; el texto secundario mantiene ≥6.9:1 sobre el tinte.
- **`CA-03` Revisión de lote (`ImportReviewView.tsx`):** `view.importReview.button.viewFull` pasa a `Revisar`/`Review`; `view.importReview.button.saveBatch` pasa a `Aceptar y guardar todo el lote`/`Accept & save all` y se renderiza **dos veces** con el mismo handler `handleSaveBatch` y el mismo `disabled` (lote vacío, `confirmBatch.isPending`, `duplicatesChecking`, duplicados sin decisión): `data-testid="import-accept-all-top"` en `.import-review-summary-actions` y `data-testid="import-accept-all-bottom"` en el `<nav>` de pie. `view.importReview.backToLibraryArrow` (`← Volver a Biblioteca` / `← Back to Library`) se muestra arriba (`import-back-to-library-top`) y abajo (`import-back-to-library-bottom`) con la clase `.button-back` (borde y texto de acento). El pie se separa del listado con `.import-review-footer-actions`.
- **`CA-03` Visor (`DocumentView.tsx` / `ReceiptEditor.tsx`):** la cabecera y el pie del formulario ofrecen siempre `← Volver a Biblioteca` (`viewer.backToLibraryArrow`) o `← Volver a Revisión de lote` (`viewer.backToBatchReviewArrow`) según `?from=import-review`, ambos con `.button-back`; el regreso contextual al lote se conserva.
- **`CA-06` Búsqueda (`ResultCard.tsx` / `CitationLink.tsx`):** se retira la etiqueta `Puntuación: {score}`/`Score: {score}`; `CitationLink` ya no acepta `score`. `SearchResult.score` permanece en el DTO OpenAPI y en Evals (sin cambios de contrato).
- **A11y/i18n:** ES/EN completos (`view.importReview.actions` incluida), `aria-label` en el `<nav>` del pie, foco visible en ambos temas, 0 overflow a 1440×900 y 360×800 en Claro y Oscuro, cero gradientes.

## 15. Contratos de UI consolidados en `IMP12-T02` (fase Designer · Pase B)

- **`CA-02` Picker nativo con fallback (`ImportFolderDialog.tsx` / `importWorkflow.ts`):** `usePickFolder` (`POST system/pick-folder`) devuelve `PickFolderResponse`; `useFolderPreview` (`POST documents/import-folder/preview`) devuelve `FolderPreviewResponse`. El diálogo recibe `onPickNativeFolder`/`onPreviewNativeFolder` (presentacional) y guarda `folder_path` **solo en una ref**: nunca se pinta ni se escribe en `data-*`. Al pulsar `Seleccionar carpeta` (`data-testid="import-folder-select"`): `supported:true` + ruta ⇒ preview de DocLenz con `Carpeta: {nombre}`, `Archivos soportados`, `Archivos ignorados` e issues traducidos (`data-testid="import-native-preview"`, `-name`, `-supported`, `-ignored`); `supported:false`, error o excepción ⇒ **un** clic al input `webkitdirectory` (`data-testid="import-folder-input"`); cancelar no modifica nada. El contenedor expone `data-testid="import-folder-picker"` y `data-picker-source="none|native|input"` para E2E. «Incluir subcarpetas» re-ejecuta el preview cuando hay ruta nativa; «Importar» reutiliza `onImport({ folder_path, recursive })` (sin `import-batch`). Un fallo de preview limpia la ruta y muestra `data-testid="import-native-error"` con clave i18n estable. Ruta manual y límites intactos; la nota del permiso del navegador se sustituye por `library.importFolder.native.hint` cuando el origen es nativo.
- **`CA-04` Exportar seleccionados (`LibraryView.tsx` / `SearchView.tsx`):** `ExportReceiptsParams` añade `document_ids?: string[]` y `endpoints.exportReceiptsXlsx` emite el parámetro **repetido** (`document_ids=a&document_ids=b`), omitiéndolo si está vacío. `.selection-export` / `[data-testid="selection-export"]` en Biblioteca y `[data-testid="search-selection-export"]` en Búsqueda muestran `Exportar seleccionados a Excel` / `Export selected to Excel`, estado `Exportando seleccionados…`, `aria-busy`, y quedan deshabilitados sin selección o durante cualquier descarga. En Búsqueda se envían solo resultados con `receipt` (confirmados). El export global (`export.action`) conserva su contrato sin `document_ids`.
- **`CA-05` Edición masiva (`SearchView.tsx` / `BulkEditDialog.tsx`):** botón `Editar en lote` (`[data-testid="search-bulk-edit"]`) en la barra de selección; `useBulkUpdateReceipts` (`POST receipts/bulk-update`) devuelve `{updated_ids, forbidden_ids, not_found_ids}` e invalida documentos, resumen y búsquedas activas (mismo `SearchRequest`, sin perder filtros). El modal `role="dialog"` (`bulk-edit-title`/`bulk-edit-description`) usa focus trap, Escape y `aria-modal`; muestra `bulk.count`, el aviso RBAC `bulk.foreignWarning` cuando hay seleccionados ajenos, y precarga desde el **primer** `SearchReceipt` los campos disponibles. Los 9 campos (`issuer_ruc`, `issuer_name`, `issuer_address`, `payment_method`, `currency`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `customer_address`) tienen checkbox `bulk-apply-<campo>` y control `bulk-field-<campo>`; `customer_doc_type` es un `select` con los valores del contrato. `Aplicar a seleccionados` (`[data-testid="bulk-apply"]`) envía **solo** los campos marcados; tras confirmar muestra `[data-testid="bulk-result"]` con los tres conteos y limpia la selección. Error `[data-testid="bulk-error"]` con clave estable; `bulk.applying` y botones deshabilitados durante la petición. Dirección, forma de pago y dirección del cliente no viajan en `SearchReceipt`: quedan vacíos para que el usuario los escriba al marcarlos.
- **A11y/i18n:** nuevas claves ES/EN (`bulk.*`, `export.selected*`, `library.importFolder.native.*`) con paridad tipada, etiquetas asociadas por `htmlFor`/`id`, `aria-label` por checkbox, `role="alert"`/`role="status"` en error/confirmación, 0 overflow a 1440×900 y 360×800 en Claro y Oscuro, foco visible y cero gradientes.
