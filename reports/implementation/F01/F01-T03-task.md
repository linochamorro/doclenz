# F01-T03 — Contrato de tarea: autenticación local y RBAC

**Estado final:** `PASSED — CA-05/CA-06; Auditoría previa y posterior completadas`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `3`  
**Criterios:** `CA-05`, `CA-06` de `P-01-core-contracts.md`.

## Estado de entrada

- F01-T01 `PASSED` y commit local F00/Dominio presentes en `main`.
- F01-T02 `PASSED` por Tester; commit local `6ffae36 feat: add dual persistence adapters`.
- Auditoría T02 posterior `READY_WITH_CONCERNS`; única limitación residual: ejecución real PostgreSQL queda al job CI, sin Docker/servicio local.
- Árbol limpio al abrir T03, `.env` ignorado y sin remoto. G-3/G-4/G-6/G-8 siguen dentro de la autorización F01; G-5/G-7 no autorizados.
- Developer no iniciará hasta que Auditor registre revisión previa en `reports/audits/F01/F01-T03-auditor.md`.

## Alcance de CA-05

1. Autenticación local FastAPI con hashing Argon2id y sesiones JWT; cookie `HttpOnly; SameSite=Lax` y soporte Bearer según OpenAPI/decisión aprobada.
2. Endpoints `/api/v1/auth/*` y `/api/v1/users/*`: login, logout, me, preferencias; CRUD de usuarios solo por `admin`.
3. Enforce persistente de `1 admin + hasta 3 users`, rechazo de quinta cuenta `409 USER_LIMIT_REACHED`, protección contra borrado/desactivación del único admin y autorización `403` para operaciones admin de `user`.
4. Pruebas de integración FastAPI con SQLite real, incluyendo intentos negativos y alcance a documentos ajenos, con mínimo `12` pruebas y `0` fallos. Las reglas de persistencia T02 y el contrato G-1 no se debilitan.

## Alcance de CA-06 / revisión de Auditor

- Revisión previa de amenazas, controles y pruebas antes de implementar, en especial hashing/parámetros Argon2id, creación/rotación/validación del secreto, firma/expiración JWT, cookies, logout/revocación, CORS/CSRF/orígenes y dependencias de auth.
- Revisión posterior tras Tester funcional, con dictamen explícito, incluyendo `uv audit --project backend --locked`, `pnpm --dir frontend audit --prod`, hallazgos `HIGH`/`CRITICAL` y evidencia de ausencia de secretos en archivos/logs. No se etiquetarán riesgos como aceptados sin G-10.

## Restricciones

No APIs LLM, Docker, PostgreSQL local, Git remoto/push, `%TEMP%` ni dependencias pesadas. Dependencias deben estar dentro de G-8 autorizado. Secretos solo placeholders en `.env.example`; valores locales reales nunca en reportes/logs. Archivos en disco usan `<PROJECT_ROOT>` o rutas relativas (P4=0).

## Evidencia requerida para cierre

- Reporte Developer con RED/GREEN/REFACTOR cronológico y salidas preservadas.
- Tester independiente `PASSED` en CA-05 con `≥12` pruebas de integración y `0` fallos.
- Auditor PRE y POST en `reports/audits/F01/F01-T03-auditor.md` sin hallazgos bloqueantes; auditorías actuales de dependencias con dictamen.
- Ruff, mypy, suite relevante, `check-hygiene.py = 0`/P4=0 y teardown sin procesos/puertos propios.
- Reporte Architect, `docs/sdd/tasks.md`, `STATE.md` actualizados y commit local únicamente tras reportes completos.

## Addendum de cierre Architect — 2026-11-21

**Estado final:** `PASSED` — Tester independiente CA-05/CA-06 `PASSED`; Auditor POST `READY_WITH_CONCERNS`.

- Suite completa independiente: `96 passed, 1 skipped, 0 failed`; el skip corresponde a PostgreSQL condicionado a CI. Tras el traslado final del bootstrap, Tester revalidó auth/login/logout/me/bootstrap: `16 passed, 10 deselected, 0 failed`.
- Auditor PRE/POST: `READY_WITH_CONCERNS`. PRE-01..PRE-05 y la desviación de ámbito del bootstrap se cerraron. No se hallaron vulnerabilidades conocidas en `uv audit`/`pnpm audit`; higiene final 0/P4=0.
- Bootstrap CLI permanece dentro del ámbito autorizado (`backend/app/modules/auth/bootstrap.py`, invocado desde `backend/`); `tools/scripts/bootstrap-admin.py` fue eliminado. Runbook y prueba de entrypoint actualizados.
- Concern abierto, no aceptado formalmente: no hay rate limiting; la app mantiene loopback como binding por defecto. Auditor recomienda no exponer fuera de loopback hasta decidir y probar mitigación de intentos.
- No Docker, servicio PostgreSQL, APIs externas, lectura de `.env`, remoto/push ni `%TEMP%`. Árbol validado sin procesos/puertos propios; tras este reporte se verifican higiene y ámbito para commit local autorizado.

### Addendum final de alcance — 2026-11-21

La revisión de alcance detectó que el handler de borrado documental había quedado bajo `backend/app/modules/documents/`, área no autorizada. Se movió a `backend/app/modules/contracts/routes.py`, manteniendo `/api/v1/documents/{document_id}` y la misma autorización por uploader; `main.py` registra `contracts_router`. Los archivos del módulo fuera de scope se eliminaron. Tester revalidó `pytest -k 'document or bootstrap'`: `4 passed, 22 deselected, 0 failed`, higiene posterior 0/P4=0. Auditor confirmó en su addendum POST que no quedan desviaciones.
