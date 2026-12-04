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

---

# Parte 4 — `IMP10-T02` · E2E del visor y de la selección múltiple (`CA-01`..`CA-05`)

- **Base Git:** `bc40f76` (`feat(IMP10-T02): add multi-select and bulk actions to library and search`), sin `git push`.
- **Alcance:** solo `tests/e2e/`, este reporte y `reports/implementation/IMP10/evidence/IMP10-T02-e2e-*`. Sin cambios en `backend/`, `frontend/src/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/` ni dependencias.
- **P4 = 0** · 100 % datos sintéticos · gate Human-Like real sin `page.route`, mocks, `force`, overrides ni `nth()` posicional.

## 18. Fixtures nuevos (`tests/e2e/support/provision.py`)

| Fixture | Uso | Contenido sintético |
|---|---|---|
| `issuer_logo_pdf` (`factura-emisor-logo.pdf`) | `S66` / `CA-04` | Logo en 2 líneas, eslogan, `INVERSIONES SALUD TOTAL S.A.C.`, `RUC: 20123456786`, `F010-00042424`, 2 ítems |
| `bulk_library_a_pdf`, `bulk_library_b_pdf` | `S68` / `CA-05` | Boletas `B010-00091001/2` con token `ZZIM10LIB2026BULK` |
| `bulk_search_a_pdf`, `bulk_search_b_pdf` | `S69` / `CA-05` | Boletas `B010-00092001/2` con token `ZZIM10SEARCH2026BULK` |

El token vive en el texto del PDF para que la búsqueda léxica real (FTS5) encuentre exactamente los documentos creados. Los seis fixtures se declaran en el manifiesto del `provision` y se eliminan del workdir con el teardown habitual.

## 19. Escenarios nuevos (`S64`..`S69`)

| ID | Criterio | Cobertura real | Resultado final |
|---|---|---|---|
| `S64` | `CA-01` | 100 % → `+` 125…300 con botón deshabilitado, scroll interno (`scrollWidth > clientWidth`, `overflowX:auto`), 0 overflow global (1440×900 y 360×800), `−` 275…50 y deshabilitado, `Restablecer` → 100, reset al cambiar a página 2, Claro/Oscuro y ES/EN (`Alejar`/`Zoom out`, etc.) | **PASSED** (10,4 s) |
| `S65` | `CA-02` | Carpeta con un borrador duplicado → `/import-review` con badge y acciones de duplicado; `Ver completo`; diálogo «Cambios sin guardar» + «Seguir editando»; `Guardar en el lote` → `draft` + `is_manually_edited=true`, badge `Editado` y `Editados: 1`; segunda edición + `Guardar y confirmar` → `confirmed`, retiro de `sessionStorage`, navegación a `/library` al ser el último y ausencia en `/import-review` | **PASSED** (12,5 s) |
| `S66` | `CA-04` | Subida por API sin `title` (título extraído): `issuer_name = INVERSIONES SALUD TOTAL S.A.C.`, sin logo ni eslogan, `issuer_ruc = 20123456786`, `F010-00042424`, título `Factura F010-00042424 — INVERSIONES SALUD TOTAL S.A.C.` y campo visible en el visor | **PASSED** (4,9 s) |
| `S67` | `CA-03` | Botón deshabilitado, `<progress value max aria-valuenow>`, muestras monótonas 10 → 17 → 24 → 31 → 38 → 45 → 52 → 59 → 66 → 73 → 100, una sola etiqueta viva sin duplicados y botón rehabilitado; confirmación `Datos re-extraídos.` visible tras el refetch | **PASSED** (5,2 s) |
| `S68` | `CA-05` | 2 confirmados temporales; maestro `Seleccionar todos` marca/desmarca, contador exacto, `Limpiar selección`; selección de los 2 y `Eliminar seleccionados` → diálogo «Comprobantes seleccionados: 2.» → 404, tabla/cuota refrescadas; `user` ve el checkbox ajeno deshabilitado con motivo; **A03:** checkboxes, barra y diálogo operables en 360×800/Oscuro/EN con overflow 0 | **PASSED** (11,8 s) |
| `S69` | `CA-05` | 2 confirmados con token único; búsqueda léxica real, checkbox por tarjeta + `Seleccionar todos`, contador, cola `1 de 2 → 2 de 2 → 1 de 2` con Anterior/Siguiente y cita sin perder la consulta; borrado con confirmación y refresco; con `user`, aviso de 1 ajeno, diálogo con 1 y el ajeno sobrevive (200); **A03:** barra, cola y diálogo operables en 360×800/Oscuro/EN con overflow 0 | **PASSED** (11,0 s) |

### 19.1 `A03` — selección responsive y en tema Oscuro (`S68`/`S69`)

El flujo principal se mantiene en **1440×900 / Claro / ES**. Antes de cerrar cada escenario se abre un contexto independiente en **360×800 / Oscuro / English** y se repite la interacción real:

| Escenario | Comprobaciones A03 | Overflow global |
|---|---|---|
| `S68` Biblioteca | Checkboxes por fila visibles y marcables; barra con `2 selected`; `Delete selected` y `Clear selection` operables; diálogo `Selected receipts: 2.` con `Cancel`; limpiar selección oculta la barra | Barra `0`, diálogo `0` |
| `S69` Búsqueda | Checkboxes de tarjeta y `Select all`; barra `2 selected`; cola `1 of 2 → 2 of 2` con `Next`, cita y cierre; diálogo `Selected receipts: 2.` con `Cancel`; limpiar oculta la barra | Cola `0`, diálogo `0` |

Se verifica `html[lang="en"]`, `html[data-theme="dark"]` y `_measure_overflow().overflow <= 0` con la barra/cola y con el diálogo abiertos. No se sustituyó ninguna aserción existente: las nuevas se suman a las de escritorio.

## 20. Gate E2E — corridas

Comando canónico:

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP10/evidence \
DOCLENZ_E2E_EVIDENCE_STEM=IMP10-T02-e2e \
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

Aritmética de nodos: `69` escenarios (`SCENARIOS`) + `S30` (capturas) + `test_e2e_screenshots` = **71**.

| Corrida | Nodos | PASSED | FAILED | Fallos | Causa |
|---|---|---|---|---|---|
| 1 | 71 | 66 | 5 | `S47`, `S59`, `S65`, `S66`, `S67` | 2 esperas del arnés, 2 adaptaciones a la UI nueva, 1 defecto de producto |
| 2 | 71 | 69 | 2 | `S65`, `S67` | `S65`: caché de React Query pintada antes del refetch; `S67`: defecto de producto |
| 3 | 71 | 70 | 1 | `S67` | Defecto de producto `CA-03` (reset por `source`) |
| 4 | 71 | 70 | 1 | `S67` | Sobre `5a035fa` (loop 1): `S67` seguía sin confirmación visible por el cambio a modo lectura en el refetch |
| 5 | 71 | 71 | 0 | — | Sobre `91be2c2` (loop 2): la edición se conserva en el refetch y la confirmación permanece visible |
| **6 (final)** | **71** | **71** | **0** | — | Sobre `a965cdf` (loops A01/A02): se suma cobertura `A03` responsive/Oscuro en `S68`/`S69`; sin regresiones |

Evidencias finales (corrida 6): `IMP10-T02-e2e-{results.json,results.txt,console.json,console.txt,green.txt}` y `IMP10-T02-e2e-pytest.txt` (rutas normalizadas). `results.json` reporta `total=70, passed=70, failed=0, screenshots=16`; pytest suma el nodo `test_e2e_screenshots` hasta **71/71**.

Trazabilidad 70→71: las corridas 3 y 4 mantuvieron **70/71** con `S47`/`S59`/`S65`/`S66` verdes; el loop 2 de producto (`91be2c2`) cerró `S67` y la corrida 5 alcanzó **71/71**. La corrida 6 (`a965cdf`) mantiene **71/71** y añade la cobertura `A03` responsive/Oscuro. No se alteró la aserción de `S67` (confirmación visible, texto exacto y una sola etiqueta viva).

## 21. Fallos y causa raíz

| ID | Dictamen | Causa / corrección |
|---|---|---|
| `S47` | Arnés (preexistente) | La barra de cuota pinta `0 MB / 512 MB` por defecto hasta que responde el GET de cuota. Se espera el dato real del seed (`2048 MB`) antes de medir; no se relajó ninguna aserción. |
| `S59` | Arnés (UI nueva) | Desde `?from=import-review` la acción de conservar borrador es `Guardar en el lote` (`keep_draft=true`), no `Guardar`. Se adaptó el clic conservando el mismo efecto esperado. |
| `S65` | Arnés (carrera real) | Tras el guardado, la tabla y el formulario pueden pintar la caché previa mientras llega el refetch invalidado. Se espera la fila y el valor persistidos con `wait_for_selector`/`wait_for_function`. |
| `S66` | Arnés (enmascaramiento) | `_upload` enviaba `title=<nombre del archivo>` y el título extraído nunca se usaba. Se sube sin `title` para verificar el título real del parser. |
| `S67` | **Producto — resuelto en loop 2 (`91be2c2`)** | Loop 1 (`5a035fa`) eliminó el reset por `source`; loop 2 conservó `editMode` en el refetch del mismo documento. La confirmación queda visible y la etiqueta viva es única. Ver §22. |

## 22. `S67` — cierre del defecto de producto (`CA-03`)

**Historial de loops:**

- **Loop 1 (`5a035fa`):** quitó `setReextracted(false)` de `resetFromSource` y lo movió a `[mode]`/acciones de edición. En la corrida 4 el progreso llegaba a 100 y el botón se rehabilitaba, pero el refetch seguía devolviendo el visor a modo lectura; al cambiar `mode` se limpiaba `reextracted` y `ReextractActions` no se renderizaba en lectura.
- **Loop 2 (`91be2c2`):** conserva el modo edición cuando el refetch corresponde al mismo documento ya abierto. La confirmación `Datos re-extraídos.` permanece visible, el progreso mantiene una sola etiqueta viva y el botón se rehabilita.

**Verificación final (corrida 5, `HEAD 91be2c2`):**

```text
values = [10, 17, 24, 31, 38, 45, 52, 59, 66, 73, 100]
done   = "Datos re-extraídos."
single_live_label = true
button = {disabled_while_running: true, reenabled_after: true}
```

`S67` exige `[data-testid=receipt-reextract-done]` visible, su texto exacto, `aria-valuenow == value`, un único `<progress>`/etiqueta por muestra y ausencia de duplicados del texto; no se relajó ninguna aserción.

## 23. Consola, red, teardown e higiene

| Comprobación | Resultado |
|---|---|
| `pageerror` | **0** |
| HTTP 5xx (consola y red) | **0** |
| 4xx observados | Solo los esperados por escenarios negativos: `401` de `auth/me` sin sesión y login fallido, `415` de `.txt` y `422` de no-comprobante/pasarela |
| Teardown | `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir temporal eliminado |
| Listeners residuales | **0** en ambos puertos |
| `docs/images/` | Restaurado con `git checkout` tras la corrida; sin cambios versionados |
| `temporary/`, `IMP/`, `IMP2/` | Intactos |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4=0)** |
| Evidencias | `IMP10-T02-e2e-*` normalizadas; sin rutas del host |

## 24. Residuales y estado del commit

1. **Resuelto:** `S67`/`CA-03` pasa desde la corrida 5 (`91be2c2`): `editMode` se conserva en el refetch del mismo documento y la confirmación `Datos re-extraídos.` permanece visible con una sola etiqueta viva. La corrida 6 (`a965cdf`) lo mantiene verde.
2. **Commits locales:** `test(IMP10-T02): cover zoom, edited batch actions, parser and bulk selection in e2e` y `test(IMP10-T03): cover selection at mobile and dark theme in e2e`, limitados a `tests/e2e/`, este reporte y las evidencias `IMP10-T02-e2e-*`; sin `STATE.md` ni archivos de los loops de producto.
3. **Riesgo residual del arnés:** las esperas añadidas (`S47`, `S65`) dependen de datos reales del servidor y no de tiempos fijos; no hay aserciones de ausencia usadas como PASSED. `S67` conserva la exigencia de confirmación visible, texto `Datos re-extraídos.` y una sola etiqueta viva. `A03` añade 360×800/Oscuro/EN sin sustituir las comprobaciones de escritorio.
