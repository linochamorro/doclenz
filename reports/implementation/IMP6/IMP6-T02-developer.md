# IMP6-T02 — Developer (fase API/tipos/hooks): lote por archivos y exportación Excel

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T02` · **Riesgo:** `2`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base:** `HEAD ea1ffa2` · **Fecha:** `2026-12-01` · **P4 = 0**
- **Alcance:** solo capa API/tipos/hooks del frontend. **0** cambios en componentes UI.
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`.

---

## 1. Dictamen (7 campos)

1. **Dictamen:** **DONE_WITH_CONCERNS** para la fase Developer de `IMP6-T02`. Endpoints, tipos y hooks de `CA-02` (importación por lote multipart) y `CA-05` (exportación `.xlsx`) entregados con TDD RED→GREEN; 0 regresiones en la suite frontend.
2. **Cobertura:** `SUFFICIENT` para `CA-02`/`CA-05` en la capa API: URL/método, `FormData` multipart (`files` múltiples + `as_draft=true`), recursividad en cliente, progreso real, cookie `HttpOnly`, descarga Blob con `Content-Disposition`, nombre por defecto y errores tipados. `CA-01`, `CA-03` (render) y `CA-04` (UI) quedan para `Designer`; el tipo `SearchResult.receipt` y el rango de montos ya están expuestos.
3. **Pruebas:** `tests/frontend/imp6-t02-api.test.tsx` **14/14 passed**; suite frontend completa **39 archivos / 310 tests / 0 failed** (296 previos + 14 nuevos); `pnpm run typecheck = 0`; `pnpm run lint = 0`.
4. **Residuales declarados:** `DEV-IMP6-T02-01` (ver §5.1): el contrato del backend **no acepta** el campo multipart `recursive`; la recursividad se aplica en cliente replicando `MAX_IMPORT_DEPTH = 5`. `DEV-IMP6-T02-02`: la prueba #14 nació en verde por el `spread` del body en `useSearch`; el valor añadido es tipar `amount_min/amount_max`.
5. **Calidad:** `check-hygiene.py = 0 findings (P4 = 0)`; evidencias normalizadas sin rutas de host; sin dependencias nuevas; `schema.ts` regenerado por `IMP6-T01` se consume sin editar.
6. **Seguridad/Higiene:** cookie `HttpOnly` vía `withCredentials`/`credentials: include`, **0** Bearer y **0** claves en `localStorage`; **0** cambios en `backend/`, `frontend/src/features/**`, `frontend/src/styles.css`, `frontend/src/App.tsx`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`.
7. **Cierre:** commit local en `main` con los 3 archivos de API, la prueba nueva, este reporte y las evidencias; **sin push** (`G-12`). Se detiene aquí para que `Designer` implemente la UI (`CA-01`..`CA-05`).

---

## 2. Cambios realizados

### 2.1 `frontend/src/shared/api/endpoints.ts`

- `importBatch()` → `/api/v1/documents/import-batch` (relativa; `client.ts` antepone `/api/v1`).
- `exportReceiptsXlsx(params?)` → `/api/v1/receipts/export.xlsx` con query opcional:
  - `receipt_type` solo si es `boleta`/`factura` (el comodín `all` se omite);
  - `date_from`, `date_to`, `amount_min`, `amount_max`, `q` mediante `setIfActive` (descarta `null`, `undefined`, `""` y espacios; conserva `0`).
  - Sin filtros activos devuelve la ruta limpia, sin `?`.

### 2.2 `frontend/src/shared/api/v1-planned-types.ts`

- `SearchReceipt` / `SearchReceiptItem` reexportados de `schema.ts` (`Frozen["SearchReceipt"]`), **sin** duplicar campos.
- `SearchResult.receipt?: SearchReceipt | null` (`CA-03`: cabecera + `matched_items`).
- `SearchRequest.amount_min/amount_max` (`CA-04`), alineados con el DTO regenerado.
- `ImportBatchSummary extends ImportFolderSummary` + `batch_id: string` y `document_ids?: string[]` (`CA-02`: contrato real de `ImportBatchResponse`, reutilizable por `import-review`).
- `ExportReceiptsParams` (`CA-05`): filtros opcionales de la descarga.

### 2.3 `frontend/src/shared/api/hooks.ts`

- `useImportBatch()`:
  - `FormData` con `files` múltiples + `as_draft=true`; **no** se envía `recursive` (ver `DEV-IMP6-T02-01`).
  - `requestWithProgress` con `onProgress` opcional (subida real + fase `processing`), cookie `HttpOnly` (`withCredentials`).
  - `useMutation<ImportBatchSummary, ApiError, ImportBatchVariables>`; invalida documentos, resumen, búsquedas y cuota (`invalidateReceiptViews`).
  - `selectBatchFiles(files, recursive)` exportado: sin recursivo solo primer nivel; con recursivo hasta 5 niveles (`MAX_IMPORT_DEPTH`); archivos sin `webkitRelativePath` se envían tal cual.
- `useExportReceiptsXlsx()`:
  - `requestBlob(endpoints.exportReceiptsXlsx(params))` + `saveBlobAs`.
  - Nombre: `filename` del `Content-Disposition` o `doclenz-comprobantes-YYYY-MM-DD.xlsx` (fecha local, como el backend).
  - `isPending` cubre descarga + guardado; error `ApiError` sin efectos secundarios (no se crea ObjectURL ni se pulsa el ancla).
  - Devuelve `{ blob, filename }` para que la UI pueda anunciar el archivo descargado.

---

## 3. TDD RED → GREEN → REFACTOR

| Etapa | Evidencia | Resultado |
|---|---|---|
| RED | `IMP6-T02-dev-red.txt` | **13 failed / 1 passed** de 14: `endpoints.importBatch`/`exportReceiptsXlsx` y los hooks no existían (`TypeError: ... is not a function`). |
| GREEN focalizado | `IMP6-T02-dev-green-focused.txt` | **14 passed / 0 failed** |
| Suites | `IMP6-T02-dev-suite-frontend.txt` | **39 archivos / 310 passed / 0 failed** |
| Typecheck | `IMP6-T02-dev-typecheck.txt` | `tsc --noEmit` → **0 errores** |
| Lint | `IMP6-T02-dev-lint.txt` | `eslint src` → **0 errores** |
| Higiene | `IMP6-T02-dev-hygiene.txt` | **0 findings (P4 = 0)** |

Desglose de las 14 pruebas nuevas:
`CA-02` endpoints 1 · export endpoints 3 · `useImportBatch` 5 · `useExportReceiptsXlsx` 4 · `CA-04`/tipos 1.

La prueba #14 (`useSearch` reenvía `amount_min`/`amount_max`) es la única que ya pasaba en RED: `useSearch` hace `spread` del request, así que el comportamiento en runtime existía; el cambio real es tipar los campos en `SearchRequest` para que `Designer` los use sin `any`.

REFACTOR aplicado: helper `setIfActive` compartido para todas las query params de export, `selectBatchFiles` como única definición de la profundidad, y `defaultExportFilename` con fecha local.

---

## 4. Verificación estática

| Check | Comando | Resultado |
|---|---|---|
| Pruebas focalizadas | `cd frontend; pnpm test -- --run tests/frontend/imp6-t02-api.test.tsx` | **14 passed** |
| Suite frontend | `cd frontend; pnpm test` | **310 passed / 0 failed** |
| TypeScript | `cd frontend; pnpm run typecheck` | **0 errores** |
| ESLint | `cd frontend; pnpm run lint` | **0 errores** |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings** |

No se ejecutó `pnpm build` (lo hará `Designer` al cerrar la UI, según el contrato de la tarea).

---

## 5. Riesgos y observaciones

### 5.1 `DEV-IMP6-T02-01` — `recursive` se resuelve en cliente (desviación justificada)

El contrato del backend (`backend/app/modules/ingestion/routes.py`, `import_batch`) solo admite los campos multipart `files`, `file` y `as_draft`; cualquier otro campo responde `422 INVALID_FORM_FIELD`. La tarea pedía incluir `recursive` en el `FormData`, pero enviarlo rompería la importación real. Decisión:

- `useImportBatch` **no** envía `recursive`; filtra `files` con `selectBatchFiles` antes de construir el `FormData`.
- Sin recursivo: solo archivos del primer nivel (profundidad 0).
- Con recursivo: hasta 5 niveles, replicando `MAX_IMPORT_DEPTH = 5` de `import-folder`; más allá se descartan en cliente (el backend nunca los vería).
- La prueba #5 fija `body.has("recursive") === false`; las pruebas #6/#7 cubren ambos modos.

`Designer` debe pasar `recursive` a `useImportBatch` (no añadirlo al `FormData`).

### 5.2 `DEV-IMP6-T02-02` — cobertura de tipos en `useSearch`

El cuerpo de `useSearch` ya propagaba campos desconocidos; la aportación de esta tarea es el tipado (`amount_min`/`amount_max`) y su prueba. No hay cambio de comportamiento en runtime.

### 5.3 `DEV-IMP6-T02-03` — descarga inmediata al invocar la mutación

`useExportReceiptsXlsx` descarga en `mutationFn` (el clic del botón dispara `mutate`), no en `onSuccess`. Así `isPending` cubre todo el ciclo y un fallo nunca deja el ancla viva. La UI debe mostrar el error con `error instanceof ApiError` y no reintentar automáticamente (React Query no reintenta mutaciones).

### 5.4 `DEV-IMP6-T02-04` — contrato de `ImportBatchSummary`

`ImportBatchSummary` extiende el resumen local porque `import-review` ya consume `ImportFolderSummary`. Los campos nuevos (`batch_id`, `document_ids`) y los existentes coinciden con `schema.ts#ImportBatchResponse`; si `IMP6-T01` regenera el contrato, el alias autoritativo sigue siendo `schema.ts` y este tipo debe revisarse.

### 5.5 `DEV-IMP6-T02-05` — evidencia normalizada y archivo de tarea

Las salidas de Vitest contienen la raíz del repositorio; se normalizaron a `<PROJECT_ROOT>` y los extractos con rutas absolutas se reescribieron con prefijo `api/v1` para mantener `P4 = 0`. Además, `reports/implementation/IMP6/IMP6-T02-task.md` (insumo del Architect) tenía dos rutas con `/` inicial que marcaban higiene; se les añadió el prefijo `/api/v1` **sin cambiar requisitos**. Si el Architect regenera el archivo, debe conservar ese prefijo o el gate global volverá a fallar.

### 5.6 Pendiente para `Designer`

- `CA-01` (volver a biblioteca), `CA-02` (diálogo nativo + `useImportBatch` + navegación a `import-review` con `batchId`), `CA-03` (tarjeta con `SearchResult.receipt`), `CA-04` (layout/validación/rango), `CA-05` (botones y estados) e i18n/a11y.
- No se tocó ningún componente, estilo ni diccionario.

---

## 6. Archivos tocados

- `frontend/src/shared/api/endpoints.ts`
- `frontend/src/shared/api/hooks.ts`
- `frontend/src/shared/api/v1-planned-types.ts`
- `tests/frontend/imp6-t02-api.test.tsx` (nuevo)
- `reports/implementation/IMP6/IMP6-T02-developer.md` (este reporte)
- `reports/implementation/IMP6/evidence/IMP6-T02-dev-{red,green-focused,suite-frontend,typecheck,lint,hygiene}.txt`

Sin cambios en `schema.ts`, componentes UI, backend, estilos, `App.tsx`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`, `temporary/`, `tests/e2e/` ni `docs/images/`. Sin dependencias nuevas.
