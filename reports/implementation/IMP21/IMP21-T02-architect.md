# IMP21-T02 — Cierre del Architect — «Datos de la cuenta» en Configuración → Personal

- **Bloque:** `P-05-IMP21` · **Tarea:** `IMP21-T02` · **Riesgo:** 2
- **Base:** `db64891` · **Commit:** `4014b69` · **Fecha:** `2026-12-15` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **`CA-02`:**
  - `PersonalTab.tsx` incorpora el formulario **«Datos de la cuenta»** (`Account data` EN) **encima** de «Cambiar contraseña», separado de él y con estados independientes (`saving`/`success`/`error`), botón **«Guardar datos»** y `data-testid` estables (`account-form`, `account-display-name`, `account-username`, `account-email`, `account-submit`, `account-success`, `account-error`).
  - Precarga desde `useAuth().user` (sincroniza por `user.id` sin pisar edición en curso). Validación cliente ES/EN alineada al backend: nombre visible obligatorio ≤120, usuario 3..64 sin espacios con el patrón del backend, correo opcional válido ≤254; errores accesibles (`aria-invalid`, `aria-describedby`, `aria-required`, `role="alert"`).
  - Envío `PATCH api/v1/auth/me` con valores recortados y `email=""` para borrar. Mapeo de errores sin fugas: `USERNAME_TAKEN` → «Ese nombre de usuario ya está en uso.» / «That username is already in use.»; `EMAIL_TAKEN` → «Ese correo electrónico ya está en uso.» / «That email is already in use.»; `EMPTY_UPDATE`/422 → datos inválidos; resto → genérico traducido.
  - `AuthProvider` expone `updateUser(user)`: actualiza el estado `user` y `queryClient.setQueryData(keys.me, user)`. Tras guardar, el **Topbar refleja el nuevo `display_name` al instante sin recargar** y la sesión continúa válida.
  - Estilo sobrio con `.settings-account-form`/`.field-error`, tokens semánticos Claro/Oscuro, sin gradientes, contraste texto 15.59–17.85:1 / bordes 3.74–4.83:1 / error 4.83:1 y 0 overflow horizontal en 1366×768, 1440×900 y 360×800.
  - `docs/architecture/04-api-and-component-contract.md` §23 documenta el contrato y la suite.

## TDD y verificación
- RED real 16/16 fallando → GREEN `imp21-t02-personal-account.test.tsx` **16/16**; suite frontend **771/771** (92 archivos); `tsc`, `eslint` y `build` en 0; higiene 0; 9 capturas Claro/Oscuro/EN/éxito/validación en `reports/implementation/IMP21/evidence/`.
- Regresiones `t04-settings` e `imp4-t05-fix-visor` actualizadas ampliando su mock de `useAuth` con `updateUser` sin debilitar aserciones.

## Residuales
- `I01` INFO (Auditor): el reporte Designer menciona 318 px de ancho en una medición a 360×800 mientras el JSON registra 286 px; ambos con overflow 0. Solo narrativa documental, sin impacto funcional.

- Architect: `architect` (OpenCode Harness) · `2026-12-15`
