# DocLenz — Contratos de API, puertos y componentes (`04-api-and-component-contract`)

**Estado:** `APROBADO POR LINO (G-1 — 2026-11-21)`  
*(El esquema OpenAPI definitivo se congela con guardia de hash al cerrar `F01-T04`.)*

## 1. Superficie REST v1 (`/api/v1`)

### Autenticación y usuarios
- `POST /api/v1/auth/login` — Inicio de sesión.
- `POST /api/v1/auth/logout` — Cierre de sesión.
- `GET /api/v1/auth/me` — Perfil actual, rol y preferencias (`es`/`en`, `light`/`dark`).
- `PATCH /api/v1/auth/me/preferences` — Actualizar idioma, tema o contraseña propia (`admin` y `user`).
- `GET /api/v1/users` | `POST /api/v1/users` | `PATCH /api/v1/users/{id}` — Gestión del equipo máx. 4 cuentas (**solo `admin`**).

### Documentos e ingesta
- `POST /api/v1/documents` — Subida `multipart/form-data` (≤ 50 MB, *magic bytes*, `profile_id`, metadatos) + ejecución OCR/extracción/indexación (`admin` y `user`).
- `GET /api/v1/documents` — Listado paginado con filtros básicos (`admin` y `user`).
- `GET /api/v1/documents/{id}` — Detalle, páginas, fragmentos, campos extraídos/corregidos y estado de validaciones (`admin` y `user`).
- `GET /api/v1/documents/{id}/download` — Descarga segura del original (`admin` y `user`).
- `PATCH /api/v1/documents/{id}/fields` — Completar/corregir campos y metadatos (`admin` y `user`).
- `DELETE /api/v1/documents/{id}` — Eliminar documento y liberar cuota (**`admin`: cualquiera; `user`: solo si `uploaded_by == current_user.id`**, de lo contrario `403 FORBIDDEN`).

### Perfiles documentales y reglas
- `GET /api/v1/profiles` | `GET /api/v1/profiles/{id}` — Listar/ver perfiles y sus esquemas (`admin` y `user`).
- `POST /api/v1/profiles` | `PATCH /api/v1/profiles/{id}` | `DELETE /api/v1/profiles/{id}` — Gestión de perfiles y reglas (**solo `admin`**).

### Búsqueda híbrida y consulta con citas
- `POST /api/v1/search` — Búsqueda híbrida por `query`, `profile_id`, `date_eq`, `date_from`, `date_to`, `mode` (`hybrid` | `lexical` | `semantic`), `page`, `page_size`. Devuelve **todas** las coincidencias paginadas con citas `[document_id, page_number, chunk_index, snippet, score]`.
- `POST /api/v1/query` — Consulta con citas verificables:
  - Por defecto modo `local_extractive` (100 % determinista, sin LLM).
  - Modo `llm_assisted` solo si `admin` habilitó un proveedor y la petición incluye `external_llm_consent: true` (envía exclusivamente los fragmentos recuperados).

### Evals y configuración del sistema
- `GET /api/v1/evals/runs` | `GET /api/v1/evals/runs/{id}` — Consultar historial y métricas de *Evals* (`admin` y `user`).
- `POST /api/v1/evals/runs` — Ejecutar corrida reproducible de *Evals* (**solo `admin`**).
- `GET /api/v1/settings/system` | `PATCH /api/v1/settings/system` — Ruta de almacenamiento, cuota (mín. 512 MB, reserva 2 GB), toggle semántico y configuración de proveedores LLM (**solo `admin`**).
- `POST /api/v1/settings/backup` — Exportación/respaldo consistente local (**solo `admin`**).
- `GET /api/v1/health` — Estado del servicio, motor de BD activo (`sqlite` o `postgres`), OCR y cuota.

## 2. Puertos Python obligatorios (`backend/app/ports/`)

- `DocumentRepositoryPort` / `HybridSearchPort`: implementados por `sqlite` y `postgres`.
- `OcrPort`: implementado por `RapidOcrAdapter` + `PyMuPdfExtractor`.
- `EmbeddingPort`: implementado por `FastEmbedAdapter` y `NullEmbeddingAdapter` (modo solo-léxico).
- `StoragePort`: implementado por `LocalQuotaStorageAdapter`.
- `LlmProviderPort`: implementado por `DisabledLlmAdapter`, `GeminiAdapter`, `OpenAiAdapter`, `DeepSeekAdapter`.

## 3. Contratos visuales y de UX (`frontend/`)

- **Dirección estética:** profesional, sobria, orientada a densidad documental legible, **cero gradientes** (`linear-gradient` / `radial-gradient` prohibidos en tokens y componentes).
- **Temas y contraste:** `light` y `dark` sobre variables CSS semánticas cumpliendo contraste WCAG AA (`>= 4.5:1` texto normal).
- **Idiomas:** `es` y `en` completos sin cadenas hardcodeadas en componentes.
- **Estados obligatorios en toda vista:** normal, vacío (*empty state* accionable), carga (*loading*), error claro y control visual de permisos (`admin` vs. `user` reflejado en botones, reforzado siempre en backend).
- **Accesibilidad:** navegación completa por teclado, foco visible, etiquetas ARIA en formularios, tablas, modales y visor de citas.
- **Seguridad en frontend:** renderizado seguro de `.md` y fragmentos resaltados (sin `dangerouslySetInnerHTML` sin sanitización estricta) y banner/modal explícito antes de usar un proveedor LLM externo.
