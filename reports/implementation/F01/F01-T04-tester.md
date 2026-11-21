# F01-T04 — Verificación independiente de Tester

**Dictamen:** NO-PASSED (CA-08 requiere Auditor POST y CA-09 Ruff del comando CI no está en cero).
**Alcance:** CA-07, CA-08 y CA-09 conforme a P-01 y `F01-T04-task.md`.

## Matriz de aceptación

| Criterio | Resultado | Evidencia  →  observación |
|---|---|---|
| CA-07 — Ports → OpenAPI → TS | PASSED | 6 Protocols; mypy strict 0; export `--check` dos veces estable; OpenAPI refleja 10 operaciones montadas en F01; frontend checks verdes. |
| CA-08 — Guardia hash | NO-PASSED | Guardia funcional 4 → 4 y mutaciones independientes detectadas, pero auditoría T04 solo tiene PRE; falta el dictamen Auditor POST requerido por el task y evidencia de cierre del criterio. |
| CA-09 — Suite, seguridad e higiene | NO-PASSED | Suite global y frontend → audits → higiene pasan; Ruff del comando CI termina con N999 en `tools → scripts → check-hygiene.py`. |

## Resultados

Export-contracts `--check` pasó dos veces consecutivas. El manifiesto SHA-256 cubre OpenAPI y schema TypeScript, calculados desde bytes exactos y sin self-hash. OpenAPI contiene solo operaciones implementadas en F01. La guardia usa el verificador real común al CLI; pasa en estado sincronizado y falla por separado al mutar bytes de OpenAPI o TS. Cuatro tests cubren sincronía, ambas derivas y hash exacto.

La excepción de higiene reemplaza el prefijo JSON Pointer únicamente al escanear `docs → architecture → openapi-v1.json`. La prueba afirma que el puntero OpenAPI se acepta y una prueba separada sigue detectando una ruta de host en otro archivo. Higiene global: 0 hallazgos, P4=0.

Suite backend: 102 passed, 1 skipped, 0 failed; el skip corresponde a PostgreSQL reservado a CI. Vitest 1 → 1, tsc, eslint y build en 0. Mypy backend 0 y puertos strict 0. Auditorías uv y pnpm sin vulnerabilidades, incluyendo 0 HIGH → CRITICAL.

**Defecto reproducible de tooling:** el comando CI `ruff check backend → app tools → scripts tests → unit tests → integration` reporta `N999 Invalid module name: 'check-hygiene'` en `tools → scripts → check-hygiene.py`. Se reprodujo también con `ruff check backend tests tools → scripts`. El Ruff focalizado en puertos → typegen → guard pasa, pero eso no elimina el fallo del comando global. No modifiqué código → configuración. Se requiere ajuste táctico de lint y repetir el check.

## Evidencia

`reports → implementation → F01 → evidence → F01-T04-tester.txt` registra comandos y resultados. La suite completa se ejecutó desde `backend → ` con basetemp confinada al repositorio; se limpió. No se leyó `.env`, ni se utilizaron secretos, servicios, Docker o llamadas externas.

## Límites de cierre

- La auditoría disponible `reports → audits → F01 → F01-T04-auditor.md` contiene solo PRE; falta revisión POST.
- Debe corregirse N999 sin excluir el script de lint y volver a ejecutar el comando CI completo; tras ello, higiene y P4 deben seguir en cero.

**Resultado final Tester:** NO-PASSED. CA-07 PASSED; CA-08 y CA-09 permanecen NO-PASSED por las condiciones descritas.


## Addendum — re-verificación post-fix Ruff

El diff de `check-hygiene.py` añade únicamente una directiva inline `noqa: N999` acotada al nombre contractual del script. No se excluye el archivo ni directorios completos. La excepción de JSON Pointer sigue limitada a escanear el artefacto OpenAPI; las rutas de host en otros archivos permanecen sujetas al escaneo normal.

El comando Ruff global de CI pasó (`All checks passed!`); higiene quedó en 0 → P4=0; guardia T04 4 → 4; conjunto guardia + tests de higiene 18 → 18. La suite completa previa permanece 102 passed, 1 skipped, 0 failed; frontend y auditorías también permanecen verdes.

**Dictamen actualizado:** CA-07 PASSED, CA-09 PASSED, CA-08 NO-PASSED pendiente de Auditor POST. La auditoría disponible sigue siendo solo PRE, por lo que el cierre T04 total conserva NO-PASSED.

## Addendum — verificación final OpenAPI y P4

Pruebas independientes nuevas de contrato de seguridad OpenAPI más guardia: **7 passed, 0 failed**. Cubren Bearer → cookie, semántica OR sólo en rutas protegidas, login público, logout opcional, Set-Cookie y errores documentados. Export `--check` pasó dos veces; el manifiesto hash corresponde a los bytes exactos de OpenAPI y TS, sin self-hash.

Suite backend global: **105 passed, 1 skipped, 0 failed**; el skip PostgreSQL es exclusivo de CI. Vitest 1 → 1; tsc, eslint, build, mypy backend → strict ports y Ruff global pasan. Auditorías uv → pnpm no reportan vulnerabilidades; higiene final 0 → P4=0.

Probé la excepción P4 directamente: el JSON Pointer local válido bajo el artefacto OpenAPI se acepta, pero un path tipo host dentro de ese mismo artefacto se detecta; también se detecta en otro archivo. La excepción no oculta rutas host.

La revisión POST de Auditor es `READY_WITH_CONCERNS`, sin bloqueantes. La metadata OpenAPI señalada anteriormente quedó corregida y cubierta por las nuevas pruebas; permanece como concern el rate limit bajo binding loopback, sin aceptación formal de riesgo.

**Dictamen final Tester: PASSED para CA-07, CA-08 y CA-09.**

