# F05-T01 — Reporte del Tester independiente

- **Fase / tarea:** `F05` / `F05-T01` · **Rol:** Tester independiente · **Fecha:** `2026-11-22` · **P4 = 0**
- **Dictamen:** **`PASSED`** · **Criterios:** `CA-05`, `CA-06`, `CA-07`
- **Entrada:** `.agents/roles/tester.md`, `docs/sdd/packages/P-05a-integration-batch-e2e.md`, `F05-T01-task.md`, `-developer.md`, `-designer.md`, `docs/architecture/contracts-manifest.json` y evidencias `F05-T01-*`.
- **Método:** reejecución independiente de toda la batería (no reutilización de salidas ajenas), workdir `backend/` para Python y `frontend/` para pnpm, salidas normalizadas a `<PROJECT_ROOT>` / `<USERPROFILE>` (también barras `/`) y `check-hygiene.py = 0` tras cada escritura de evidencia.

---

## 1. `CA-05` — Integración v1, contratos y descarga autenticada

| Comprobación | Resultado reejecutado | Umbral | Aritmética | Evidencia |
|---|---|---:|---|---|
| Superficie v1 real desde `app.openapi()` | `OPENAPI_PATHS=20`, con health, auth (4), users (3), documents (5: POST, import-folder, GET/DELETE id, download, fields), profiles (3), settings (2), search, query, evals (3) | cobertura total | 20 rutas listadas una a una | `F05-T01-tester-contracts-guard.txt` §3 |
| Prueba de montaje + guardia | `6 passed` = 4 guardia + 2 montaje; collect-only `6 tests collected` | 4/4 guardia | 4 + 2 = 6 | `F05-T01-tester-contracts-guard.txt` |
| `export-contracts.py --check` | `Contratos sincronizados y hashes válidos`, EXIT 0 (drift 0) | 0 drift | 1/1 | `F05-T01-tester-contracts.txt` §1 |
| SHA-256 directos (`Get-FileHash`) | `openapi-v1.json` `9ba88bdb…567`; `schema.ts` `ebdc36ff…745`; `contracts-manifest.json` `30927b4d…2d` | coincidencia exacta con manifiesto y Developer | 3/3 hashes; los 2 del manifiesto coinciden byte a byte y el del manifiesto lo revalida `--check` | `F05-T01-tester-contracts.txt` §2–3 |
| Cliente frontend sin mocks en producto | `product_mock_symbols=0` (`vi.`/`msw`/`mockImplementation` en `frontend/src/**`); `25` llamadas `request<…>` en `hooks.ts` | 0 mocks | 0 + 25 = cliente real | `F05-T01-tester-static.txt` §1 |
| Descarga autenticada (`INFO-01`) — código y prueba | `requestBlob()` con `Authorization: Bearer`, 401→limpieza, 403→`ApiError`, `filename*=UTF-8''` y `saveBlobAs()`; 8/8 pruebas | 0 fallos | 8 = 8 | `F05-T01-tester-frontend.txt`, `-a11y-focus.txt` |
| Descarga en vivo (uvicorn real, SQLite local, seed local, sin cookie) | `LIVE_CHECKS=9/9`: health 200, login admin/user 200, profiles 5, upload 201, download con **Bearer exclusivo** 200 con 356 bytes idénticos y `Content-Disposition` `attachment`, sin credencial → 401, token inválido → 401, usuario con documento compartido 200 | 0 fallos | 9/9 | `F05-T01-tester-live-download.txt` §REINTENTO 2 |

**Resultado `CA-05`: PASSED.** La app global se compone con los factories reales (`__getattr__` PEP 562) y sirve las 20 operaciones; el guardián y los tres hashes están en verde; el cliente usa la API real y la descarga con Bearer funciona contra un servidor HTTP real.

---

## 2. `CA-06` — Accesibilidad de F04 y CI dual

| Comprobación | Resultado reejecutado | Umbral | Aritmética | Evidencia |
|---|---|---:|---|---|
| Pruebas a11y (foco, Tab/Shift+Tab, Escape, `inert`) | `5 passed` en `f05-t01-a11y.test.tsx`, 0 fallos | **≥ 4** | 5 ≥ 4 (margen +1) | `F05-T01-tester-a11y-focus.txt` (pruebas 1–5) |
| Diálogos `aria-modal` con trap | `aria-modal_count=5`; 5 sitios de llamada a `useFocusTrap({…})` (visor, respaldo, editor y borrado de perfiles, importación) | 5 diálogos | 5 = 5 | `F05-T01-tester-static.txt` §1 |
| Sidebar móvil | `inert={isMobile && !open}`; la prueba 5 verifica cerrada→`inert`, abierta→sin `inert`, escritorio→nunca `inert` | 0 regresiones | 3 estados verificados | `-a11y-focus.txt`, `-static.txt` §2 |
| CI `.github/workflows/ci.yml` | PyYAML: `YAML_OK`, `JOB_COUNT=4` (`check-hygiene`, `sqlite`, `pgvector`, `frontend`), `PG_IMAGE=pgvector/pgvector:pg16`, comando de higiene presente | 4 jobs | 4/4 | `F05-T01-tester-ci.txt` |

**Resultado `CA-06`: PASSED.** 5 pruebas ≥ 4 con 0 fallos, traps en los 5 diálogos y sidebar inerte solo en móvil cerrado; CI YAML válido con los cuatro jobs exigidos. La ejecución remota del job `pgvector` no se realiza en local porque `G-7` prohíbe Docker; el criterio exige configuración y parseo, ambos verificados.

---

## 3. `CA-07` — Regresión integral y calidad

| Comando | Resultado reejecutado | Exit |
|---|---|---:|
| `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` (canónico) | `367 passed, 3 skipped, 0 failed, 4 warnings` | 0 |
| `uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` (invertido) | `367 passed, 3 skipped, 0 failed, 4 warnings` | 0 |
| `pnpm test` (en `frontend/`) | `Test Files 20 passed (20)` / `Tests 92 passed (92)` | 0 |
| Foco de las 2 suites nuevas | `Test Files 2 passed (2)` / `Tests 13 passed (13)` = 8 descarga + 5 a11y | 0 |
| `uv run ruff check .` (workdir `backend/`) | `All checks passed!` | 0 |
| `uv run mypy --strict` (workdir `backend/`) | `Success: no issues found in 74 source files` | 0 |
| `pnpm typecheck` / `pnpm lint` / `pnpm build` | 0 errores / 0 errores y 0 advertencias / build OK (2235 módulos) | 0 / 0 / 0 |
| `uv audit --project backend` | `Found no known vulnerabilities and no adverse project statuses in 72 packages` | 0 |
| `pnpm audit` | `No known vulnerabilities found` | 0 |
| `export-contracts.py --check` + `test_contract_guard.py` | drift 0 + `4 passed` | 0 |

**Aritmética verificada:** `365 + 2 = 367` backend en ambos órdenes; `79 + 13 = 92` frontend (`13 = 8 + 5`); `4 + 2 = 6` en la corrida focalizada backend; 20 archivos frontend; 74 archivos mypy; 72 paquetes auditados. Contratos congelados regenerados legítimamente en T01: se valida que el guardián esté en verde y que `--check` no detecte drift, no que permanezcan bytes antiguos.

**Resultado `CA-07`: PASSED.**

---

## 4. Teardown, gates y higiene

- **Teardown:** `STOPPED_PID` y `STOPPED_LISTENER_PORT=8011`; `LISTENERS_AFTER=0` en `8000`/`5173`/`8011`; scratch de la prueba en vivo eliminado y `TEMPORARY_ENTRIES_FINAL=0`. Evidencia: `F05-T01-tester-teardown.txt`.
- **Sin LLM reales:** servidor en vivo con `LLM_ENABLED=false` y `LLM_PROVIDER=disabled`; la bitácora del servidor tiene `SUSPICIOUS=0` (sin `Traceback`/`ERROR`/llamadas a proveedor); los adaptadores exigen consentimiento explícito y usan `httpx.MockTransport` en pruebas. `0` llamadas pagas.
- **Sin Docker:** ningún comando local usó Docker; el único `pgvector/pgvector:pg16` es el servicio del workflow de GitHub Actions (`G-7` intacto en local).
- **Higiene:** `check-hygiene.py = 0 findings (P4=0)` tras cada escritura de evidencia y tras el borrado final; cero rutas de host en reportes/evidencias propias (incluidos stack traces normalizados).
- **Sin Git de escritura, sin `%TEMP%`, sin edición de código, pruebas ni reportes ajenos.** No se iniciaron `F05-T02` ni `F05-T03`.

---

## 5. Incidencias registradas (con los 7 campos obligatorios)

Todas corresponden al **arnés de diagnóstico del propio Tester**, no al producto; ninguna quedó sin resolver.

### INC-T01 — Codificación de consola al capturar `--check`

- **Identificación:** `INC-T01` · `2026-11-22` · `F05-T01` · verificación de contratos · `F05-T01-tester-contracts.txt`.
- **Problema:** la salida capturada mostró `hashes vßlidos` (mojibake) en lugar de `válidos`.
- **Causa:** la canalización de `uv` por PowerShell usó la codepage del host en la primera captura.
- **Solución:** fijar `[Console]::OutputEncoding` y `$OutputEncoding` a UTF-8 y repetir la captura; sin tocar producto.
- **Verificación:** recaptura con texto correcto y `EXIT1=0`.
- **Superficie:** evidencia del Tester.
- **Incertidumbre pendiente:** ninguna.

### INC-T02 — Suposición errónea sobre el formato de `/profiles`

- **Identificación:** `INC-T02` · `2026-11-22` · `F05-T01` · prueba en vivo · `F05-T01-tester-live-download.txt`.
- **Problema:** `AttributeError: 'list' object has no attribute 'get'`; `EXIT_LIVE=1`.
- **Causa:** el script efímero asumió `{items: [...]}` cuando el endpoint devuelve una lista plana.
- **Solución:** adaptar el script de diagnóstico para aceptar ambos formatos, sin modificar código de producto.
- **Verificación:** reintento 1 con `profiles reales count=5`, `upload 201` y descarga Bearer 200; 8/9 (véase INC-T03).
- **Superficie:** `temporary/f05-t01-tester-live.py` (efímero, eliminado).
- **Incertidumbre pendiente:** ninguna.

### INC-T03 — Cookie de sesión enmascaraba la verificación del negativo 401

- **Identificación:** `INC-T03` · `2026-11-22` · `F05-T01` · prueba en vivo · `F05-T01-tester-live-download.txt`.
- **Problema:** `download sin Bearer -> 401` devolvió 200 en el reintento 1 (`LIVE_CHECKS=8/9`).
- **Causa:** el cliente `httpx` conservaba la cookie `doclenz_session` emitida por el login; la petición "sin Bearer" seguía autenticada por cookie (comportamiento legítimo de la API, no defecto).
- **Solución:** descartar la cookie tras cada login para que todas las peticiones usen exclusivamente Bearer, igual que `requestBlob()`.
- **Verificación:** reintento 2 con `LIVE_CHECKS=9/9`, `LIVE_OK`, `EXIT_REINTENTO2=0`; `download sin Bearer -> 401` y `token invalido -> 401` en verde.
- **Superficie:** script efímero del Tester.
- **Incertidumbre pendiente:** ninguna.

### INC-T04 — Falso positivo P4 por ruta absoluta en salida de Vitest

- **Identificación:** `INC-T04` · `2026-11-22` · `F05-T01` · higiene · `F05-T01-tester-frontend.txt`.
- **Problema:** `check-hygiene.py` reportó 1 hallazgo `host path` en la evidencia del Tester (`RUN v4.1.12 <PROJECT_ROOT>/frontend`).
- **Causa:** Vitest emite la ruta con barras `/`; la normalización inicial solo cubría barras `\`.
- **Solución:** normalizar también la variante con `/` y corregir la línea de la evidencia propia.
- **Verificación:** `check-hygiene.py = 0 findings` tras la corrección y en el cierre final.
- **Superficie:** evidencia del Tester.
- **Incertidumbre pendiente:** ninguna.

### INC-T05 — Herramienta de auditoría Python ejecutada desde directorio sin `pyproject.toml`

- **Identificación:** `INC-T05` · `2026-11-22` · `F05-T01` · `uv audit` · `F05-T01-tester-backend-checks.txt`.
- **Problema:** dos intentos (`--project ..` desde `backend/`, y `uv audit` desde la raíz) terminaron con `EXIT=2` (`No pyproject.toml found`).
- **Causa:** invocación incorrecta del comando; el proyecto Python vive en `backend/`.
- **Solución:** ejecutar `uv audit --project backend` desde la raíz, tal como prescribe el paquete.
- **Verificación:** `Found no known vulnerabilities … in 72 packages`, `EXIT3ter=0`.
- **Superficie:** comandos de evidencia del Tester.
- **Incertidumbre pendiente:** ninguna.

---

## 6. Observaciones no bloqueantes (sin `RIESGO ACEPTADO`, sin `G-10`)

1. `UserWarning: Duplicate Operation ID delete_document_…` al generar OpenAPI: patrón preexistente de las factories `F02`/`F03`; esquema determinista, guardia 4/4 y `--check` sin drift. Se sugiere documentar como deuda técnica en `F05-T02/T03`.
2. `js-yaml` no resoluble en el entorno local; se validó el CI con PyYAML 6.0.4 instalado en el venv de `backend/`, sin instalar nada nuevo (Protocolo de Proactividad Obligatoria).
3. El job `pgvector` de GitHub Actions usa un servicio Docker en CI; no se ejecutó en local por `G-7`. La validación exigida por `CA-06` (configuración + YAML) está cubierta.
4. Los tres artefactos se regeneraron legítimamente en T01; el valor del guardián es verificar la integridad actual, no congelar bytes históricos.

---

## 7. Dictamen final

**`PASSED` — `CA-05`, `CA-06`, `CA-07`.** No hay fallos, regresiones, aserciones de ausencia ni aritmética sin verificar. Desglose agregado: backend `367 passed / 3 skipped / 0 failed` en cada orden · frontend `92/92` en 20 archivos · focos `6/6` backend y `13/13` frontend · a11y `5 ≥ 4` · descarga en vivo `9/9` · CI `4/4` jobs · guardia `4/4` + drift `0` · hashes `3/3` · ruff/mypy/typecheck/lint/build/audits/higiene a `0` · teardown `0`. El dictamen se emite con los reportes de Developer y Designer como entrada y sin haber editado código, pruebas ni reportes ajenos.

---

## 8. Evidencias propias

`reports/implementation/F05/evidence/F05-T01-tester-contracts.txt`, `-contracts-guard.txt`, `-backend-canonical.txt`, `-backend-inverted.txt`, `-backend-checks.txt`, `-frontend.txt`, `-a11y-focus.txt`, `-ci.txt`, `-static.txt`, `-live-download.txt`, `-teardown.txt`.
