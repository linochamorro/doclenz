# IMP5-T02 — Contratos + Auth Cookie HttpOnly única + Visor + Cuota

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T02` · **Riesgo:** 2
- **Roles:** `Designer` (visor) + `Developer` (auth/cliente/cuota/contratos) → `Tester` independiente.
- **Base:** HEAD `1487c58` (T01 PASSED, `64d8645` + cierre) · **Fecha:** `2026-11-28` · **P4 = 0**.

---

## 1. Paso 0

Ya declarado en `IMP5-T01-task.md §1` y `STATE.md`: contratos de rol, subagentes independientes y seis skills accesibles. Se mantiene vigente para T02.

---

## 2. Alcance

### 2.1 Contratos (Developer)
- Verificar `export-contracts.py --check = 0`, guardia SHA-256 `4/4` y 0 `operation_id` duplicado (T01 ya regeneró `openapi-v1.json`, `schema.ts`, `contracts-manifest.json`).
- Actualizar `frontend/src/shared/api/v1-planned-types.ts` con `chunk_index` en `SearchResult`/`Citation` y cualquier DTO nuevo de cuota; actualizar `endpoints.ts`/`hooks.ts` (`documentPreview(id, page)`, `quota()`).

### 2.2 Auth Cookie HttpOnly única (Developer) — `D07/D09`
- `client.ts`: `fetch` con `credentials: "include"` en `request`/`requestBlob`; `xhr.withCredentials = true` en `requestWithProgress`; **eliminar** lectura/escritura de `access_token` en `localStorage` (`writeSession`/`readAccessToken`/`SESSION_KEY`).
- `AuthProvider.tsx`: resolver sesión siempre desde `GET <API>/auth/me` con cookie; `isLoading` inicial verdadero hasta la primera resolución; 401 baja sesión; `login()` recarga `<API>/auth/me`; `logout()` llama `POST <API>/auth/logout`, limpia React Query y estado.
- Mantener Bearer solo si algún cliente API lo usa; el navegador no debe enviarlo.
- Pruebas: login cookie, `/me` sin token local, logout revoca y redirige, 401 limpia, no hay `access_token` en `localStorage`.

### 2.3 Visor (Designer) — `A01`/`A02`/`A05`/`M01`/`M02`/`M06`/`B04`
- `A01`: `useEffect` carga `loadPreview(selectedPage)` al llegar `detail` con `viewMode="image"`, `AbortController` y revocación limpia; nunca mostrar «No se encontró el documento» mientras carga/antes de cargar.
- `A02`/`B04`: `endpoints.documentPreview(id, page)` con `?page=${page}`; recargar al cambiar `selectedPage` solo en modo imagen; no pedir preview en modo texto.
- `M01`: separar estrictamente `Imagen` (solo imagen + un selector de página) y `Texto OCR` (texto/fragmentos + selector), sin controles duplicados.
- `A05`: leer `?page`/`?chunk` con `useSearchParams`, abrir la página exacta y resaltar/enfocar el fragmento `chunk_index`; `CitationLink` usa el `chunk_index` del DTO (no el último número del texto).
- `M02`: Cancelar resetea `ReceiptEditor` desde `source` (sin valores no guardados).
- `M06`: reset completo al cambiar `documentId` (`key` o efecto) sin fugas de `ObjectURL`.
- Pruebas frontend: auto-carga sin clic, `?page=2`, pestañas separadas, salto de cita, Cancelar, cambio entre documentos.

### 2.4 Cuota real sin 403 (Developer) — `A07`
- `LibraryView.tsx`: usar el endpoint de cuota autenticado para `admin` y `user`; no llamar `settings/system` como `user`; mostrar `used_mb/quota_mb/usage_ratio`.
- `SystemTab.tsx`: `usedMb` real desde cuota; sin `0` fijo.
- Pruebas: `user` no genera 403, cuota real visible, `admin` sigue viendo configuración.

---

## 3. Propiedad de archivos

| Rol | Archivos |
|---|---|
| **Developer** | `frontend/src/shared/api/{client.ts,AuthProvider.tsx,endpoints.ts,hooks.ts,v1-planned-types.ts}`, `frontend/src/features/library/LibraryView.tsx`, `frontend/src/features/settings/components/SystemTab.tsx`, `frontend/src/features/settings/SettingsView.tsx` (si aplica), `tests/frontend/imp5-t02-auth-quota.test.tsx`. |
| **Designer** | `frontend/src/features/viewer/{DocumentView.tsx,ReceiptEditor.tsx}`, `frontend/src/features/search/components/CitationLink.tsx`, `frontend/src/styles.css`, `frontend/src/App.tsx` (si hace falta `key`), `tests/frontend/imp5-t02-viewer.test.tsx`. |

Sin solapamiento. No tocar `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`.

---

## 4. TDD y verificación

- RED real → GREEN → REFACTOR por cada bloque; ≥ 12 pruebas frontend para CA-05 (6 auth/cuota + 6 visor como mínimo).
- `pnpm test -- --run` completa 0 failed; `pnpm run typecheck`; `pnpm run lint`; **solo Designer** ejecuta `pnpm run build` (evita colisión de `dist/`).
- `export-contracts.py --check = 0`, guardia 4/4, 0 warnings.
- `check-hygiene.py = 0` tras cada evidencia.
- Reportes `IMP5-T02-developer.md` y `IMP5-T02-designer.md` + evidencias `IMP5-T02-*`.
- Commits locales por rol, sin `git push`; el Architect hará el commit de cierre si hace falta.

---

## 5. Criterio de aceptación (`CA-04`, `CA-05`)

- `CA-04`: contratos 0 drift, guardia 4/4, 0 warnings.
- `CA-05`: cookie HttpOnly única (0 token en `localStorage`), visor completo (`A01`/`A02`/`A05`/`M01`/`M02`/`M06`/`B04`) y cuota real sin `403`; ≥ 12 pruebas frontend, `Tester` independiente.

---

## 6. Límites

Prohibido: datos reales; `tests/` desde Tester; `git push`/remoto (G-12); dependencias (G-8); Docker (G-7); LLM reales (G-5); `%TEMP%`; borrar `temporary/` (G-11); tocar `IMP/`/`IMP2/`. Sin cambios de backend salvo contrato ya generado.
