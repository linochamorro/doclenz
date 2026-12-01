# IMP5-T02 — Cierre del Architect — Contratos, cookie HttpOnly, visor y cuota

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T02` · **Riesgo:** 2
- **Rol:** Architect (coordinación y cierre; sin implementar producto ni sustituir al Tester)
- **HEAD:** `550bc3c` (base `1487c58`) · **Fecha:** `2026-11-28` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-04`, `CA-05`)

---

## 1. Resultado

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-04` | Contratos OpenAPI/TS sin drift, guardia 4/4, 0 `operation_id` duplicado | **PASSED** |
| `CA-05` | Cookie `HttpOnly` única en frontend + Visor `A01/A02/A05/M01/M02/M06/B04` + cuota real sin `403` (≥ 12 pruebas) | **PASSED** (20 pruebas nuevas + 23 checks en vivo) |

- Frontend: **258/258** en 34 archivos; `typecheck`/`lint`/`build` en 0.
- Contratos: `--check = 0`, guardia SHA-256 **4/4**, 26 paths / 32 operaciones / 32 `operationId` únicos, 0 warnings.
- Verificación en vivo (Playwright real, 0 mocks): **23/23 checks** — cookie sin token en `localStorage`, F5 mantiene sesión, logout revoca; auto-carga `naturalWidth 1190`; `?page=2` con SHA distinto; pestañas separadas; cita `?page=2&chunk=0` con resaltado; Cancelar y cambio entre documentos correctos; cuota `admin`/`user` 200 sin `403`.
- `check-hygiene = 0`; teardown 0 listeners 8000/5173, 0 procesos propios, `temporary/` intacto, `IMP/`/`IMP2/` sin tocar, 0 push.

---

## 2. Implementación

1. **Cookie `HttpOnly` única (`D07/D09`):** `fetch`/XHR con `credentials`/`withCredentials`; eliminados `access_token`, `SESSION_KEY` y `Authorization` del navegador; `AuthProvider` resuelve siempre `<API>/auth/me`; logout revoca cookie y limpia estado.
2. **Visor:** auto-carga con `AbortController`, `?page=` real, pestañas excluyentes, cita con `chunk_index` del DTO y resaltado, Cancelar resetea desde `source`, reset completo por `documentId`.
3. **Cuota:** `useQuota()` para `admin` y `user`; `LibraryView` y `SystemTab` con cuota real; `user` ya no llama `settings/system`.
4. **Contratos/tipos:** `chunk_index` en `SearchResult`/`Citation`; `QuotaResponse`; `documentPreview(id, page)`.

---

## 3. Observaciones no bloqueantes

- `LoginRoute` no considera `isLoading`: parpadeo cosmético del formulario con cookie válida; se corregirá en T03 (App.tsx/Designer).
- Redondeo UI de cuota (0.8 MB → «1 MB»); aceptable.
- `access_token` permanece solo en el cuerpo de login (T01) y el frontend lo ignora; no se persiste.
- `DocumentDetail` usa un tipo local opcional para `chunks`; conviene declararlo en `v1-planned-types.ts` en T03.

---

## 4. Handoff

`IMP5-T03` parte de `550bc3c`: lote `as_draft`/recarga real/errores, Biblioteca con filtro servidor, Equipo, Settings, Evals/i18n, móvil, Perfiles y diferidos. Se ejecutará en dos fases (Developer y Designer) para evitar conflictos en `dictionaries.ts`.

- Architect: `architect` (OpenCode Harness) · `2026-11-28`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · `temporary/` intacto
