# IMP10-T02 — Developer · capa API de `bulk-delete` y `can_delete`

- **Bloque:** `P-05-IMP10` · **Tarea:** `IMP10-T02` · **Rol:** `developer` · **Fecha:** `2026-12-03`
- **Base Git:** `4cd96bc` (`feat(IMP10-T01): fix issuer extraction and add bulk delete with can_delete`), sin `git push`.
- **Alcance:** solo capa API/lógica del frontend para `CA-05` (tipos, endpoint, hook y helper puro). **Sin UI**: no se tocaron componentes `.tsx`, `styles.css`, `dictionaries.ts`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md` ni `temporary/`.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM · Sin `G-10`.
- **Estado:** `DONE`.

## 1. Alcance entregado

| Pieza | Archivo | Resultado |
|---|---|---|
| Tipos `BulkDeleteRequest` / `BulkDeleteResponse` | `frontend/src/shared/api/v1-planned-types.ts` | Contrato explícito con las tres listas requeridas |
| `SearchResult.can_delete?: boolean` | `frontend/src/shared/api/v1-planned-types.ts` | Opcional; `undefined` se interpreta como permitido |
| `endpoints.bulkDeleteDocuments()` | `frontend/src/shared/api/endpoints.ts` | `POST /api/v1/documents/bulk-delete` |
| `useBulkDeleteDocuments()` | `frontend/src/shared/api/hooks.ts` | Mutación tipada `ApiError`; devuelve el resumen e invalida vistas |
| `selectedDeletableIds()` | `frontend/src/shared/api/hooks.ts` | Helper puro compartible por Búsqueda y Biblioteca |

## 2. Capa API

### 2.1 Tipos (`v1-planned-types.ts`)

```ts
export interface BulkDeleteRequest { document_ids: string[]; }

export interface BulkDeleteResponse {
  deleted_ids: string[];
  forbidden_ids: string[];
  not_found_ids: string[];
}
```

`BulkDeleteResponse` declara las tres listas como **obligatorias** (el backend
IMP10-T01 siempre las envía, vacías cuando no aplica) para que la UI no tenga
que defenderse de `undefined`. `SearchResult` gana `can_delete?: boolean` con
ausencia tolerada como `true`, de modo que una respuesta antigua o cacheada
nunca bloquea por error un borrado legítimo; solo un `false` explícito lo
impide.

### 2.2 Endpoint

`endpoints.bulkDeleteDocuments()` compone la ruta relativa con el mismo helper
`route()` del catálogo, sin prefijo `/api/v1` (lo antepone `client.ts`). La
petición viaja con la cookie `HttpOnly` y el CSRF `Origin` que ya resuelve el
cliente; no se añade `Authorization` local.

### 2.3 Hook

`useBulkDeleteDocuments()`:

- `mutationFn`: `request<BulkDeleteResponse>("POST", endpoints.bulkDeleteDocuments(), payload)`.
- Tipo de error `ApiError`, por lo que un `403`/`422` conserva `status` y `code`
  del backend (`FORBIDDEN`, validación de límites, etc.).
- `onSuccess`: reutiliza `invalidateReceiptViews(queryClient)`, que invalida
  documentos, resumen, cuota y **el prefijo global de búsquedas**
  (`keys.searchAll`). No se invalida nada si la mutación falla.
- Devuelve el `BulkDeleteResponse` completo para que la UI distinga
  `deleted_ids`, `forbidden_ids` y `not_found_ids`.

### 2.4 Helper puro `selectedDeletableIds`

```ts
selectedDeletableIds(results)            // todos los permitidos, en orden de results
selectedDeletableIds(results, selected)  // solo los seleccionados permitidos
```

- Filtra por `can_delete !== false`; la ausencia del campo cuenta como permitido.
- Sin `selectedIds` sirve para «seleccionar todos» sobre los resultados.
- Con `selectedIds` conserva el orden de la selección, descarta ajenos y
  deduplica ids repetidos.
- Es pura y no importa `features/`: la UI de Búsqueda y la de Biblioteca aplican
  exactamente la misma regla sin duplicarla.

## 3. TDD — RED → GREEN

Evidencias en `reports/implementation/IMP10/evidence/IMP10-T02-api-*`.

### 3.1 RED real

| Suite | Comando | Resultado | Evidencia |
|---|---|---|---|
| `tests/frontend/imp10-t02-api.test.tsx` | `pnpm --dir frontend test -- --run imp10-t02-api` | **10 failed / 10** (`endpoints.bulkDeleteDocuments`, `useBulkDeleteDocuments` y `selectedDeletableIds` no existían) | `IMP10-T02-api-red.txt` |

El RED se recapturó sobre el archivo de prueba final, con la implementación
revertida temporalmente: los 10 casos fallan por ausencia de la capa API, no por
un error de compilación del arnés.

### 3.2 GREEN

| Suite | Comando | Resultado | Evidencia |
|---|---|---|---|
| `tests/frontend/imp10-t02-api.test.tsx` | `pnpm --dir frontend test -- --run imp10-t02-api` | **10 passed / 10** | `IMP10-T02-api-green.txt` |
| Suite frontend completa | `pnpm --dir frontend test -- --run` | **53 archivos / 431 tests passed** (base 421 + 10 nuevos) | `IMP10-T02-api-suite.txt` |

### 3.3 Cobertura añadida (10 pruebas)

| # | Caso | Qué fija |
|---|---|---|
| 1 | Ruta del endpoint | Ruta relativa exacta del borrado en lote |
| 2 | Envío | `POST`, `{document_ids}`, `credentials: include`, sin `Authorization` y respuesta íntegra |
| 3 | Resumen | Las tres listas llegan y son distinguibles |
| 4 | Invalidación | Las cuatro vistas activas se **vuelven a consultar** (documentos, cuota, resumen y búsqueda) |
| 5 | 403 | `ApiError` con `status: 403` y `code: "FORBIDDEN"` |
| 6 | 422 | `ApiError` con `status: 422` y código del backend |
| 7 | Fallo | Un rechazo no invalida ninguna vista (contadores intactos) |
| 8 | `can_delete` | Solo permitidos; `undefined` incluido como permitido |
| 9 | Selección | Orden de la selección, ajenos descartados |
| 10 | Duplicados | Deduplicación sin reordenar |

La prueba 4 monta las consultas reales y cuenta peticiones por vista: demuestra
la invalidación por refetch efectivo (no solo que se llame al método), incluido
el prefijo global de búsquedas. La 7 verifica el contrapunto: sin `onSuccess`
no hay refetch.

## 4. Verificación

| Comprobación | Comando | Resultado | Evidencia |
|---|---|---|---|
| Typecheck | `pnpm --dir frontend typecheck` | **0 errores** | `IMP10-T02-api-static.txt` |
| Lint | `pnpm --dir frontend lint` | **0 errores** | `IMP10-T02-api-static.txt` |
| Build | `pnpm --dir frontend build` | **0 errores** (tsc + vite; aviso preexistente de chunk > 500 kB) | `IMP10-T02-api-build.txt` |
| Higiene | `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** | `IMP10-T02-api-hygiene.txt` |
| Suite | `pnpm --dir frontend test -- --run` | **431/431 passed** | `IMP10-T02-api-suite.txt` |

Aritmética de la suite: base `421` + `10` nuevas = `431`.

## 5. API final para el Designer

```ts
import {
  selectedDeletableIds,
  useBulkDeleteDocuments,
} from "../../shared/api/hooks";

// 1) Selección
const deletableAll = selectedDeletableIds(results);        // «seleccionar todos»
const deletablePicked = selectedDeletableIds(results, selection); // borrar seleccionados

// 2) Mutación
const bulkDelete = useBulkDeleteDocuments();
const summary = await bulkDelete.mutateAsync({ document_ids: deletablePicked });
// summary.deleted_ids  -> retirar de la lista y limpiar selección
// summary.forbidden_ids -> informar «sin permiso» (nunca se borraron)
// summary.not_found_ids -> informar «ya no existe»
```

Notas de integración:

- `bulkDelete.isPending` cubre el ciclo completo; el error expuesto es
  `ApiError` (`status`/`code`) para mensajes ES/EN.
- Tras el éxito, documentos, cuota, resumen y búsquedas activas ya quedan
  invalidados por el hook: no hace falta invalidar a mano desde la vista.
- `selectedDeletableIds` tolera `can_delete === undefined`; para deshabilitar un
  checkbox concreto la UI debe mirar `result.can_delete === false`.
- El hook no abre diálogos ni confirma: la confirmación con conteo exacto es
  responsabilidad de la capa visual.
- El endpoint acepta entre 1 y 200 ids (validación del backend); conviene no
  enviar una lista vacía para evitar el `422`.

## 6. Problemas y decisiones (7 campos)

| # | Campo | Detalle |
|---|---|---|
| 1 | **Problema** | Faltaba toda la capa API del borrado en lote y la noción de permiso por resultado de búsqueda. |
| 2 | **Causa** | IMP10-T01 expuso el endpoint y `can_delete`, pero el frontend no tenía tipos, ruta, hook ni regla de filtrado. |
| 3 | **Solución** | Tipos explícitos, endpoint, hook que reutiliza `invalidateReceiptViews` y helper puro `selectedDeletableIds`. |
| 4 | **Alternativas descartadas** | (a) Filtrar `can_delete` dentro de cada vista: duplicaba la regla; (b) hacer el filtro dentro del hook: mezclaba permiso con transporte y complicaba las pruebas; (c) invalidar solo `keys.documents`: dejaba cuota, resumen y búsquedas obsoletas. |
| 5 | **Riesgo residual** | `can_delete` ausente se trata como permitido por compatibilidad; si un backend futuro omitiera el campo en un borrado ajeno, la UI ofrecería la acción y el backend seguiría respondiendo `forbidden_ids`/`403`, sin borrado real. |
| 6 | **Verificación** | RED 10/10 → GREEN 10/10; suite 431/431; typecheck/lint/build 0; higiene 0. |
| 7 | **Observación no bloqueante** | No se añade una prueba de tipos del contrato generado (`schema.ts`) para el frontend: los DTOs planificados son explícitos y los cubre la suite; el contrato sigue verificado por la guardia del backend. |

## 7. Archivos tocados

| Archivo | Tipo |
|---|---|
| `frontend/src/shared/api/v1-planned-types.ts` | Tipos `BulkDelete*` y `SearchResult.can_delete` |
| `frontend/src/shared/api/endpoints.ts` | Ruta del borrado en lote |
| `frontend/src/shared/api/hooks.ts` | Hook y helper puro |
| `tests/frontend/imp10-t02-api.test.tsx` | Nuevo (10 pruebas) |
| `reports/implementation/IMP10/IMP10-T02-developer.md` + `evidence/IMP10-T02-api-*` | Este reporte y evidencias |

Sin `git push`, sin `temporary/` en producto ni pruebas, sin dependencias nuevas.
