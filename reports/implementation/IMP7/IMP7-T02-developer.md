# IMP7-T02 — Developer: capa API de lote secuencial, progreso y duplicados

- **Estado:** `DONE`
- **Rol:** `Developer` · **Fase:** `P-05-IMP7` · **Tarea:** `IMP7-T02` · **Riesgo:** 2
- **Base Git:** `HEAD f3598a6` (`IMP7-T01` cerrado) · **Fecha:** `2026-12-02`
- **Ámbito ejecutado:** solo capa API/lógica frontend (`CA-02` y `CA-03`). **No** se tocaron componentes `.tsx`, `styles.css`, `dictionaries.ts` ni `backend/`; la UI queda para el `Designer`.
- **Dependencias nuevas:** ninguna.

---

## 1. Diseño implementado

### 1.1 Tipos de aplicación (`v1-planned-types.ts`)

Se añadieron tipos manuales alineados con el contrato ya generado por `IMP7-T01` en `schema.ts` (sin editar `schema.ts`):

- `ReplacePair { document_id, replace_document_id }`.
- `ConfirmBatchRequest` gana `replace_pairs?: ReplacePair[]`.
- `DuplicateCheckRequest` (alias del DTO congelado `schema.ts`).
- `DuplicateMatch`, `DuplicateCheckItem`, `DuplicateCheckResponse` con campos obligatorios (`matches` y `batch_duplicate_ids` siempre arrays, como exige la UI).
- `BatchProgress { processed, total, currentName }`.

`ImportFolderSummary`/`ImportBatchSummary` **no** se extendieron: ya cubren el resumen agregado (`batch_id` incluido) y así no se rompen usos actuales.

### 1.2 Endpoint y hooks (`endpoints.ts`, `hooks.ts`)

- `endpoints.checkDuplicates()` → `POST <API>/documents/check-duplicates`.
- `useCheckDuplicates()`: mutación tipada `DuplicateCheckRequest → DuplicateCheckResponse`; usa `request` (cookie `HttpOnly`/CSRF ya resueltos). Es de **solo lectura**, por lo que no invalida cachés (documentado en el hook).
- `useConfirmBatch`: sin cambios de firma; `ConfirmBatchRequest.replace_pairs` viaja **tal cual** (el `mutationFn` ya enviaba el payload completo) y la respuesta mantiene `{ confirmed, document_ids }`.
- `useImportBatch` **no se modificó** (compatibilidad).
- **`useImportBatchSequential`** (nuevo):
  - Pre-filtra con `selectBatchFiles(files, recursive)` (misma regla de profundidad ya existente).
  - Extensiones no soportadas (`pdf,png,jpg,jpeg,webp`) y archivos > 50 MB → `skipped` con `UNSUPPORTED_EXTENSION` / `FILE_TOO_LARGE`, **sin petición**.
  - `> 200` archivos soportados → lanza `ApiError(422, "TOO_MANY_FILES")`; `> 512 MB` total → `ApiError(422, "BATCH_TOO_LARGE")`, antes de enviar nada.
  - Sube **un archivo por petición** (`POST import-batch`, `files` único + `as_draft=true`) **en orden secuencial** (cada `await` termina antes de la siguiente).
  - Progreso: `{processed: 0, total, currentName: ""}` al inicio, `{processed: i, total, currentName: file.name}` antes de subir el archivo `i` (0-based) y `{processed: total, total, currentName: ""}` al 100 %.
  - Fallo individual (HTTP o red): se agrega a `failed` `{ name, reason: error.code ?? "UNKNOWN" }` y **continúa**.
  - **Regla de aborto:** solo se aborta si el **primer** archivo (índice 0) falla con `STORAGE_QUOTA_EXCEEDED` o `STORAGE_UNAVAILABLE` (errores globales de lote). El resto de códigos, incluido `http_error`, son fallos individuales.
  - `total_found = archivos en alcance (soportados + ignorados + fallidos)`; se garantiza `imported + skipped + failed === total_found`.
  - `batch_id` del primer éxito (si existe) para no romper el contrato de `ImportBatchSummary`; cada petición crea su propio `batch_id` en backend, pero `/import-review` no lo consume.
- **`aggregateBatchSummary(parts, options)`**: agregación pura exportada (sin red) de `imported`, `imported_documents`, `imported_items`, `skipped`, `failed`, `batch_id` y cuadre de `total_found`. Las pruebas la ejercitan directamente.

### 1.3 Mapeo de códigos de error (`client.ts`)

`errorCode()` ahora reconoce también `{"detail": {"code": "..."}}`, la forma real del backend de ingesta. Antes, un `422` con `detail.code = NOT_A_RECEIPT` se convertía en `ApiError.code = "http_422"` y el resumen secuencial habría perdido la razón. Es un cambio de 8 líneas en la misma capa API, sin alterar la semántica de `error.code` ya usada por los demás endpoints.

---

## 2. TDD RED → GREEN

| Etapa | Evidencia | Resultado real |
|---|---|---|
| RED | `IMP7-T02-dev-api-red.txt` | **1 archivo / 12 pruebas: 10 failed / 2 passed**. Fallan `endpoints.checkDuplicates`, `useImportBatchSequential`, `aggregateBatchSummary` y `useCheckDuplicates` por no existir; las 2 que pasan son la compatibilidad de `useConfirmBatch` (el hook ya reenviaba el payload íntegro), que igualmente queda asegurada en GREEN. |
| GREEN focalizado | `IMP7-T02-dev-api-green.txt` | **12 passed / 0 failed** |
| Suite completa | `IMP7-T02-dev-api-suite.txt` | **349 passed / 0 failed** (41 archivos; línea base 337 + 12 nuevas) |

Cobertura de las pruebas (`tests/frontend/imp7-t02-api.test.tsx`):

1. Ruta `check-duplicates`.
2. Una petición por archivo, en orden y sin paralelismo (la 2.ª no sale hasta resolver la 1.ª), `FormData` con un solo `files` + `as_draft=true`, cookie `withCredentials`.
3. Fallo intermedio `422 NOT_A_RECEIPT` → `failed` con `reason` y el lote continúa; cuadre aritmético.
4. Ignorados por extensión/tamaño sin petición; cuadre con `total_found`.
5. `> 200` archivos → `TOO_MANY_FILES` sin peticiones.
6. `> 512 MB` → `BATCH_TOO_LARGE` sin peticiones (11 × 50 MB).
7. Aborto solo por cuota/almacenamiento en el primer archivo.
8. Progreso monótono `0 → total`, nombres por archivo y cierre `{processed: total, currentName: ""}`.
9. `aggregateBatchSummary` pura.
10. `useCheckDuplicates` envía `{document_ids}` y devuelve `items`.
11. `useConfirmBatch` reenvía `replace_pairs` sin filtrar.
12. `useConfirmBatch` sin `replace_pairs` mantiene el cuerpo de compatibilidad.

Datos 100 % sintéticos (`File` en memoria, respuestas simuladas); sin backend real ni datos de comprobantes.

---

## 3. Verificación de tarea

| Check | Comando | Resultado | Evidencia |
|---|---|---|---|
| Suite frontend | `pnpm --dir frontend test -- --run` | **349/349**, 0 failed | `IMP7-T02-dev-api-suite.txt` |
| Typecheck | `pnpm --dir frontend typecheck` | **0** | `IMP7-T02-dev-api-static.txt` |
| Lint | `pnpm --dir frontend lint` | **0** | `IMP7-T02-dev-api-static.txt` |
| Build | `pnpm --dir frontend build` | **0** | `IMP7-T02-dev-api-static.txt` |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP7-T02-dev-api-hygiene.txt` |

Nota de ejecución: la primera corrida de la suite completa (en paralelo con typecheck/lint/build) marcó 1 fallo en `imp6-t02-ui.test.tsx` test 6 (navegación a `/import-review`), una prueba preexistente de P-05-IMP6 que pasa aislada (27/27) y en las corridas posteriores de la suite completa. No hay relación causal con estos cambios (no se tocó `LibraryView` ni `DocumentView`); ver `DEV-IMP7-T02-02`.

---

## 4. Archivos tocados

**Producto (capa API):**
- `frontend/src/shared/api/v1-planned-types.ts`
- `frontend/src/shared/api/endpoints.ts`
- `frontend/src/shared/api/hooks.ts`
- `frontend/src/shared/api/client.ts` (mapeo `detail.code`; ver §1.3)

**Pruebas:**
- `tests/frontend/imp7-t02-api.test.tsx` (nuevo, 12 pruebas)

**Reportes:**
- `reports/implementation/IMP7/IMP7-T02-developer.md`
- `reports/implementation/IMP7/evidence/IMP7-T02-dev-api-{red,green,suite,static,hygiene}.txt`

No se tocó `schema.ts`, ningún `.tsx`, `styles.css`, `dictionaries.ts`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/` ni `%TEMP%`.

---

## 5. Problemas (7 campos obligatorios)

| ID | Problema | Impacto | Causa raíz | Evidencia | Estado | Acción / responsable |
|---|---|---|---|---|---|---|
| `DEV-IMP7-T02-01` | Se modificó `client.ts` (`errorCode`) aunque no figuraba en la lista literal de entregables | Mejora: `ApiError.code` conserva el código real (`NOT_A_RECEIPT`, `TOO_MANY_FILES`, cuota) en vez de `http_422` | El extractor solo leía `error.code`, pero el backend de documentos responde `detail.code` | `tests/frontend/imp7-t02-api.test.tsx` test 3 (fallo 422) | RESUELTO | Ninguna; cambio acotado a la capa API — `Developer` |
| `DEV-IMP7-T02-02` | `imp6-t02-ui.test.tsx` test 6 falló una vez dentro de la suite completa | Ninguno en producto: prueba preexistente flaky bajo carga (espera `waitFor` del mock y luego lee la ubicación) | Carrera de la prueba con la suite en paralelo; pasa aislada (27/27) y en corridas posteriores completas | `IMP7-T02-dev-api-suite.txt` (corrida final 349/349); corrida aislada 27/27 | MITIGADO / OBSERVACIÓN | Estabilizar ese `waitFor` en `P-05b` si reaparece — `Designer`/`Tester` |
| `DEV-IMP7-T02-03` | Cada petición secuencial crea un `batch_id` distinto en backend; se conserva el del primer éxito | Ninguno para `/import-review` (no usa `batch_id`); identidad de lote aproximada | El contrato de `import-batch` genera un lote por petición | `aggregateBatchSummary` | INFORMATIVO | Si se necesita un lote canónico único, decidirlo en backend — `Architect` |
| `DEV-IMP7-T02-04` | Un fallo de red tras procesar el archivo puede marcarlo como `failed` aunque ya esté en BD | Duplicado potencial de conteo en ese caso extremo | No hay idempotencia por petición en `import-batch` | Regla documentada en el hook | ACEPTABLE (equipo pequeño) | Reintento/deduplicación por hash en `P-05b` — `Architect` |
| `DEV-IMP7-T02-05` | Los abortos globales no devuelven resumen parcial | La UI recibe el `ApiError` y muestra el mensaje de cuota/almacenamiento | Decisión para no cerrar un lote a medias como éxito | `GLOBAL_BATCH_FAILURE_CODES` + test 7 | CONFORME AL DISEÑO | La UI debe mostrar `importRequestErrorKey` — `Designer` |
| `DEV-IMP7-T02-06` | `total_amount` de duplicados viaja como cadena decimal | La UI debe formatearlo, no sumarlo | Serialización Pydantic de `Decimal` (`IMP7-T01`) | `DuplicateMatch.total_amount` | INFORMATIVO | Usar `formatMoney` — `Designer` |
| `DEV-IMP7-T02-07` | `STATE.md` sigue modificado en el árbol de trabajo | No afecta la tarea | Cambio previo del `Architect` al abrir `P-05-IMP7` | `git status` | FUERA DE ALCANCE | Mantener intacto hasta el cierre — `Architect` |

Sin `RIESGO ACEPTADO` con ID `G-10`; los residuales son informativos o de fase posterior.

---

## 6. Notas para el Designer (UI de `IMP7-T02`)

- **Importación:** sustituir la llamada a `useImportBatch` por `useImportBatchSequential` en el flujo del modal; el hook devuelve un `ImportBatchSummary` agregado listo para `sessionStorage` (`doclenz.importReviewBatch`). `useImportBatch` sigue existiendo para el flujo legacy.
- **Progreso:** `onProgress({processed,total,currentName})`. `processed` es el índice del archivo que se está subiendo; mostrar `Progreso {processed+1} de {total}` (o `processed` como `value` de `<progress>` según `CA-02`), `percent = total === 0 ? 0 : Math.round((processed / total) * 100)` y sanear `currentName` con `safeDisplayName`. Al 100 % llega `{processed: total, currentName: ""}`.
- **Límites:** `SEQUENTIAL_BATCH_LIMITS` (`maxFiles`, `maxFileBytes`, `maxTotalBytes`) está exportado desde `hooks.ts` si la UI quiere reutilizarlo en el resumen previo, aunque `features/library/importFolder.ts` ya tiene sus constantes equivalentes.
- **Errores de lote:** capturar el `ApiError` y traducir con `importRequestErrorKey` (ya mapea `TOO_MANY_FILES`, `BATCH_TOO_LARGE`, cuota). Los fallos por archivo llegan en `summary.failed` con `reason` y se traducen con `reasonTranslationKey`.
- **Duplicados:** `useCheckDuplicates()` → `mutateAsync({document_ids})` y leer `items`. `matches` son coincidencias confirmadas (con `can_replace`) y `batch_duplicate_ids` los hermanos del lote. `receipt_type/series/correlative` pueden ser `null` (tupla incompleta, no duplicado).
- **Guardar lote:** enviar `useConfirmBatch({document_ids, replace_pairs})` con los pares de las filas «Reemplazar anterior»; no filtrar ni deduplicar en la UI (el backend valida y es atómico; `403` si un `user` intenta reemplazar un comprobante ajeno).
- **Cuadre:** usar `imported + skipped.length + failed.length === total_found` para el resumen del modal y de `/import-review`.

---

## 7. Evidencias

- `IMP7-T02-dev-api-red.txt` — RED real (implementación ausente).
- `IMP7-T02-dev-api-green.txt` — GREEN focalizado 12/12.
- `IMP7-T02-dev-api-suite.txt` — suite completa 349/349.
- `IMP7-T02-dev-api-static.txt` — typecheck, lint y build en 0.
- `IMP7-T02-dev-api-hygiene.txt` — `check-hygiene.py = 0` (P4 = 0).

Rutas absolutas normalizadas a `<PROJECT_ROOT>`; sin secretos ni datos reales de comprobantes.

---

## 8. §Loop 1 — Corrección de causa raíz (`2026-12-02`)

- **Estado:** `DONE` · **HEAD base:** `0f58fc6` · **Ámbito:** `backend/` + `frontend/src/` + pruebas/contratos.
- **Causa raíz confirmada por el Architect leyendo el código (no era un fallo del arnés):**
  1. `patch_document_receipt` fijaba `document.review_status = "confirmed"` **siempre**. Al editar un borrador abierto desde `/import-review`, el `PATCH` lo confirmaba antes de tiempo, rompiendo el lote (`CA-04`).
  2. En `LibraryView.handleImportBatch`, el último `onProgress({processed: total})` y la navegación a `/import-review` ocurrían en el mismo tick: el 100 % podía no llegar a pintarse (`CA-02`).

### 8.1 Cambios

**Backend:**
- `backend/app/modules/receipts/schemas.py`: `ReceiptPatchRequest.keep_draft: bool = False` (documentado; solo borradores del lote, retrocompatible).
- `backend/app/modules/ingestion/routes.py` (`patch_document_receipt`): si `payload.keep_draft` es `True` no se toca `review_status`; en cualquier otro caso se conserva la confirmación histórica. No se modificó edición, auditoría, warnings, embeddings ni el flujo de `confirm-batch`.

**Contratos:**
- Regenerados con `export-contracts.py`: `docs/architecture/openapi-v1.json` (+ `keep_draft`), `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` (solo regenerado, sin edición manual).

**Frontend:**
- `frontend/src/features/viewer/ReceiptEditor.tsx`: prop opcional `keepDraftOnSave?: boolean`; el payload se construye con `{ ...toPatchPayload(receipt), keep_draft: true }` únicamente cuando la prop es verdadera.
- `frontend/src/features/viewer/DocumentView.tsx`: pasa `keepDraftOnSave={fromImportReview}`; el flujo normal de Biblioteca sigue confirmando como antes.
- `frontend/src/features/library/LibraryView.tsx` (`handleImportBatch`): ref con el último `BatchProgress`; tras `mutateAsync` fija `loading` con `processed === total` y `currentName: ""`, espera **un** `requestAnimationFrame` (con fallback si no existe) y recién entonces guarda en `sessionStorage` y navega. Sin `setTimeout` ni retardos artificiales.

### 8.2 TDD RED → GREEN

| Etapa | Evidencia | Resultado real |
|---|---|---|
| RED | `IMP7-T02-loop1-red.txt` | Backend **2 failed / 1 passed** (`422 extra_forbidden` por `keep_draft` inexistente). Frontend **3/3 failed**: `payload.keep_draft` `undefined` y la ruta ya era `/import-review` sin `import-progress` visible. |
| GREEN focalizado | `IMP7-T02-loop1-green.txt` | Backend **3 passed**; frontend **3 passed**. |
| Suite backend canónica | `IMP7-T02-loop1-suite.txt` | **690 passed / 3 skipped / 0 failed** (394,62 s). |
| Suite backend invertida | `IMP7-T02-loop1-suite.txt` | **690 passed / 3 skipped / 0 failed** (388,97 s). |
| Suite frontend | `IMP7-T02-loop1-suite.txt` | **366/366 en 43 archivos, 0 failed**. |
| Estáticos/contratos | `IMP7-T02-loop1-static.txt` | `ruff` 0 · `mypy --strict` 0 (87 archivos) · guardia **4/4** · `--check` 0 drift · `tsc`/`eslint`/`build` 0. |
| Higiene | `IMP7-T02-loop1-hygiene.txt` | `check-hygiene = 0` (P4 = 0). |

Pruebas nuevas:
- `tests/integration/ingestion/test_keep_draft_patch.py` (3): `keep_draft=true` mantiene `draft`; sin campo confirma; confirmado + `keep_draft=true` sigue confirmado.
- `tests/frontend/imp7-t02-loop1.test.tsx` (3): `keep_draft` con `?from=import-review`; sin `from` no se envía; el 100 % se pinta antes de navegar (rAF mockeado).

### 8.3 Notas de ejecución

- Una corrida intermedia de la suite frontend completa marcó 1 fallo aislado en `imp-t02-auth-ux.test.tsx` test 14 bajo carga; pasó aislada (20/20) y la corrida completa final terminó **366/366**. Sin relación causal con este loop.
- El escaneo de higiene detectó falsos positivos de ruta POSIX en la prueba nueva y en `IMP7-T03-task.md`; se normalizaron sin cambiar su significado (`P4 = 0`).
- `STATE.md` sigue modificado por el `Architect` (fuera de alcance de esta tarea); no se tocó. Sin `git push`, sin dependencias nuevas, `temporary/` intacto.

### 8.4 Archivos del Loop 1

- Producto: `backend/app/modules/receipts/schemas.py`, `backend/app/modules/ingestion/routes.py`, `frontend/src/features/viewer/ReceiptEditor.tsx`, `frontend/src/features/viewer/DocumentView.tsx`, `frontend/src/features/library/LibraryView.tsx`.
- Contratos regenerados: `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`.
- Pruebas: `tests/integration/ingestion/test_keep_draft_patch.py`, `tests/frontend/imp7-t02-loop1.test.tsx`.
- Evidencias: `IMP7-T02-loop1-{red,green,suite,static,hygiene}.txt`.


## Addendum (Architect, 2026-12-02) — rotulación de residuales

La mención de §5 al borrador huérfano por fallo de red se re-clasifica como **diferida a `P-05b` (`A08`)**, no como «aceptable» ni como riesgo aceptado: no existe `G-10`. El consolidado `IMP7-T03-developer.md` §10 es la referencia vigente de diferidos del bloque.
