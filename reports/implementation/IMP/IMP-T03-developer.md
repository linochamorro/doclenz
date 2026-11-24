# IMP-T03 — Entrega del Developer (capa API frontend de comprobantes)

- **Tarea:** `IMP-T03` — capa API de comprobantes para Biblioteca / Importar / Visor con ítems / Búsqueda y Evals.
- **Bloque / paquete:** `P-05-IMP` · `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` · **Criterios relacionados:** `CA-07` y `CA-08` (la verificación compete al Tester).
- **Rol:** Developer — implementación no visual. **No emite `PASSED` / `NO-PASSED`**. No edita `STATE.md`, `docs/sdd/tasks.md`, contratos, `backend/**` ni código visual del Designer.
- **Fecha:** `2026-11-23` · **Estado:** `DONE_WITH_CONCERNS` (entregable completo y verificado; dos hallazgos de higiene **global** en archivos del Designer, fuera de mi ámbito — ver `INC-01`).
- **Higiene:** `P4 = 0` en los 9 archivos de mi ámbito (escaneo dirigido con `find_content_issues()` → `[]` en todos). El `check-hygiene.py` global aún reporta 2 findings ajenos (`INC-01`).

---

## 1. Resumen ejecutivo

Se completó la superficie de datos que consume el Designer sin tocar los DTO congelados (`schema.ts`) ni el cliente HTTP (`client.ts`):

- Nueva ruta `documentReceipt(id)` y hook `useUpdateReceipt(id)` para `PATCH /api/v1/documents/{document_id}/receipt`, tipado con los DTO regenerados `DocumentDetailResponse` / `ReceiptPatchRequest`.
- Hook `useReceiptSummary()` (nombre contractual singular) tipado con `ReceiptSummaryResponse`; se conserva `useReceiptsSummary()` (plural) usado ya por `HomeView`, compartiendo la misma clave de caché.
- `useDocuments()` conserva y expone el bloque `receipt` del DTO `DocumentSummaryResponse` (tipo, serie, correlativo, emisor, RUC, moneda y total), y `useDocument()` conserva la ficha completa (con `items[]`) junto a las páginas/campos ya adaptados.
- Filtro `receipt_type` (`boleta` | `factura` | `all`) añadido a `SearchRequest` y `QueryFilters`, traducido a `profile_id` antes de enviarlo: el contrato congelado no admite un campo literal y el backend persiste el tipo de comprobante en `profile_id` (ver `INFO-01`).
- Invalidación centralizada: toda mutación de comprobantes refresca `documents`, `receipts.summary`, todas las búsquedas y, cuando aplica, el detalle del documento.
- `useProfiles()` sigue siendo **solo lectura**; los hooks heredados de gestión de perfiles se marcaron `@deprecated` (el backend responde `403`) sin eliminarlos para no romper la compilación de `ProfilesView.tsx` mientras se retira su ruta.

---

## 2. Archivos escritos (ámbito exclusivo)

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/api/endpoints.ts` | Añade `documentReceipt(id)` → ruta relativa `documents/{id}/receipt`. |
| `frontend/src/shared/api/hooks.ts` | Añade `useUpdateReceipt`, `useReceiptSummary`, `keys.searchAll`, helper `toSearchWire` e `invalidateReceiptViews`; enriquece `useDocument`; traduce el filtro en `useSearch`/`useQueryAnswer`; invalida vistas tras mutaciones; marca `@deprecated` los hooks de mutación de perfiles. |
| `frontend/src/shared/api/v1-planned-types.ts` | Alias cortos de DTO congelados (`DocumentDetailResponse`, `ReceiptPatchRequest`, `ReceiptResponseDto`, `ReceiptSummaryResponse`), `ReceiptTypeFilter`, `receipt?` en `DocumentSummary`/`DocumentDetail` y `receipt_type?` en `SearchRequest`/`QueryFilters`. |
| `tests/frontend/imp-t03-api.test.ts` | **Test propio único** (7 pruebas) para el ciclo TDD; ninguna prueba del Designer fue editada. |
| `reports/implementation/IMP/evidence/IMP-T03-api-{red,green,refactor,frontend-checks}.txt` | Cuatro volcados normalizados (`<PROJECT_ROOT>`; sin rutas del host ni secretos). |
| `reports/implementation/IMP/IMP-T03-developer.md` | Este reporte. |

**No modificados:** `schema.ts`, `client.ts`, `adapters.ts`, `QueryProvider.tsx`, `backend/**`, contratos, `STATE.md`, `tasks.md`, tests del Designer.

---

## 3. Interfaz expuesta al Designer (contrato fijo)

| Hook / endpoint | Firma y comportamiento |
|---|---|
| `useDocuments(params?)` | Sin cambios de firma. `DocumentSummary.receipt?` expone tipo/serie/correlativo/emisor/RUC/moneda/total del DTO congelado. |
| `useDocument(id)` | Devuelve `DocumentDetail` con `pages`, `fields` y ahora `receipt?` (ficha completa con `items[]`), sin alterar el adaptador existente. |
| `useUpdateReceipt(id)` | `UseMutationResult<DocumentDetailResponse, Error, ReceiptPatchRequest>` → `PATCH /api/v1/documents/{id}/receipt`. Invalida detalle, `documents`, `receipts.summary` y `search`. |
| `useReceiptSummary()` | `UseQueryResult<ReceiptSummaryResponse, Error>` → `GET /api/v1/receipts/summary`. Comparte clave con `useReceiptsSummary()` (que se mantiene por compatibilidad con `HomeView`). |
| `useSearch(req)` | `SearchRequest` acepta `receipt_type?: "boleta" \| "factura" \| "all"`. La clave de caché lo incluye; el cuerpo enviado no contiene ese campo. |
| `useQueryAnswer()` | Igual criterio para `filters.receipt_type`: se traduce a `profile_id` y no se envía el literal. |
| `useProfiles()` | `UseQueryResult<ProfileList, Error>` — **solo lectura**, catálogo `boleta`/`factura`, sin mutaciones. |
| `endpoints.documentReceipt(id)` | Ruta relativa `documents/{id}/receipt`. |
| `endpoints.receiptsSummary()` | Ruta relativa `receipts/summary` (preexistente, sin cambios). |

Sin `any` en producto. Sin mocks en producto: el `fetch` se simula únicamente en el arnés de prueba.

---

## 4. TDD: RED → GREEN → REFACTOR (desglose aritmético)

Archivo propio: `tests/frontend/imp-t03-api.test.ts` — **7 pruebas** (2 de endpoints + 5 de hooks):

1. `expone la ruta relativa PATCH /documents/{id}/receipt`
2. `expone la ruta relativa GET del resumen de comprobantes`
3. `useUpdateReceipt hace PATCH al documento y devuelve el detalle con receipt`
4. `useReceiptSummary consulta GET del resumen y lo tipa`
5. `useSearch traduce receipt_type=boleta a profile_id sin enviar el campo al backend`
6. `useSearch con receipt_type=all omite el filtro de tipo`
7. `useDocuments conserva el bloque receipt del DTO DocumentSummaryResponse`

| Fase | Resultado | Evidencia |
|---|---|---|
| **RED** (antes del código productivo) | 7 ejecutadas → **5 fallidos / 2 pasados**. Fallos por comportamiento nuevo ausente: `documentReceipt` no era función, `useUpdateReceipt` y `useReceiptSummary` no existían, y `useSearch` enviaba `receipt_type` literal. Los 2 pasados son preexistentes (`receiptsSummary()` y el passthrough de `receipt`). | `IMP-T03-api-red.txt` |
| **GREEN** | 7 ejecutadas → **7 pasados / 0 fallidos**. | `IMP-T03-api-green.txt` |
| **REFACTOR** | Centralización de invalidaciones en `invalidateReceiptViews()` (sin cambio de comportamiento) → **7 pasados / 0 fallidos**. | `IMP-T03-api-refactor.txt` |
| **Regresión completa** | `pnpm test` → **24 archivos, 142 pruebas pasadas** (incluye las 7 propias). | `IMP-T03-api-frontend-checks.txt` |

---

## 5. Checks frontend (reintento final)

Ejecutados desde `frontend/`; volcado normalizado en `reports/implementation/IMP/evidence/IMP-T03-api-frontend-checks.txt`.

| Check | Exit | Nota |
|---|---|---|
| `pnpm typecheck` | 0 | `tsc --noEmit` limpio. |
| `pnpm lint` | 0 | `eslint src` limpio. |
| `pnpm test` | 0 | 24/24 archivos, 142/142 pruebas. |
| `pnpm build` | 0 | `tsc --noEmit && vite build` completado. |
| `pnpm audit` | 0 | `No known vulnerabilities found`. |

**Nota de coordinación:** la primera pasada de `typecheck`/`lint`/`build` falló en `LibraryView.tsx` y `receipts/receiptModel.ts` (archivos del Designer, en edición concurrente). Se documentó, **no se editaron esos archivos** y se reintentó al final con los 5 checks en verde (`INFO-02`).

---

## 6. Incidencias (7 campos)

### INC-01 — Hallazgos globales de higiene en archivos concurrentes del Designer

1. **ID:** `INC-01`.
2. **Severidad:** `MEDIA` (bloquea el cierre global; no bloquea este entregable).
3. **Descripción:** `check-hygiene.py` global devuelve `2 findings`: `reports/implementation/IMP/evidence/IMP-T03-ui-red.txt: host path` y `tests/frontend/imp-t03-receipts-ui.test.tsx: host path`.
4. **Causa raíz:** rutas literales de varios segmentos escritas en el volcado y en la prueba del Designer durante su trabajo paralelo; ninguno pertenece a mi ámbito exclusivo.
5. **Solución propuesta:** el Designer normaliza esas rutas a `<PROJECT_ROOT>`; el Architect verifica `check-hygiene.py = 0` global en el cierre de `IMP-T03`. Este Developer **no las modifica**.
6. **Verificación:** escaneo dirigido `find_content_issues()` sobre mis 9 archivos (3 producto, 1 prueba, 4 evidencias y este reporte) → `[]` en todos; mis evidencias ya están normalizadas.
7. **Alcance:** esos dos archivos — **no modificados** por este Developer.

### INFO-01 — `receipt_type` no existe en el contrato congelado de búsqueda

1. **ID:** `INFO-01`.
2. **Severidad:** `INFO`.
3. **Descripción:** `SearchRequest` y `QueryFilters` del OpenAPI/`schema.ts` no incluyen `receipt_type`; el backend `app/modules/search/schemas.py` tampoco lo acepta.
4. **Causa raíz:** el contrato regenerado en `IMP-T02` no incorporó un campo literal para el tipo de comprobante.
5. **Solución:** `toSearchWire()` y `useQueryAnswer()` traducen `boleta`/`factura` a `profile_id`, campo que el backend persiste con el tipo de comprobante (`boleta`/`factura`); `all` omite el filtro. El literal `receipt_type` nunca sale del cliente. Es funcionalmente equivalente a filtrar sobre `receipt.receipt_type` pero sin peticiones adicionales ni acoplamiento con `useDocuments`.
6. **Verificación:** dos pruebas propias cubren la traducción (`boleta` → `profile_id`, `all` → `null`) y la ausencia del campo en el cuerpo; GREEN 7/7 y regresión 142/142.
7. **Alcance:** `hooks.ts` y `v1-planned-types.ts` — modificados; `backend/**` y contratos — **no modificados**.

### INFO-02 — Fallos temporales de `typecheck`/`lint`/`build` por trabajo concurrente

1. **ID:** `INFO-02`.
2. **Severidad:** `INFO` (resuelto).
3. **Descripción:** la primera pasada falló con `TS6133` (`setProfileId` sin usar) y `TS2322` (`quantity: string | null` vs `string`) en archivos del Designer; `eslint` marcó el primero.
4. **Causa raíz:** edición concurrente del Designer en progreso sobre `frontend/src/features/**`.
5. **Solución:** documentar y reintentar al final sin tocar esos archivos; el Designer los corrigió por su cuenta.
6. **Verificación:** reintento final con `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm build` y `pnpm audit` todos en exit 0, registrados en la evidencia.
7. **Alcance:** `src/features/library/LibraryView.tsx` y `src/features/receipts/receiptModel.ts` — **no modificados** por este Developer.

---

## 7. Límites y handoff

- No se emite dictamen de verificación: `CA-07` / `CA-08` los decide el Tester en `IMP-T03-tester.md`.
- No se escribió en `%TEMP%`, no se usaron rutas del host en código/reportes/evidencias, no se hicieron commits ni `git push`, no se usó Docker ni LLM reales y no se borró `temporary/`.
- La ruta exacta del proyecto permanece solo en memoria; no aparece en archivos ni reportes (`P4 = 0`).
- `useProfiles()` se mantiene como consulta de solo lectura; los hooks de mutación de perfiles quedan marcados como obsoletos pero presentes para no romper la compilación mientras `ProfilesView.tsx` siga existiendo.
- Pendiente para el Architect: resolver `INC-01` (2 findings de higiene en archivos del Designer) antes del cierre global.
- Sin commit: la regla «sin reportes, no hay commit» exige además `check-hygiene = 0` global.
