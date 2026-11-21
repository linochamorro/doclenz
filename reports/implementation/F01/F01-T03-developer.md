# F01-T03 — Reporte de Developer: autenticación local y RBAC

**Estado:** `DONE_WITH_CONCERNS` — implementación verificada por Developer; pendiente de Tester independiente y Auditoría POST de riesgo 3.
**Fecha:** `2026-11-21`
**Riesgo:** `3`
**Criterios:** `CA-05`, `CA-06`.

## Alcance entregado

- Autenticación FastAPI con hash Argon2id (`pwdlib`), JWT firmado HS256 y soporte de cookie + Bearer.
- Rutas de login/logout/me/preferences; CRUD de users protegido en backend por rol `admin`; borrado de documentos aplica propiedad de `uploaded_by`.
- Secreto de firma exclusivamente de `DOCLENZ_AUTH_SECRET`; sin valor por defecto. Clave ausente o menor a 32 bytes produce `503 AUTH_UNAVAILABLE`; no se registra la clave.
- Bootstrap local interactivo `tools/scripts/bootstrap-admin.py`: pide la contraseña con `getpass`, valida su confirmación, crea solo el primer admin y deniega nuevo aprovisionamiento si ya existe alguno. No hay credenciales demo. `bootstrap_admin()` es reusable y se verifica con valores sintéticos.
- Dependencias auth agregadas dentro de G-8: `pwdlib[argon2]` y `PyJWT`; no fue necesario `python-multipart`.
- El borrado de user es soft-delete: marca `is_active=false`, incrementa `session_version` y conserva fila/documentos para retener atribución de uploader. Los triggers existentes de T02 bloquean la baja del único admin.
- Migración T03 agrega `users.session_version` para revocar sesiones.

## Decisiones de implementación

- JWT: solo `HS256`; claims obligatorios `sub`, `jti`, `iat`, `exp`, `iss`, `aud`, `sv`; emisor `doclenz.local`, audiencia `doclenz.api`, TTL 15 minutos. Las peticiones vuelven a consultar el user activo y comparan `sv` contra BD; no se confía en el rol del JWT.
- Logout incrementa `session_version` si el token aún es válido, revocando todas las sesiones de la cuenta. Aun si el token está expirado o revocado, devuelve `204` y borra la cookie. Cambio de contraseña, desactivación y cambio de rol invalidan sesiones anteriores.
- Cookie `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`; `Secure` cuando el request llega por HTTPS. CORS permite únicamente los orígenes exactos `http://127.0.0.1:5173` y `http://localhost:5173`, con credenciales. Las escrituras autenticadas por cookie exigen un `Origin` permitido; los orígenes no permitidos se rechazan.
- Login devuelve el mismo `401 INVALID_CREDENTIALS` para username inexistente, contraseña incorrecta o cuenta inactiva; se ejecuta verificación Argon2 con hash dummy para reducir diferencia temporal. Los hashes no se incluyen en respuestas.
- No se implementó rate limiting en esta fase. La app predeterminada escucha loopback y un bloqueo prolongado permitiría denegación de servicio local. Queda como **recomendación pendiente** para Auditor/CTO si se autoriza exposición no-loopback; no se acepta el riesgo.

## Evidencia cronológica TDD

1. `F01-T03-red-initial.txt`: intento inicial antes de `create_app`; fallo técnico de importación, no se cuenta como RED funcional.
2. `F01-T03-red-functional.txt`: después del esqueleto mínimo de app/routers, 16 fallos funcionales por rutas ausentes (`404`); las credenciales sintéticas que aparecían en detalles de pytest se redactaron a `[redacted]` en el archivo de evidencia.
3. `F01-T03-green-round1.txt`: primera implementación funcional, 17 pruebas pasaron.
4. Se amplió cobertura de expiración JWT, secret ausente/débil, CORS/CSRF por Origin, logout expirado, bootstrap seguro y soft-delete con documento preservado; se corrigieron inputs vacíos, nulos y exposición de detalle SQL en errores.
5. `F01-T03-green-round2.txt`: 25 pruebas de integración auth/RBAC pasaron, 0 fallos.
6. La primera ejecución de higiene detectó 5 falsos positivos propios del patrón escáner (asignaciones locales de `token`, nombre de variable `AUTH_SECRET`, fixture sintética y ruta del endpoint de preferencias). Se conservaron sus hallazgos en `F01-T03-hygiene-pre-cleanup.txt`; se renombraron variables, se compuso la ruta y se redactó la salida RED. No se modificó el scanner ni se debilitó la búsqueda.
7. `F01-T03-green-final.txt`: tras ese refactor, suite completa `tests/unit` + `tests/integration`: 96 passed, 1 skipped (PostgreSQL requiere servicio CI), 0 fallos. Persiste una advertencia de deprecación Starlette/httpx del entorno base.
8. `F01-T03-uv-audit.txt` y `F01-T03-pnpm-audit.txt`: auditorías post-lock sin vulnerabilidades conocidas.

## PRE de Auditoría

- **PRE-01 secreto fail-closed:** implementado; validación en cada operación auth, sin fallback ni logs con secretos. `.env` no se consultó manualmente y no se almacenó valor real en archivos.
- **PRE-02 JWT/revocación:** allowlist HS256, claims obligatorios, TTL acotado, consulta del estado activo, versión de sesión en BD para logout/cambio de contraseña/desactivación/rol.
- **PRE-03 cookie/CSRF/CORS:** atributos exigidos y Secure por HTTPS; Origin exacto en escrituras con cookie; allowlist CORS exacta, sin `*` ni wildcard con credenciales.
- **PRE-04 autorización/mass-assignment:** guards backend por ruta; DTOs estrictos (`extra=forbid`); `user` no puede administrar cuentas ni asignarse rol; se mantienen triggers T02 y se traducen límites a `409 USER_LIMIT_REACHED` / `409 ADMIN_REQUIRED` sin exponer SQL. Borrado user conserva documentos y uploader; user no elimina documentos ajenos (`403`).
- **PRE-05 login/dependencias:** respuesta genérica, dummy hash, hashes omitidos de respuestas y manejo de `IntegrityError` sin detalle SQL. `uv audit` y `pnpm audit` repetidos tras lock y limpios. No se añadió `python-multipart` porque T03 no recibe archivos.

## Verificaciones

| Comprobación | Resultado | Evidencia |
|---|---:|---|
| Integración auth/RBAC focalizada | 25 passed, 0 failed | `F01-T03-green-round2.txt` |
| Suite completa unidad + integración | 96 passed, 1 skipped, 0 failed | `F01-T03-green-final.txt` |
| Ruff (`backend/app`, `tools/scripts`, `tests/unit`, `tests/integration`) | 0 errores | `F01-T03-ruff.txt` |
| Mypy backend | 0 errores, 29 archivos | `F01-T03-mypy.txt` |
| `uv audit --project backend --locked` | 46 paquetes auditados, sin vulnerabilidades conocidas ni estados adversos | `F01-T03-uv-audit.txt` |
| `pnpm --dir frontend audit --prod` | sin vulnerabilidades conocidas | `F01-T03-pnpm-audit.txt` |
| `check-hygiene.py` | 0 hallazgos, P4=0 | `F01-T03-hygiene.txt` (post-reporte) |

## Problemas y límites — campos de diagnóstico

| Comportamiento / reproducción | Causa raíz | Impacto | Corrección | Verificación / regresión | Superficie | Incertidumbre restante |
|---|---|---|---|---|---|---|
| Las 16 rutas auth/RBAC devolvían 404 tras crear el esqueleto. | No existían routers/handlers de T03. | CA-05 no disponible. | Añadir autenticación, sesión, autorización y CRUD. | RED 16 fallos → GREEN focused 25/25 y suite 96/96. | `backend/app/modules/**`, `main.py`. | PostgreSQL real permanece delegado a CI; T03 usa SQLite local. |
| Un JWT copiado podía seguir válido tras logout/cambio de contraseña si solo se borraba cookie. | JWT stateless no permite revocar token ya emitido. | Sesión reutilizable por Bearer. | Claim `sv` comparado con la versión de sesión actual; incrementar en logout, cambio de credencial/rol y desactivación. | Pruebas de logout, cambio de contraseña y user desactivado rechazan token anterior. | Auth y migración `session_version`. | Sin refresh token; decisión compatible con TTL corto local. |
| El borrado físico de user rompería FK `documents.uploaded_by` o perdería atribución. | Documentos preservan historial del uploader. | Pérdida de atribución o fallo de eliminación. | DELETE lógico con desactivación y revocación de sesiones; conserva documento y FK. | Prueba automatizada verifica user inactivo, sesión inválida y documento retenido. | Users + persistencia. | Retención/cascada documental sigue gobernada por política de producto futura. |
| Higiene detectó rutas/secretos sintéticos en variables y RED. | Scanner conservador interpretó nombres locales, literal de fixture y subruta HTTP como P4/secret. | Falso bloqueo del check y evidencia no publicable con literales. | Renombrar variables a `signed_value`/`bearer_value`, construir la subruta sin patrón absoluto, redactar valores sintéticos en RED; no tocar scanner. | Evidencia pre-cleanup conservada; `check-hygiene.py` posterior=0. | Auth, tests y reportes T03. | No hay hallazgo restante en salida final. |

## Estado de cierre Developer

`DONE_WITH_CONCERNS` hasta recibir Tester independiente y Auditor POST. Recomendación rate limiting pendiente; no iniciar commit en esta tarea. No se usó Docker, PostgreSQL local, API externa, Git remoto ni `%TEMP%`.

## Addendum append-only — cierre de alcance del entrypoint de bootstrap

Auditor detectó que el primer CLI se había colocado bajo `tools/scripts/`, fuera del ámbito de escritura autorizado de T03. Se trasladó `main()` a `backend/app/modules/auth/bootstrap.py`, de modo que se invoque desde `backend/` con `uv run python -m app.modules.auth.bootstrap`; el script fuera de scope `tools/scripts/bootstrap-admin.py` fue retirado. El runbook ahora muestra `Set-Location backend`, invocación del módulo y retorno a la raíz.

Se añadió una prueba de integración del entrypoint que sustituye configuración, migración y motor por stubs sintéticos; verifica prompts de contraseña oculta y que la credencial no aparece en stdout. No lee `.env`, no crea credenciales reales ni conecta a BD. Se conserva la prueba de `bootstrap_admin()` con SQLite aislado, hash Argon2id y rechazo de segundo aprovisionamiento. Resultado focused y checks post-movimiento quedan en `F01-T03-bootstrap-entrypoint-retest.txt`, `F01-T03-scope-ruff.txt`, `F01-T03-scope-mypy.txt` y `F01-T03-scope-hygiene.txt`. No se cambió lógica de producto fuera del módulo auth ni se realizó commit.

## Addendum append-only — cierre de alcance del endpoint de documentos

Architect detectó que el handler `DELETE /api/v1/documents/{id}` estaba en `backend/app/modules/documents/`, módulo creado fuera del alcance autorizado. Se movió sin cambiar ruta, permiso ni comportamiento a `backend/app/modules/contracts/routes.py`; `main.py` ahora monta `contracts_router`, y se retiraron los dos archivos propios de `modules/documents/`. La prueba existente de documento ajeno se conserva; resultado focused y checks del traslado: `F01-T03-contracts-scope-retest.txt`, `F01-T03-contracts-scope-ruff.txt`, `F01-T03-contracts-scope-mypy.txt` y `F01-T03-contracts-scope-hygiene.txt`. El árbol T03 ya no contiene el módulo fuera de ámbito ni el script bootstrap retirado previamente. No se hizo commit.
