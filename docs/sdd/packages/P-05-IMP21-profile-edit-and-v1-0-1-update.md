# Paquete `P-05-IMP21` — Edición de datos de cuenta (nombre, usuario y correo) en Configuración → Personal + Release `v1.0.1` para prueba real de actualización

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-15` · **Base:** `HEAD db64891` (`P-05b-prep` aprobado por CTO, `G-11` completado)  
**Origen:** Prueba manual real de Lino sobre la instalación limpia `v1.0.0` en el disco `C:` (carpeta `DocLenz`).  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Objetivo y criterios de aceptación (`CA-01`..`CA-03`)

| CA | Requisito de Lino | Resultado verificable |
|---|---|---|
| `CA-01` | Editar nombre visible, usuario y correo en `Configuración → Personal` (Backend + Contratos) | `PATCH /api/v1/auth/me` (`current_user`, CSRF `require_cookie_write_origin`, `extra="forbid"`) permite actualizar `display_name`, `username` y `email` (nunca `role` ni `is_active`), valida formato y unicidad (`409 USERNAME_TAKEN` si el usuario ya existe) y devuelve `UserResponse` actualizado sin romper la sesión activa. OpenAPI y tipos TS regenerados (`0` drift, guardia `4/4`). |
| `CA-02` | Formulario «Datos de la cuenta» en `Configuración → Personal` (Frontend + UX) | `PersonalTab.tsx` incorpora la sección «Datos de la cuenta» con campos **Nombre visible**, **Usuario** y **Correo electrónico** (opcional), validaciones claras ES/EN (incluido `USERNAME_TAKEN`), refresco inmediato del usuario en `AuthProvider`/Topbar al guardar, Claro/Oscuro y 360 px sin overflow. Funciona tanto para `admin` como para `user`. |
| `CA-03` | Subida de versión a `1.0.1` y generación real de `doclenz-update-v1.0.1.zip` | `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` y `frontend/package.json` actualizados a `1.0.1`. `build-release.py --version 1.0.1` genera en `dist-releases/` (no versionado) `doclenz-update-v1.0.1.zip` (y `doclenz-installer-v1.0.1.zip`) con `manifest.json` + SHA-256 reales y `0` archivos prohibidos, listo para que Lino pruebe en vivo la actualización `v1.0.0 → v1.0.1` sobre su instalación limpia del disco `C:` (carpeta `DocLenz`). |

---

## 2. Especificación técnica

### `CA-01` — `PATCH /api/v1/auth/me`
- **Esquema (`backend/app/modules/auth/schemas.py`):**
  - Nuevo modelo `ProfileUpdate` con `model_config = ConfigDict(extra="forbid")`:
    - `display_name: str | None = Field(default=None, min_length=1, max_length=120)` (normalizado `.strip()`, rechaza solo espacios).
    - `username: str | None = Field(default=None, min_length=3, max_length=64)` (mismas reglas de formato/normalización que `UserCreate`: sin espacios, caracteres válidos).
    - `email: str | None = Field(default=None, max_length=254)` (cadena vacía `""` se normaliza a `None` para permitir borrar el correo; si no es vacío, validar formato básico de correo).
  - Si el payload llega vacío (sin campos enviados) → `422 EMPTY_UPDATE`.
  - **Seguridad:** `extra="forbid"` impide elevar privilegios (`role`, `is_active`, `password_hash`, `session_version` rechazados con `422`).
- **Ruta (`backend/app/modules/auth/routes.py`):**
  - `@router.patch("/me", response_model=UserResponse)` (`operation_id` único).
  - Exige `current_user` y `require_cookie_write_origin`.
  - Si cambia `username` y ya existe otro usuario con ese `username` (case-insensitive o restricción `UNIQUE` de BD), capturar `IntegrityError` / pre-check → `409 {"code": "USERNAME_TAKEN"}` sin filtrar datos de terceros.
  - Guardar y devolver `UserResponse`. El `sub` del JWT es `user.id`, por lo que la sesión sigue válida sin desloguear al usuario.
- **Contratos:** regenerar `contracts/openapi.json` y tipos TS del frontend (`0` drift, guardia `4/4`).

### `CA-02` — Sección «Datos de la cuenta» en `PersonalTab.tsx`
- En `frontend/src/features/settings/components/PersonalTab.tsx`:
  - Precargar `displayName`, `username` y `email` desde el usuario autenticado (`useAuth()`).
  - Formulario accesible **«Datos de la cuenta»** (separado del formulario «Cambiar contraseña», con su propio botón **«Guardar datos»**, estados `saving`/`success`/`error` independientes).
  - Validación en cliente antes de enviar:
    - `display_name` obligatorio (no vacío tras `trim()`).
    - `username` obligatorio (sin espacios, ≥ 3 caracteres).
    - `email` opcional; si se escribe, formato válido de correo.
  - Manejo de error del servidor: si devuelve `USERNAME_TAKEN` (`409`), mostrar mensaje específico ES/EN («Ese nombre de usuario ya está en uso.» / «That username is already in use.»).
  - Tras guardar con éxito: actualizar el estado de usuario en `AuthProvider` (refetch/setUser) para que el Topbar muestre el nuevo `display_name` de inmediato sin recargar la página.
  - Estilo coherente con `PersonalTab` / `.agents/skills/impeccable/`, Claro/Oscuro y 360 px sin overflow.

### `CA-03` — Versión `1.0.1` y generación del paquete de actualización real
- Actualizar a `1.0.1`:
  - `VERSION` → `1.0.1`
  - `backend/pyproject.toml` → `version = "1.0.1"` + sincronizar `backend/uv.lock` (`uv lock --check` en 0)
  - `frontend/package.json` → `"version": "1.0.1"`
- Ejecutar `uv run --project backend python tools/scripts/build-release.py --version 1.0.1` generando en `dist-releases/` (no versionado):
  - `dist-releases/doclenz-update-v1.0.1.zip`
  - `dist-releases/doclenz-installer-v1.0.1.zip`
- Verificar que `doclenz-update-v1.0.1.zip` tiene `VERSION=1.0.1`, `manifest.json` con `"version": "1.0.1"` y SHA-256 válidos, y `0` archivos prohibidos (`data/`, `.env`, `.backups/`, `tests/`, `reports/`, `*.db`, `Generar-Release.bat`).

---

## 3. Plan de tareas (`IMP21-T01`..`IMP21-T03`)

1. **`IMP21-T01` (Developer — Backend + Contratos + Versión `1.0.1`):**
   - `PATCH /api/v1/auth/me` + `ProfileUpdate` (`extra="forbid"`) + tests TDD (admin y user editan nombre/usuario/correo, vaciar correo, `409 USERNAME_TAKEN`, rechazo de `role`/`is_active` con `422`, CSRF sin `Origin` `403`, sesión intacta tras cambiar `username`).
   - Bump limpio a `1.0.1` (`VERSION`, `pyproject.toml`, `uv.lock`, `frontend/package.json`) y regeneración de OpenAPI/TS (`0` drift, guardia `4/4`).
2. **`IMP21-T02` (Designer + Developer — Frontend `PersonalTab.tsx`):**
   - Formulario «Datos de la cuenta» en `PersonalTab.tsx` + refresco inmediato de `AuthProvider`/Topbar + traducciones ES/EN + pruebas unitarias/integración frontend.
3. **`IMP21-T03` (Auditor + Tester independientes + Gate E2E + Paquete `v1.0.1` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP21/IMP21-auditor.md`): 0 CRITICAL/HIGH/MEDIUM (seguridad de `PATCH api/v1/auth/me`, no escalada de privilegios, CSRF, integridad del ZIP `v1.0.1`).
   - Tester independiente con Playwright CLI real (0 muletas): `CA-01`..`CA-03` en vivo (incluyendo actualización real simulada `1.0.0 → 1.0.1` y edición de perfil en `admin` y `user` verificando persistencia y Topbar) + Gate E2E Human-Like 100 % `PASSED`.
   - Generar `dist-releases/doclenz-update-v1.0.1.zip` y `dist-releases/doclenz-installer-v1.0.1.zip`, reportar ruta/tamaño/SHA-256 y guía corta para la prueba de Lino en `reports/verification/P05-IMP21-architect.md`.

---

## 4. Restricciones y gates obligatorios

- **`temporary/` permanece ausente (`Test-Path temporary == False`, `G-11` ya completado).**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners al cierre, `dist-releases/` no versionado.
