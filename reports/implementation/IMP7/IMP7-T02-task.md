# IMP7-T02 — Encargo de tarea (Frontend: modal Opción A, progreso real, duplicados y regreso al lote)

- **Bloque:** `P-05-IMP7` · **Tarea:** `IMP7-T02` · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP7-batch-ux-progress-duplicates.md`
- **Base Git:** contratos de `IMP7-T01` · **Fecha:** `2026-12-02`
- **Cobertura:** `CA-01`, `CA-02`, `CA-03` (UI) y `CA-04`.
- **P4 = 0** · Sin `git push` · Sin borrar `temporary/` · Sin Docker · Sin LLM reales.

## 1. Contrato backend disponible (fijado por `IMP7-T01`)

- `POST /api/v1/documents/check-duplicates` → `{ items: DuplicateCheckItem[] }`
  - `DuplicateCheckItem`: `document_id`, `receipt_type`, `series`, `correlative`, `matches: DuplicateMatch[]`, `batch_duplicate_ids: string[]`.
  - `DuplicateMatch`: `document_id`, `receipt_number`, `issuer_name`, `issue_date`, `total_amount`, `can_replace`.
- `POST /api/v1/documents/confirm-batch` acepta `replace_pairs?: {document_id, replace_document_id}[]`; la respuesta mantiene `{confirmed, document_ids, ignored_ids}`.
- `schema.ts` ya está regenerado por T01: **no editarlo a mano**. Los tipos de aplicación viven en `frontend/src/shared/api/v1-planned-types.ts`.

## 2. Decisiones de diseño (Architect)

### `CA-01` — Modal con dos orígenes
- Dos entradas ocultas y dos botones:
  - `Seleccionar archivos`: `<input type="file" multiple accept=".pdf,.png,.jpg,.jpeg,.webp" data-testid="import-files-input" />`.
  - `Seleccionar carpeta`: input actual con `webkitdirectory`/`directory`, `multiple` y **conservar `data-testid="import-folder-input"`** (lo usa el Gate E2E vigente).
- Nota discreta bajo «Seleccionar carpeta»: el navegador pedirá confirmación local de acceso a la carpeta (clave i18n nueva, ES/EN).
- Resumen previo con el estilo DocLenz: origen («Archivos seleccionados» / «Carpeta: nombre»), soportados, ignorados, límites `200 archivos · 50 MB por archivo · 512 MB en total`; checkbox de subcarpetas **solo cuando el origen es carpeta**.
- La selección directa de archivos **no** debe evaluarse como «no es una carpeta»: `summarizeFolderSelection` (o un `summarizeBatchSelection(files, recursive, source)`) debe aceptar `source: "files"` sin profundidad (todos en alcance) y `source: "folder"` con la regla actual (1 nivel o hasta 5).
- Conservar `<details>` «Escribir una ruta manualmente» y el endpoint `import-folder`.

### `CA-02` — Progreso real archivo por archivo
- Nuevo hook (API layer) `useImportBatchSequential` que sube **de uno en uno** (`POST import-batch` con un archivo y `as_draft=true`, cookie/CSRF ya gestionados por `requestWithProgress`) y agrega los resúmenes.
  - Pre-filtrado en cliente: extensiones no soportadas y archivos > 50 MB → `skipped` con razón; total > 512 MB o > 200 archivos → error bloqueante antes de subir (reusar claves actuales).
  - Un fallo individual (ApiError con código) se agrega a `failed` con `{name, reason: code}` y **no aborta** el resto.
  - Devuelve un `ImportFolderSummary` agregado (`imported`, `total_found`, `imported_documents`, `imported_items`, `skipped`, `failed`).
- Estado `loading` con progreso `{processed, total, currentName}`:
  - `<progress className="import-progress-bar" value={processed} max={total} aria-valuenow={processed} aria-valuemin={0} aria-valuemax={total} />` (visible desde 0 %).
  - Texto vivo `aria-live="polite"`: ES `Procesando {current} de {total} ({percent} %): {name}` / EN `Processing {current} of {total} ({percent}%): {name}` con `name` saneado (`safeDisplayName`).
  - Al terminar (100 %), navegar a `/import-review` con el resumen agregado en `sessionStorage` (misma clave actual).

### `CA-03` — Duplicados en `/import-review`
- Al montar y al volver del visor, llamar `check-duplicates` con los `document_id` de las filas vigentes y reconciliar (la vista ya refresca cada documento al hidratar).
- Cada fila puede tener: `matches` (BD confirmada), `batch_duplicate_ids` (mismo lote) y `decision: "keep" | "replace" | "remove" | null`.
- Mostrar badge/alerta **`Posible duplicado`** / `Possible duplicate` con detalle legible (número, emisor, fecha, total del existente; o nombres de los otros archivos del lote).
- Tres acciones por fila duplicada, con estado seleccionado visible (`aria-pressed` + texto):
  1. `Cargar nuevamente` / `Keep both`.
  2. `Reemplazar anterior` / `Replace existing`: solo habilitado si hay match con `can_replace === true`; si no, `disabled` + motivo claro (sin permiso). Marca el par `{document_id, replace_document_id}`.
  3. `Eliminar del lote` / `Remove from batch`: `DELETE` inmediato del borrador, quita la fila y revoca miniatura (reusar `handleDelete`), sin tocar el existente.
- `Guardar lote` deshabilitado mientras exista **cualquier** fila duplicada sin decisión; aviso `Quedan {count} duplicados sin resolver` / `{count} duplicates still need a decision`. Al guardar, enviar `replace_pairs` de las filas «Reemplazar anterior».

### `CA-04` — Volver a Revisión de lote
- `Ver completo` → `/documents/:id?from=import-review` (conservar el lote en `sessionStorage`).
- `DocumentView.tsx` con `?from=import-review`:
  - Cabecera `← Volver a Revisión de lote` / `← Back to Batch Review` y botón inferior equivalente; navegan a `/import-review`.
  - `Guardar` del borrador: PATCH del receipt **sin confirmar** (no cambiar `review_status`) y navegar automáticamente a `/import-review` al terminar.
  - Volver con ediciones sin guardar → diálogo «Cambios sin guardar»; «Salir sin guardar» va a `/import-review`.
  - `Eliminar` → borra ese borrador y navega a `/import-review`; el resto del lote se conserva (la vista reconcilia 404 al montar).
- `ReceiptEditor` puede recibir una clave i18n opcional para el botón inferior (por defecto la actual de Biblioteca).
- Al volver, `/import-review` debe refrescar datos editados y **re-evaluar duplicados** (misma llamada a `check-duplicates`).

### Calidad visual y a11y
- Dirección A · sin gradientes, tokens existentes, Claro/Oscuro, 1440×900 y 360×800 sin overflow.
- `aria-live` en progreso, `role="alert"` en errores, foco atrapado en el diálogo, botones con nombre accesible, ES/EN completos.
- `data-testid` estables para el Gate E2E: `import-files-input`, `import-folder-input`, `import-progress`, `import-progress-text`, `import-duplicate-badge`, `import-duplicate-actions`, `import-save-blocked`.

## 3. TDD y verificación
- Pruebas **RED → GREEN** en `tests/frontend/` (Vitest + Testing Library), mínimo:
  - `imp7-t02-import-dialog.test.tsx`: dos orígenes, resumen de archivos sin error «no es carpeta», límites, nota de carpeta, manual conservado.
  - `imp7-t02-progress.test.tsx`: progreso 0→100, `aria-valuenow`, texto ES/EN con nombre saneado, fallo intermedio continúa.
  - `imp7-t02-duplicates.test.tsx`: badge, 3 acciones, `can_replace=false` deshabilitado con motivo, `Guardar lote` bloqueado y `replace_pairs` enviado.
  - `imp7-t02-return-batch.test.tsx`: `?from=import-review`, etiquetas correctas, guardar sin confirmar + navegación, eliminar vuelve al lote, diálogo de cambios sin guardar.
- `pnpm --dir frontend test -- --run` (0 failed), `typecheck`, `lint`, `build` en 0.
- `check-hygiene.py = 0 (P4 = 0)`.

## 4. Entregables
- Código: `frontend/src/features/library/ImportReviewView.tsx`, `components/ImportFolderDialog.tsx`, `importFolder.ts`, `features/viewer/DocumentView.tsx`, `ReceiptEditor.tsx`, `shared/api/{endpoints,hooks,v1-planned-types}.ts`, `shared/i18n/dictionaries.ts`, `styles.css`.
- Pruebas y evidencias en `reports/implementation/IMP7/evidence/` (`IMP7-T02-*`).
- `reports/implementation/IMP7/IMP7-T02-developer.md` y `IMP7-T02-designer.md` según el rol que ejecute cada parte, con tablas RED→GREEN y resultados reales.
- Commits locales ordenados (API layer / UI), sin push.

## 5. Prohibido
Editar `frontend/src/shared/api/schema.ts` a mano, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, borrar `temporary/`, `%TEMP%`, datos reales, `git push`.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
