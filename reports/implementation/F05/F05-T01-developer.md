# F05-T01 — Reporte del Developer

- **Fase:** `P-05a` / `F05-T01` · **Rol:** Developer · **Estado:** `DONE` · **Fecha:** `2026-11-22`
- **Criterios cubiertos en este entregable:** `CA-05`, `CA-07` (integración backend, contratos y CI). La a11y diferida de `F04`, el cliente frontend y la batería E2E son competencia del Designer y del Tester dentro de la misma tarea.
- **Dependencia:** `F05-T00` cerrado por Tester. No se inicia `F05-T02` ni `F05-T03`.

---

## 1. Archivos modificados

| Archivo | Cambio |
|---|---|
| `backend/app/main.py` | Conserva `create_app()` (base `F01`) y añade `_build_full_app()` + `__getattr__` (PEP 562) para exponer una única app real con todos los routers. |
| `tests/unit/test_full_api_mount.py` | **Nuevo.** 2 pruebas: montaje de las 14 operaciones v1 exigidas y uso real de la composición `F03`. |
| `docs/architecture/openapi-v1.json` | Regenerado por `export-contracts.py`. |
| `frontend/src/shared/api/schema.ts` | Regenerado por `export-contracts.py` (único archivo frontend tocado). |
| `docs/architecture/contracts-manifest.json` | Regenerado por `export-contracts.py`. |
| `.github/workflows/ci.yml` | Reorganizado en 4 jobs: `check-hygiene`, `sqlite`, `pgvector`, `frontend`. |
| `docs/architecture/00-overview.md` | Nueva §4 con la decisión de integración global. |
| `docs/runbooks/development-workflow.md` | Nueva §6 con comandos de contratos, orden invertido y validación YAML. |

Sin cambios en `backend/pyproject.toml`, `backend/uv.lock`, `tools/scripts/export-contracts.py`, `docs/architecture/04-api-and-component-contract.md`, `STATE.md` ni `docs/sdd/tasks.md`. Sin dependencias nuevas, sin Docker, sin LLM reales, sin Git y sin `%TEMP%`.

---

## 2. Desglose aritmético por criterio

| Criterio | Comprobación | Conteo | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-05` ( routers v1 ) | `test_full_api_mount.py` = 2 | **2** | ≥ 1 | 2/2 ✔ |
| `CA-05` ( guardia de contratos ) | `test_contract_guard.py` = 4 + `export-contracts.py --check` | **4 + 1** | 4/4 | 4/4 + drift 0 ✔ |
| Focalizada | 2 (integración) + 6 (regresión OpenAPI/health) + 1 (aislamiento OCR) | **9** | — | 9/9, 0 fallos ✔ |
| `CA-07` ( suite backend ) | línea base 365 + 2 nuevas | **367** | — | canónico 367/3 skipped/0 fallos; invertido 367/3 skipped/0 fallos ✔ |
| `CA-06` ( CI ) | 4 jobs parseados + imagen `pgvector/pgvector:pg16` | **4/4** | 4 | 4/4 ✔ |
| Cualidad | `ruff`, `mypy --strict`, `uv audit`, `tsc` | **0 / 74 archivos / 72 paquetes / 0** | 0 | todo en 0 ✔ |

`pytest --collect-only -q` confirma 6 elementos (2 nuevos + 4 de la guardia). La suma es exacta: `365 + 2 = 367`.

---

## 3. Ciclo TDD (RED → GREEN → REFACTOR)

- **RED** (`F05-T01-red.txt`): las 2 pruebas nuevas fallan. Faltan 7 operaciones (`/documents` POST, `import-folder`, `evals`, `profiles`, `query`, `search`, `settings`) y el estado `search_embedding_adapter`. EXIT=1.
- **GREEN** (`F05-T01-green.txt`): `app.main` compone la app completa; 2/2 + 6/6 + 1/1 = 9 pruebas, EXIT=0. Se conserva el aislamiento OCR de F02 (subprocess sin `rapidocr_onnxruntime` cargado).
- **REFACTOR** (`F05-T01-refactor.txt`): la composición se materializa bajo demanda con `__getattr__`, se documenta la decisión y se verifica el conteo. Sin cambio de contrato de dominio.

---

## 4. Resultados de export, guardia, CI y YAML

| Verificación | Comando | Resultado |
|---|---|---|
| Regeneración | `uv run --project backend python tools/scripts/export-contracts.py` | `Contratos exportados y hashes validados`, EXIT=0 |
| Sin drift | `uv run --project backend python tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos`, EXIT=0 (también en la verificación final) |
| Guardia SHA-256 | `uv run python -m pytest ../tests/unit/test_contract_guard.py -q` | `4 passed`, EXIT=0 |
| Suite canónica | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | `367 passed, 3 skipped, 0 failed`, EXIT=0 |
| Suite invertida | `uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` | `367 passed, 3 skipped, 0 failed`, EXIT=0 |
| Lint / tipos | `uv run ruff check .` / `uv run mypy --strict` | `All checks passed!` / `no issues found in 74 source files`, EXIT=0 |
| Auditoría dependencias | `uv audit --project backend` | 0 vulnerabilidades, 0 estados adversos en 72 paquetes, EXIT=0 |
| Sintaxis CI | `yaml.safe_load` con PyYAML 6.0.4 | `YAML OK`, 4 jobs, imagen `pgvector/pgvector:pg16`, EXIT=0 |
| Frontend (sanity) | `pnpm --dir frontend typecheck` | `tsc --noEmit`, EXIT=0 |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)`, EXIT=0 (tras cada escritura y al cierre) |

**SHA-256 final de los tres artefactos generados** (idempotentes; el manifiesto coincide byte a byte):

| Artefacto | SHA-256 |
|---|---|
| `docs/architecture/openapi-v1.json` | `9ba88bdb9c4970734173fdc112dde9a23438b9aca2a20e51a3b703ba2f697567` |
| `frontend/src/shared/api/schema.ts` | `ebdc36ff65b36ddeb6a194e9aac42ad5f27fb02e86e5de0b3b124e64c4c2f745` |
| `docs/architecture/contracts-manifest.json` | `30927b4d739e1e783d01395ac01c23c5034032eb74c4d9f37161c15dd13f072d` |

---

## 5. Evidencia

`reports/implementation/F05/evidence/F05-T01-{red,green,refactor,contracts,ci,backend-checks}.txt`. Todas las salidas están normalizadas a `<PROJECT_ROOT>` y `<USERPROFILE>`; sin rutas de host, secretos ni `%TEMP%`.

---

## 6. Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| RED: 2 pruebas nuevas fallan; faltan 7 rutas y el estado de búsqueda. | `main.py` sólo montaba los routers de `F01` (`app = create_app()`). | `CA-05` no estaba cubierto; el OpenAPI exportado era incompleto. | Añadir `_build_full_app()` reutilizando `create_f03_app()` (que a su vez reutiliza `create_f02_app()`). | GREEN 2/2; 14 operaciones v1 presentes en `app.openapi()`. | `backend/app/main.py`, `tests/unit/test_full_api_mount.py` | El Tester debe repetir la comprobación de forma independiente. |
| Primer GREEN: `ImportError: cannot import name 'create_f02_app' from partially initialized module`. | Importación eager de los factories al importar `app.main`: si el punto de entrada era `ingestion.app_factory`, el ciclo `app.main → search.app_factory → ingestion.app_factory` encontraba el módulo a medio definir. | Rompía la suite de integración de F02 y cualquier importación directa del factory. | Construcción diferida con `__getattr__` (PEP 562): la app se materializa en el primer acceso, cuando todos los módulos ya cargaron, y se cachea en `globals()`. Ningún factory fue modificado. | GREEN [3] 1/1; suite completa en ambos órdenes 367/0 fallos. | `backend/app/main.py` | Ninguna conocida. |
| GREEN: la aserción sobre `route.path` del endpoint `import-folder` fallaba aunque el OpenAPI sí lo contenía. | FastAPI agrupa los routers incluidos en objetos `_IncludedRouter` con `path=""`, no los aplana en `app.routes`. | Falsa negativa en la prueba nueva. | Verificar la composición real por el estado que sólo fija `create_f03_app()` y por la presencia de la ruta en `app.openapi()["paths"]`. | 2/2 en verde. | `tests/unit/test_full_api_mount.py` | Ninguna conocida. |
| Primera corrida de contratos: script no encontrado y guardia con `No module named pytest`; el traceback contenía rutas del perfil de usuario. | Ejecutar `export-contracts.py` desde `backend/` con `--project backend` y la guardia con el intérprete equivocado. | Evidencia temporal con P4; no se escribió como definitiva. | Ejecutar el export desde la raíz con `--project backend`, la guardia desde `backend/`, y normalizar también `<USERPROFILE>`. Regeneración determinista: los hashes finales son idénticos y `--check` da drift 0. | `F05-T01-contracts.txt` sin rutas de host; `check-hygiene = 0`. | comandos de evidencia | Ninguna conocida. |
| Hallazgo transitorio de higiene: `tests/frontend/f05-t01-download.test.tsx: host path`. | Una ruta relativa al endpoint de descarga de documentos coincide con el regex de rutas POSIX del escáner. | `check-hygiene = 1` durante unas corridas intermedias. | Archivo fuera de mi alcance (Designer). No lo modifiqué; el agente propietario lo ajustó en paralelo. | `check-hygiene = 0` en la verificación final y tras el reporte. | `tests/frontend/**` (Designer) | El Tester debe confirmarlo en su propia corrida. |
| Aviso `UserWarning: Duplicate Operation ID delete_document_...` al generar el OpenAPI. | Coexisten el router de contratos (documentación) y el router de ingesta (precedencia de DELETE de F02) con la misma función. | Aviso no bloqueante; 0 fallos, esquema determinista. | No alterar: patrón preexistente en las factories ya usadas por F02/F03. | Guardia 4/4 y `--check` sin drift en tres ejecuciones. | `modules/contracts`, `modules/ingestion` | Tester/Auditor pueden decidir si se documenta como deuda técnica. |
| `js-yaml` no resoluble desde el entorno local del proyecto. | No está instalado en `frontend/node_modules` ni globalmente. | No se podía usar el validador preferido por el encargo. | Usar PyYAML 6.0.4, ya presente en el venv de `backend/` (equivalente instalado), sin instalar nada nuevo. | `F05-T01-ci.txt`: YAML OK, 4 jobs, imagen correcta. | validación de `.github/workflows/ci.yml` | Ninguna conocida. |

---

## 7. Límites y handoff

- `backend/app/main.py` expone la app completa sin duplicar la lógica de los factories; éstos siguen intactos y son usados por las pruebas de F02/F03.
- Los tres artefactos generados no se editaron a mano; cualquier cambio futuro debe pasar por `export-contracts.py`.
- El job `pgvector` de CI usa `pgvector/pgvector:pg16` en modo servicio; el job `sqlite` usa los defaults locales y el job `frontend` ejecuta typecheck, lint, pruebas y build.
- No se han tocado `STATE.md`, `tasks.md` ni el contrato visual del Designer. Queda para Tester la verificación independiente de `CA-05`/`CA-06`/`CA-07` y para el Architect el cierre de la tarea.
- Sin emisión de juicios de verificación propios; los veredictos quedan para el Tester. Sin `RIESGO ACEPTADO` y sin `G-10`.
