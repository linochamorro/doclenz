# F01-T04 — Reporte Developer

**Estado:** `DONE_WITH_CONCERNS`  
**Fecha:** `2026-11-21`  
**Alcance:** puertos tipados, exportación de contratos F01, tipos TypeScript generados y guardia SHA-256.  
**Git:** sin commit.

## Resultado

- Se añadieron los seis `Protocol` neutrales solicitados en `backend/app/ports/__init__.py`: `DocumentRepositoryPort`, `HybridSearchPort`, `OcrPort`, `EmbeddingPort`, `StoragePort` y `LlmProviderPort`. No dependen de FastAPI, SQLAlchemy, SDKs ni `Any`.
- `tools/scripts/export-contracts.py` obtiene el esquema con `app.openapi()` de la aplicación FastAPI real, serializa JSON ordenado y genera tipos TS con un conversor stdlib determinista. El conversor rechaza las formas no soportadas y representa schemas sin tipo concreto como `unknown`, nunca como `any`.
- Se generaron `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json`. El manifiesto registra SHA-256 de los dos artefactos, calculados desde sus bytes exactos; no se calcula hash del propio manifiesto.
- El OpenAPI contiene la superficie realmente montada en F01: health, auth, preferencias, users y DELETE de documentos. `docs/architecture/04-api-and-component-contract.md` distingue esa superficie de las rutas planificadas F02/F03 e incorpora DELETE de usuario como soft-delete admin-only. No se añadieron endpoints.
- `tests/unit/test_contract_guard.py` verifica artefactos actuales, rechazo independiente de bytes mutados de OpenAPI y TS, y hash exacto de bytes leídos. CLI `--check` y tests comparten `verify_contract_hashes` de `tools/scripts/contract_integrity.py`.
- El chequeo de higiene identificó como falso positivo el JSON Pointer local de esquema estándar de OpenAPI y el prefijo correspondiente que consume el generador. Se añadió una excepción delimitada al archivo OpenAPI para este puntero, junto con una prueba unitaria; no se relaja la detección de rutas host en otros archivos.

## Evidencia TDD y verificación

- **RED guardia funcional:** `evidence/F01-T04-red-shared-guard.txt` — el manifiesto con hashes obsoletos provoca fallo de integridad (1 failed, 3 passed); la prueba positiva no acepta el drift.
- **GREEN:** `evidence/F01-T04-green-contract-guard.txt` — 4/4 pruebas de la guardia.
- **REFACTOR:** `evidence/F01-T04-refactor-tests.txt` — 18/18 pruebas de higiene y contratos; `evidence/F01-T04-hygiene.txt` — `check-hygiene: 0 findings`.
- Exportación reproducible y sincronizada: `evidence/F01-T04-contract-check.txt` — `python tools/scripts/export-contracts.py --check` exitoso.
- `evidence/F01-T04-ruff.txt`: Ruff 0 findings en puertos, generador, verificador y pruebas pertinentes.
- `evidence/F01-T04-mypy-strict-ports.txt`: `mypy --strict backend/app/ports` sin errores. `evidence/F01-T04-mypy-backend.txt`: mypy backend sin errores.
- Frontend: `evidence/F01-T04-tsc.txt`, `F01-T04-eslint.txt` y `F01-T04-build.txt` pasan.
- Auditorías: `evidence/F01-T04-uv-audit.txt` y `F01-T04-pnpm-audit.txt`; sin vulnerabilidades conocidas en dependencias resueltas.
- Suite completa ejecutada desde `backend/` para que pytest tome el `pythonpath` configurado en `backend/pyproject.toml`: `evidence/F01-T04-full-suite.txt` — 101 passed, 1 skipped, 1 warning. El skip corresponde al test PostgreSQL reservado para CI. La advertencia es deprecación de integración Starlette/httpx.
- El intento inicial de pytest desde la raíz (`pythonpath` no se aplicó porque el rootdir de pytest fue la raíz) falló al importar `app`; se conserva como diagnóstico de comando en los logs de sesión, no como defecto de código. La corrida desde `backend/` finalizó con exit 0.

## Diagnóstico de problemas (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| Un hash de artefacto obsoleto debe fallar y bytes mutados deben ser rechazados por la misma guardia que usa el CLI. | El test inicial solo comparaba `hashlib` local y no llamaba al verificador consumido por exportación. | Podía dar una falsa señal de protección contra drift. | Se extrajo `verify_contract_hashes(bytes, bytes, manifest_bytes)` y se conectó tanto a CLI como a pruebas positivas/negativas. | Guardia 4/4; funcional RED preservado y mutaciones independientes rechazadas. | `tools/scripts/contract_integrity.py`, exportador y test unitario. | Auditor/Tester deben validar el contrato final y su uso en el flujo CI.
| `check-hygiene` detectaba un JSON Pointer local de esquema como ruta absoluta. | El JSON Pointer requerido por OpenAPI coincide con el patrón genérico de ruta POSIX. | Higiene bloqueaba artefactos válidos aunque no incluyeran rutas del host. | Excepción precisa por archivo OpenAPI y prueba que confirma que el JSON Pointer no oculta rutas en otros archivos. | Higiene 0 y pruebas unitarias 18/18. | `tools/scripts/check-hygiene.py`, test de higiene, exportador. | Auditor debe revisar el alcance de la excepción delimitada.
| Un pytest completo desde la raíz no encontraba el paquete `app`. | `backend/pyproject.toml` define `pythonpath = ["."]`, pero pytest usa la raíz del proyecto como `rootdir` cuando se lanza desde allí. | Corrida inválida por ubicación del comando. | Reejecución desde `backend/` con `uv run --project . python -m pytest ../tests`. | 101 passed, 1 skipped, exit 0. | Solo comando de verificación. | Runbook/Architect puede decidir si documenta el cwd canónico en el cierre de fase.

## Concerns para revisión

- La prueba PostgreSQL se omite localmente por diseño y debe correr en el job CI con pgvector; no se ejecutó servicio local ni Docker.
- El reporte global de mypy incluyó errores existentes dentro de tests T01–T03 al incluir `tests/` explícitamente. Los comandos de alcance del paquete (`mypy backend/app` y `mypy --strict backend/app/ports`) pasan; se conservó el resultado para que Architect decida si requiere seguimiento.
- No se ejecutaron llamadas LLM ni servicios externos. No se alteraron `.env`, SDD, ADRs, `STATE.md` ni `docs/sdd/tasks.md`.

## Handoff

Listo para Tester independiente y Auditor POST. No marcar `PASSED` desde Developer y no crear commit hasta completar los reportes oficiales y el dictamen de Architect.

## Addendum — ajuste Ruff por N999 (post-verificación Tester)

El Tester encontró que el comando global `uv run --project backend ruff check backend/app tools/scripts tests/unit tests/integration` fallaba solo en `N999` para `tools/scripts/check-hygiene.py`, cuyo nombre con guion es contractual. El intento de configurar `per-file-ignores` en `backend/pyproject.toml` no surtía efecto porque Ruff se invoca desde la raíz y esa configuración no gobierna dicho archivo en esta ejecución; la configuración redundante se retiró. Se añadió una directiva inline `# ruff: noqa: N999` con motivo en el encabezado del script. La directiva suprime únicamente N999: el resto del archivo permanece incluido en el comando global.

- `evidence/F01-T04-ruff-global-postfix.txt`: comando global exacto, `All checks passed!`.
- `evidence/F01-T04-hygiene-postfix.txt`: `check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)`.
- No se editaron el reporte Tester ni el dictamen Auditor. No se actualizó `STATE.md`, que corresponde al Architect. Sin commit.

## Addendum — OpenAPI de autenticación y errores reales (revisión Auditor POST)

Se contrastaron las rutas y dependencias actuales: `current_user` acepta alternativamente `Authorization: Bearer` o la cookie `doclenz_session`; login no exige autenticación y emite la cookie `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`, con `Secure` bajo HTTPS. Logout no exige token y siempre borra cookie; si recibe un token válido revoca su sesión. `require_admin` genera 403; las mutaciones de usuario traducen conflictos de integridad a 409; autenticación o BD no disponibles producen 503. No se modificó lógica de auth/runtime.

El export OpenAPI ahora declara ambos esquemas y OR para operaciones protegidas, ausencia de `security` en login, autenticación opcional en logout, y cabecera `Set-Cookie` de login. Se documentan 401/403/503 en rutas protegidas y login, 403 por origen no permitido en las operaciones expuestas y 409 solo para mutaciones de usuarios donde el backend lo produce. Los errores refieren a `ApiError`, compatible con el envelope `{error: {code}}` del handler actual.

- **RED:** `evidence/F01-T04-auth-openapi-red.txt` — 3 pruebas fallaron porque el OpenAPI carecía de security schemes, seguridad por operación y respuestas 401/403/409.
- Una iteración de implementación dejó la sustitución de `application.openapi` inalcanzable; las 3 pruebas fallidas están preservadas y normalizadas en `evidence/F01-T04-auth-openapi-green-attempt1-noop.txt`. La asignación se movió al ámbito correcto de `create_app`; no se descartó la evidencia.
- **GREEN:** `evidence/F01-T04-auth-openapi-final.txt` — 7/7 pruebas del contrato de auth + guardia SHA-256.
- Export OpenAPI/TS/manifiesto regenerado; `evidence/F01-T04-auth-contract-check.txt` confirma `--check` sin drift. TS typecheck, lint y build siguen pasando.
- Regresión completa tras ampliar el OpenAPI: `evidence/F01-T04-auth-full-suite.txt` — 105 passed, 1 skipped, 1 warning (deprecación Starlette/httpx); el skip es PostgreSQL condicionado a CI.
- Ruff global, mypy backend (28 archivos), `mypy --strict` de puertos, ambas auditorías de dependencias y `check-hygiene` (0; P4=0) están evidenciados en archivos `F01-T04-auth-*`.

Listo para nueva revisión de Tester y Auditor POST. No marcar `PASSED` desde Developer ni crear commit.
