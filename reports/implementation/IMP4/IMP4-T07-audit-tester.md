# IMP4-T07 — Auditoría integral en vivo (Vía A · Tester)

| Campo | Valor |
|---|---|
| **Tarea** | `IMP4-T07` — auditoría integral de solo lectura, vía A (producto real) |
| **Rol** | `Tester` independiente (sesión hija separada) |
| **HEAD** | `8f12288` (`docs(IMP4-T06): cierra consistencia Inicio/Biblioteca y borrado tolerante`) |
| **Fecha** | `2026-11-28` · ejecución 08:32–08:34 UTC (última corrida íntegra) |
| **Entorno** | Uvicorn `127.0.0.1:8000` + Vite `127.0.0.1:5173` reales, Chromium/Edge headless |
| **Datos** | SQLite aislada `tests/.tmp/e2e-<uuid>` + fixtures 100 % sintéticos; `LLM_ENABLED=false` |
| **Cobertura** | 58 escenarios · 42 OK · 10 FALLO · 6 observaciones · 0 omitidos por error del arnés |
| **Dictamen** | **NO-PASSED (auditoría)** — 16 hallazgos priorizados (4 `ALTA`, 7 `MEDIA`, 5 `BAJA`), materializados en 10 escenarios `FALLO`; requiere bloque correctivo antes de `P-05b` |

> Auditoría de solo lectura: **no** se editó `backend/`, `frontend/`, `tests/`, `docs/images/`, `STATE.md` ni `docs/sdd/`; **0 commits/push**, **0 mocks**, **0 llamadas LLM reales**.

---

## 1. Entorno y método

- Arranque con el soporte E2E existente **sin editarlo**: `tests/e2e/support/runtime.py` → `start_environment()` / `stop_environment()` (Uvicorn + Vite + SQLite aislada; `LLM_ENABLED=false`; `admin`/`user` del seed sintético).
- Guion efímero: `temporary/audit-qa/audit_qa.py` (ejecutado con `uv run --project backend python temporary/audit-qa/audit_qa.py`). Log: `temporary/audit-qa/audit-qa.log`. Diagnósticos auxiliares en el mismo directorio (`probe_search.py`, `probe_ui_search.py`).
- Navegador real: `playwright.chromium.launch(channel="msedge", headless=True)`; **sin** `page.route`/`context.route`, **sin** overrides de rate-limit ni interceptación de APIs.
- Viewports: `1440×900` (escritorio) y `390×844` (móvil). Temas Claro/Oscuro. Idiomas ES/EN (selector del footer y de Personal).
- `continue-on-failure`: cada escenario se ejecuta aunque falle el anterior; únicamente login y precondiciones de sesión abortan su propia fase.
- Recorrido humano: se registra **el estado tal como se pinta al llegar** (sin clic extra). El clic en la pestaña «Imagen» solo se usa **después** de capturar la primera pintura, para comparar.
- Fixtures: `factura-sunat.pdf` (digital), `boleta-sunat.png`, `imagen-borrosa.png`, carpeta de revisión de 6 archivos (2 correctos, 1 con alerta, 1 omitido, 2 fallidos) y **PDF multipágina sintético de 2 páginas** generado con PyMuPDF (`temporary`, no versionado).
- Evidencia visual: 15 PNG (límite acordado ~15), más JSON/TXT normalizados con `P4 = 0`.

### Matriz de pantallas y escenarios

| Pantalla / flujo | Escenarios | Resultado |
|---|---|---|
| `/login` (sin sesión, errores, ES/EN, redirección) | A01.1–A01.5 | 5 OK |
| `/` vacío y `/library` vacía (0/0, cuota, DropZone) | A02.1–A02.2 | 2 OK |
| Subida individual → borrador (primera pintura, F5, pestañas, ítems) | A03.1, A03.1b, A03.2, A03.3 | 4 OK |
| Guardar → confirmado → lectura/F5/Editar/Cancelar/Re-extraer/Descarga | A03.4, A03.5, A03.6 (+OBS A03.4b/A03.6b) | 2 OK · **1 FALLO** · 2 OBS |
| PDF multipágina (imagen por página, navegación duplicada) | A04.1–A04.5 (+OBS A04.1b/A04.3) | 5 OK · 2 OBS |
| `/unreadable-review` (imagen primera pintura, alerta, recarga, 0 filas) | A05.1–A05.3 | 3 OK |
| Lote: modal, importación, orden, miniaturas, Ver completo, Eliminar+F5, Guardar lote | A06.1–A06.9 (+OBS A06.2c) | 7 OK · **3 FALLO** · 1 OBS |
| `/search`: texto, tipo, fecha, rango, frase, sin resultados, cita, consulta, LLM | A07.1–A07.6 | 5 OK · **1 FALLO** |
| `/evals` (ejecución real y métricas) | A08.1 | 1 OK |
| `/settings` Personal/Sistema (validaciones, cuota, respaldo, LLM) | A09.1–A09.3 | 2 OK · **1 FALLO** |
| `/team` (límite 4, alta/baja, admin único, RBAC) | A10.1–A10.2 | **1 FALLO** · 1 OBS |
| RBAC `user` (team, settings, evals, library, visor, API 403) | A11.1–A11.4 | 3 OK · **1 FALLO** |
| Responsive móvil + Oscuro + contraste + overflow + menú | A12.1–A12.4 | 2 OK · **2 FALLO** |
| i18n EN en pantallas principales y visor | A13.1–A13.2 | 2 OK |

---

## 2. Hallazgos base `H-BASE-01/02/03` (tabla explícita)

| ID | Estado | Evidencia en vivo | Detalle |
|---|---|---|---|
| **`H-BASE-01`** | **CONFIRMADO** | `A03.1`, `A03.1b`, `A03.5`, `A04.1`, `A07.4`, `A12.2` · captura `IMP4-T07-tester-viewer-draft-initial.png` | Al abrir `/documents/:id` (borrador, confirmado, tras F5, PDF multipágina, llegada desde cita y móvil) la pestaña «Imagen» está activa pero `img` no existe (`image: null`), se muestra `«No se encontró el documento.»` y **no hay ninguna petición `/preview` al montar** (`preview_requests_before_click: []`). Tras pulsar «Imagen» llega `GET /documents/:id/preview` y la imagen carga (`naturalWidth: 1190`). |
| **`H-BASE-02`** | **CONFIRMADO** | `A03.1` · misma captura | Con la pestaña «Imagen» seleccionada se ven `Página 1` (`.page-list`) y el bloque `Fragmentos` con el texto OCR (`chunkCount: 1`, `heading: "Fragmentos"`). Deberían reservarse a «Texto OCR». En multipágina se duplica además la navegación: `Página 1/2` en `.page-selector` **y** en `.page-list` (4 botones). |
| **`H-BASE-03`** | **CONFIRMADO** | `A04.2`, `A04.5` · captura `IMP4-T07-tester-viewer-multipage-page2.png` | PDF de 2 páginas: al pulsar «Página 2» la petición sigue siendo `GET /documents/:id/preview` **sin `?page=`**, la respuesta tiene el **mismo sha256[:16]** que la página 1 (`6810e84d51fd6bd6`) y el blob mostrado tampoco cambia (`blob_sha_page1 == blob_sha_page2`). El backend **sí** distingue páginas: `?page=1` → `6810e84d51fd6bd6`; `?page=2` → `8dd645e522c93e2a`. La causa es exclusivamente el frontend. |

**Conclusión de los tres hallazgos base:** los tres se reproducen exactamente como se describieron, en todas las entradas al visor, sin depender de datos ni navegador.

---

## 3. Hallazgos priorizados

Se distingue **fallo reproducible** (verificado en vivo, repetible), **observación heurística** (juicio/UX no bloqueante) y **falso positivo** (no se reprodujo o era artefacto del arnés).

### `ALTA`

#### `A-01` · La imagen del comprobante no carga al llegar al visor (`H-BASE-01`)
- **Pantalla:** `/documents/:id` (cualquier entrada: subida, Biblioteca, cita, F5, móvil).
- **Pasos:** subir `factura-sunat.pdf` → llegar al visor → observar sin tocar nada → pulsar «Imagen».
- **Actual:** placeholder «No se encontró el documento.» con pestaña «Imagen» activa; 0 peticiones `/preview`; tras el clic, imagen 1190×… correcta.
- **Esperado:** la vista previa se carga automáticamente al montar (o al menos un estado de carga real, no un error).
- **Causa observada:** `frontend/src/features/viewer/DocumentView.tsx` define `loadPreview()` (línea 111) pero **no hay `useEffect` que la invoque** al llegar el detalle; solo se llama desde `onClick` de la pestaña (líneas 302–310) y de los botones de página (346–351, 364–369). El único `useEffect` es el de limpieza de `ObjectURL` (139–146). El placeholder de error se pinta en 333.
- **Consola/red:** 0 errores; 0 peticiones al montar; 1×200 tras el clic.
- **Evidencia:** `A03.1`, `A03.1b`, `A03.5`, `A04.1`, `A07.4`, `A12.2`; captura `viewer-draft-initial.png`.

#### `A-02` · PDF multipágina: cambiar de página no cambia la imagen (`H-BASE-03`)
- **Pantalla:** visor de un PDF de 2 páginas.
- **Pasos:** subir el PDF multipágina → pulsar «Imagen» → anotar URL y bytes → pulsar «Página 2».
- **Actual:** misma URL `…/preview` sin `?page=`, misma respuesta (`sha16 6810e84d…`), mismo blob; la página 2 nunca se muestra.
- **Esperado:** `…/preview?page=2` y render distinto (el backend lo soporta: página 2 → `8dd645e5…`).
- **Causa observada:** `DocumentView.tsx:124` llama `requestBlob(endpoints.documentPreview(id))` sin `selectedPage`; `endpoints.ts:47` no admite página. El backend acepta `page` (`backend/app/modules/ingestion/routes.py:693-725`).
- **Consola/red:** 0 errores; 3 peticiones `/preview`, todas sin `page=`.
- **Evidencia:** `A04.2`, `A04.5`; captura `viewer-multipage-page2.png`.

#### `A-03` · El lote se guarda como confirmado antes de «Guardar lote»
- **Pantalla:** `/library` → «Importar carpeta» → `/import-review`.
- **Pasos:** importar la carpeta de revisión → **sin** pulsar «Guardar lote», ir a `/library` y a `/` → volver a `/import-review` → «Guardar lote».
- **Actual:** la Biblioteca muestra 5 filas (antes 2) y la API devuelve `total: 5` con **todos** los `review_status: "confirmed"`; Inicio ya los cuenta. «Guardar lote» no cambia el total (`confirmed_before: 3` → `confirmed_after: 3`).
- **Esperado:** los 3 documentos importados deben quedar en `draft` y ocultos de Inicio/Biblioteca/Búsqueda hasta confirmar; «Guardar lote» debe ser el punto de persistencia visible.
- **Causa observada:** `LibraryView.tsx:140-143` envía `POST <UI>/documents/import-folder` **sin `as_draft`**; `backend/app/modules/ingestion/schemas.py:110` usa `as_draft: bool = False` y `folder_import.py:342` crea `confirmed`. El frontend sí tiene toda la UX de revisión, pero no marca el lote como borrador.
- **Consola/red:** 0 errores.
- **Evidencia:** `A06.3`, `A06.7`; captura `import-review.png`.

#### `A-04` · «Volver a cargar» en una fila ya cargada **elimina** el documento en lugar de reemplazarlo
- **Pantalla:** `/import-review`, fila «Cargado correctamente».
- **Pasos:** pulsar «Volver a cargar» → elegir `factura-sunat.pdf` → esperar.
- **Actual:** la fila desaparece y el documento se borra (`confirmed_docs 4 → 3`), sin subir el archivo elegido (`upload_request_sent: false`), sin mensaje. Es pérdida de datos silenciosa.
- **Esperado:** sustituir el documento de la fila por el nuevo archivo (o pedir confirmación explícita antes de borrar).
- **Causa observada:** `ImportReviewView.tsx:336-395`: en la rama `row.kind === "ok" || "warnings"` con `documentId` el `onchange` **ignora el `File`** y ejecuta `deleteDocument` + filtra la fila (389–392). El reemplazo real solo existe para `failed`/`skipped`.
- **Consola/red:** 0 errores; `DELETE` 204; **ningún** `POST /documents` nuevo.
- **Evidencia:** `A06.6`.

### `MEDIA`

#### `M-01` · En la pestaña «Imagen» siguen visibles `Página 1` y `Fragmentos` (`H-BASE-02`)
- **Actual:** `page-list` y `chunk-list` se renderizan siempre, fuera del condicional de pestaña; en multipágina hay doble navegación (`page-selector` + `page-list`).
- **Esperado:** imagen sola en «Imagen»; página/fragmentos OCR solo en «Texto OCR».
- **Causa observada:** `DocumentView.tsx:358-383` (page-list y chunks incondicionales) y `339-357` (selector duplicado).
- **Evidencia:** `A03.1` (pageButtons `["Página 1"]`, `chunkCount 1`, `headings` incluye «Fragmentos»), `A04.1b` (4 botones de página).

#### `M-02` · La cita `[documento, página, fragmento]` no abre la página/fragmento citados
- **Pasos:** buscar «PAGINA DOS» (léxico) → abrir la cita de la página 2.
- **Actual:** URL correcta `…?page=2&chunk=0`, pero el visor selecciona `Página 1`, muestra el OCR de la página 1 y el placeholder de imagen. El `page`/`chunk` de la URL se ignora.
- **Esperado:** abrir en página 2 y resaltar/posicionar el fragmento citado.
- **Causa observada:** `DocumentView.tsx` no usa `useSearchParams`; `selectedPage` se inicializa con `detail.pages[0]` (línea 100). `CitationLink.tsx:38` sí genera `?page=&chunk=`.
- **Evidencia:** `A07.4`; captura `search-citation-viewer.png`.

#### `M-03` · «Cancelar» en edición no revierte cambios: el modo lectura muestra valores no guardados
- **Pasos:** confirmar un comprobante → «Editar» → cambiar «Razón social» → «Cancelar» → observar.
- **Actual:** el modo lectura muestra el valor editado con sufijo (`…QA CANCEL`), aunque la BD conserva `…QA`; al volver a «Editar» el valor no guardado sigue ahí. Desincronización UI ↔ BD.
- **Esperado:** «Cancelar» restaura los valores persistidos (o descarta el estado local).
- **Causa observada:** `DocumentView.tsx:397` `onCancel={() => setEditMode(false)}`; `ReceiptEditor` mantiene `receipt` local (`useState`, línea 250) y no se remonta ni se resetea al cambiar de modo.
- **Evidencia:** `A03.5` (`cancel_restores_value: false`, `read_value_after_cancel: "…QA CANCEL"`, `persisted_issuer: "…QA"`).

#### `M-04` · Respaldo: «Respaldo undefined iniciado (undefined)»
- **Pasos:** `/settings` → Sistema → «Crear respaldo» → «Confirmar».
- **Actual:** mensaje literal con `undefined`; el backend responde 200.
- **Esperado:** mostrar `backup_id`/estado reales.
- **Causa observada:** deriva de contrato: `SystemTab.tsx:230-237` usa `job_id`/`status`; el backend devuelve `backup_id`, `artifact_name`, `size_bytes`, `sha256`, `objects_checked`, `integrity_verified`, `retained` (`backend/app/modules/settings/schemas.py:37-44`). `v1-planned-types.ts:165-169` quedó con el contrato antiguo.
- **Evidencia:** `A09.2`; captura `settings-system.png`.

#### `M-05` · Equipo: las cuentas «eliminadas» siguen contando para el límite de 4
- **Pasos:** `/team` con 2 activos → crear 2 usuarios (4 de 4) → «Eliminar» ambos → observar contador y botón «Añadir usuario».
- **Actual:** `DELETE` 204 ×2; las filas siguen en la tabla con el checkbox en «No»; el contador sigue «4 de 4 activos» con solo **2 activas** y «Añadir usuario» queda **deshabilitado**. No se pueden crear reemplazos.
- **Esperado:** contador de **activas** (2 de 4) y alta disponible; o retirar las inactivas de la tabla/contador.
- **Causa observada:** borrado lógico (`users/routes.py:102-104` `is_active=False`) + `GET /users` devuelve todas (`users/routes.py:19-24`) + `TeamView.tsx:107-109` usa `members.length` como “activos”.
- **Evidencia:** `A10.1` (`active_rows_after_delete: 2`, `counter_after_delete: "4 de 4 activos"`, `add_disabled_after_delete: true`).

#### `M-06` · Biblioteca de `user`: 403 a `GET <UI>/settings/system` y cuota incorrecta
- **Pasos:** iniciar como `user` → `/library` (varias veces).
- **Actual:** 4× `GET /api/v1/settings/system` → **403**; la barra muestra `0 MB de 512 MB usados (0 %)` (defaults), no la cuota real de 2048 MB. Consola con errores 403.
- **Esperado:** no pedir un endpoint solo-admin como `user`; mostrar la cuota real (o un estado neutro sin error).
- **Causa observada:** `LibraryView.tsx:72` llama `useSystemSettings()` incondicionalmente; el backend exige admin para ese endpoint. Al fallar, el componente cae a `DEFAULT_QUOTA_MB = 512` y `usedMb = 0`.
- **Evidencia:** `A11.1`, `A11.4`; red (4×403).

#### `M-07` · Overflow horizontal en móvil: Inicio y visor
- **Viewport:** `390×844`.
- **Actual:** Inicio `scrollWidth 502 / clientWidth 390` (**+112 px**): la segunda columna de tarjetas y la tabla de recientes se cortan. Visor `537 / 390` (**+147 px**). Biblioteca, Búsqueda y Configuración están en 0.
- **Esperado:** 0 overflow horizontal en todas las pantallas.
- **Causa:** no aislada en CSS; se observa en `.home-cards`/tabla y `.viewer-grid`. **Hipótesis** (no confirmada): grids con `min-width` intrínseco y tablas sin contenedor que las limite.
- **Evidencia:** `A12.1`, `A12.2`; captura `mobile-home-overflow.png`.

### `BAJA`

#### `B-01` · El resumen del lote cuenta los omitidos como «Fallidos»
- **Actual:** 1 omitido + 2 fallidos → resumen «Fallidos: 3»; no hay línea «Omitidos».
- **Causa observada:** `ImportReviewView.tsx:428-431` suma `failed + skipped` y lo rotula «Fallidos»; existe `view.importReview.summary.skipped` sin usar.
- **Evidencia:** `A06.2b`; captura `import-review.png`.

#### `B-02` · La barra de progreso del lote es decorativa
- **Actual:** durante la importación, `aria-valuenow` queda en `0` y el texto no avanza («Procesando carpeta…»).
- **Causa observada:** `ImportFolderDialog.tsx:143-151` fija `value={0}`/`aria-valuenow={0}`.
- **Evidencia:** `A06.2c`.

#### `B-03` · Cabecera de Equipo duplica «Acciones» y no rotula la columna «activo»
- **Actual:** cabeceras `[Nombre visible, Correo, Rol, Acciones, Acciones]`; la columna del checkbox Sí/No no tiene título.
- **Causa observada:** `TeamView.tsx:255-260`.
- **Evidencia:** `A10.2`.

#### `B-04` · Navegación de páginas duplicada y preview innecesario en «Texto OCR»
- **Actual:** 2 páginas → 4 botones idénticos (`Página 1/2` ×2). Estando en «Texto OCR», cambiar de página dispara `GET /preview` (1 petición) aunque la imagen no se ve.
- **Causa observada:** `DocumentView.tsx:339-357` + `358-375`; el `onClick` de página llama `loadPreview()` sin comprobar `viewMode`.
- **Evidencia:** `A04.1b`, `A04.3`.

#### `B-05` · Estado LLM muestra el valor interno `disabled` en ES
- **Actual:** «Estado: Desactivado (modo local) · **disabled**» (se duplica el estado y aparece en inglés).
- **Causa observada:** `SystemTab.tsx:205-213` imprime `settings.llm_provider` crudo junto al estado traducido.
- **Evidencia:** `A09.2`; captura `settings-system.png`.

---

## 4. Consola, red e imágenes

| Métrica | Conteo | Clasificación |
|---|---|---|
| `console.error` | **11** | 1 favicon 404 (**D06 diferido conocido**), 1×401 login erróneo esperado, 2×422 `UNREADABLE_RECEIPT` esperados, 2×404 de reconciliación intencional de `/import-review` (FIX-04/D02), 1×400 contraseña actual incorrecta esperada, **4×403 de `M-06`** |
| `pageerror` | **0** | — |
| HTTP 4xx/5xx | **10** (6 esperados: 1×401, 2×422, 2×404 de reconciliación, 1×400 + **4×403 del defecto `M-06`**) | Sin 5xx. Ver `IMP4-T07-tester-network.txt` |
| Imágenes `naturalWidth === 0` | **0** | No hay imágenes rotas cuando existen; el fallo `A-01` es ausencia de `<img>`, no imagen rota |
| Peticiones `/preview` | **16** | 0 al montar el visor; 0 con `?page=` (defecto `A-02`); miniaturas del lote 200 con `naturalWidth 240` |
| Errores de red (`requestfailed`) | **0** | — |
| Mezcla ES/EN (heurística) | **0** en pantallas ES y EN | Sin hallazgos; los nombres `Administrator`/`User` son datos del seed |
| Contraste WCAG (Oscuro, muestreo) | **0** fallos | 0 pares <4.5:1 en Inicio/Búsqueda/Biblioteca móvil |

---

## 5. Observaciones heurísticas y falsos positivos

- **`OBS-01` — Falso positivo (descartado): mensaje de guardado.** En una corrida temprana el `.inline-confirm` no se vio por el remonte de `key`; en la corrida final **sí se ve** (`A03.4b: true`). No se reporta como defecto.
- **`OBS-02` — Falso positivo (arnés): búsqueda con 0 resultados.** Una corrida temprana hizo `fill` + clic en el mismo tick y el formulario envió estado previo; con pausa humana/Enter devuelve 2 resultados (`A07.1`). **No es defecto de producto**, pero revela fragilidad si se automatiza sin espera.
- **`OBS-03` — Falso positivo (arnés): backdrop móvil.** El centro del `backdrop` queda bajo el sidebar; un humano cierra tocando el área visible (se cerró correctamente con clic en `x=380`). No es defecto.
- **`OBS-04` — `A03.6b`:** «Re-extraer datos» devuelve el visor a solo lectura (el mensaje de éxito se ve). Comportamiento estable, no se observó pérdida de datos; a revisar solo como decisión UX si se desea conservar el modo edición.
- **`OBS-05` — Progreso individual:** la barra real existe y pasa a «Procesando el documento (OCR)» al 100 %; en archivos pequeños el porcentaje visible es 0→100 sin pasos intermedios. Además `LibraryView.tsx:208-214` pinta un `role=status` con el porcentaje **fuera** de la barra (texto duplicado del progreso). No bloqueante.
- **`OBS-06` — Código muerto visible en la UI:** la clave i18n `view.importReview.button.accept` («Aceptar») no se usa; `thumbnailError` nunca se activa (si falla una miniatura, el placeholder queda indefinidamente). No se pudo forzar el fallo de miniatura; se declara como cobertura no ejecutada.

---

## 6. Cobertura omitida (declarada)

| Área | Motivo |
|---|---|
| Paginación de Biblioteca (>10) y de Búsqueda (>20) | El corpus sintético confirmado quedó en 2–5 filas; no se generaron 11/21 documentos por coste de OCR |
| Umbrales de cuota 85 % / 100 % y bloqueo de subida | Requiere llenar la cuota; solo se verificó cuota visible, mínimo 512 MB y guardado 2048 MB |
| Topes de lote (200 archivos, 50 MB/archivo, 512 MB, 5 niveles) | Solo se verificó el texto de límites y el submit deshabilitado con ruta vacía; la aplicación de topes ya está cubierta por pruebas de backend |
| «Volver a cargar» en filas `Omitido`/`Fallido` | Se probó la fila cargada (donde está el defecto `A-04`); el reemplazo real de fallidos no se ejecutó |
| `user` elimina un documento **propio** | Se verificó el 403 sobre documento ajeno (y ausencia de botón), no el borrado propio |
| Cambio de contraseña **exitoso** | Se validaron vacío/corta/actual incorrecta; no se cambió la credencial para no invalidar la sesión del recorrido |
| Cambio de rol de un usuario | Solo se verificó que el rol del único admin está deshabilitado |
| Fallback visual de miniatura fallida | No se pudo provocar el fallo sin mocks |
| Toggle LLM en UI | No existe por diseño (`llmAvailable=false`, G-5); el bloqueo se verificó en API (`422 LLM_DISABLED`) |

---

## 7. Evidencias entregadas (`reports/implementation/IMP4/evidence/`)

| Archivo | Contenido |
|---|---|
| `IMP4-T07-tester-results.json` | 58 escenarios con vista/tema/idioma, detalles, conteos, H-BASE y teardown |
| `IMP4-T07-tester-results.txt` | Resumen legible por escenario |
| `IMP4-T07-tester-console.txt` | `console.error` y `pageerror` normalizados |
| `IMP4-T07-tester-network.txt` | 4xx/5xx, fallos de red y todas las peticiones `/preview` con sha256 |
| `IMP4-T07-tester-images.txt` | Imágenes con `naturalWidth === 0` (0) |
| `IMP4-T07-tester-hbase.json` | Tabla H-BASE-01/02/03 con evidencia y hashes |
| `IMP4-T07-tester-login-es-light.png` | `/login` sin sidebar, ES, Claro |
| `IMP4-T07-tester-home-empty-light.png` | Inicio 0/0 con acción y accesos rápidos |
| `IMP4-T07-tester-viewer-draft-initial.png` | **H-BASE-01 + H-BASE-02**: Imagen activa, placeholder, Página 1 y Fragmentos |
| `IMP4-T07-tester-viewer-image-loaded.png` | Vista previa real tras pulsar «Imagen» |
| `IMP4-T07-tester-viewer-multipage-page2.png` | Página 2 seleccionada con la imagen de la página 1 (**H-BASE-03**) |
| `IMP4-T07-tester-unreadable-first-paint.png` | Ilegible: alerta + imagen local en primera pintura |
| `IMP4-T07-tester-import-review.png` | Lote: orden, miniaturas, resumen «Fallidos: 3» |
| `IMP4-T07-tester-library-after-batch.png` | Biblioteca con el lote ya confirmado |
| `IMP4-T07-tester-search-citation-viewer.png` | Cita a página 2 que aterriza en página 1 y sin imagen |
| `IMP4-T07-tester-evals-admin.png` | Corrida real de Evals con métricas |
| `IMP4-T07-tester-settings-system.png` | Sistema: cuota guardada, LLM y respaldo (**recortada para excluir la ruta de almacenamiento**, P4) |
| `IMP4-T07-tester-mobile-home-overflow.png` | **Overflow +112 px** en Inicio 390×844 |
| `IMP4-T07-tester-mobile-library.png` | Biblioteca móvil sin overflow |
| `IMP4-T07-tester-dark-home.png` | Inicio en Oscuro (contraste correcto) |
| `IMP4-T07-tester-en-library.png` | Biblioteca en EN sin restos de ES |

> No se sobrescribió ninguna evidencia de `IMP4-T04/T05/T06`, `IMP/` ni `IMP2/`.

---

## 8. Teardown e higiene

| Check | Resultado |
|---|---|
| `stop_environment` | ejecutado; workdir aislado eliminado (`workdir removed: yes`) |
| Listeners 8000 / 5173 | **0 / 0** |
| Procesos propios | 0 (Uvicorn/Vite terminados) |
| Artefactos en `%TEMP%` | 0 (todo en `temporary/audit-qa/` y `tests/.tmp/` aislado y eliminado) |
| `temporary/` | intacto (script, probes, log y sanitizador conservados) |
| `IMP` / `IMP2` / `docs/images` | sin cambios (no se escribió en ellos) |
| `backend/` / `frontend/` / `tests/` | sin modificaciones |
| `check-hygiene.py` | **0 findings (P4 = 0)** tras cada escritura de evidencia |
| Git | 0 commits, 0 push; solo artefactos nuevos de auditoría en `reports/implementation/IMP4/` |

---

## 9. Dictamen

**`NO-PASSED` (auditoría en vivo).** Se confirman los tres hallazgos base y se detectan **16 hallazgos priorizados** (4 `ALTA`, 7 `MEDIA`, 5 `BAJA`), materializados en **10 escenarios `FALLO`**, con dos defectos de integridad relevantes: el lote se persiste como confirmado antes de «Guardar lote» (`A-03`) y «Volver a cargar» borra el documento en lugar de reemplazarlo (`A-04`). Se recomienda un bloque correctivo único antes de `P-05b`, priorizando `A-01`–`A-04`, y reejecutar esta misma batería (58 escenarios) como verificación de no regresión.
