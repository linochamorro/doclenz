# F01-T03 — Auditoría previa (riesgo 3)

**Estado:** `READY_WITH_CONCERNS` — Developer puede iniciar con las condiciones de diseño y pruebas abajo; todos deben revisarse de nuevo después del veredicto funcional.  
**Fecha:** `2026-11-21`  
**Fase de revisión:** PRE, antes de implementar auth/RBAC.  
**Skills:** `security-audit` y lentes `Identidad y sesión`, `Autorización y aislamiento`, `Secretos y criptografía`, `APIs e integraciones`, `Dependencias y configuración`.  
**Cobertura Git:** `HEAD` y árbol actual; no se inspeccionaron todos los refs ni el historial completo.

## Activos, actores y límites

- Activos: hashes de contraseñas, credenciales de firma JWT, sesiones activas, documentos del equipo y controles de privilegio `admin`/`user`.
- Actores: una instalación local, 1 `admin` y hasta 3 `users`; los usuarios comparten documentos y los permisos deben imponerse en el servidor.
- Fuentes: contrato `F01-T03-task.md`, paquete P-01, `docs/sdd/spec.md`, arquitectura API `04-api-and-component-contract.md`, modelo T02 `03-data-model-and-storage-contract.md`, `backend/app/core/config.py`, `.env.example`, `backend/pyproject.toml` y workflow CI.
- No existe aún implementación de los módulos `auth`/`users`; esta es revisión de amenazas y condiciones de diseño, no validación funcional. No leí `.env`, no instalé dependencias, no inicié servicios ni usé Docker/APIs.
- Baseline actual: `uv audit --project backend --locked` resolvió 41 paquetes y no encontró vulnerabilidades conocidas en 40; `pnpm --dir frontend audit --prod` reportó cero. **Estos resultados no cubren futuras dependencias de auth:** el `pyproject.toml`/lock actual aún no incluye `pwdlib[argon2]` ni `PyJWT`; repetir ambas auditorías tras el cambio de lock.

## Hallazgos / condiciones de diseño

### AUD-F01-T03-PRE-01 — Secreto JWT ausente del modelo de configuración y sin política fail-closed

- **Activo:** integridad de todas las sesiones autenticadas y datos locales accesibles por API.
- **Escenario:** código de auth obtiene una clave vacía, constante o derivada de un default si falta `.env`; un atacante que conozca el valor falsifica tokens. Rotación accidental o longitud débil también permite compromiso.
- **Evidencia:** `CORROBORATED`. `.env.example` contiene `DOCLENZ_AUTH_SECRET=` vacío; `backend/app/core/config.py` no define aún `auth_secret`. P-01 exige `DOCLENZ_AUTH_SECRET` solo como placeholder y prohíbe claves reales en archivos/reportes.
- **Reproducción segura:** inspección estática de configuración y plantilla; no se leyó `.env` ni se imprimieron secretos.
- **Impacto:** compromiso de sesión y acceso a documentos/capacidades admin. **Probabilidad:** media si se implementa una clave de desarrollo fija o se acepta el vacío. **Confianza:** alta.
- **Cobertura:** `SUFFICIENT` para confirmar que la base actual aún no define el control; sin auth runtime que probar.
- **Resultado esperado:** secreto tomado solo de variable de entorno/local `.env`, representado como secreto en settings, nunca logueado; startup/auth debe fallar cerrado ante vacío o longitud insuficiente, sin fallback hardcodeado. Instrucción de generación segura en runbook sin registrar el valor.
- **Recomendación:** `REMEDIATE` durante T03; testear ausencia/valor débil y redacción de logs. Guardar el valor solo en `.env` ignorado.

### AUD-F01-T03-PRE-02 — Semántica de JWT, expiración y revocación de logout no definida

- **Activo:** autenticidad y ciclo de vida de sesiones, incluidas credenciales Bearer emitidas para pruebas/API.
- **Escenario:** aceptar algoritmo controlado por token, validar firma sin `exp`/claims, usar el mismo token indefinidamente o solo borrar la cookie al logout dejando válido el Bearer copiado. Tokens viejos podrían permanecer válidos después de logout, cambio de contraseña o desactivación de usuario.
- **Evidencia:** `CORROBORATED`. La superficie API enumera login/logout/me y la tarea exige cookie JWT más Bearer, pero no especifica algoritmo allowlist, claims (`sub`, `exp`, `iat`, `iss`/`aud`), duración, `jti`/revocación ni efecto de logout sobre tokens emitidos. La tabla `users` T02 no tiene campo de versión de sesión/revocación.
- **Reproducción segura:** revisión documental; no se emiten tokens durante la revisión PRE.
- **Impacto:** reutilización de credenciales y persistencia de acceso tras logout/gestión de cuenta. **Probabilidad:** media si se usa JWT stateless sin expiración/revocación. **Confianza:** alta.
- **Cobertura:** `LIMITED`; no hay implementación que inspeccionar.
- **Resultado esperado:** fijar explícitamente algoritmo de firma (allowlist HS256 u opción aprobada), verificar firma y `exp` en toda petición con claims de identidad y audiencia/emisor según despliegue; TTL acotado y validado. Logout invalida realmente tokens emitidos (por `jti`/sesión revocable o versión de token), y cambio de contraseña/desactivación invalida sesiones previas. Rechazar `alg=none`, tokens expirados, firma/claims/audiencia incorrectos y token revocado.
- **Recomendación:** `REMEDIATE` en diseño/implementación T03. No es necesario añadir refresh token si la sesión local puede usar TTL acotado y revocación simple.

### AUD-F01-T03-PRE-03 — Cookie autenticada requiere defensa CSRF y CORS de origen exacto

- **Activo:** operaciones mutables de usuarios, preferencias, contraseñas y futuras rutas admin.
- **Escenario:** el navegador envía automáticamente la cookie HttpOnly en una petición iniciada desde un origen no confiable; `SameSite=Lax` no reemplaza validación de origen para escenarios same-site/loopback. Un CORS permisivo con credenciales podría además exponer respuestas.
- **Evidencia:** `CORROBORATED`. Arquitectura exige cookie `HttpOnly; SameSite=Lax`; el API FastAPI actual no define middleware CORS y el contrato no define lista de orígenes, validación `Origin`/CSRF ni comportamiento de métodos mutables. Frontend dev y API usan distintos puertos aunque loopback.
- **Reproducción segura:** inspección de arquitectura/configuración actual; todavía no existe ruta autenticada ni CORS implementado.
- **Impacto:** acciones autenticadas forjadas o lectura cross-origin si se combinan credenciales y allowlist amplia. **Probabilidad:** media para una app local abierta en navegador; depende del origen que sirva el frontend. **Confianza:** media-alta.
- **Cobertura:** `LIMITED`; requiere revisar middleware/rutas tras implementación.
- **Resultado esperado:** permitir solo los orígenes locales necesarios exactos; nunca `*` con credenciales. Para métodos mutables autenticados por cookie, validar `Origin` (y CSRF token si el diseño lo necesita); Bearer explícito no debe inducir uso de cookie como fallback inseguro. Cookie `HttpOnly`, `SameSite=Lax`, ruta acotada y `Secure` cuando se use HTTPS; no guardar tokens en localStorage. Mantener escucha loopback por defecto.
- **Recomendación:** `REMEDIATE` y agregar pruebas negativas con origen no permitido, cookie ausente y Bearer inválido. Documentar explícitamente la excepción de HTTP solo loopback si `Secure` depende del entorno local.

### AUD-F01-T03-PRE-04 — El límite admin/user requiere autorización backend y pruebas de no escalación

- **Activo:** administración de cuentas, credenciales y control de integridad de equipo.
- **Escenario:** un `user` invoca directamente un endpoint admin, cambia `role`/`is_active` mediante mass assignment, o una sesión antigua de usuario desactivado continúa autorizando; el frontend oculta botones pero el backend no deniega.
- **Evidencia:** `CORROBORATED`. La arquitectura exige `users` CRUD solo admin, máx. 4 cuentas y bloquea eliminación del único admin; T02 tiene triggers SQLite/Postgres para límites. El módulo auth/users no existe todavía. El modelo admite `role`/`is_active`; por ello los endpoints deben excluirlos de esquemas editables por `user`.
- **Reproducción segura:** no aplica antes de que existan rutas; los controles de T02 están revisados documentalmente, no se duplicaron ejecuciones de Tester.
- **Impacto:** escalación a admin o pérdida de control de la instalación. **Probabilidad:** media sin guards por ruta o ante desactivación sin revocar sesión. **Confianza:** alta.
- **Cobertura:** `SUFFICIENT` para requisito contractualmente claro; funcionalidad aún no implementada.
- **Resultado esperado:** dependencia de autenticación y autorización de servidor en cada endpoint; denegación por defecto; `user` no puede listar/crear/editar/eliminar cuentas ni mutar campos de rol; traducir la violación de límite persistente a `409 USER_LIMIT_REACHED` sin exponer SQL; conservar los triggers T02 como autoridad final; bloquear eliminación/desactivación del único admin. Tests de integración negativos (401 sin sesión, 403 por rol, 409 quinto usuario, admin único protegido), incluyendo requests directos sin UI.
- **Recomendación:** `REMEDIATE` y verificar ≥12 pruebas integración exigidas por CA-05; añadir cambios `role`/estado y sesión desactivada a negativos.

### AUD-F01-T03-PRE-05 — Dependencias y configuración de login requieren controles posteriores al lockfile

- **Activo:** resistencia de credenciales y cadena de suministro de auth.
- **Escenario:** una versión nueva de hash/JWT introduce advisory HIGH/CRITICAL o el login filtra existencia de cuentas, hashes o detalles internos; auditoría base pre-cambio parece cubrir dependencias que todavía no están instaladas.
- **Evidencia:** `REPRODUCED` para alcance de lockfile por las auditorías actuales limpias; `CORROBORATED` para auth deps ausentes del lock actual. No hay todavía endpoint/log de login que permita reproducir filtración.
- **Reproducción segura:** correr `uv audit --project backend --locked` y `pnpm --dir frontend audit --prod`; revisar lock actualizado antes de revisión POST. No se instalaron paquetes durante esta PRE.
- **Impacto:** explotación de una dependencia de autenticación o enumeración/brute force de cuentas. **Probabilidad:** baja-media. **Confianza:** media.
- **Cobertura:** `LIMITED`, baseline de dependencias sin versiones finales de auth.
- **Resultado esperado:** incorporar solo G-8 permitido (`pwdlib[argon2]`, `pyjwt`); repetir auditorías. Respuesta de login genérica para usuario inexistente/clave incorrecta, nunca retornar/registrar hash, contraseña, JWT ni cookie; no incluir secretos en excepciones. Evaluar limitación/delay de intentos local evitando bloqueo permanente que permita DoS.
- **Recomendación:** `REMEDIATE` tras lockfile y confirmar antes del cierre POST. No hay vulnerabilidad conocida identificada en el baseline actual.

## Controles ya presentes y DoR de T03

- Escucha local predeterminada `127.0.0.1` en settings; mantener loopback por defecto y no ampliar a interfaces LAN sin autorización/decisión explícita.
- `.env.example` no contiene valor real de secreto; el secreto permanece solo en `.env` local ignorado. No leer `.env`.
- T02 persiste `password_hash`, `role`, `is_active`, límite cuatro usuarios y único admin; usar esa capa y traducir errores a códigos API estables.
- No registrar tokens, cabeceras `Authorization`, cookie, cuerpos de contraseña ni hash. No devolver credenciales en create/update.
- No cambiar SDD/gates ni añadir dependencias fuera de G-8. Auditoría PRE no ejecuta auth ni sustituye Tester.

## Dictamen PRE

`READY_WITH_CONCERNS` para iniciar implementación. Las cinco condiciones descritas son requisitos de seguridad/DoR para el diseño de T03, no afirmaciones de controles implementados. El Developer debe registrar las decisiones de configuración dentro del task/reporte, escribir pruebas negativas RED antes de código y conservar salidas. La revisión POST repetirá seguridad y auditorías con el estado funcional real. No se emite `RIESGO ACEPTADO`.

## Revisión POST — implementación y re-verificación funcional

**Fecha:** `2026-11-21`  
**Fase de revisión:** POST, tras implementación y re-verificación de Tester.  
**Dictamen:** `READY_WITH_CONCERNS` — los controles principales de autenticación, autorización, sesión y dependencias revisados están implementados; se mantiene como riesgo abierto de baja prioridad la ausencia de rate limit, con uso local loopback como límite operativo. No se emite `RIESGO ACEPTADO`.

### Cobertura y evidencia

- Revisé el estado final de `backend/app/modules/auth/{bootstrap,routes,schemas,security}.py`, `backend/app/modules/users/routes.py`, `backend/app/core/{config,dependencies}.py`, `backend/app/main.py`, el modelo/migración y el runbook. Revisé además los reportes de Developer y Tester. La re-verificación reportada por Tester ejecutó 96 pruebas pasadas y 1 omitida, 0 fallidas; CA-05 está `PASSED`. No repetí ni sustituyo esa suite independiente.
- Las decisiones PRE-01..05 se corroboran contra el código y pruebas/reportes disponibles. `auth_signing_key` falla cerrado cuando falta el secreto o tiene menos de 32 bytes UTF-8; el campo usa `SecretStr` y no hay fallback predeterminado. El bootstrap solicita credenciales interactivamente con `getpass`, valida confirmación/longitud y no imprime contraseña ni secreto.
- JWT se emite con `HS256`, `sub`, `jti`, `iat`, `exp` de 15 minutos, `iss`, `aud` y versión de sesión. La verificación fija el algoritmo y exige claims; compara versión/estado del usuario en DB. Logout incrementa la versión de sesión, y los cambios de contraseña, estado y rol revocan sesiones previas. `Authorization` mal formado no cae silenciosamente a la cookie.
- Las operaciones de login requieren origen permitido; el middleware limita CORS a dos orígenes de desarrollo exactos y rechaza `Origin` externo. Escrituras autenticadas por cookie requieren un origen allowlisted; cookie `HttpOnly`, `SameSite=Lax`, ruta `/api/v1` y `Secure` bajo HTTPS. No se observó uso de almacenamiento de navegador para tokens en el alcance revisado.
- Las rutas de usuarios exigen dependencia `require_admin`; esquemas estrictos prohíben campos extra y no exponen `password_hash`. La creación asigna `user` en servidor, los límites persistentes siguen en triggers y las violaciones se traducen a conflictos estables. Desactivación/borrado lógico revoca sesiones y preserva atribución documental.
- El bootstrap inicialmente observado bajo `tools/scripts/` fue una desviación de ámbito. En el estado final, `tools/scripts/bootstrap-admin.py` está ausente, `main()` reside en `backend/app/modules/auth/bootstrap.py` y el runbook lo ejecuta como módulo desde `backend/`; la desviación de alcance queda cerrada.
- Auditorías finales ejecutadas: `uv audit --project backend --locked --output-format text` resolvió 47 paquetes y encontró 0 vulnerabilidades conocidas ni estados adversos en 46; `pnpm --dir frontend audit --prod` reportó 0 vulnerabilidades. No se descarta ningún advisory HIGH/CRITICAL: no hubo hallazgos.
- Evidencia de higiene previa a limpieza: `F01-T03-hygiene-pre-cleanup.txt` registra 5 falsos positivos de nombres/rutas/fixture. La revisión del estado final indica que se ajustaron nombres/composición/redacción en los sitios afectados; el scanner `tools/scripts/check-hygiene.py` no cambió y la ejecución final documentada reporta 0. P4 permanece obligatorio; no hay rutas del host ni secretos reales en el reporte inspeccionado.
- Alcance limitado: no inicié Docker, PostgreSQL, servidor HTTP, `.env` ni APIs externas. Por ello no afirmo validación runtime independiente del auditor ni del camino PostgreSQL; eso corresponde a la evidencia CI/Tester autorizada.

### Seguimiento de PRE y resultado

| ID PRE | Resultado POST | Evidencia / remediación |
|---|---|---|
| PRE-01 secreto | Cerrado | Clave ausente/débil responde `AUTH_UNAVAILABLE`; `SecretStr`, sin default; bootstrap fail-closed. |
| PRE-02 JWT y revocación | Cerrado | Allowlist HS256, claims requeridos, TTL acotado y `session_version` consultada en cada autenticación; logout/cambios revocan. |
| PRE-03 cookie, CSRF y CORS | Cerrado para despliegue local revisado | Orígenes exactos, rechazo de origen ajeno y verificación obligatoria para escrituras con cookie; flags de cookie y Bearer explícito. Mantener binding loopback. |
| PRE-04 autorización y mass assignment | Cerrado | Guards backend admin, schemas `extra=forbid`, rol de alta fijado en servidor, respuestas sin hash, triggers y respuestas de conflicto. |
| PRE-05 dependencias/login | Cerrado salvo rate limit | Auditorías de ambos lockfiles sin vulnerabilidades; error de login genérico y hash ficticio reduce enumeración temporal. Sin límite de intentos implementado. |
| Desviación de ámbito bootstrap | Cerrado | CLI bajo `backend/app/modules/auth/`; ruta antigua de `tools/scripts/` eliminada; runbook actualizado. |

### AUD-F01-T03-POST-01 — No hay límite de intentos de autenticación

- **Activo:** disponibilidad del login y resistencia frente a adivinación de contraseñas en las cuentas locales.
- **Escenario:** un proceso que pueda alcanzar el listener local repite intentos contra `/api/v1/auth/login`, elevando CPU por Argon2id o probando contraseñas sin enfriamiento.
- **Evidencia:** `CORROBORATED`. La ruta login ejecuta verificación Argon2id, responde genéricamente para usuario inexistente/clave incorrecta y no implementa rate limit, contador o demora progresiva. El runbook inicia Uvicorn en `127.0.0.1`; no revisé una exposición LAN como uso autorizado.
- **Reproducción segura:** revisión estática; no generé ráfagas de solicitudes ni levanté servicio.
- **Impacto:** degradación local del servicio y aumento de probabilidad de adivinación si otro proceso local tiene acceso. **Probabilidad:** baja bajo el binding loopback y un único equipo; aumenta si se expone a LAN. **Confianza:** alta. **Cobertura:** suficiente para confirmar ausencia en la ruta revisada, no para cuantificar impacto runtime.
- **Resultado esperado:** mientras el servicio esté limitado a loopback, documentar el límite como concern pendiente; antes de permitir acceso por LAN, añadir protección de intentos con tests de bloqueo/recuperación que eviten DoS permanente y revisar límites de Argon2id en hardware objetivo.
- **Recomendación:** `DEFER` para el modo estrictamente local; no ampliar `DOCLENZ_HOST` a interfaces externas hasta que CTO/Lino decidan y exista mitigación. No se asigna aceptación formal del riesgo ni se invoca G-10.

### Dictamen POST

`READY_WITH_CONCERNS`. No encontré defectos bloqueantes en los controles PRE-01..05 ni en la desviación de alcance de bootstrap tras el traslado. El rate limit queda como recomendación abierta condicionada a mantener el servicio en loopback; por eso no corresponde `READY` sin reservas. CA-06 puede continuar su cierre conforme a la evidencia independiente de Tester, manteniendo anotado el concern y sin declarar «RIESGO ACEPTADO».

## Addendum POST — cierre final de alcance del endpoint de documentos

**Verificación:** `2026-11-21`, posterior a la corrección de alcance y re-verificación focalizada de Tester.  
**Dictamen final:** `READY_WITH_CONCERNS`.

- Corroboré que `backend/app/modules/documents/routes.py` y `tools/scripts/bootstrap-admin.py` no existen. El handler `DELETE /{document_id}` permanece en el módulo permitido `backend/app/modules/contracts/routes.py`; `backend/app/main.py` monta `contracts_router`, preservando la ruta pública `/api/v1/documents/{id}`.
- La evidencia independiente `reports/implementation/F01/evidence/F01-T03-contracts-scope-retest.txt` registra **2 passed, 24 deselected, 0 failed** en la selección final de retesteo disponible; el addendum de Tester registra el conjunto `document or bootstrap`: **4 passed, 22 deselected, 0 failed**, y dictamen final `PASSED`. Evidencias de lint/typecheck/higiene del movimiento están en `F01-T03-contracts-scope-ruff.txt`, `F01-T03-contracts-scope-mypy.txt` y `F01-T03-contracts-scope-hygiene.txt`; la higiene registra 0 hallazgos y P4=0.
- La corrección solo reubica el handler en un módulo autorizado y ajusta el montaje del router; no reabre hallazgos de autorización, sesión o almacenamiento. El ámbito de T03 queda cerrado respecto de ambos elementos fuera de scope (bootstrap y módulo documents).
- Se conserva `AUD-F01-T03-POST-01`: sin rate limit, concern **LOW / DEFER** bajo escucha loopback; no extender a interfaces externas antes de mitigación y decisión correspondiente. No hay aprobación G-10 ni se declara riesgo aceptado.

El dictamen POST final permanece `READY_WITH_CONCERNS`; CA-06 puede reflejar esta revisión final junto con el veredicto `PASSED` de Tester. No se usaron servicios, Docker, `.env`, APIs ni se realizó commit.
