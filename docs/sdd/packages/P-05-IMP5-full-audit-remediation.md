# Paquete de fase — `P-05-IMP5`: Remediación integral de auditoría (`IMP4-T07`) — 7 ALTA, 13 MEDIA, 8 BAJA y 7 diferidos

- **Proyecto:** DocLenz (`T2` — Webapp fullstack)
- **Fase / Bloque:** Fase Final — Bloque de Remediación Integral **`P-05-IMP5`** (`IMP5-T01`..`IMP5-T04`)
- **Harness asignado:** `OpenCode Harness` (único harness activo; 0 paralelismo)
- **Riesgo máximo del bloque:** `3` (**Auditor PRE/POST obligatorio en `IMP5-T01`** por autenticación con cookie `HttpOnly` única, indexación de embeddings en ingesta, `confirm-batch` y endpoint de cuota)
- **Fecha de emisión:** `2026-11-28` · **Decisiones aprobadas por Lino (`2026-11-28`):**
  1. `T07-A06` → **Opción A:** indexar embeddings reales en la ingesta (`upload`, `import-folder`, `reextract`, `patch`) con `FastEmbed` CPU local (fallback limpio si falta el modelo).
  2. `D07/D09` → **Opción B:** **Cookie `HttpOnly` única** como fuente única de sesión en el navegador (sin guardar `access_token` en `localStorage`, `credentials: "include"` / `withCredentials = true`, protección CSRF por `Origin`, y `logout()` revocando sesión y limpiando cookie).
  3. **Alcance completo confirmado:** 7 `ALTA` + 13 `MEDIA` + 8 `BAJA` + 7 diferidos en un solo bloque ordenado antes de `P-05b`.
- **Carpeta de reportes del bloque:** `reports/implementation/IMP5/` y `reports/audits/IMP5/` · **Cierre de bloque:** `reports/verification/P05-IMP5-architect.md`

---

## 1. Objetivo verificable del bloque

Cerrar el 100 % de los hallazgos verificados en [`P05-IMP4-full-audit-architect.md`](../../reports/verification/P05-IMP4-full-audit-architect.md) (`T07-A01..A07`, `T07-M01..M13`, `T07-B01..B08` y `D03`, `D06`, `D07/D09`, `D08`, `U03`, `U05`, `OBS-IMP4-02`) bajo SDD + TDD real, dejando DocLenz listo para la validación final de Lino y el cierre/publicación `P-05b`.

---

## 2. Alcance y exclusiones

### Incluye (`IMP5-T01`..`IMP5-T04`)
- **Backend:** `backend/app/modules/{auth,contracts,ingestion,receipts,search,settings,users}/`, `backend/app/domain/`, `tests/{unit,integration,evals,e2e}/`.
- **Contratos:** `docs/architecture/{openapi-v1.json,contracts-manifest.json}`, `frontend/src/shared/api/`.
- **Frontend:** `frontend/public/favicon.svg`, `frontend/index.html`, `frontend/src/features/`, `frontend/src/shared/`, `frontend/src/styles.css`, `tests/frontend/`.
- **Evidencia y estado:** `docs/images/*.png` (capturas renovadas si cambian), `docs/sdd/tasks.md`, `STATE.md`, `reports/implementation/IMP5/`, `reports/audits/IMP5/`, `reports/verification/P05-IMP5-architect.md`.

### Excluye (PROHIBIDO en `P-05-IMP5`)
- **NO** incluir datos privados ni archivos reales (100 % sintético).
- **NO** ejecutar `F05-T05`, **NO** borrar `temporary/` (`G-11`), **NO** hacer `git push` ni crear remoto (`G-12`), **NO** instalar paquetes nuevos (`G-8`), **NO** usar Docker (`G-7`), **NO** llamar APIs LLM reales (`G-5`), **NO** escribir en `%TEMP%`, **NO** sobreescribir `reports/implementation/IMP/` o `IMP2/`, **NO** editar `tests/` desde el rol `tester`.

---

## 3. Especificación técnica detallada por tarea

### `IMP5-T01` — Backend: Embeddings en ingesta (`A06`), Cookie `HttpOnly` única (`D07/D09`), Cuota (`A07`), `chunk_index` (`A05`) y Consistencia (`M04`/`M09`/`M10`/`M11`/`B08`) (`Riesgo 3 — Auditor PRE/POST`)
1. **Auditor PRE obligatorio** antes de escribir código de producción: revisar migración a sesión Cookie `HttpOnly` única en navegador (CSRF/Origin en escrituras, `SameSite=Lax`, revocación en `logout`), validación de `confirm-batch` (`M09`), alcance de cuota accesible a `user` (`A07`) y latencia/fallback de embeddings en ingesta (`A06`).
2. **Embeddings reales en ingesta (`T07-A06` — Opción A):**
   - Indexar `embedding_vector` en `DocumentChunk` usando el adaptador `FastEmbed` local ya instalado al crear/actualizar chunks en `upload_document`, `run_folder_import`, `reextract_document` y `apply_receipt_patch` (respetando `semantic_enabled` y con fallback limpio a `NullEmbeddingAdapter` si el modelo no está disponible en un entorno de prueba).
   - Añadir prueba verificando que un documento subido por `POST /api/v1/documents` genera `embedding_vector` real y responde en búsqueda `mode="semantic"` y `mode="hybrid"`.
3. **Cookie `HttpOnly` única en navegador (`D07/D09` — Opción B):**
   - Mantener la cookie `HttpOnly` (`SameSite=Lax`) emitida en `POST /api/v1/auth/login` como fuente única de sesión para la webapp (asegurando que `POST /api/v1/auth/logout` revoca el token en BD y limpia la cookie, y que todas las rutas de escritura autenticadas por cookie verifican `require_cookie_write_origin`).
   - Documentar claramente si el header `Authorization: Bearer` permanece solo para clientes API/CLI o pruebas directas sin interferir con el flujo de navegador.
4. **Cuota real accesible para `admin` y `user` (`T07-A07`):**
   - Exponer endpoint ligero de solo lectura autenticado para `admin` y `user` (p. ej. `GET /api/v1/documents/quota` o `GET /api/v1/settings/quota`) devolviendo `used_bytes`, `quota_bytes`, `used_mb`, `quota_mb`, `usage_ratio`, `alert_threshold` y `blocked` calculados desde el almacenamiento real, sin exponer configuración sensible de `settings/system` al rol `user`.
5. **`chunk_index` en citas (`T07-A05`) y consistencia de búsqueda (`T07-M11`):**
   - Exponer `chunk_index: int` en `SearchResult` y `Citation` (`search/schemas.py`).
   - Unificar `search/service.py` y `query_service.py` para exigir `JOIN Receipt` + `Document.review_status == "confirmed"` y excluir el chunk interno de resumen (`_SUMMARY_CHUNK_INDEX = 1_000_000`) de las citas citables.
6. **Validaciones y saneamiento backend (`T07-M04`, `T07-M09`, `T07-M10`, `T07-B08`):**
   - `T07-M04`: en `GET /api/v1/users` y lógica de límite de 4 cuentas, asegurar que los conteos y mensajes distingan claramente cuentas activas vs. inactivas y no bloqueen el alta si hay < 4 activas.
   - `T07-M09`: en `POST /api/v1/documents/confirm-batch`, validar existencia, `review_status == "draft"` y `Receipt` asociado (y permisos del usuario), devolviendo resumen claro (`confirmed`, `document_ids`, `ignored_ids`).
   - `T07-M10`: eliminar la ruta/handler duplicada `delete_document` en `contracts/routes.py` dejando un único `operation_id` canónico en `ingestion/routes.py` (0 warnings de OpenAPI).
   - `T07-B08`: en `/preview` devolver MIME real (`image/jpeg` cuando es JPEG, `image/png` cuando es PNG/PDF renderizado) y sanear comillas en `Content-Disposition` de `/download`.
7. **Pruebas TDD + Auditor POST obligatorio** sobre `IMP5-T01`; suite backend completa en orden canónico e invertido (`0 failed`).

### `IMP5-T02` — Contratos OpenAPI/TS + Auth Cookie `HttpOnly` + Visor (`A01`/`A02`/`A05`/`M01`/`M02`/`M06`/`B04`) + Cuota (`A07`) (`Riesgo 2`)
1. **Regenerar contratos congelados:** `openapi-v1.json`, `frontend/src/shared/api/schema.ts`, `contracts-manifest.json` (`export-contracts.py --check = 0`, 0 warnings de `operation_id` duplicado y guardia SHA-256 `4/4`), actualizando `v1-planned-types.ts`, `endpoints.ts` y `hooks.ts`.
2. **Auth por Cookie `HttpOnly` única en frontend (`D07/D09` — Opción B):**
   - En `client.ts`: usar `credentials: "include"` en `fetch` (`request`, `requestBlob`) y `xhr.withCredentials = true` en `requestWithProgress`; **dejar de guardar/leer `access_token` en `localStorage`**.
   - En `AuthProvider.tsx`: resolver sesión directamente desde `GET /api/v1/auth/me` con cookie; al hacer `logout()`, llamar `POST /api/v1/auth/logout` y limpiar estado de React Query.
3. **Visor completamente corregido (`T07-A01`, `T07-A02`, `T07-A05`, `T07-M01`, `T07-M02`, `T07-M06`, `T07-B04`):**
   - `T07-A01`: `useEffect` que carga automáticamente `loadPreview(selectedPage)` al llegar `detail` cuando `viewMode === "image"`, con `AbortController` y revocación limpia de `ObjectURL` (nunca mostrar «No se encontró el documento.» mientras carga o antes de cargar).
   - `T07-A02` y `T07-B04`: `endpoints.documentPreview(id, page, thumbnail)` enviando `?page=${page}`; recargar al cambiar `selectedPage` **solo** cuando `viewMode === "image"`.
   - `T07-M01`: separar estrictamente el contenido por pestaña (`Imagen` muestra solo la imagen/PDF + un único selector de página si `page_count > 1`; `Texto OCR` muestra texto/fragmentos + selector de página; sin controles de página duplicados).
   - `T07-A05`: leer `?page` y `?chunk` vía `useSearchParams` en `DocumentView.tsx`, abrir en esa página exacta y resaltar/enfocar el fragmento correspondiente (`chunk_index`); actualizar `CitationLink.tsx` para usar `chunk_index` del DTO (no el último número del texto).
   - `T07-M02`: al pulsar **Cancelar** en modo edición, resetear el estado local de `ReceiptEditor` desde `source` (descartando cualquier cambio no guardado).
   - `T07-M06`: añadir `key={documentId}` o reset completo de estado (`previewUrl`, `selectedPage`, `viewMode`, `editMode`, errores) al navegar entre documentos.
4. **Cuota real sin `403` para `user` (`T07-A07`):**
   - Consumir el endpoint de cuota autenticado para `admin` y `user` en `LibraryView.tsx` y `SystemTab.tsx` usando `used_mb`/`quota_mb`/`usage_ratio` reales; dejar de llamar `GET /api/v1/settings/system` cuando el usuario es `user` (`0` errores `403` en consola).
5. **Pruebas frontend TDD (`tests/frontend/`):** cubrir auto-carga de imagen sin clic en pestaña, cambio de página `?page=2`, separación `Imagen | Texto OCR`, salto de cita `?page&chunk`, Cancelar reseteando ediciones, cambio entre documentos sin fugas, auth por cookie sin token en `localStorage` y cuota real para `user` sin `403`.

### `IMP5-T03` — Frontend: Lote `as_draft` (`A03`/`A04`/`M08`/`B01`/`B02`/`B06`), Biblioteca (`M07`), Equipo (`M04`/`B03`), Settings (`M03`/`B05`), Móvil (`M05`), Evals/i18n (`M12`/`M13`), Perfiles (`B07`) y Diferidos (`D03`/`D06`/`D08`/`U03`/`U05`/`B08`) (`Riesgo 2`)
1. **Lote (`T07-A03`, `T07-A04`, `T07-M08`, `T07-B01`, `T07-B02`, `T07-B06`):**
   - `T07-A03`: enviar `as_draft: true` desde `LibraryView.tsx` en `handleImport` para que los archivos del lote permanezcan ocultos en Inicio/Biblioteca hasta pulsar **Guardar lote**.
   - `T07-A04`: en `ImportReviewView.tsx`, cuando se usa **Volver a cargar** en una fila `ok` o `warnings`, subir el nuevo archivo (`draft`) y reemplazar la fila (eliminando el borrador anterior solo si la subida nueva tuvo éxito, nunca borrando el documento descartando el archivo).
   - `T07-M08`: manejo de errores explícito con rollback de fila si falla eliminar y aviso visible si falla «Guardar lote» (0 `catch {}` silenciosos).
   - `T07-B01`, `T07-B02`, `T07-B06`: mostrar contador **Omitidos** separado de **Fallidos** en `/import-review`, barra de progreso honesta (indeterminada/etapas visibles) en `ImportFolderDialog` y revocar `ObjectURL` de miniaturas al desmontar/actualizar.
2. **Biblioteca, Equipo, Configuración y Evals (`T07-M03`, `T07-M04`, `T07-M07`, `T07-M12`, `T07-M13`, `T07-B03`, `T07-B05`):**
   - `T07-M07`: pasar filtro `boleta`/`factura` como parámetro `profile_id` en `useDocuments` (reseteando a página 1 al cambiar filtro) y corregir el mensaje de estado vacío.
   - `T07-M03` y `T07-B05`: alinear `SystemTab.tsx` con `backup_id` / `integrity_verified` (adiós `"undefined"`) y traducir el estado `disabled` del proveedor LLM en ES/EN.
   - `T07-M04` y `T07-B03`: en `TeamView.tsx`, contar solo usuarios activos (`is_active`), distinguir o filtrar inactivos claramente, validar contraseña ≥ 12 caracteres con mensaje específico y corregir las cabeceras `thead` duplicadas.
   - `T07-M12` y `T07-M13`: diferenciar error de carga vs. «sin métricas» y mostrar feedback de ejecución en `EvalsView.tsx`; traducir etiquetas/citas/tipos en ES/EN en la UI.
3. **Móvil, limpieza legacy y diferidos (`T07-M05`, `T07-B07`, `T07-B08`, `D03`, `D06`, `D08`, `U03`, `U05`):**
   - `T07-M05`: eliminar overflow horizontal en móvil `390×844` en Inicio (`+112 px` → `0`) y Visor (`+147 px` → `0`) con `min-width: 0` y scroll interno en tablas/contenedores.
   - `T07-B07` y `T07-B08`: retirar código muerto de `ProfilesView.tsx` y selector legacy «Perfil» en `SearchFilters.tsx`; ocultar botón hamburguesa inerte en `/login`; corregir `aria-label` de paginación en Biblioteca.
   - `D03`: validar descripción obligatoria en ítems del visor antes de guardar (sin sustituir silenciosamente por `"-"`).
   - `D06`: añadir `frontend/public/favicon.svg` y `<link rel="icon">` en `frontend/index.html` (`0` 404 de favicon).
   - `D08`: mapear códigos de error de petición de `ImportFolderDialog` con `reasonTranslationKey`.
   - `U03`: bloquear envío de pregunta vacía en `QueryPanel` con aviso claro.
   - `U05`: mapear códigos de archivos corruptos/vacíos (`INVALID_UPLOAD`, `INVALID_IMAGE`, `PDF_TOO_MANY_PAGES`, etc.) en `uploadErrorKey`.
4. **Pruebas frontend TDD (`tests/frontend/`):** cubrir todos los puntos nuevos y suite completa (`0 failed`), `tsc`/`eslint`/`pnpm build` en `0`.

### `IMP5-T04` — Gate E2E Human-Like real (`OBS-IMP4-02` + cero clics artificiales) + Capturas + DoD (`Riesgo 2`)
1. **`OBS-IMP4-02`:** parametrizar la ruta de salida de evidencias en `tests/e2e/run_battery.py` (por defecto `reports/implementation/IMP5/evidence/` o argumento `--evidence-dir`) para no sobreescribir nunca `IMP2/evidence/`.
2. **Gate E2E Human-Like real (`tests/e2e/battery.py`, `continue-on-failure`, 0 muletas):**
   - **Quitar el clic artificial** en la pestaña «Imagen» en los escenarios del visor para verificar que la imagen carga automáticamente al abrir (`naturalWidth > 0`).
   - Verificar en vivo: PDF multipágina (`?page=2` devuelve imagen distinta), lote con `as_draft=true` oculto hasta «Guardar lote», «Volver a cargar» reemplazando fila `ok`, clic en cita abriendo página/fragmento exacto, búsqueda híbrida real con embeddings generados en ingesta, cuota real (> 0 MB tras subir) y `0` `403` para `user`, sesión por Cookie `HttpOnly` única sin `access_token` en `localStorage`, respaldo sin `"undefined"`, Cancelar revirtiendo ediciones, `0` overflow móvil `390×844` (`scrollWidth <= clientWidth`), `0` 404 de favicon, `0` `console.error` de app, `0` `pageerror`, `0` HTTP `5xx`.
3. **Renovar capturas afectadas en `docs/images/`** (1440×900 Claro/Oscuro) reflejando el visor con imagen auto-cargada y limpia.
4. **DoD completo y parada obligatoria:**
   - Backend en orden canónico e invertido (`0 failed`), frontend (`0 failed`), E2E (`100 % PASSED`), `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256 `4/4`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` tras cada escritura de evidencia, teardown (`0` listeners en 8000/5173, `0` `%TEMP%`), `temporary/` intacto (`G-11`), `0` push (`G-12`).
   - Entregar `reports/verification/P05-IMP5-architect.md` (con guía de validación para Lino en §5), actualizar `docs/sdd/tasks.md` y `STATE.md`, commit local sin push y **detenerse** para revisión CTO y validación final de Lino antes de `P-05b`.

---

## 4. Criterios de aceptación verificables (`CA-01`..`CA-10`)

| ID | Criterio verificable | Verifica | Evidencia |
|---|---|---|---|
| `CA-01` | Auditor PRE y Auditor POST completos en `IMP5-T01` sin bloqueantes ni `RIESGO ACEPTADO` sin `G-10` | Auditor | `reports/audits/IMP5/IMP5-T01-auditor.md` |
| `CA-02` | `T07-A06` (embeddings reales en ingesta + búsqueda semántica/híbrida real), `D07/D09` (Cookie `HttpOnly` única + revocación + CSRF Origin) y `T07-A07` (endpoint de cuota accesible a `admin` y `user`) (≥ 10 pruebas backend) | Tester | `reports/implementation/IMP5/IMP5-T01-tester.md` |
| `CA-03` | `T07-A05` (`chunk_index` en citas), `T07-M04`, `T07-M09` (`confirm-batch` validado), `T07-M10` (0 `operation_id` duplicado), `T07-M11` (`search`/`query` con `JOIN receipts` sin chunk resumen) y `T07-B08` + suite backend en ambos órdenes `0 failed` (≥ 10 pruebas backend) | Tester | `reports/implementation/IMP5/IMP5-T01-tester.md` |
| `CA-04` | Contratos OpenAPI/TS regenerados sin drift (`export-contracts.py --check = 0`, 0 warnings duplicados) y guardia SHA-256 `4/4` | Tester | `reports/implementation/IMP5/IMP5-T02-tester.md` |
| `CA-05` | Cookie `HttpOnly` única en frontend (`0` token en `localStorage`), Visor (`A01` auto-carga imagen, `A02` `?page=`, `A05` `?page&chunk`, `M01` pestañas separadas, `M02` Cancelar resetea, `M06` cambio entre docs, `B04`) y Cuota real sin `403` (`A07`) (≥ 12 pruebas frontend) | Tester | `reports/implementation/IMP5/IMP5-T02-tester.md` |
| `CA-06` | Lote `as_draft=true` (`A03`), *Volver a cargar* reemplazando fila (`A04`), rollback/errores (`M08`), Omitidos separados (`B01`), progreso honesto (`B02`), revocación miniaturas (`B06`), Biblioteca filtro en servidor (`M07`), Equipo (`M04`/`B03`), Settings (`M03`/`B05`), Evals/i18n (`M12`/`M13`) (≥ 12 pruebas frontend) | Tester | `reports/implementation/IMP5/IMP5-T03-tester.md` |
| `CA-07` | Móvil `390×844` sin overflow (`M05`), limpieza legacy Perfiles (`B07`/`B08`) y diferidos (`D03`/`D06`/`D08`/`U03`/`U05`) + suite frontend `0 failed` y `tsc`/`eslint`/`pnpm build` en `0` (≥ 8 pruebas frontend) | Tester | `reports/implementation/IMP5/IMP5-T03-tester.md` |
| `CA-08` | `OBS-IMP4-02` parametrizado en `run_battery.py` + Gate E2E Human-Like real (`continue-on-failure`, 0 muletas, **sin clics artificiales en «Imagen»**) cubriendo todos los fixes críticos (`A01..A07`, `M01..M05`, `D06`, `D07/D09`) al **100 % `PASSED`** | Tester | `reports/implementation/IMP5/IMP5-T04-tester.md` |
| `CA-09` | Capturas renovadas en `docs/images/` (1440×900 Claro/Oscuro) reflejando el visor limpio con imagen auto-cargada | Tester | `reports/implementation/IMP5/IMP5-T04-tester.md` |
| `CA-10` | `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)`, teardown `0`, `temporary/` intacto (`G-11`), `0` push (`G-12`), `IMP/` y `IMP2/` sin tocar | Tester / Architect | `reports/verification/P05-IMP5-architect.md` |

---

## 5. Reglas de verificación aritmética, higiene continua y commits
1. En todo criterio `≥ N`, el Tester verifica aritmética real por **re-collect y reejecución** (`archivo::test`, sin duplicar conteos).
2. Normalizar rutas del host a `<PROJECT_ROOT>` y `<VENV>` en todo volcado o stack trace en `evidence/`.
3. Ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` (`0 findings`) tras cada escritura de reporte o evidencia.
4. Regla **«sin reportes, no hay commit»**: commit local en `main` al cerrar cada tarea, **sin `git push`**.
5. Independencia estricta de roles: el `tester` nunca edita `backend/`, `frontend/` ni `tests/`.
