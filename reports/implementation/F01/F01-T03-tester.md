# F01-T03 — Verificación independiente de Tester

**Estado:** NO-PASSED (bloqueo de cierre por CA-06 pendiente de Auditor POST).
**Alcance:** CA-05 funcional y CA-06 seguridad/evidencia; verificación independiente en SQLite local. No se leyó `.env`, no se inició Docker/servicios, ni se usó red remota o `%TEMP%`.

## Dictamen por criterio

| Criterio | Dictamen | Evidencia |
|---|---|---|
| CA-05 — integración auth/RBAC SQLite | PASSED | Suite completa: 96 passed, 1 skipped, 0 failed; 25 casos/parametrizaciones en `test_auth_rbac.py`. |
| CA-06 — controles, auditorías y cierre de riesgo 3 | NO-PASSED | Checks y dependencias limpios; está pendiente el dictamen independiente POST del Auditor requerido tras la verificación funcional. |

El reporte Tester no sustituye la revisión POST ni acepta riesgos. El archivo Auditor disponible contiene únicamente la revisión PRE con `READY_WITH_CONCERNS`.

## Verificaciones funcionales y estáticas

La suite de integración comprueba autenticación, errores 401/403/409, límite de cuentas, protección del único administrador, revocación y expiración de sesión, origen/CORS, bootstrap con Argon2id, baja lógica que preserva documentos, y rechazo al borrar documentos ajenos. Resultado global `tests/unit` + `tests/integration`: **96 passed, 1 skipped, 0 failed**. El skip es la integración PostgreSQL que corresponde al servicio CI; no se levantó un servicio local.

Ruff y mypy terminaron con 0 errores. `uv audit --locked` halló 0 vulnerabilidades conocidas/estados adversos en 46 paquetes. `pnpm audit --prod` halló 0 vulnerabilidades (incluyendo HIGH/CRITICAL). `check-hygiene.py` reportó 0 hallazgos y P4=0. La salida previa a limpieza fue revisada: 5 hallazgos de patrón que el Developer reporta corregidos; no se debilitó el scanner.

La inspección de rutas, migración de `session_version`, validación de JWT, cookies, DTOs estrictos y autorización coincide con el contrato. No reproduje defectos funcionales en SQLite.

## Evidencias

- `reports/implementation/F01/evidence/F01-T03-tester-run.txt`
- `reports/implementation/F01/evidence/F01-T03-green-final.txt` (evidencia Developer; corroborada por ejecución independiente)
- `reports/implementation/F01/evidence/F01-T03-hygiene-pre-cleanup.txt`
- `reports/implementation/F01/evidence/F01-T03-hygiene.txt`
- `reports/audits/F01/F01-T03-auditor.md` (PRE solamente)

## Riesgos y límites

- Cierre de CA-06 queda bloqueado hasta Auditor POST, incluyendo dictamen posterior al lockfile sobre `uv audit`/`pnpm audit` y revisión de la implementación funcional.
- Existe una recomendación de evaluar rate limiting para exposición fuera de loopback, señalada por Developer; no se acepta ni descarta como riesgo. Debe ser resuelta explícitamente por Auditor/CTO conforme al proceso.
- Una advertencia de deprecación Starlette/httpx no afecta el resultado actual; conviene actualizarla en una tarea de higiene posterior.

**Resultado Tester:** NO-PASSED para cierre de F01-T03 hasta satisfacer CA-06 con Auditor POST. CA-05 queda PASSED.

## Addendum — re-verificación del traslado de bootstrap

Se verificó el delta final: el módulo vive en `backend/app/modules/auth/bootstrap.py`, el script fuera de alcance fue eliminado y el runbook utiliza `python -m app.modules.auth.bootstrap` desde `backend/`. Se ejecutó independientemente la selección `bootstrap or login or logout or me`: **16 passed, 10 deselected, 0 failed**. El entrypoint está probado con stdin/getpass y dependencias de persistencia parcheadas; no usó credenciales reales ni servicios. La evidencia de suite completa anterior sigue vigente: **96 passed, 1 skipped, 0 failed**.

El Auditor añadió revisión POST con dictamen `READY_WITH_CONCERNS`, sin defectos bloqueantes; mantiene el rate limit como recomendación bajo límite loopback, sin aceptación formal de riesgo. No se observan cambios que invaliden CA-05/CA-06.

**Dictamen final Tester: PASSED para F01-T03 (CA-05 y CA-06).** La advertencia Starlette/httpx de deprecación y el concern de rate limit quedan registrados como no bloqueantes, sin etiquetarlos como riesgos aceptados.

## Addendum — re-verificación de scope de documentos y bootstrap

El handler de borrado de documento está en `backend/app/modules/contracts/routes.py`, importado e incluido por `contracts_router` en `main.py`. La ruta pública sigue siendo `/api/v1/documents/{id}`. Bootstrap permanece en `backend/app/modules/auth/bootstrap.py`; los scripts fuera de scope están ausentes.

La ejecución independiente `pytest -k 'document or bootstrap'` dio **4 passed, 22 deselected, 0 failed**. Esto incluye borrado de documento ajeno y bootstrap. No se usaron secretos, `.env` ni servicios. La evidencia de suite completa anterior permanece válida.

**Dictamen final: PASSED**, sin regresión de CA-05/CA-06 por el traslado de scope.
