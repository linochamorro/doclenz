# F04-T02 — Autenticación, equipo, biblioteca/subida y visor con edición

- **Fase:** `F04` · **Depende de:** `F04-T01` · **Rol:** Designer + Developer (apoyo lógica no visual) · **Riesgo:** 2
- **Criterios:** `CA-04`, `CA-05` · **Estado:** `PENDIENTE` (a la espera de `F04-T01 PASSED`)
- **Fecha:** `2026-11-21` · **P4 = 0**

## 1. Objetivo

Implementar, sobre el shell y los tokens de `F04-T01`, todas las vistas de autenticación y ciclo documental inicial:

1. **Login**: formulario usuario/contraseña contra `POST /api/v1/auth/login`; estados normal/carga/error; sesión persistida con el cliente tipado; redirección a la ruta protegida; cierre de sesión vía `POST /api/v1/auth/logout`.
2. **Equipo (solo `admin`)**: listado desde `GET /api/v1/users`, alta con `POST /api/v1/users`, edición con `PATCH /api/v1/users/{id}`, baja lógica con `DELETE`. **Límite máximo 4 cuentas activas** visible en UI (contador «3 de 4»), deshabilitando «Añadir usuario» al reached; bloquear degradar/eliminar al único `admin`.
3. **Biblioteca y subida**: listado paginado `GET /api/v1/documents?profile_id=&page=&page_size=`; selección de perfil; arrastrar/soltar y selector de archivo con validación cliente **≤ 50 MB** y extensiones permitidas; `POST /api/v1/documents` multipart; **barra de cuota** con marca 85 % (alerta ámbar `--color-warning`) y bloqueo 100 % (botón deshabilitado con mensaje i18n).
4. **Visor de documento**: detalle `GET /api/v1/documents/{id}`, páginas y fragmentos, descarga `GET .../download`; edición de **todos** los campos extraídos vía `PATCH .../fields`, con historial visible (quién/cuándo).
5. **RBAC visual**: botón **Eliminar** visible para `admin` siempre y para `user` **solo si** `uploaded_by === currentUser.id` (reforzado en backend por F01).

## 2. Contratos (sin tocar `schema.ts`)

Tipos congelados F01 en `frontend/src/shared/api/schema.ts` (solo lectura): `LoginRequest`, `LoginResponse`, `UserCreate`, `UserUpdate`, `UserResponse`, `PreferencesUpdate`, `ApiError`. DTOs planificados en `frontend/src/shared/api/v1-planned-types.ts` (F04-T01): documentos, perfiles, settings y búsqueda. No inventar rutas fuera del §2 de `P-04`.

## 3. TDD y evidencia

`>= 8 pruebas` en `tests/frontend/` (Vitest + Testing Library), cronología REAL `RED → GREEN → REFACTOR` con salidas en `reports/implementation/F04/evidence/F04-T02-*.txt`. Cubrir: validación 50 MB, cuota 85/100 %, estados vacío/carga/error, límite 4 usuarios, controles solo `admin`, y RBAC de borrado (admin siempre / user solo propio). Sin aserciones de ausencia como `PASSED`.

## 4. Límites

Sin tocar `backend/**`, `tests/unit/**`, `tests/integration/**`, `schema.ts`, `STATE.md`, `tasks.md`, `openapi-v1.json`, `contracts-manifest.json`. Sin Git, Docker, APIs LLM, `%TEMP%`, gradientes ni rutas absolutas en disco. Verificar `pnpm typecheck/lint/test/build/audit` y `check-hygiene.py` en el alcance F04. Reporte propio en `F04-T02-designer.md` (y `F04-T02-developer.md` si hay apoyo de lógica). Tester independiente emite el dictamen.
