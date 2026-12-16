# IMP21-T02 — Designer: «Datos de la cuenta» en Configuración → Personal

- **Paquete:** `docs/sdd/packages/P-05-IMP21-profile-edit-and-v1-0-1-update.md`
- **Base:** `db64891` · **Riesgo:** 2 · **Fecha:** `2026-12-15`
- **Ámbito exclusivo:** `frontend/src/features/settings/components/PersonalTab.tsx`, `frontend/src/features/auth/AuthProvider.tsx`, `frontend/src/shared/api/{hooks.ts,v1-planned-types.ts}` (si hace falta), `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md`, `reports/implementation/IMP21/IMP21-T02-*` y `reports/implementation/IMP21/evidence/IMP21-T02-*`.
- **No tocar:** `backend/`, `VERSION`, `frontend/package.json`, `pnpm-lock.yaml`, `frontend/src/shared/api/schema.ts`, `tests/unit`, `tests/integration`, `tests/e2e`, `tools/`, `docs/sdd/`, `STATE.md`, `temporary/`, `tests/.tmp/`, `dist-releases/`.

## CA-02 — Formulario «Datos de la cuenta»
- **Precarga:** desde `useAuth().user` (username, display_name, email) en `PersonalTab.tsx`. Si el usuario cambia tras login, sincroniza valores sin pisar lo que se está editando salvo cambio de identidad (`user.id`).
- **Estructura:** nueva sección/formulario **«Datos de la cuenta»** (`Account data` EN) **encima** del formulario «Cambiar contraseña», separada de él, con su propio botón **«Guardar datos»** (`Save details` EN) y estados independientes (`saving`/`success`/`error`), sin interferir con el formulario de contraseña ni con idioma/tema.
  - Campos con labels visibles: **Nombre visible** (`display_name`, obligatorio), **Usuario** (`username`, obligatorio), **Correo electrónico** (`email`, opcional). `data-testid` estables: `account-form`, `account-display-name`, `account-username`, `account-email`, `account-submit`, `account-success`, `account-error`. `autocomplete`: name/username/email; inputs con `aria-invalid`/`aria-describedby` y `role="alert"` para errores.
- **Validación cliente (ES/EN, antes de enviar):**
  - `display_name`: recorta espacios; no vacío; máx 120.
  - `username`: recorta espacios; 3..64; sin espacios; patrón `^[A-Za-z0-9][A-Za-z0-9._-]*$`.
  - `email`: opcional; si no está vacío, formato `^[^@\s]+@[^@\s]+\.[^@\s]+$` y máx 254.
- **Envío:** `PATCH api/v1/auth/me` con `display_name`, `username`, `email` (valores recortados; email vacío se envía como `""` o `null` para borrar). Usa la cookie de sesión existente (`request` / hook nuevo `useUpdateProfile`). Deshabilita el botón mientras guarda (`saving`), limpiar error al reintentar.
- **Respuesta/errores:** si 200, actualizar inmediatamente el usuario en `AuthProvider` (añade `updateUser(user)` o `refreshUser` al contexto y sincroniza la caché de `keys.me` con `queryClient.setQueryData`) para que el **Topbar muestre el nuevo `display_name` al instante sin recargar**; mostrar mensaje de éxito (`role="status"`). Si `ApiError.code === "USERNAME_TAKEN"` → «Ese nombre de usuario ya está en uso.» / «That username is already in use.»; si `EMAIL_TAKEN` → «Ese correo electrónico ya está en uso.» / «That email is already in use.»; `EMPTY_UPDATE`/422 → mensaje de datos inválidos; cualquier otro → error genérico traducido sin `str(exc)`/rutas. Conserva el formulario con los valores para corregir y reintentar.
- **AuthProvider:** exponer `updateUser` (y opcionalmente `refreshUser`) en `AuthContextValue` sin romper `login`/`logout`/`isLoading`; actualizar `user` y `keys.me` en caché. Ajusta mocks de `useAuth` existentes en tests si los hay.

## Pruebas y verificación
- **TDD RED→GREEN** en `tests/frontend/` (nueva `imp21-t02-personal-account.test.tsx`): precarga admin y user; validaciones ES/EN (nombre vacío, usuario corto/con espacio/carácter inválido, email inválido, email vacío permitido); envío `PATCH` con cuerpo recortado y método/ruta; éxito actualiza Topbar/AuthProvider sin recargar (renderiza `Topbar` junto a `PersonalTab` o harness real de `AuthProvider` con `GET auth/me` sintético); `USERNAME_TAKEN` 409 → mensaje específico; `EMAIL_TAKEN`; error genérico; botón deshabilitado guardando; independencia del formulario de contraseña y de idioma/tema.
- Actualiza `tests/frontend/t04-settings.test.tsx` e `imp4-t05-fix-visor.test.tsx` (u otros que rendericen `PersonalTab`) para el nuevo `useAuth`/AuthProvider sin debilitar aserciones.
- `pnpm typecheck`, `pnpm lint`, `pnpm build`, `pnpm test` completos en verde; `check-hygiene.py=0`; `temporary/` y `tests/.tmp/` ausentes.
- **Revisión visual** con `.agents/skills/impeccable/` (si el engine no está disponible, procedimiento manual documentado): Claro/Oscuro, 1366×768, 1440×900 y 360 px, sin overflow horizontal, contraste ≥3:1, sin gradientes; capturas y mediciones `IMP21-T02-*` en `reports/implementation/IMP21/evidence/` con datos 100 % sintéticos (sin rutas del host).
- Actualiza `docs/architecture/04-api-and-component-contract.md` con §23 (contrato `PATCH api/v1/auth/me`, `ProfileUpdate`, formulario «Datos de la cuenta» y refresco inmediato de Topbar).
- Reporte `reports/implementation/IMP21/IMP21-T02-designer.md` con estado, RED/GREEN, suite, capturas/higiene y residuales.

Responde con: estado, archivos, RED/GREEN, suite/estáticos, capturas/higiene y riesgos.
