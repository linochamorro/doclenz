# F01-T04 — Cierre Architect

**Estado:** `PASSED (CA-07/08/09)`  
**Fecha:** `2026-11-21`  
**Riesgo:** `3`  
**Tester independiente:** `PASSED`  
**Auditor PRE:** `READY_WITH_CONCERNS`  
**Auditor POST final:** `READY_WITH_CONCERNS, sin bloqueantes`  
**Git:** `01fe9a9 feat: freeze F01 API contracts` — commit local en `main`.

## Revisión y resultado

- Se verificó que Developer, Tester y Auditor emitieron reportes independientes. Los NO-PASSED iniciales se conservaron y fueron supersedidos mediante addenda con las correcciones y verificaciones posteriores.
- OpenAPI se exporta desde la aplicación FastAPI real, declara únicamente las 10 operaciones montadas en F01 y distingue rutas planificadas F02/F03 en `docs/architecture/04-api-and-component-contract.md`.
- El contrato OpenAPI documenta Bearer JWT y cookie HttpOnly como alternativas en operaciones protegidas; login es público, logout opcional, y se describen `Set-Cookie` y respuestas aplicables 401/403/409/503. No se modificó el runtime de autenticación para esta metadata.
- Los seis puertos son `Protocol` neutrales a framework/adapters; `mypy --strict` pasa. El generador stdlib determinista sincroniza OpenAPI, TypeScript y manifiesto.
- La guardia compara SHA-256 de bytes exactos, no se autocubre el manifiesto, y los tests prueban estado sincronizado, deriva OpenAPI y deriva TS. Export `--check` repetido pasa.
- Se corrigió Ruff N999 con una directiva inline limitada al nombre contractual `check-hygiene.py`; el script permanece en lint. La excepción de higiene del JSON Pointer aplica solo al OpenAPI y el escaneo detecta rutas host sintéticas en memoria.

## Criterios de aceptación

| CA | Resultado | Evidencia principal |
|---|---|---|
| CA-07 | `PASSED` | Puertos strict, OpenAPI real y actualizado, TypeScript generado, Ruff/mypy/frontend en verde; Tester independiente. |
| CA-08 | `PASSED` | Guardia positiva y dos mutaciones independientes, hash de bytes exactos; Auditor POST final y Tester PASSED. |
| CA-09 | `PASSED` | Suite backend `105 passed, 1 skipped, 0 failed`; pruebas OpenAPI/guardia `7/7`; Vitest, typecheck, ESLint, build, audits e higiene en 0; P4=0. |

## Evidencia y concerns

Los detalles cronológicos, comandos y salidas se encuentran en `reports/implementation/F01/F01-T04-developer.md`, `reports/implementation/F01/F01-T04-tester.md`, `reports/audits/F01/F01-T04-auditor.md` y `reports/implementation/F01/evidence/`.

- El skip es la prueba PostgreSQL destinada a CI; no se inició servicio PostgreSQL ni Docker.
- Una advertencia de deprecación Starlette/httpx permanece reportada; no afecta el resultado de la suite.
- Auditor mantiene rate limiting como `LOW / DEFER` mientras el binding sea loopback; no se declara riesgo aceptado ni G-10.
- La detección negativa de ruta host dentro del artefacto OpenAPI se comprobó por la función pura en memoria, además del test persistente para JSON Pointer válido y ruta host en otro archivo. Auditor recomienda añadir ese caso negativo como endurecimiento `LOW / DEFER`.
- No hubo llamadas LLM/API, servicios externos, instalación fuera de G-8, remoto/push ni procesos de producto persistentes.

## Decisión Architect

Los criterios de F01-T04 están satisfechos. No queda hallazgo bloqueante de Tester o Auditor. Check-hygiene final dio `0` y P4=`0`; se creó el commit local `01fe9a9` en `main` conforme a G-6. F01 queda completa; F02/F04 no se inician desde esta sesión y requieren consolidación/despacho del CTO.
