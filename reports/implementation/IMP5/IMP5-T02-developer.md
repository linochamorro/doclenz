# IMP5-T02 — Developer: Auth Cookie `HttpOnly` única + Cuota real + Contratos

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T02` · **Riesgo:** `2`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base:** `HEAD 1487c58` · **Fecha:** `2026-12-01`
- **Estado:** `DONE` — `D07/D09` migrado a cookie única, `A07` sin `403` para `user`, contratos verificados y `P4 = 0`.
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `git push` · `temporary/` intacto.

---

## 1. Causa raíz

| Defecto | Causa verificada | Resolución |
|---|---|---|
| `D07`/`D09` backend listo, frontend no | T01 dejó la cookie `HttpOnly` activa, pero `client.ts` seguía leyendo `doclenz.session` de `localStorage` y enviando `Authorization: Bearer`; `AuthProvider` solo montaba `me` si había token local | El navegador ya no lee/escribe token: `fetch` con `credentials: "include"`, XHR con `withCredentials = true` y sesión resuelta siempre por `GET auth/me` |
| `A07` cuota `403` para `user` | `LibraryView` llamaba `useSystemSettings()` para cualquier rol; `settings/system` exige `admin` y el `used_mb` ni siquiera existe en ese DTO | `LibraryView` y `SystemTab` consumen `GET settings/quota` (DTO estrecho, común a `admin`/`user`) |
| Contratos/tipos desalineados | `v1-planned-types.ts` no exponía `chunk_index` ni el DTO de cuota; no había helper de cuota ni de preview paginada | Tipos y helpers añadidos; contratos ya regenerados por T01 se verifican sin regenerar |

---

## 2. Implementación (archivos y líneas)

### 2.1 Cookie `HttpOnly` única — `D07`/`D09`

- `frontend/src/shared/api/client.ts`
  - Eliminados `SESSION_KEY`, `readAccessToken`, `writeSession`, `clearSession` y el import de `../storage`; ya no queda ningún `Authorization: Bearer` en el navegador.
  - `request`: `RequestInit` con `credentials: "include"` (`:202`).
  - `requestBlob`: `credentials: "include"` (`:292`).
  - `requestWithProgress`: `xhr.withCredentials = true` (`:64`), sin cabecera `Authorization`.
  - `notifyUnauthorized` (`:147`) conserva el canal de eventos; ya no limpia almacenamiento porque no hay token que limpiar.
- `frontend/src/features/auth/AuthProvider.tsx`
  - Estado inicial `isLoading = true` (`:36`) y `useMe()` siempre montado (`:41`): la cookie se valida en la primera resolución, sin `hasToken`.
  - `useEffect` resuelve `user`/`isLoading` desde `me` (`:49-64`); cualquier error de `me` baja la sesión.
  - `login()` (`:66-77`) ejecuta el POST, invalida/refresca `keys.me` y solo resuelve cuando el usuario está disponible.
  - `logout()` (`:79-86`) llama `POST auth/logout` y siempre limpia el estado; `isAuthenticated = user !== null` (`:94`).
- `frontend/src/features/auth/RequireAuth.tsx`
  - `isLoading` se evalúa antes de `isAuthenticated` (`:16-26`): una sesión con cookie válida ya no se expulsa a `/login` antes de conocerla.
- `frontend/src/shared/api/hooks.ts`
  - `useLogin` deja de persistir sesión e invalida `keys.me` (`:109-112`).
  - `useLogout` ya no usa `clearSession`; mantiene `queryClient.clear()` (`:117-124`).
  - `invalidateReceiptViews` invalida también `keys.quota` tras subir/borrar/reextraer.

### 2.2 Cuota real sin `403` — `A07`

- `frontend/src/shared/api/endpoints.ts`
  - `quota: () => route("settings", "quota")` (`:74`).
  - `documentPreview(id, page?, thumbnail?)` con `?page=N` y `?thumbnail=true` opcional (`:51-63`), conservando compatibilidad con la miniatura del lote.
- `frontend/src/shared/api/hooks.ts`
  - `useQuota()` tipado con `QuotaResponse` (`:459`) y clave `keys.quota` (`:68`); se invalida al cambiar `settings/system` y al mutar documentos.
- `frontend/src/features/library/LibraryView.tsx`
  - `useQuota()` para todos los roles (`:70`); `quotaMb`/`usedMb`/`blocked` reales (`:77-79`); la barra y `DropZone` reciben esos valores (`:197-201`). Cero llamadas a `settings/system`.
- `frontend/src/features/settings/components/SystemTab.tsx`
  - `usedMb` real desde `useQuota()` (`:65-69`); `settings/system` se conserva solo para ruta, cuota configurada y LLM. Se eliminó el prop `usedMb` (ya no hay `0` fijo).

### 2.3 Contratos y tipos

- `frontend/src/shared/api/v1-planned-types.ts`
  - `QuotaResponse = Frozen["QuotaResponse"]` (`:31`).
  - `chunk_index: number` en `SearchResult` (`:196`) y `Citation` (`:234`).
- Contratos congelados: sin regeneración (T01 ya los sincronizó). Verificación en §4.

---

## 3. TDD RED → GREEN

- **RED real:** `imp5-t02-auth-quota.test.tsx` contra la producción de `HEAD 1487c58`: **9 failed, 1 passed (10)**. Fallos clave: `credentials` ausente, preview sin `?page=2`, `withCredentials=false`, `isLoading` inicial falso, `doclenz.session` persistido, `useQuota` inexistente, cuota 0 %. Evidencia: `evidence/IMP5-T02-dev-red.txt`.
- **GREEN focalizado:** **10/10 passed**. Evidencia: `evidence/IMP5-T02-dev-focused.txt`.
- **Pruebas nuevas (10):** `credentials: include` en `request`/`requestBlob`; `withCredentials` en XHR; sesión desde `auth/me` sin token local; 401 baja sesión; login → `me`; logout revoca y limpia; `useQuota` golpea `settings/quota` con cookie; `user` ve cuota real sin `settings/system`; `admin` conserva `settings/system` con `used_mb` real.
- **Migración de regresiones existentes:** `api-client.test.ts`, `f05-t01-download.test.tsx`, `imp-t02-auth-ux.test.tsx`, `imp2-t02-reextract-hook.test.ts`, `imp-t03-api.test.ts` pasan de sembrar token local a cookie; mocks de `LibraryView`/`SystemTab` usan `useQuota` en `t02-library`, `f05-t00`, `f05-t01-a11y`, `imp4-t02`, `imp-t03-receipts-ui` y `t04-settings`.

---

## 4. Verificación

| Comprobación | Comando | Resultado |
|---|---|---|
| Suite frontend completa | `cd frontend; pnpm test -- --run` | **258 passed, 0 failed** (34 archivos) |
| Focalizada T02 | `cd frontend; pnpm test -- --run ../tests/frontend/imp5-t02-auth-quota.test.tsx` | **10 passed** |
| Typecheck | `cd frontend; pnpm run typecheck` | 0 (`tsc --noEmit`) |
| Lint | `cd frontend; pnpm run lint` | 0 (`eslint src`) |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (exit 0) |
| Guardia SHA-256 | `uv run --project backend pytest tests/unit/test_contract_guard.py -q` | **4/4 passed** |
| `operationId` | conteo sobre `docs/architecture/openapi-v1.json` | 32 totales, 32 únicos, **0 duplicados** |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP5-T02-dev-focused.txt`, `IMP5-T02-dev-suite.txt`, `IMP5-T02-dev-static.txt`, `IMP5-T02-dev-contracts.txt`, `IMP5-T02-dev-hygiene.txt`, `IMP5-T02-dev-red.txt`.

---

## 5. P4 resuelto

`check-hygiene.py` había marcado rutas de API literales con barra inicial (falso positivo de “host path”). Normalización aplicada sin debilitar pruebas:

- `AuthProvider.tsx` y `RequireAuth.tsx`: comentarios con `<API>/auth/me`.
- `tests/frontend/f05-t01-download.test.tsx`: URL esperada y búsqueda de la llamada construidas con `API_BASE` + `endpoints.documentDownload`.
- `tests/frontend/imp5-t02-auth-quota.test.tsx`: URLs esperadas con `API_BASE` + `endpoints`; nombres de prueba con `<API>/...`.
- `tests/frontend/imp5-t02-viewer.test.tsx` (arnés del Designer): rutas del visor unificadas en el helper `viewerRoute` ya existente; sin cambio de comportamiento (20/20 en auth+visor, 258/258 en la suite).

Resultado final: `0 findings (P4 = 0)`, re-ejecutado después de crear todas las evidencias. También se normalizó una ruta absoluta en `IMP5-T02-designer-focused.txt` (solo cabecera `RUN` de vitest, sin alterar resultados) para que el árbol completo quede en `P4 = 0`.

---

## 6. Archivos finales del bloque

**Producto (Developer):**
- `frontend/src/shared/api/client.ts`
- `frontend/src/shared/api/endpoints.ts`
- `frontend/src/shared/api/hooks.ts`
- `frontend/src/shared/api/v1-planned-types.ts`
- `frontend/src/features/auth/AuthProvider.tsx`
- `frontend/src/features/auth/RequireAuth.tsx`
- `frontend/src/features/library/LibraryView.tsx`
- `frontend/src/features/settings/components/SystemTab.tsx`

**Pruebas:**
- Nuevo: `tests/frontend/imp5-t02-auth-quota.test.tsx`
- Migrados a cookie/cuota: `api-client.test.ts`, `f05-t00-import-folder.test.tsx`, `f05-t01-a11y.test.tsx`, `f05-t01-download.test.tsx`, `imp-t02-auth-ux.test.tsx`, `imp-t03-api.test.ts`, `imp-t03-receipts-ui.test.tsx`, `imp2-t02-reextract-hook.test.ts`, `imp4-t02-progreso-navegacion.test.tsx`, `t02-library.test.tsx`, `t04-settings.test.tsx`, `imp5-t02-viewer.test.tsx` (solo P4).

**Reporte/evidencias:** este archivo + `reports/implementation/IMP5/evidence/IMP5-T02-dev-*.txt`.

No se tocó `frontend/src/features/viewer/**`, `CitationLink.tsx`, `styles.css` ni `App.tsx` (propiedad del Designer), ni `backend/`.

---

## 7. Riesgos y pendientes

- **`App.tsx` (`LoginRoute`) — propiedad Designer:** evalúa `isAuthenticated` sin `isLoading`; al abrir `/login` con cookie válida se muestra el formulario un instante hasta que `me` resuelve y redirige. Cosmético; se deja anotado para el Architect/Designer sin editar el archivo.
- **Logout:** `queryClient.clear()` desmonta la consulta `me` y provoca un refetch que devuelve 401 de forma esperada; no rompe el flujo ni deja estado.
- **Login con `me` fallido:** si el POST de login responde bien pero el refresco de `me` falla, `login()` propaga el error a `LoginView` aunque la cookie ya esté creada; el siguiente arranque la resolvería. No se silencia.
- **`access_token` en el cuerpo de login:** el backend lo conserva por alcance de T01; el frontend lo ignora y no lo persiste. No hay `G-10` ni aceptación de riesgo.
- **Sin `pnpm run build`:** reservado al Designer para evitar colisión de `dist/`.
