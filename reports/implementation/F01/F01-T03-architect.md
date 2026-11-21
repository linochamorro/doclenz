# F01-T03 — Cierre Architect

**Estado:** `PASSED` — CA-05 y CA-06.  
**Fecha:** `2026-11-21`  
**Riesgo:** `3`  
**Auditoría POST:** `READY_WITH_CONCERNS`.

## Verificación consolidada

- **Tester independiente:** CA-05 y CA-06 `PASSED`. Suite global: `96 passed, 1 skipped, 0 failed`; skip de integración PostgreSQL por requerir CI. Tras el traslado de bootstrap a su ámbito autorizado, revalidación focalizada de auth/bootstrap: `16 passed, 10 deselected, 0 failed`. Ruff, mypy y `check-hygiene.py` en 0; P4=0.
- **Developer:** Argon2id, JWT HS256 de 15 minutos con claims exigidos y revocación por `session_version`, cookie `HttpOnly; SameSite=Lax` + Bearer, CORS/orígenes exactos, guards server-side RBAC, gestión de usuarios con baja lógica, bootstrap inicial interactivo y runbook. TDD RED funcional de 16 endpoints ausentes, GREEN focalizado de 25 pruebas y suite completa. Evidencia inicial de higiene conserva 5 falsos positivos; refactor posterior deja 0 sin cambiar el scanner.
- **Auditor PRE/POST:** `READY_WITH_CONCERNS`. PRE-01..05 cerrados en POST; se corrigió el scope issue del bootstrap y Auditor verificó que el script ya no existe en `tools/scripts/`. `uv audit` (47 resueltos, 0 vulnerabilidades conocidas en 46) y `pnpm audit --prod` (0) limpios; sin advisories HIGH/CRITICAL pendientes de dictamen.
- **Architect:** inspección final de alcance, P4 y reportes. No se leyó `.env`, ni se usó Docker, PostgreSQL local, API externa, Git remoto/push o `%TEMP%`; no quedan procesos/puertos propios. T02 y F00 permanecen en commits locales de `main`.

## Concern abierto del Auditor

No hay rate limiting para el login. Auditor clasifica esto como concern de baja probabilidad mientras el servicio escuche en `127.0.0.1`, y recomienda añadir protección con pruebas antes de cualquier exposición fuera de loopback. No se marca como `RIESGO ACEPTADO` ni se invoca G-10; el acceso no-loopback permanece fuera de la configuración autorizada.

## Cierre y siguiente paso

Developer, Tester y Auditor PRE/POST (incluido addendum de alcance final) están completos; este reporte y las evidencias están actualizados. Con higiene `0`/P4=`0`, G-6 permite el commit local. Después se abre `F01-T04`; riesgo 3 requiere Auditoría PRE antes de Developer.

## Addendum Architect — corrección final del ámbito documental

En una inspección previa al commit se detectó un segundo archivo propio fuera del ámbito de T03 (`backend/app/modules/documents/routes.py`). El endpoint existente de borrado de documentos se movió a `backend/app/modules/contracts/routes.py`, que sí está autorizado, conservando ruta y semántica; `main.py` monta `contracts_router` y el módulo `documents` se eliminó. Tester revalidó propiedad y bootstrap: `4 passed, 22 deselected, 0 failed`, sin regresión; higiene posterior a reporte `0`/P4=`0`. Auditor confirmó en su addendum POST que no quedan desviaciones de scope. El concern de rate limiting previo permanece sin aceptación formal: loopback es el único binding habilitado.
