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
