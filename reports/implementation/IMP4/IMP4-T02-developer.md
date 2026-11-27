# IMP4-T02 — Developer Report (DONE)

**Tarea:** `IMP4-T02` — Contratos OpenAPI/TS + lógica de progreso y navegación (CA-04 + lógica de CA-05/CA-06)
**Bloque:** `P-05-IMP4` · **Criterios:** `CA-04`, `CA-05`, `CA-06` · **Riesgo:** 2
**Fecha:** `2026-11-26` · **Estado:** `DONE`
**Depende de:** `IMP4-T01` (PASSED, commit `2ce9ecf`)

---

## 1. Resumen de cambios

Se ejecutó la parte de contratos OpenAPI/TS y lógica de progreso/navegación de `IMP4-T02` bajo SDD + TDD, con el backend ya preparado por `IMP4-T01` (`review_status`, `as_draft`, `/preview`, `confirm-batch`). No se usaron dependencias nuevas, Docker, APIs LLM reales ni `%TEMP%`; los datos de pruebas son 100 % sintéticos.

### 1.1 Contratos OpenAPI/TS (CA-04)

Se regeneraron a partir del backend (`tools/scripts/export-contracts.py` sin `--check`, luego verificado con `--check`):

- `docs/architecture/openapi-v1.json`
  - `review_status: "draft" | "confirmed"` en `DocumentDetailResponse` y `DocumentSummaryResponse`.
  - `as_draft: boolean` en `FolderImportRequest`.
  - Nuevo esquema `ConfirmBatchRequest` (`document_ids: string[]`).
  - Nueva ruta `GET /api/v1/documents/{document_id}/preview`.
  - Nueva ruta `POST /api/v1/documents/confirm-batch`.
- `frontend/src/shared/api/schema.ts` (regenerado desde el OpenAPI actualizado).
- `docs/architecture/contracts-manifest.json` (hashes SHA-256 actualizados).

Se actualizaron los tipos TS congelados y el catálogo de endpoints para alinearlos con el contrato regenerado (sin editar `schema.ts` manualmente):
- `frontend/src/shared/api/v1-planned-types.ts`: `ConfirmBatchRequest`, `as_draft` en `ImportFolderRequest`, `review_status` en `DocumentSummary`.
- `frontend/src/shared/api/endpoints.ts`: `documentPreview(id)` y `confirmBatch()`.

### 1.2 Lógica de progreso y navegación (CA-05 / CA-06 lógica)

- `frontend/src/shared/api/client.ts`
  - `ProgressEvent` / `ProgressHandler` y `requestWithProgress(method, path, body: FormData, onProgress)` sobre `XMLHttpRequest` con `upload.onprogress` (porcentaje real de subida, fase `processing` al 100 % mientras el servidor responde/OCR).
  - `storeUnreadableFile(file)` / `takeUnreadableFile(key)`: almacén en memoria de un solo uso para pasar el `File` a `/unreadable-review` sin escribir en BD.
- `frontend/src/shared/api/hooks.ts`
  - `useUploadDocument`: envía `review_status: "draft"`, acepta `onProgress`, usa `requestWithProgress`.
  - `useConfirmBatch`: mutación para `POST` al endpoint `confirm-batch`.
- `frontend/src/features/library/LibraryView.tsx`
  - Subida individual como borrador (`review_status: "draft"`).
  - `201`: navega inmediatamente al visor de revisión (`/documents/:id`), sin mostrarlo en la tabla de Biblioteca.
  - `422 UNREADABLE_RECEIPT`: no se guarda en BD; navega a `/unreadable-review?file=<clave>` pasando el `File` en memoria.
  - `422 NOT_A_RECEIPT` / `415 UNSUPPORTED_MEDIA_TYPE`: rechazo claro mantenido (clave i18n estable).
  - Barra de progreso visible durante la subida.
- `frontend/src/features/library/components/DropZone.tsx`
  - Botón estilizado «Seleccionar archivo» con `<input type="file">` oculto asociado (`aria-controls`/`id`, accesible).
  - Barra de progreso (`role="progressbar"`, `aria-valuenow`/mín/máx, porcentaje y fase) mientras sube.
  - Conservada advertencia de carga única y aviso al soltar múltiples archivos.
- `frontend/src/features/library/UnreadableReviewView.tsx` (nueva)
  - Vista de archivo ilegible: imagen local del documento original (`URL.createObjectURL`), alerta clara en cabecera, botón «Volver a cargar» (reintenta subida como borrador; si sigue siendo ilegible, conserva el `File` en memoria en la misma vista) y «Volver a Biblioteca».
- `frontend/src/App.tsx`
  - Ruta `/unreadable-review` (1 segmento, cumple P4) bajo `RequireAuth`.
- `frontend/src/shared/i18n/dictionaries.ts`: claves ES/EN para progreso y vista de archivo ilegible.
- `frontend/src/styles.css`: estilos de barra de progreso y panel de archivo ilegible (0 gradientes, Dirección A).

### 1.3 Pruebas TDD añadidas

- `tests/frontend/imp4-t02-progreso-navegacion.test.tsx` (nuevo, 18 pruebas, 100 % sintéticas):
  - CA-05 ≥ 8 (10): botón estilizado + input oculto, barra de progreso con porcentaje, fase de procesamiento (OCR), aviso multi-archivo, rechazo cliente >50 MB, envío de `review_status: "draft"` en 201, navegación a visor en 201, `UNREADABLE_RECEIPT` → `/unreadable-review` con `File` en memoria, rechazo `NOT_A_RECEIPT`, rechazo `415`, fases reales de subida/procesamiento.
  - CA-06 ≥ 8 (8): título y alerta de archivo ilegible, imagen local + nombre, botones «Volver a cargar» / «Volver a Biblioteca», navegación a `/library`, re-carga 201 → visor, re-carga `UNREADABLE_RECEIPT` → misma vista con `File` en memoria, error sin clave de archivo, estado `aria-busy`/deshabilitado durante re-envío.
- `tests/frontend/imp-t03-receipts-ui.test.tsx` (ajuste necesario por el cambio de comportamiento requerido): la prueba 6 de `UNREADABLE_RECEIPT` ahora verifica la navegación a `/unreadable-review` con el `File` en memoria en vez de la alerta antigua (el flujo de alerta de `UNREADABLE_RECEIPT` fue reemplazado por la navegación, según el nuevo contrato de navegación).

---

## 2. Evidencias

| Archivo | Contenido |
|---|---|
| `reports/implementation/IMP4/evidence/IMP4-T02-contracts-check.txt` | `export-contracts.py --check = 0` |
| `reports/implementation/IMP4/evidence/IMP4-T02-frontend-tests.txt` | Suite frontend: 189 passed, 0 failed (28 archivos) |
| `reports/implementation/IMP4/evidence/IMP4-T02-quality-checks.txt` | tsc, eslint, vite build: 0 errores |
| `reports/implementation/IMP4/evidence/IMP4-T02-hygiene.txt` | check-hygiene: 0 findings (P4 = 0) |

Todas las rutas en evidencias están normalizadas a `<PROJECT_ROOT>` (P4 = 0). Nada escrito en `%TEMP%`. `temporary/` intacto (G-11).

---

## 3. Calidad de código

| Herramienta | Resultado |
|---|---|
| `tsc --noEmit` (frontend) | 0 errores |
| `eslint src` (frontend) | 0 errores |
| `vite build` (frontend) | 0 errores |
| Suite frontend `vitest run` | 189 passed, 0 failed (28 archivos) |
| `export-contracts.py --check` | 0 (contratos sincronizados) |
| Guardia SHA-256 | 4/4 (manifest + `verify_contract_hashes` sobre openapi + schema) |
| `check-hygiene.py` | 0 findings (P4 = 0) |

Nota: el arranque del backend emite una advertencia pre-existing de FastAPI sobre `Operation ID` duplicado (`delete_document`); no afecta a `--check` ni a los contratos generados y es anterior a esta tarea.

---

## 4. Archivos modificados y pruebas añadidas

### Archivos de producción modificados/creados

1. `docs/architecture/openapi-v1.json` (regenerado)
2. `docs/architecture/contracts-manifest.json` (regenerado)
3. `frontend/src/shared/api/schema.ts` (regenerado)
4. `frontend/src/shared/api/client.ts` — `requestWithProgress`, `storeUnreadableFile`, `takeUnreadableFile`
5. `frontend/src/shared/api/endpoints.ts` — `documentPreview`, `confirmBatch`
6. `frontend/src/shared/api/hooks.ts` — `useUploadDocument` (draft + progreso), `useConfirmBatch`
7. `frontend/src/shared/api/v1-planned-types.ts` — `ConfirmBatchRequest`, `as_draft`, `review_status`
8. `frontend/src/features/library/LibraryView.tsx` — flujo borrador, navegación, progreso
9. `frontend/src/features/library/components/DropZone.tsx` — botón estilizado + barra de progreso
10. `frontend/src/features/library/UnreadableReviewView.tsx` (nueva)
11. `frontend/src/App.tsx` — ruta `/unreadable-review`
12. `frontend/src/shared/i18n/dictionaries.ts` — claves ES/EN
13. `frontend/src/styles.css` — estilos progreso / archivo ilegible

### Pruebas nuevas

14. `tests/frontend/imp4-t02-progreso-navegacion.test.tsx` (18 pruebas)

### Pruebas existentes ajustadas

15. `tests/frontend/imp-t03-receipts-ui.test.tsx` — prueba 6 de `UNREADABLE_RECEIPT` (navegación en vez de alerta)

---

## 5. Estado de entrega

`DONE` — Contratos regenerados sin drift (`--check = 0`, guardia SHA-256 4/4), `requestWithProgress` con progreso real de subida y fase OCR, flujo borrador `draft` con navegación al visor en `201`, `UNREADABLE_RECEIPT` navegando a `/unreadable-review` con el `File` en memoria sin guardar en BD, rechazos `NOT_A_RECEIPT` / `415` mantenidos, ruta `/unreadable-review` (1 segmento), 18 pruebas frontend (CA-05 ≥ 8 y CA-06 ≥ 8), suite 189/189 en verde, calidad de código en 0, higiene 0, sin dependencias nuevas, sin Docker, sin LLM reales, sin `%TEMP%`, `temporary/` intacto.

Pendiente: commit local en `main` (sin `git push`) tras la entrega del reporte y verificación del Tester independiente.

---

## 6. Firma

- Desarrollador: `developer` (Pi Harness, `agentScope: "project"`)
- Fecha: `2026-11-26`
