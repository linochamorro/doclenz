# IMP5-T04 — Developer: fix del login fallido (`DEV-IMP5-T04-01`, S04)

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T04` (fix autorizado por el Architect)
- **Rol:** `Developer` · **Base:** `HEAD 52a477b` · **Fecha:** `2026-12-01`
- **Estado:** `DONE` — el 401 del POST de login conserva el mensaje en pantalla.
- **Datos:** 100 % sintéticos · Sin backend · Sin dependencias · Sin `git push`.

---

## 1. Causa raíz

`AuthProvider.login()` activaba `setIsLoading(true)` al iniciar el envío. `LoginRoute` usa `isLoading` para no pintar el formulario mientras se resuelve la cookie inicial, así que al enviar el formulario pintaba `Cargando.` y desmontaba `LoginView`. Al responder el `401`, `login()` hacía `setIsLoading(false)` y `LoginView` se remontaba con `errorKey = null`: el mensaje de credenciales se perdía.

`isLoading` debe representar **solo** la primera resolución de `<API>/auth/me`, no el envío del formulario (que ya tiene su `submitting` local).

---

## 2. Cambio

`frontend/src/features/auth/AuthProvider.tsx` (`login`):

- Eliminados `setIsLoading(true)` y el `setIsLoading(false)` del `catch`.
- En éxito se mantiene el POST, el refresco de `keys.me` y la actualización de `user` (lectura del caché tras el refresco para que `LoginRoute` navegue sin estado de carga global).
- En fallo no se toca `user` ni `isLoading`: la excepción se propaga y `LoginView` conserva su `submitting` y su `errorKey`.

Sin cambios en `LoginView`, `LoginRoute`, `RequireAuth` ni backend.

---

## 3. Prueba de regresión

Nuevo `tests/frontend/imp5-t04-login-error.test.tsx` (2 pruebas, `App` real + `fetch` simulado):

1. **Fallido:** `auth/me` 401 y POST de login 401 → el `alert` con «Usuario o contraseña incorrectos.» sigue visible, el formulario conserva lo escrito, el botón vuelve a estar activo y la ruta permanece en `/login`; no aparece `Cargando.`.
2. **Correcto:** POST 200 y `auth/me` con usuario → navega a `/` y se monta la navegación autenticada.

### RED → GREEN

- **RED:** 1 failed / 1 passed. `TestingLibraryElementError: Unable to find role="alert"` (el spinner desmontaba la vista). Evidencia: `evidence/IMP5-T04-dev-login-fix-red.txt`.
- **GREEN:** 2/2 passed. Evidencia: `evidence/IMP5-T04-dev-login-fix-focused.txt`.

---

## 4. Verificación

| Comprobación | Comando | Resultado |
|---|---|---|
| Suite frontend completa | `cd frontend; pnpm test -- --run` | **296 passed, 0 failed** (38 archivos) |
| Focalizada | `cd frontend; pnpm test -- --run ../tests/frontend/imp5-t04-login-error.test.tsx` | **2 passed** |
| Typecheck | `cd frontend; pnpm run typecheck` | 0 |
| Lint | `cd frontend; pnpm run lint` | 0 |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP5-T04-dev-login-fix-red.txt`, `IMP5-T04-dev-login-fix-focused.txt`, `IMP5-T04-dev-login-fix-suite.txt`, `IMP5-T04-dev-login-fix-static.txt`.

---

## 5. Archivos

- `frontend/src/features/auth/AuthProvider.tsx` (fix).
- `tests/frontend/imp5-t04-login-error.test.tsx` (nuevo).
- Este reporte + evidencias `IMP5-T04-dev-login-fix-*`.

No se tocó `tests/e2e/`, `backend/`, `STATE.md` ni `docs/sdd/tasks.md`; el Developer de T04 re-ejecutará el Gate E2E.

---

## 6. Riesgos

- **Navegación tras login:** se conserva el refresco de `me` y se sincroniza `user` desde el caché antes de resolver; la prueba 2 cubre la navegación real a `/`.
- **Fallback de `me`:** si el POST funciona pero el refresco falla, `login()` resuelve sin usuario y `LoginRoute` no navega; el siguiente arranque resolvería la cookie. No se silencia.
