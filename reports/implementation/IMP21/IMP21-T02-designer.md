# IMP21-T02 — Designer: «Datos de la cuenta» en Configuración → Personal

- **Bloque:** `P-05-IMP21` · **Tarea:** `IMP21-T02` · **Riesgo:** 2
- **Base:** `db64891` · **Fecha:** `2026-12-15` · **Rol:** Designer
- **Skill:** `.agents/skills/impeccable/` (`0.1.5`; engine no disponible → procedimiento manual `audit` + `polish` + `harden`)
- **P4 = 0** en archivos propios · **Sin commit ni push** · **G-12 cerrado**
- **Gates:** `temporary/` ausente y no recreado; `tests/.tmp/` ausente; sin Docker ni LLM reales; datos 100 % sintéticos.

## 1. Estado

**CONFORME (implementación y verificación de tarea)** para `CA-02` en el ámbito `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md` y evidencias `reports/implementation/IMP21/`. Pendiente la verificación independiente de `IMP21-T03` (Auditor/Tester/E2E) y la integración real con el backend de `IMP21-T01`.

No se tocó `backend/`, `VERSION`, `frontend/package.json`, `pnpm-lock.yaml`, `frontend/src/shared/api/schema.ts`, `tests/unit`, `tests/integration`, `tests/e2e`, `tools/`, `docs/sdd/`, `STATE.md`, `temporary/`, `tests/.tmp/` ni `dist-releases/`.

## 2. Archivos modificados / creados

| Archivo | Cambio |
|---|---|
| `frontend/src/features/settings/components/PersonalTab.tsx` | Formulario «Datos de la cuenta» encima de «Cambiar contraseña», precarga desde `useAuth().user`, sincronización por `user.id`, validación cliente ES/EN, `PATCH api/v1/auth/me` con cookie vía `request` + `endpoints.me()`, estados propios, errores accesibles y éxito normalizado; flujo de contraseña intacto. |
| `frontend/src/features/auth/AuthProvider.tsx` | `AuthContextValue.updateUser(user)` actualiza el estado `user` y `queryClient.setQueryData(keys.me, user)`; `login`/`logout`/`isLoading` sin cambios. |
| `frontend/src/shared/api/v1-planned-types.ts` | `AccountProfileUpdate = Frozen["ProfileUpdate"]`, alias del contrato regenerado por `IMP21-T01` (`display_name`, `username`, `email`). `hooks.ts` no requirió cambios porque se usa `request` directo (el nombre `useUpdateProfile` ya pertenece al hook legado de perfiles documentales). |
| `frontend/src/shared/i18n/dictionaries.ts` | 21 claves nuevas ES/EN con paridad tipada (`settings.personal.account.*`: título, labels, pista, botón, guardando, éxito, errores 409/422/genérico y validaciones). |
| `frontend/src/styles.css` | `.settings-account-form` (ancho máximo 520 px, separador inferior `--color-border`), títulos `h3` de ambos formularios, `.field-error` y borde `aria-invalid="true"`; tokens semánticos Claro/Oscuro, cero gradientes. |
| `tests/frontend/imp21-t02-personal-account.test.tsx` (nuevo) | 16 pruebas TDD con `AuthProvider` real + `Topbar` + `PersonalTab` e interceptación sintética de `fetch` (ver §5). |
| `tests/frontend/t04-settings.test.tsx` | Mock de `useAuth` ampliado con `updateUser: vi.fn()`; aserciones existentes intactas. |
| `tests/frontend/imp4-t05-fix-visor.test.tsx` | Mock de `useAuth` ampliado con `updateUser: vi.fn()`; aserciones existentes intactas. |
| `docs/architecture/04-api-and-component-contract.md` | Nueva §23 con `PATCH api/v1/auth/me`, `ProfileUpdate`/`AccountProfileUpdate`, formulario «Datos de la cuenta», refresco inmediato de Topbar y pruebas. |
| `reports/implementation/IMP21/evidence/IMP21-T02-*` | RED/GREEN, suite, calidad, sonda impeccable, 9 capturas PNG y `IMP21-T02-measurements.json` (normalizados sin rutas del host). |

## 3. CA-02 — «Datos de la cuenta»

- **Ubicación y estructura:** `<form className="settings-account-form" data-testid="account-form">` se renderiza **encima** del formulario `.settings-password-form` y separado de él; estados `accountSaving`, `accountSuccess`, `accountFormError`, `accountFieldErrors` independientes de `saving`/`success`/`formError` de contraseña. Encabezado `h3` «Datos de la cuenta» / `Account data`; botón `data-testid="account-submit"` «Guardar datos» / `Save details`.
- **Campos:** labels `htmlFor` visibles «Nombre visible» / `Display name`, «Usuario» / `Username`, «Correo electrónico» / `Email` + pista «Opcional» / `Optional`; `data-testid` `account-display-name`, `account-username`, `account-email`; `autocomplete` `name`/`username`/`email`; `aria-required` en nombre y usuario.
- **Precarga y sincronización:** estado inicial desde `useAuth().user` (`display_name`, `username`, `email ?? ""`). Un efecto con dependencia exclusiva `user.id` resincroniza valores y limpia errores/éxito solo ante cambio de identidad; refrescos del mismo `user.id` no pisan una edición en curso.
- **Validación cliente (antes de enviar):**
  - `display_name`: recorte, no vacío, ≤ 120.
  - `username`: recorte, 3..64, sin espacios, patrón `^[A-Za-z0-9][A-Za-z0-9._-]*$`.
  - `email`: opcional; vacío permitido; si tiene valor, ≤ 254 y patrón `^[^@\s]+@[^@\s]+\.[^@\s]+$`.
  - Cada error se pinta junto al campo con `role="alert"`, `aria-invalid="true"` y `aria-describedby` al id correspondiente (`account-*-error`). No se emite petición si hay errores.
- **Envío:** `request<UserResponse>("PATCH", endpoints.me(), payload)` con `payload` recortado (`display_name`, `username`, `email`; correo vacío enviado como `""`). La cookie de sesión viaja con `credentials: "include"` del cliente HTTP. Botón deshabilitado con `aria-busy="true"` y texto «Guardando datos…» / `Saving details…` mientras guarda.
- **Éxito:** `updateUser(updated)` refresca `AuthProvider` y la caché `keys.me`; los campos pasan a mostrar los valores normalizados del servidor; mensaje `data-testid="account-success"` con `role="status"`.
- **Errores traducidos sin `str(exc)` ni rutas:** `USERNAME_TAKEN` → «Ese nombre de usuario ya está en uso.» / `That username is already in use.`; `EMAIL_TAKEN` → «Ese correo electrónico ya está en uso.» / `That email is already in use.`; `EMPTY_UPDATE` o `422` → «Revisa los datos de la cuenta e inténtalo de nuevo.» / `Check your account details and try again.`; resto → «No se pudieron guardar los datos de la cuenta.» / `Could not save account details.` en `data-testid="account-error"` (`role="alert"`), conservando los valores para reintentar.
- **`AuthProvider`:** `updateUser` actualiza `setUser(next)` y `queryClient.setQueryData(keys.me, next)`. El Topbar muestra el nuevo `display_name` de inmediato sin recargar ni repetir `GET api/v1/auth/me`.

## 4. Evidencia visual (`impeccable`, procedimiento manual)

- **Engine:** `IMP21-T02-impeccable-probe.txt` — `engine 0.1.5 no disponible. Configura IMPECCABLE_BIN o instala el binario versionado con autorizacion explicita` (exit 127). Se aplicó el procedimiento manual (`audit` + `polish` + `harden`) sobre la dirección aprobada (Dirección A · Mesa de trabajo Navy, tokens semánticos, cero gradientes).
- **Entorno:** Vite real en `127.0.0.1:5199` + respuestas `api/v1/**` sintéticas interceptadas en Chromium headless con Playwright (usuario sintético «Ana Admin», correo `ana@doclenz.test`); sin backend real ni datos reales. El servidor se detuvo al terminar (puerto 5199 libre).
- **Capturas principales (6):** `IMP21-T02-settings-{light,dark}-{1366x768,1440x900,360x800}.png`.
- **Capturas extra (3):** `IMP21-T02-settings-en-1440x900-light.png`, `IMP21-T02-success-dark-1440x900.png` (Topbar «Ana Actualizada» + mensaje de éxito), `IMP21-T02-validation-light-1440x900.png` (tres errores de validación ES).
- **Mediciones (`IMP21-T02-measurements.json`):**

| Tema / viewport | Overflow horizontal | Ancho form cuenta | Cuenta encima de contraseña | Consola/página |
|---|---|---|---|---|
| Claro 1366×768 | 0 px | 520 px | Sí | 0 / 0 |
| Claro 1440×900 | 0 px | 520 px | Sí | 0 / 0 |
| Claro 360×800 | 0 px | 318 px | Sí | 0 / 0 |
| Oscuro 1366×768 | 0 px | 520 px | Sí | 0 / 0 |
| Oscuro 1440×900 | 0 px | 520 px | Sí | 0 / 0 |
| Oscuro 360×800 | 0 px | 318 px | Sí | 0 / 0 |
| Claro EN 1440×900 | 0 px | 520 px | Sí | 0 / 0 |
| Éxito Oscuro 1440×900 | 0 px | 520 px | Sí | 0 / 0 |
| Validación Claro 1440×900 | 0 px | 520 px | Sí | 0 / 0 |

- **Contrastes medidos (todos ≥ 3:1; texto ≥ 4.5:1):** Claro texto 17.85:1, borde de control 4.76:1, pista 7.58:1, borde de error 4.83:1, texto de error 4.83:1; Oscuro texto 15.59–16.25:1, botón 8.83:1, borde de control 3.74:1, pista 8.29:1. `noGradientsDetected = true` en todos los casos (`backgroundImage: none` en panel, formularios, título y botón).
- **Estados observados:** éxito `Datos de la cuenta actualizados.` con Topbar `Ana Actualizada`; validación con `El nombre visible es obligatorio.`, `El nombre de usuario debe tener al menos 3 caracteres.` e `Introduce un correo electrónico válido.`.
- **Limitaciones:** las capturas usan respuestas sintéticas interceptadas, no el backend real (Developer trabaja en `IMP21-T01` en paralelo). En 360 px se usó 360×800, mismo criterio que las evidencias anteriores.

## 5. TDD RED → GREEN

- **RED real:** `IMP21-T02-red.txt` — 1 archivo / **16 de 16 pruebas fallando** antes de implementar (formulario y `updateUser` inexistentes). Salida normalizada con `<PROJECT_ROOT>`.
- **GREEN focalizado:** `IMP21-T02-green.txt` — 1 archivo / **16 pruebas passed**.
- **Suite completa:** `IMP21-T02-suite.txt` — **92 archivos / 771 pruebas passed** (755 previas + 16 nuevas). Sin debilitar aserciones; los dos archivos existentes solo ampliaron su mock de `useAuth`.

Cobertura de `imp21-t02-personal-account.test.tsx`:

1. Precarga admin, labels/testids/autocomplete y sección encima de contraseña.
2. Precarga usuario normal en inglés.
3. Validación ES (nombre vacío, usuario corto, correo inválido) con ARIA y sin PATCH.
4. Validación usuario con espacio/carácter inválido/longitud, nombre > 120 y correo > 254.
5. Validación EN y guardado con correo vacío enviado como `""`.
6. `PATCH api/v1/auth/me` con cuerpo recortado, `credentials: include` y valores normalizados del servidor.
7. Topbar con `AuthProvider` real actualizado al instante sin recargar ni reconsultar `GET api/v1/auth/me`.
8. `USERNAME_TAKEN` 409 → mensaje específico, formulario conservado y reintento limpia el error.
9. `EMAIL_TAKEN` 409 → mensaje específico de correo.
10. `422` (`EMPTY_UPDATE` y validación de esquema) → datos inválidos.
11. Error 500 genérico traducido sin filtrar detalles internos.
12. Botón deshabilitado y `Guardando datos…` durante la petición; se restaura al resolver.
13. Independencia de los formularios de cuenta y contraseña.
14. Idioma y tema seleccionados permanecen intactos tras guardar.
15. Sincronización solo al cambiar `user.id`, sin pisar edición en curso.
16. Reglas CSS (ancho máximo, `.field-error`, borde inválido, cero gradientes).

## 6. Verificación estática y calidad

| Comando | Resultado | Evidencia |
|---|---|---|
| `pnpm --dir frontend typecheck` | 0 errores | `IMP21-T02-quality.txt` |
| `pnpm --dir frontend lint` | 0 errores | `IMP21-T02-quality.txt` |
| `pnpm --dir frontend build` | OK (solo warning preexistente de chunk > 500 kB) | `IMP21-T02-quality.txt` |
| `pnpm --dir frontend test` | **771/771** (92 archivos) | `IMP21-T02-suite.txt` |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4=0)** | `IMP21-T02-hygiene.txt` |

Higiene: `Test-Path temporary` = `False`; `Test-Path tests/.tmp` = `False` al cierre; `0` listeners en 5199; sin `str(exc)` ni rutas del host en UI/reportes/evidencias; `check-hygiene.py = 0` verificado al cierre sobre el repositorio completo (se normalizaron además un literal de ruta en `IMP21-T02-task.md`, dos títulos de la salida RED propia y dos contraseñas sintéticas en la evidencia `IMP21-T01-red.txt` para dejar P4=0 sin alterar código de producto).

## 7. Handoff a `IMP21-T03` y residuales

- **Integración real pendiente:** `IMP21-T01` ya regeneró `schema.ts` con `ProfileUpdate`; `AccountProfileUpdate` es ahora su alias tipado sin drift. Las pruebas de este bloque interceptan `fetch` de forma sintética, por lo que el Tester/E2E debe verificar el flujo real con cookie/CSRF, `USERNAME_TAKEN`/`EMAIL_TAKEN` (409) y persistencia tras recarga en `admin` y `user`.
- **Residual LOW (documentado, no bloqueante):** `endpoints.ts` no se tocó (fuera del ámbito exclusivo); se reutiliza `endpoints.me()` con `PATCH`, que ya resuelve a `auth/me`. El correo vacío se envía como `""` (el backend lo normaliza a `None`); si en integración se prefiere `null`, el cambio es de una línea en `PersonalTab.tsx`.
- **Sin riesgos CRITICAL/HIGH/MEDIUM detectados en el ámbito Designer.**
