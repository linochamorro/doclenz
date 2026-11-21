# F01-T04 — Auditoría previa (riesgo 3)

**Estado:** `READY_WITH_CONCERNS` — Developer puede iniciar con las remediaciones y límites aquí registrados; revisar de nuevo después de la verificación funcional.  
**Fecha:** `2026-11-21`  
**Fase:** PRE, antes de implementar puertos y contratos congelados.  
**Skills:** `security-audit` (lentes de APIs, dependencias/configuración, datos sensibles e integridad); no se ejecutó código ni servicio.  
**Cobertura Git:** revisión estática del árbol y reportes previos; no se inspeccionaron todos los refs ni el historial completo.

## Activos, actores y límites

- Activos: contrato REST consumido por futuros harnesses, tipos TypeScript, límites de arquitectura hexagonal Python, trazabilidad de cambios de contrato y secretos/documentos descritos por OpenAPI.
- Fronteras: backend FastAPI local; artefactos OpenAPI/TS versionados; generación/hash ejecutados localmente. Sin Docker, servicios HTTP/DB, APIs, `.env`, instalaciones ni mutaciones de implementación.
- Fuentes: `P-01-core-contracts.md`, `F01-T04-task.md`, `docs/architecture/04-api-and-component-contract.md`, `docs/architecture/03-data-model-and-storage-contract.md`, ADR-001..003, `backend/app/main.py`, routers auth/users/contracts, auditorías T02/T03 y skill `security-audit` con lentes aplicables.
- Estado antes de T04: `backend/app/ports/`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` no existen. Esto concuerda con la tarea aún no iniciada y no se trata como fallo.
- Rutas actualmente montadas incluyen health, auth login/logout/me/preferences, gestión de users y borrado de documentos. El contrato de arquitectura describe además rutas futuras de ingesta, búsqueda, perfiles, evals y settings, aún no implementadas en estos routers.
- Baseline actual: `uv audit --project backend --locked --output-format text` resolvió 47 paquetes y reportó 0 vulnerabilidades conocidas/estados adversos en 46; `pnpm --dir frontend audit --prod` reportó 0 vulnerabilidades. Son auditorías del lock actual, no de futuras dependencias.
- Concern heredado de T03: ausencia de rate limit (`LOW / DEFER`) mientras el servicio conserve binding loopback; no habilitar interfaces externas sin mitigación/decisión. No hay `G-10` ni aceptación de riesgo.

## Hallazgos y condiciones de diseño

### AUD-F01-T04-PRE-01 — Ambigüedad entre API v1 aprobado y superficie ejecutable actual

- **Activo:** interoperabilidad y expectativa de los harnesses F02/F04 sobre el contrato REST congelado.
- **Escenario:** el OpenAPI extraído del objeto FastAPI contendría solo rutas actuales, pero otros equipos interpretan “contrato v1 congelado” como la superficie completa descrita en `04-api-and-component-contract.md`, incluidos ingesta, búsqueda, perfiles, evals y settings. También existe diferencia directa: el contrato describe CRUD de usuarios (GET/POST/PATCH) sin enumerar DELETE, mientras que `users.routes` sí publica DELETE.
- **Evidencia:** `CORROBORATED` por inspección estática del router montado y el documento aprobado. Aún no hay OpenAPI exportado que permita comparar.
- **Reproducción segura:** comparar decoradores de rutas de `main.py` y routers con §1 del contrato API; no se levantó aplicación ni se exportó schema.
- **Impacto:** clientes y planes de fase pueden asumir endpoints no presentes, omitir endpoints existentes o generar tipos incorrectos; impacto material en integración, sin evidencia de exposición de datos actual. **Probabilidad:** media. **Confianza:** alta. **Cobertura:** suficiente para confirmar la diferencia documental; no se validó schema generado.
- **Resultado esperado:** `openapi-v1.json` debe ser export real de FastAPI y representar únicamente operaciones implementadas en F01, sin inventar rutas futuras. Documentar en `04-api-and-component-contract.md` o manifiesto que ese artefacto congela la superficie implementada de F01 y que las rutas de fases posteriores siguen planificadas; incluir/corregir explícitamente DELETE de users como corresponda al contrato aprobado antes del hash final.
- **Recomendación:** `REMEDIATE` dentro de T04 en documentación de arquitectura permitida y pruebas de cobertura/rutas; no cambiar endpoints ni ampliar alcance sin CTO/Lino.

### AUD-F01-T04-PRE-02 — Integridad del manifiesto depende de hash de bytes y guardia verdaderamente negativa

- **Activo:** integridad y reproducibilidad del contrato publicado a frontend y próximos harnesses.
- **Escenario:** si el manifiesto compara un hash de JSON reserializado, de contenido normalizado o de valores esperados copiados, cambios de bytes (incluidos encoding/line endings) podrían no detectarse; una prueba solo positiva no demuestra que el guardia detecte drift real. Incluir el propio manifiesto en su hash produciría autorreferencia.
- **Evidencia:** `CORROBORATED` como riesgo de implementación: CA-08 exige SHA-256 de OpenAPI y schema TS, estado sincronizado y fallos ante drift de cada artefacto, pero los archivos/guardia aún no existen.
- **Reproducción segura:** revisión del criterio CA-08 y task; no se mutaron archivos.
- **Impacto:** contrato alterado podría integrarse silenciosamente y romper consumidores en fases paralelas. **Probabilidad:** media si el test solo valida el estado verde. **Confianza:** alta. **Cobertura:** limitada a requisitos previos; POST deberá inspeccionar y verificar pruebas.
- **Resultado esperado:** hash SHA-256 de `read_bytes()` de cada artefacto canónico, con rutas y algoritmo explícitos en manifiesto; no incluir el manifiesto en sí. Generación determinista repetida sin cambios. Guardia con caso positivo y dos negativos independientes (drift de OpenAPI y de TS) que comprueben fallo; test del digest sobre bytes exactos. Evitar usar `%TEMP%`; el test puede probar la función pura con bytes mutados en memoria o paths de fixture confinados al proyecto.
- **Recomendación:** `REMEDIATE` en T04; Auditor POST revisará implementación y resultado funcional de Tester.

### AUD-F01-T04-PRE-03 — Puertos pueden congelar dependencias de framework/adapter o tipos demasiado débiles

- **Activo:** aislamiento de dominio y capacidad de sustituir SQLite/PostgreSQL, OCR local, embeddings y proveedores LLM sin contaminar lógica de aplicación.
- **Escenario:** declarar interfaces con tipos `Any`, esquemas ORM/FastAPI como contratos, o tipos concretos de un adapter acopla futuros harnesses y hace que `mypy --strict` pase sin validar intercambiabilidad. Contratos LLM también podrían omitir consentimiento/fragmentos, aunque G-5 prohíbe llamadas reales en F01.
- **Evidencia:** `CORROBORATED` como condición de diseño. Los seis nombres de ports y el tipado estricto están requeridos, pero `backend/app/ports/` está vacío/ausente y no hay firmas que inspeccionar. ADR-001..003 definen consumidores y límites relevantes.
- **Reproducción segura:** inspección documental; no se escribió ni probó código.
- **Impacto:** acoplamiento y falsas garantías de typecheck; riesgo posterior de que F02/F03/F05 implementen contratos incompatibles o filtren payloads al LLM. **Probabilidad:** media. **Confianza:** media-alta. **Cobertura:** limitada hasta la implementación.
- **Resultado esperado:** puertos como `Protocol`/interfaces estrictamente tipadas usando modelos de dominio neutrales; sin imports de FastAPI, SQLAlchemy o SDKs de proveedores. Métodos y errores tipados con semántica suficiente para adapters duales. `LlmProviderPort` representa proveedor deshabilitado/consentimiento y contenido mínimo permitido, sin llamadas externas ni dependencias nuevas. `mypy --strict` en puertos con al menos stubs/mocks de contrato.
- **Recomendación:** `REMEDIATE` en T04; mantener interfaces pequeñas y sin fijar detalles internos de fases posteriores.

### AUD-F01-T04-PRE-04 — Generador debe ser determinista, liviano y no ampliar tooling innecesariamente

- **Activo:** artefactos de contrato, supply chain del frontend y portabilidad local Windows.
- **Escenario:** dependencia adicional de generación trae advisories, exige toolchain externa, depende del orden de propiedades/versión, o transforma operaciones de forma ambigua; regenerar en distinta máquina causa diffs repetidos.
- **Evidencia:** `CORROBORATED` por `F01-T04-task.md`, que prefiere `tools/scripts/export-contracts.py` y no instalar dependencias adicionales si no hacen falta; G-8 permite generador liviano. `frontend/package.json` no declara generador OpenAPI actualmente.
- **Reproducción segura:** revisión de manifests y task; auditorías de lock actuales limpias. No instalé ni evalué generadores externos.
- **Impacto:** drift no intencional, mantenimiento de supply chain o ruptura del typegen en entorno de desarrollo. **Probabilidad:** baja-media. **Confianza:** alta. **Cobertura:** suficiente para confirmar estado de tooling actual, no decisión final de implementación.
- **Resultado esperado:** preferir stdlib Python/artefactos existentes o herramienta ya instalada y autorizada; documentar versión/comando, ordenamiento estable y comprobación idempotente. Si se añade dependencia, justificar que es necesaria y auditar lockfiles; no incluir SDKs pesados ni OCR/LLM.
- **Recomendación:** `DEFER` una dependencia nueva mientras exista export determinista liviano sin ella; `REMEDIATE` si una herramienta elegida resulta no reproducible.

## Controles y límites de revisión

- OpenAPI debe provenir del objeto de aplicación FastAPI, sin iniciar listener ni BD; revisar que schemas no incluyan campos internos como `password_hash`, secretos ni datos de configuración local.
- Los cambios de contrato deben regenerar de manera sincronizada OpenAPI, tipos TS y manifest; el guardia debe fallar con cualquier archivo desfasado.
- No revisar ni afirmar la ejecución de pruebas/red/servicios en PRE. No se ejecutó código producto, Tester independiente ni Auditoría POST.
- No se declara `RIESGO ACEPTADO`. Concern rate-limit heredado T03 sigue documentado y limitado al modo loopback.

## Dictamen PRE

`READY_WITH_CONCERNS` para iniciar T04. Los hallazgos PRE-01..04 son condiciones de DoR verificables al implementar y revisar POST, no defectos presentes en artefactos aún inexistentes. El punto que debe quedar explícito es el alcance del OpenAPI congelado: superficie realmente implementada en F01 frente a rutas planificadas en el contrato de arquitectura. No se requiere cambiar SDD/ADRs ni ampliar gates para resolverlo documentalmente dentro del ámbito T04.

## Revisión POST — contratos, puertos y guardia

**Fecha:** `2026-11-21`  
**Cobertura:** revisión posterior a implementación y verificación independiente disponible, incluidos los ajustes de Ruff.  
**Dictamen POST:** `READY_WITH_CONCERNS` — sin hallazgos bloqueantes en los controles de hash, neutralidad de puertos o higiene revisados; queda una mejora de documentación de seguridad en OpenAPI y se conserva el concern heredado de rate limit.

### Evidencia y controles verificados

- Revisé `.agents/roles/auditor.md`, `P-01-core-contracts.md`, `F01-T04-task.md`, reportes Developer/Tester, seis Protocols, exportador, verificador compartido, guardia, OpenAPI/TS, manifiesto, actualización de arquitectura y diferencias de higiene.
- **Puertos:** `backend/app/ports/__init__.py` define los seis Protocols requeridos con DTOs dataclass neutrales; no importa FastAPI, SQLAlchemy, SDKs ni usa `Any`. `mypy --strict` tiene evidencia de 0 errores. `LlmProviderPort` recibe los pasajes recuperados y consentimiento explícito, sin implementar o invocar un proveedor en F01.
- **Superficie:** el exportador llama `app.openapi()` y el artefacto declara 10 operaciones montadas de F01, incluyendo `DELETE /api/v1/users/{user_id}` y `DELETE /api/v1/documents/{document_id}`. `04-api-and-component-contract.md` distingue rutas implementadas y futuras F02/F03. No se inventaron rutas futuras.
- **Esquemas/secretos:** el OpenAPI y TS contienen tipos de credenciales de petición/respuesta (password/access token) esperados por el contrato, pero no valores concretos; no encontré `password_hash`, secreto de firma ni claves. Respuestas de usuario solo exponen el DTO `UserResponse`. El OpenAPI no contiene configuración ni valores de `.env`.
- **Hash:** `contracts-manifest.json` registra SHA-256 para OpenAPI y TS, no para sí mismo. Inspeccioné que `verify_contract_hashes` calcula sobre bytes recibidos y los compara contra el manifest; mutaciones independientes de OpenAPI/TS están cubiertas por pruebas, además del caso positivo. Verificación de lectura actual con `Get-FileHash` confirmó `matches=True` para ambos artefactos. La evidencia Tester registra export `--check` dos veces estable y cuatro pruebas de guardia.
- **Generador:** usa `json.dumps` ordenado, UTF-8 y conversor basado en stdlib; ordena schemas y falla ante construcciones no soportadas o `additionalProperties=true` en vez de producir `any`. No añade dependencia de generación. Evidencia de exportación `--check` satisfecha; no lo ejecuté en esta revisión para evitar importar configuración local.
- **Higiene / Ruff:** el diff del checker mantiene la excepción JSON Pointer estricta al archivo `docs/architecture/openapi-v1.json` y sustituye solo el prefijo local descrito como hash + separador + `components` + separador + `schemas`; no excluye el archivo del escaneo. Test positivo cubre un pointer válido, y el suite conserva detección de rutas host en otro artefacto. El ajuste Ruff es solo inline `noqa: N999` en el nombre contractual `check-hygiene.py`, no excluye archivo ni regla general. Evidencia posterior al fix: Ruff global `All checks passed!`, higiene 0 y P4=0; el guard + higiene reportan 18/18.
- **Auditorías repetidas:** `uv audit --project backend --locked --output-format text` resolvió 47 paquetes y halló 0 vulnerabilidades conocidas/estados adversos en 46; `pnpm --dir frontend audit --prod` reportó 0 vulnerabilidades. No hay HIGH/CRITICAL pendientes ni hallazgos descartados como informativos.
- **Cobertura funcional limitada al material independiente:** Tester reporta CA-07 y CA-09 `PASSED`, CA-08 pendiente de Auditor POST; su evidencia de suite global señala 102 pasadas, 1 omitida, 0 fallidas. No repetí ni sustituyo ejecución de Tester. El skip PostgreSQL es reservado a CI; no inicié servicios ni Docker.
- **Límite de evaluación:** no leí `.env`, no ejecuté generador/tests/servicios/APIs ni modifiqué implementación. Auditorías de dependencias sí se repitieron en el lock actual. El estado de Git revisado es el árbol de trabajo; no se inspeccionó todo el historial ni refs.

### AUD-F01-T04-POST-01 — OpenAPI no expresa el esquema de autenticación ni respuestas de autorización

- **Activo:** semántica de seguridad del API congelado y clientes/harnesses que consuman OpenAPI como fuente contractual.
- **Escenario:** un consumidor genera cliente o documentación desde el schema y no ve `securitySchemes` ni requisitos `security` en rutas protegidas; además, fallos esperados `401`, `403` y `409` no están descritos en respuestas de operaciones. El cliente puede omitir credenciales o tratar errores de autorización como respuestas imprevistas aunque el backend los imponga.
- **Evidencia:** `REPRODUCED` por inspección del artefacto exportado: no aparecen `securitySchemes` ni campos `security`; respuestas generadas para endpoints auth/users solo contienen respuestas de éxito y `422` donde aplica, sin el contrato 401/403/409. El backend sí impone `current_user`/`require_admin` y produce códigos de error estables; la carencia es del documento OpenAPI.
- **Reproducción segura:** buscar `securitySchemes`/`"security"` y códigos 401/403/409 en `openapi-v1.json`; contrastar con dependencias y errores de `auth/routes.py`, `users/routes.py` y contrato API. No se hizo solicitud HTTP.
- **Impacto:** documentación y SDKs no reflejan autenticación cookie/Bearer ni errores de control de acceso; facilita integración incorrecta y reduce claridad de la frontera de seguridad. No es bypass del enforcement del servidor observado. **Probabilidad:** media para los consumidores de contrato. **Confianza:** alta. **Cobertura:** suficiente para constatar omisión documental; no se probó generador de cliente downstream.
- **Resultado esperado:** describir Bearer y cookie como mecanismos admitidos (con la semántica cookie-or-Bearer correcta) y documentar respuestas relevantes por operación, evitando marcar login como protegido y evitando implicar que logout requiere sesión si el endpoint conserva su semántica actual. Añadir prueba/chequeo que mantenga ese metadata sincronizado con FastAPI.
- **Recomendación:** `REMEDIATE` antes del congelamiento final de T04 o dejarlo explícito al CTO como limitación aceptada por alcance, sin alterar protección runtime ni ampliar APIs. No se solicita G-10.

### Observación de regresión para la excepción JSON Pointer

La excepción está acotada por ruta exacta y solo neutraliza el prefijo de referencia OpenAPI (hash, separador, `components`, separador, `schemas`, separador); en código, una ruta de host literal no relacionada dentro del mismo artefacto continúa pasando por los detectores. No reproduje un bypass. La prueba actual demuestra aceptación del JSON Pointer y una ruta de host en otro archivo, pero no añade un caso negativo de ruta host en `openapi-v1.json`; recomendaría cubrir ambos casos en una mejora de higiene. Evidencia `CORROBORATED`, impacto bajo, cobertura suficiente de la implementación estática; `RECOMENDACIÓN: DEFER` porque no observé un defecto de P4.

### Estado PRE y concern heredado

- PRE-01 — alcance OpenAPI versus rutas planificadas: cerrado mediante export solo de operaciones montadas y aclaración de `04-api-and-component-contract.md`.
- PRE-02 — hash de bytes y guardia positiva/negativa: cerrado; manifest coincide con los bytes actuales y detecta drift por artefacto.
- PRE-03 — puertos neutrales/strict: cerrado; seis Protocols sin dependencia de framework/adapters y mypy estricto en 0.
- PRE-04 — generación/tooling: cerrado para el generador stdlib determinista y dependencias auditadas.
- Sigue abierto `AUD-F01-T03-POST-01`: falta rate limiting en login. Lo mantengo **LOW / DEFER** mientras el binding sea `127.0.0.1`; no extender a interfaces externas sin mitigación y decisión explícita. No se declara `RIESGO ACEPTADO` ni hay aprobación G-10.

### Dictamen final de Auditor POST

`READY_WITH_CONCERNS`. No encontré defectos bloqueantes en integridad de artefactos, pruebas de drift, neutralidad de puertos, generación o P4. La omisión de metadata de autenticación/errores en OpenAPI debe remediarse o registrarse como decisión explícita antes de considerar el contrato plenamente descriptivo; el runtime conserva sus guards y Tester mantiene el veredicto funcional independiente. CA-08 puede pasar a revisión de cierre por Tester tras registrar este dictamen. Concerns de metadata, la cobertura negativa del caso JSON Pointer y rate limit permanecen visibles; ninguno se marca como riesgo aceptado.

## Reevaluación POST final — metadata de seguridad y excepción P4

**Fecha:** `2026-11-21`  
**Resultado:** `READY_WITH_CONCERNS`, sin hallazgos bloqueantes.  
**Cobertura Git:** árbol de trabajo observado; no se inspeccionaron todos los refs ni el historial completo.

### Cierre de concern de metadata OpenAPI

- La nueva generación agrega `bearerAuth` (HTTP Bearer/JWT) y `sessionCookie` (cookie `doclenz_session`) a `components.securitySchemes`. Las 7 operaciones protegidas declaran alternativas Bearer OR cookie; login permanece sin requisito de auth; logout declara operación anónima o con cualquiera de los mecanismos. Esto coincide con el comportamiento de `current_user`, login y logout revisado en los handlers.
- El login documenta `Set-Cookie` con propiedades de seguridad/despliegue descritas; el esquema no expone valores concretos. `ApiError` modela el envelope `{error: {code}}`. OpenAPI documenta 401/403/503 para rutas protegidas/login y 409 para mutaciones de users que pueden devolverlo. No aparecen credenciales reales, claves, `.env` ni `password_hash` en artefactos.
- Las pruebas en `test_openapi_security_contract.py` corroboran esquemas, alternativas OR, login público, logout opcional, `Set-Cookie` y respuestas. El reporte Tester registra 7/7 pruebas de OpenAPI más guardia; suite global 105 pasadas, 1 omitida, 0 fallidas. La omisión corresponde al caso PostgreSQL condicionado a CI. Considero **cerrado AUD-F01-T04-POST-01**; no observé regresión en la semántica de auth declarada.

### Revisión del caso host path dentro del OpenAPI

- La función del scanner sustituye solo el prefijo JSON Pointer esperado y solo cuando la ruta del archivo coincide exactamente con `docs/architecture/openapi-v1.json`; el resto del contenido sigue por los detectores de ruta/secretos.
- Ejecuté directamente la función pura `find_content_issues` con entradas sintéticas en memoria, sin escribir archivos ni iniciar servicio: el puntero local válido retornó `[]`; el mismo artefacto acompañado de una ruta Windows sintética retornó `['host path']`. No se imprimieron valores reales.
- La prueba persistente `tests/unit/test_check_hygiene.py` en el árbol actual contiene `test_openapi_json_pointer_is_not_a_host_path` positivo, pero no contiene el caso negativo OpenAPI+host-path que el addendum de Tester afirma agregado. La funcionalidad del scanner sí fue corroborada directamente; falta conservar esa segunda comprobación como regresión automatizada. La ruta host en un archivo diferente ya está cubierta.
- **Impacto:** bajo; la transformación inspeccionada no elimina rutas host no relacionadas y el chequeo manual reproducible confirma detección. **Probabilidad:** baja. **Confianza:** alta para el código actual. **Cobertura:** suficiente para comportamiento observado; limitada para protección futura al no existir el caso negativo persistente.
- **Resultado esperado:** añadir una prueba negativa que combine el pointer legítimo y una ruta host sintética dentro del mismo `openapi-v1.json`, sin archivos temporales. **Recomendación:** `DEFER` como endurecimiento de regresión; no bloquea el cierre funcional actual ni cambia el resultado P4 observado.

### Auditorías, hashes e higiene finales

- Repetí `uv audit --project backend --locked --output-format text`: resolvió 47 paquetes, 0 vulnerabilidades conocidas/estados adversos en 46. Repetí `pnpm --dir frontend audit --prod`: 0 vulnerabilidades conocidas. Ningún HIGH/CRITICAL pendiente o descartado.
- Comprobé SHA-256 de los bytes actuales contra el manifest: ambos `docs/architecture/openapi-v1.json` y `frontend/src/shared/api/schema.ts` coinciden. El manifiesto no se auto-hashea.
- `python tools/scripts/check-hygiene.py` tras este addendum: 0 hallazgos, P4=0. Ruff global post-fix, suite, TypeScript, build y mypy se toman de evidencia independiente Developer/Tester; no repetí esos checks ni tests.
- Mantengo concern de T03 `AUD-F01-T03-POST-01`: **LOW / DEFER** mientras el binding siga en `127.0.0.1`; rate limit antes de permitir interfaces externas. No existe autorización G-10 y no se declara «RIESGO ACEPTADO».

### Dictamen final

`READY_WITH_CONCERNS`. La metadata de seguridad/errores OpenAPI queda remediada y comprobada; los artefactos y hashes corresponden. El scanner detecta una ruta host en el mismo OpenAPI, aunque esa comprobación negativa no está persistida como test pese a lo indicado en el addendum Tester; se recomienda añadirla como regresión menor. El concern rate-limit heredado sigue siendo LOW/DEFER loopback. No hay bloqueantes de Auditor para el cierre de T04; este dictamen no sustituye el veredicto funcional independiente de Tester.
