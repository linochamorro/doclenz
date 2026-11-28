# Paquete de fase — `P-05-IMP4`: Renovación UX de carga, flujo Borrador/Confirmado, Visor visual con imagen/PDF y Revisión de lote

- **Proyecto:** DocLenz (`T2` — Webapp fullstack)
- **Fase / Bloque:** Fase Final — Bloque de Mejora 4 **`P-05-IMP4`** (`IMP4-T01`..`IMP4-T04`)
- **Harness asignado:** `Pi Harness` (único harness activo; 0 paralelismo · invocar subagentes con `agentScope: "project"`)
- **Riesgo máximo del bloque:** `3` (**Auditor PRE/POST obligatorio en `IMP4-T01`** por migración dual `review_status` y nuevo endpoint `/preview` de lectura de archivos)
- **Fecha de emisión:** `2026-11-26` · **Aprobado por Lino:** `2026-11-26`
- **Carpeta de reportes del bloque:** `reports/implementation/IMP4/` y `reports/audits/IMP4/` · **Cierre de bloque:** `reports/verification/P05-IMP4-architect.md`

---

## 1. Objetivo verificable del bloque

Transformar por completo la experiencia de usuario (UX) de carga, revisión y visualización de comprobantes en DocLenz conforme a los requisitos aprobados por Lino:
1. **Estado `draft` / `confirmed` real en BD (Opción A):** los comprobantes subidos desde la UI (individual o por lote) entran como `draft` y **no aparecen en Inicio, Biblioteca ni Búsqueda/Consulta** hasta que el usuario pulse **Guardar** (`confirmed`).
2. **Vista previa visual real de imagen y PDF (`GET /api/v1/documents/{id}/preview`):** mostrar la **imagen del comprobante** (o página PDF renderizada con `PyMuPDF`) en la columna izquierda del visor (con pestaña secundaria `Imagen | Texto OCR`) y como **miniatura** en la revisión de lote.
3. **Barra de progreso en carga individual y por lote**, botón limpio estilizado en `DropZone` y retirada del selector legacy «Perfil documental» en `ImportFolderDialog`.
4. **Flujo de revisión individual:**
   - Al subir un comprobante válido desde Biblioteca, abrir directamente su pantalla de revisión (sin listarlo todavía en Biblioteca) mostrando en la cabecera el estado de carga, la imagen a la izquierda, los datos editables a la derecha, **sin** botón «Descargar original» mientras sea borrador, botón **«Añadir ítem»** bien remarcado y en la línea inferior **«Eliminar»** y **«Guardar»**.
   - Si el archivo es **ilegible por mala calidad** (`422 UNREADABLE_RECEIPT`), **no se guarda en BD**, pero abre la pantalla de revisión mostrando la **imagen local del archivo original**, la alerta clara en cabecera y un botón **«Volver a cargar»** para subir una nueva imagen.
5. **Visor en modo lectura tras guardar:** al abrir un documento ya confirmado (`confirmed`), mostrar la **imagen a la izquierda**, los **datos guardados en BD en solo lectura** a la derecha, el botón **«Descargar original»** en cabecera y al final los botones **«Editar»** y **«Eliminar»** (con redirección a `/library` tras eliminar).
6. **Flujo de revisión por lote (`/import-review`):** barra de estado durante la carga; al finalizar, resumen superior (cargados bien vs. alertas/no cargados) y lista con scroll ordenada (primero los cargados bien) mostrando **miniatura**, estado, resumen abreviado y acciones **«Ver completo»**, **«Volver a cargar»** y **«Eliminar»**, más botón final **«Guardar lote»** para confirmar todos los borradores.
7. **Detenerse al cerrar `IMP4-T04`** para validación final de Lino antes de `P-05b` (`F05-T05`, `G-11`, `G-12`).

---

## 2. Alcance y exclusiones

### Incluye (`IMP4-T01`..`IMP4-T04`)
- **Backend:** `backend/alembic/versions/`, `backend/app/adapters/db/models.py`, `backend/app/modules/ingestion/`, `backend/app/modules/receipts/`, `backend/app/modules/search/`, `tests/{unit,integration,e2e}/`.
- **Contratos:** `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/{schema,v1-planned-types,endpoints,client,hooks}.ts`.
- **Frontend:** `frontend/src/features/library/`, `frontend/src/features/viewer/`, `frontend/src/features/shell/`, `frontend/src/App.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `tests/frontend/`.
- **Evidencia y estado:** `docs/images/*.png` (renovar capturas de Biblioteca y Visor si cambian), `docs/sdd/tasks.md`, `STATE.md`, `reports/implementation/IMP4/`, `reports/audits/IMP4/`, `reports/verification/P05-IMP4-architect.md`.

### Excluye (PROHIBIDO en `P-05-IMP4`)
- **NO** incluir datos privados ni archivos reales en el repositorio, pruebas, capturas ni reportes (100 % datos sintéticos).
- **NO** ejecutar `F05-T05`, **NO** borrar `temporary/` (`G-11`), **NO** hacer `git push` ni crear remoto (`G-12`), **NO** instalar paquetes nuevos (`G-8`), **NO** usar Docker (`G-7`), **NO** llamar APIs LLM reales (`G-5`), **NO** escribir en `%TEMP%`.
- **NO** editar `tests/` desde el rol `tester` (solo `developer`/`designer` editan código y pruebas; `tester` solo verifica).

---

## 3. Especificación técnica detallada por tarea

### `IMP4-T01` — Backend: Estado `draft`/`confirmed` (migración dual), `/preview` visual y `confirm-batch` (`Riesgo 3 — Auditor PRE/POST`)
1. **Auditor PRE obligatorio** antes de escribir código de producción: revisar la migración dual `review_status` (SQLite + PostgreSQL), control de acceso y límites anti-DoS del nuevo endpoint `GET /api/v1/documents/{document_id}/preview` (renderizado seguro de página PDF con `PyMuPDF` y redimensionado de miniatura con `Pillow`, `X-Content-Type-Options: nosniff`, sin fuga de rutas ni memoria) y validación RBAC/integridad de `POST /api/v1/documents/confirm-batch`.
2. **Migración Alembic dual (`documents.review_status`):**
   - Añadir columna `review_status` (`String(16)`, no nula, `server_default="confirmed"`, valores válidos `"draft"` | `"confirmed"`) en `documents` (`models.py` + nueva revisión Alembic compatible con SQLite y PostgreSQL).
   - Exponer `review_status: Literal["draft", "confirmed"]` en `DocumentSummaryResponse` y `DocumentDetailResponse`.
   - En `POST /api/v1/documents`: aceptar campo de formulario opcional `review_status` (`"draft"` | `"confirmed"`, default `"confirmed"` para mantener retrocompatibilidad de pruebas API previas; la UI enviará `"draft"`).
   - En `POST /api/v1/documents/import-folder`: aceptar campo opcional `as_draft: bool = False` en `FolderImportRequest` (la UI enviará `True`).
3. **Aislamiento de borradores (`draft`):**
   - `GET /api/v1/documents`, `GET /api/v1/receipts/summary`, `POST /api/v1/search` y `POST /api/v1/query` filtran exclusivamente `Document.review_status == "confirmed"` (los borradores nunca aparecen en Inicio, Biblioteca ni Búsqueda hasta ser confirmados).
   - `GET /api/v1/documents/{id}`, `GET /api/v1/documents/{id}/preview`, `PATCH /api/v1/documents/{id}/receipt`, `POST /api/v1/documents/{id}/reextract` y `DELETE /api/v1/documents/{id}` operan normalmente sobre `draft` y `confirmed`.
   - Al ejecutar `PATCH /api/v1/documents/{id}/receipt` con éxito, marcar automáticamente `document.review_status = "confirmed"`.
   - Añadir `POST /api/v1/documents/confirm-batch` (autenticado, origen protegido, recibe `document_ids: list[str]`): confirma (`review_status = "confirmed"`) todos los documentos existentes indicados en una transacción y devuelve `{ confirmed: int, document_ids: list[str] }`.
4. **Endpoint de vista previa visual (`GET /api/v1/documents/{document_id}/preview`):**
   - Parámetros de query: `page: int = Query(1, ge=1)` y `thumbnail: bool = Query(False)`.
   - Autenticado (`Depends(current_user)`).
   - Si el documento es imagen (`image/*`): devuelve la imagen (si `thumbnail=True`, redimensionada con Pillow manteniendo proporción a máx. `240x240` en PNG).
   - Si el documento es PDF (`application/pdf`): valida `1 <= page <= len(pdf)` (404/422 si fuera de rango) y renderiza la página con `PyMuPDF` (`dpi=144` normal, `dpi=72` y máx. `240px` si `thumbnail=True`) devolviendo `image/png` con `Content-Disposition: inline` y `X-Content-Type-Options: nosniff`.
5. **Pruebas TDD (`tests/unit/` y `tests/integration/`):**
   - Aislamiento de `draft` en `list_documents`, `receipts/summary`, `search` y `query` hasta confirmar vía `PATCH .../receipt` o `confirm-batch`.
   - `/preview` real sobre imagen PNG y PDF (normal y `thumbnail=true`, página inválida y `401` sin sesión).
   - Suite backend en orden canónico e invertido (`0 failed`).
6. **Auditor POST obligatorio** sobre `IMP4-T01`.

### `IMP4-T02` — Contratos OpenAPI/TS + Barra de progreso + `DropZone` limpio + Visor lectura/edición con imagen (`Riesgo 2`)
1. **Regenerar contratos:** `openapi-v1.json`, `frontend/src/shared/api/schema.ts`, `contracts-manifest.json`, `v1-planned-types.ts`, `endpoints.ts`, `hooks.ts` (`export-contracts.py --check = 0` y guardia SHA-256 `4/4`).
2. **Barra de progreso y `DropZone` estilizado (`client.ts`, `DropZone.tsx`, `LibraryView.tsx`):**
   - Añadir `requestWithProgress` en `client.ts` (usando `XMLHttpRequest` con `upload.onprogress` para reportar porcentaje real de subida + fase de procesamiento OCR).
   - En `DropZone.tsx`: reemplazar el `<input type="file">` nativo crudo por un botón estilizado limpio (*«Seleccionar archivo»*, manteniendo accesibilidad y el `<input>` oculto/asociado), conservar la advertencia de carga única (1 archivo por vez y aviso al soltar múltiples) y mostrar una **barra de progreso** visible (`role="progressbar"`, porcentaje/etapa) mientras sube.
   - Al subir un documento individual desde `LibraryView.tsx`, enviar `review_status: "draft"`:
     - Si responde `201`: navegar inmediatamente al visor de revisión del documento (sin mostrarlo antes en la tabla de Biblioteca).
     - Si responde `422 UNREADABLE_RECEIPT`: **no se guarda en BD**, pero navegar a la vista de revisión de archivo ilegible (`/unreadable-review`) pasando el `File` en memoria (contexto/estado) para mostrar la **imagen local del documento original**, la alerta clara en cabecera (*«Los datos son ilegibles o de mala calidad. No se guardó; vuelve a cargar una imagen más nítida.»*) y un botón **«Volver a cargar»** (selector para subir reemplazo directo) + **«Volver a Biblioteca»**.
     - Si responde `422 NOT_A_RECEIPT` o `415 UNSUPPORTED_MEDIA_TYPE`: mantener el rechazo claro actual.
3. **Visor rediseñado (`DocumentView.tsx` y `ReceiptEditor.tsx`):**
   - **Columna izquierda:** visualización real de la **imagen del comprobante** (cargada desde `GET /api/v1/documents/{id}/preview` vía `requestBlob` autenticado con revocación limpia de ObjectURL, selector de página si `page_count > 1`) y pestaña/toggle secundario **`Imagen | Texto OCR`** para inspeccionar el texto leído o citas cuando se desee.
   - **Modo Borrador (`review_status === "draft"`):**
     - Cabecera muestra **banner de estado de carga** (*«Cargado correctamente — revisa y guarda para confirmar»* o *«Cargado con alertas de validación — revisa los campos»*).
     - **NO** muestra el botón **«Descargar original»** mientras sea borrador.
     - Columna derecha abierta en **modo edición** con todos los campos e ítems.
     - Botones al final del formulario en 2 líneas claras:
       - Línea 1: botón **«Añadir ítem»** bien remarcado (estilo destacado/borde de acento claramente diferenciado, al mismo nivel visual que **Eliminar**).
       - Línea 2 (debajo): botones **«Eliminar»** (borra el borrador y redirige a `/library`) y **«Guardar»** (guarda y confirma el documento → pasa a modo lectura).
   - **Modo Confirmado / Lectura (`review_status === "confirmed"`):**
     - Cabecera muestra el botón **«Descargar original»** (descarga el archivo original exacto).
     - Columna derecha muestra los **datos guardados en BD en modo solo lectura** (sin inputs editables: cabecera, emisor, cliente, montos y tabla de ítems limpios).
     - Al final de la ficha: botones **«Editar»** (activa modo edición con *Añadir ítem*, *Cancelar* y *Guardar*) y **«Eliminar»** (con confirmación y **redirección automática a `/library`** al eliminar).
4. **Pruebas frontend TDD (`tests/frontend/`):** cubrir barra de progreso + botón limpio en `DropZone`, flujo borrador vs confirmado (presencia/ausencia de *Descargar original*, modo lectura vs edición, layout de botones *Añadir ítem* / *Eliminar* / *Guardar*, redirección al eliminar), pestaña `Imagen | Texto OCR` y vista de archivo ilegible con imagen local + botón *Volver a cargar*.

### `IMP4-T03` — Frontend: Modal «Importar carpeta» sin Perfil + Barra de progreso + Revisión de lote con miniaturas (`Riesgo 2`)
1. **Limpieza y progreso en `ImportFolderDialog.tsx`:**
   - **Eliminar** el selector legacy «Perfil documental» del modal (la clasificación ya es automática).
   - Mantener visibles los límites del lote (`200` archivos, `50 MB`, `512 MB`, `5` niveles).
   - Mostrar una **barra de progreso** visible con estado de carga mientras se procesa la carpeta (enviando `as_draft: true`).
2. **Renovación de `/import-review` (`ImportReviewView.tsx`):**
   - Resumen superior: estado general (cuántos se cargaron bien, cuántos con alertas y cuántos no se cargaron por error/ilegibilidad).
   - Listado con scroll ordenado: **primero los cargados bien**, luego los que tienen alertas, y al final los ilegibles/fallidos/omitidos.
   - Cada tarjeta/fila de documento cargado (`draft`) muestra:
     - **Miniatura pequeña** del documento (`GET /api/v1/documents/{id}/preview?thumbnail=true` vía blob autenticado).
     - **Estado** de obtención de datos + vista abreviada (tipo, número, emisor, fecha, total).
     - Botones al costado:
       - **«Ver completo»**: abre la vista completa del documento (misma experiencia que carga individual en modo borrador, con botón para volver a `/import-review`).
       - **«Volver a cargar»**: permite seleccionar un archivo de reemplazo (elimina el borrador anterior y sube el nuevo en su lugar).
       - **«Eliminar»**: elimina ese borrador del lote y de la lista.
   - Cada fila ilegible/fallida muestra su estado y motivo traducido + botón **«Volver a cargar»** (para subir un archivo de reemplazo directo a ese lote).
   - Botón final **«Guardar lote»**: confirma todos los borradores del lote vía `POST /api/v1/documents/confirm-batch` y navega a `/library` (donde todos ya quedan confirmados y al abrir cualquiera se ve en modo lectura con imagen + datos de BD + *Editar* / *Eliminar*).
3. **Paridad ES/EN, WCAG AA Claro/Oscuro, 0 gradientes** y pruebas frontend TDD (`tests/frontend/`).

### `IMP4-T04` — Gate E2E Human-Like real + Renovación de capturas + DoD (`Riesgo 2`)
1. **Actualizar y ampliar Gate E2E Human-Like (`tests/e2e/`, `continue-on-failure`, 0 muletas):**
   - Adaptar los escenarios afectados al nuevo flujo `draft` → *Guardar* → `confirmed` (sin relajar aserciones) y añadir nuevos escenarios reales cubriendo:
     - Subida individual: barra de progreso visible → apertura directa en modo borrador (sin *Descargar original*, oculto aún en Biblioteca) → pulsar *Guardar* → aparece en Biblioteca y al reabrir se muestra en **modo lectura** con **imagen real** a la izquierda, *Descargar original*, *Editar* y *Eliminar* (que redirige a `/library`).
     - Subida de imagen ilegible (`UNREADABLE_RECEIPT`): apertura de vista de alerta mostrando la imagen local + botón *Volver a cargar* + 0 filas en BD.
     - Carga por lote (`Importar carpeta` sin selector de perfil + barra de progreso) → `/import-review` ordenado con miniaturas, *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote* confirmando todos en Biblioteca.
2. **Renovar capturas afectadas en `docs/images/`** (al menos Biblioteca y Visor Claro/Oscuro mostrando el nuevo visor con imagen real + modo lectura) y verificar que `run_battery.py` escribe evidencias en `reports/implementation/IMP4/evidence/` (nunca sobreescribiendo `IMP2/evidence/`).
3. **DoD completo y parada obligatoria:**
   - Backend en orden canónico e invertido (`0 failed`), frontend (`0 failed`), E2E (`0 failed`, 100 % `PASSED`), `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256 `4/4`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` tras cada escritura de evidencia, teardown (`0` listeners en 8000/5173, `0` `%TEMP%`), `temporary/` intacto (`G-11`), `0` push (`G-12`).
   - Entregar `reports/verification/P05-IMP4-architect.md` (con guía de validación para Lino), actualizar `docs/sdd/tasks.md` y `STATE.md`, commit local sin push y **detenerse** para validación final de Lino antes de `P-05b`.

---

## 4. Criterios de aceptación verificables (`CA-01`..`CA-09`)

| ID | Criterio verificable | Verifica | Evidencia |
|---|---|---|---|
| `CA-01` | Auditor PRE y Auditor POST completos en `IMP4-T01` sin bloqueantes ni `RIESGO ACEPTADO` sin `G-10` | Auditor | `reports/audits/IMP4/IMP4-T01-auditor.md` |
| `CA-02` | Migración dual `documents.review_status` (`draft`/`confirmed`), aislamiento de `draft` en listado/resumen/búsqueda/consulta, confirmación en `PATCH .../receipt` y `POST /api/v1/documents/confirm-batch` (≥ 8 pruebas backend) | Tester | `reports/implementation/IMP4/IMP4-T01-tester.md` |
| `CA-03` | `GET /api/v1/documents/{id}/preview` renderiza imagen y página PDF (normal y `thumbnail=true`) con autenticación y cabeceras seguras + suite backend en ambos órdenes `0 failed` (≥ 6 pruebas backend) | Tester | `reports/implementation/IMP4/IMP4-T01-tester.md` |
| `CA-04` | Contratos OpenAPI/TS regenerados sin drift (`export-contracts.py --check = 0`) y guardia SHA-256 `4/4` | Tester | `reports/implementation/IMP4/IMP4-T02-tester.md` |
| `CA-05` | `DropZone` con botón estilizado y barra de progreso real; subida individual abre revisión en modo `draft` (sin *Descargar original*, *Añadir ítem* remarcado, *Eliminar*/*Guardar* debajo); imagen ilegible muestra vista previa local + alerta + *Volver a cargar* sin guardar en BD (≥ 8 pruebas frontend) | Tester | `reports/implementation/IMP4/IMP4-T02-tester.md` |
| `CA-06` | Visor de documento `confirmed`: imagen/PDF real a la izquierda (con pestaña `Imagen | Texto OCR`), datos en solo lectura a la derecha, *Descargar original* en cabecera y *Editar* / *Eliminar* (redirige a `/library`) al final (≥ 8 pruebas frontend) | Tester | `reports/implementation/IMP4/IMP4-T02-tester.md` |
| `CA-07` | `ImportFolderDialog` sin selector de perfil + barra de progreso; `/import-review` ordenado con resumen, miniaturas reales, *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote*; paridad ES/EN y WCAG AA (≥ 8 pruebas frontend + suite frontend `0 failed`) | Tester | `reports/implementation/IMP4/IMP4-T03-tester.md` |
| `CA-08` | Gate E2E Human-Like real (`continue-on-failure`, 0 muletas) cubriendo el nuevo flujo completo de borrador/confirmado, imagen ilegible, visor con imagen + modo lectura y revisión por lote con miniaturas (100 % `PASSED`) + capturas renovadas | Tester | `reports/implementation/IMP4/IMP4-T04-tester.md` |
| `CA-09` | `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)`, teardown `0`, `temporary/` intacto (`G-11`), `0` push (`G-12`) y sin sobreescribir `IMP2/evidence/` | Tester / Architect | `reports/verification/P05-IMP4-architect.md` |

---

## 5. Reglas de verificación aritmética, higiene continua y commits
1. En todo criterio `≥ N`, el Tester verifica aritmética real por **re-collect y reejecución** (`archivo::test`, sin duplicar conteos).
2. Normalizar rutas del host a `<PROJECT_ROOT>` y `<VENV>` en todo volcado o stack trace en `evidence/`.
3. Ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` (`0 findings`) tras cada escritura de reporte o evidencia.
4. Regla **«sin reportes, no hay commit»**: commit local en `main` al cerrar cada tarea, **sin `git push`**.
5. Independencia estricta de roles: el `tester` nunca edita `backend/`, `frontend/` ni `tests/`.
