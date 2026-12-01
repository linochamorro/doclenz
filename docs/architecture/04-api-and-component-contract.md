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

- `frontend/src/shared/a11y/useFocusTrap.ts` centraliza el confinamiento de foco de los **cinco** diálogos `aria-modal` del producto: confirmación de borrado del visor (`DocumentView`), editor y confirmación de borrado de perfiles (`ProfilesView`), respaldo (`SystemTab`) e importación por lote (`ImportFolderDialog`). El hook atrapa `Tab`/`Shift+Tab`, cierra con `Escape` y restaura el foco al disparador; conserva `aria-modal`, `aria-labelledby` y `role`.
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
   - Sin sesión, cualquier ruta (incluida `/`) redirige a `/login` (vista limpia sin `Sidebar`).
