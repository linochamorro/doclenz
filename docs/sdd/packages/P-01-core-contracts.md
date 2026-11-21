# P-01 — Fase 1: Fundamentos críticos, persistencia dual, auth/RBAC y contratos congelados

- **Estado:** `LISTO PARA DESPACHO (AUTORIZADO POR LINO EL 2026-11-21)`
- **Fase del roadmap:** Fase 1 (`F01` en [docs/sdd/tasks.md](../tasks.md))
- **Prioridad:** `P0`
- **Harness asignado:** `Codex` (última fase secuencial; al cerrar `F01` se habilitan **2 harnesses en paralelo**: `F02 Backend` || `F04 Frontend`)
- **Coordinación:** Architect de fase (retorna al CTO) · Roles autorizados: `Developer`, `Tester`, `Auditor` (**riesgo 3: Auditor obligatorio antes y después**; `Designer` no participa en `F01`).

---

## 0. Paso previo obligatorio — Verificación de acceso y proactividad

Antes de iniciar `F01-T01`, Architect **debe comprobar y registrar** en `reports/implementation/F01/F01-T01-task.md` y `STATE.md`:
1. Acceso operativo real a los contratos `.agents/roles/{architect,developer,tester,auditor}.md`, invocación independiente de subagentes (`Developer`, `Tester`, `Auditor`) pasando **siempre** la ruta exacta del proyecto en el prompt en memoria (`projects/portfolio/doclenz` o su ruta absoluta de trabajo; `P4 = 0` aplica solo a archivos/reportes en disco), y acceso a `.agents/skills/` (`security-audit`, `root-cause-diagnosis`).
2. **Protocolo de Proactividad y Agotamiento Técnico Obligatorio (`2026-11-21`):** prohibido detenerse o escalar `NEEDS_CONTEXT` ante el primer obstáculo o `CommandNotFound`. Antes de escalar cualquier bloqueo, agotar equivalentes reales ya presentes en la toolchain/workspace (`uv audit`, `pnpm audit`, `python -m`, `node`, paquetes en `.venv`/`node_modules`) sin ampliar `G-8`, corregir autónomamente errores propios de ruta/prompt y resolver ajustes tácticos de tooling/lint/P4 con el equipo.

---

## 1. Objetivo y resultado verificable

Entregar los cimientos críticos y contratos congelados de **DocLenz** bajo SDD + TDD, habilitando el trabajo paralelo posterior sin conflictos (`F02 Backend` || `F04 Frontend`):
1. Commit local inicial limpio de `F00` en `main` (cumpliendo «sin reportes, no hay commit» y `check-hygiene = 0`).
2. Dominio puro (`backend/app/domain/`) verificado bajo TDD: perfiles documentales extensibles (5 base + ilimitados), validaciones generales/por perfil, política de cuota segura (mín. 512 MB, alerta 85 %, reserva 2 GB libres, máx. 50 MB/archivo) y matriz RBAC (máx. 4 cuentas activas: 1 `admin` + ≤ 3 `users`, `user` borra solo documentos propios).
3. Persistencia dual (`ADR-001`) con SQLAlchemy 2.0 + Alembic: esquema completo, adaptador `SQLite + FTS5 + vector local` operativo por defecto con `seed` idempotente, adaptador `PostgreSQL + pgvector` listo y conectado en `.github/workflows/ci.yml` contra `pgvector/pgvector:pg16`.
4. Autenticación local segura (`Argon2id` + JWT en cookie `HttpOnly; SameSite=Lax` + Bearer auditable), endpoints `/api/v1/auth/*` y `/api/v1/users/*`, y middlewares RBAC con pruebas negativas completas y doble revisión de Auditor (riesgo 3).
5. Puertos Python congelados (`backend/app/ports/`), especificación OpenAPI v1 congelada (`docs/architecture/openapi-v1.json`), tipos TypeScript generados para frontend (`frontend/src/shared/api/schema.ts`), manifiesto de hash aprobado (`docs/architecture/contracts-manifest.json`) y **guardia automatizada de hash de contrato** (`tests/unit/test_contract_guard.py`).

---

## 2. Dependencias y gates de entrada (Checklist DoR)

- **Fases previas requeridas:** `F00` cerrada y aprobada por revisión CTO (`check-hygiene = 0`, `ruff`/`mypy`/`tsc`/`eslint`/`build` en 0, `uv audit`/`pnpm audit` limpios).
- **G-1 Alcance y SDD:** `RESUELTO` (2026-11-21).
- **G-2 Apertura de fase (`F01`):** `RESUELTO` — Aprobado por Lino el `2026-11-21` para ejecución en `Codex`.
- **G-3 Entorno (`.env`):** `RESUELTO LOCAL` — Actualizar `.env.example` (y `.env` local ignorado) solo con variables no secretas necesarias para `F01` (`DOCLENZ_DB_URL`, `DOCLENZ_AUTH_SECRET` placeholder en `.env.example`, `DOCLENZ_STORAGE_PATH=data/documents`). Nunca imprimir valores de `.env` en reportes o logs.
- **G-4 Base de datos:** `RESUELTO PARA F01` — Autorizado crear BD local `SQLite` (dentro de `data/`, ignorado por Git), ejecutar migraciones Alembic y `seed` reproducible local/tests; sin tocar datos ajenos ni usar Docker.
- **G-5 Servicios externos / APIs LLM:** `NO AUTORIZADO / PENDIENTE` — Sin llamadas externas ni claves reales.
- **G-6 Git / GitHub:** `AUTORIZADO SOLO LOCAL` — Ejecutar el commit local inicial de `F00` y commits locales por tarea cerrada cumpliendo estrictamente «sin reportes, no hay commit» y `check-hygiene = 0`. **Prohibido `git push` o crear remoto en `F01`.**
- **G-6b Archivos de agentes/IA en GitHub:** `ABIERTO (PERMITIDO SUBIR)` — Mantener `P4 = 0` continuo.
- **G-7 Docker / herramientas pesadas:** `NO AUTORIZADO` — Prohibido instalar o ejecutar Docker localmente.
- **G-8 Instalación de dependencias (`F01`):** `AUTORIZADO PARA F01` — Dependencias de núcleo backend (`sqlalchemy>=2.0`, `alembic`, `pwdlib[argon2]`, `pyjwt`, `psycopg[binary]`, `pgvector`, `numpy`, `python-multipart` si se necesita para contratos) y generador liviano de tipos OpenAPI → TypeScript (o script determinista verificado) en `frontend/`. **No instalar aún OCR/embeddings pesados (`rapidocr`, `fastembed`, `pymupdf`)** — corresponden a `F02`/`F03`.

---

## 3. Ámbito exclusivo de archivos

| Área | Rutas de escritura exclusivas | Rol propietario | ¿Compartido en escritura? |
|---|---|---|---|
| Dominio, puertos y núcleo | `backend/app/domain/**`, `backend/app/ports/**`, `backend/app/core/**`, `backend/app/main.py` | Developer | No |
| Persistencia y migraciones | `backend/app/adapters/db/**`, `backend/alembic/**`, `backend/alembic.ini` | Developer | No |
| Módulos F01 | `backend/app/modules/auth/**`, `backend/app/modules/users/**`, `backend/app/modules/contracts/**` (stubs tipados de esquema v1 donde proceda) | Developer | No |
| Contratos congelados y tipos | `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `tools/scripts/export-contracts.py` | Developer | No |
| Dependencias y CI | `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `frontend/pnpm-lock.yaml`, `.env.example`, `.github/workflows/ci.yml` | Developer | No |
| Pruebas permanentes | `tests/unit/**`, `tests/integration/**` | Developer | No |
| Documentación técnica | `docs/architecture/03-data-model-and-storage-contract.md`, `docs/architecture/04-api-and-component-contract.md`, `docs/runbooks/development-workflow.md` | Developer | No |
| Reportes de fase | `reports/implementation/F01/**`, `reports/audits/F01/**`, `reports/verification/F01-architect.md` | Roles de `F01` | No |

- **Permisos tácticos implícitos de Architect (sin retorno al CTO):** ajustes menores de higiene/tooling (`ruff`, `mypy`, `eslint`, `tsc`, normalización P4, comentarios internos, fixtures, regeneración sincronizada de tipos/hash mientras `F01` está en curso); registrar siempre en reportes y `STATE.md`.

---

## 4. Tareas de la fase (avanza autónomamente tras cada `PASSED`)

| ID | Tarea | Depende de | Rol | Riesgo | Criterios de aceptación |
|---|---|---|---|---:|---|
| `F01-T01` | Commit local inicial de `F00` en `main` (`G-6`) + dominio puro TDD (`backend/app/domain/`): perfiles extensibles (5 iniciales + creación ilimitada), validaciones generales/por perfil sin contaminación cruzada, política de cuota (mín. 512 MB, alerta 85 %, reserva 2 GB, máx. 50 MB) y reglas RBAC (máx. 4 cuentas, `user` borra solo documentos propios) | Paso 0 | Developer | 2 | `CA-01`, `CA-02` |
| `F01-T02` | Capa de persistencia dual (`ADR-001`): modelos SQLAlchemy 2.0 completos, migraciones Alembic compatibles SQLite/PostgreSQL, adaptador `SQLite + FTS5 + vector local` por defecto, adaptador `PostgreSQL + pgvector` + actualización de `.github/workflows/ci.yml` para correr integración contra `pgvector/pgvector:pg16` + `seed` idempotente (`1 admin`, `1 user`, 5 perfiles base) | `F01-T01` | Developer | 3 | `CA-03`, `CA-04` |
| `F01-T03` | Autenticación local (`Argon2id` + JWT cookie `HttpOnly; SameSite=Lax` + Bearer), endpoints `/api/v1/auth/*` y `/api/v1/users/*`, middlewares RBAC y pruebas negativas exhaustivas + **revisión previa y posterior de Auditor (riesgo 3)** | `F01-T02` | Developer + Auditor | 3 | `CA-05`, `CA-06` |
| `F01-T04` | Congelamiento de contratos REST v1 (`/api/v1/...`) y puertos Python (`backend/app/ports/`): exportar `docs/architecture/openapi-v1.json`, generar `frontend/src/shared/api/schema.ts`, fijar `docs/architecture/contracts-manifest.json` con SHA-256 aprobado y crear guardia automatizada `tests/unit/test_contract_guard.py` + revisión final de Auditor de `F01` | `F01-T03` | Developer + Auditor | 3 | `CA-07`, `CA-08`, `CA-09` |

---

## 5. Criterios de aceptación y verificación

> Métricas no frágiles (`≥ N pruebas, 0 fallos, sin eliminar aserciones previas`). Prohibido usar `%TEMP%`, prohibido aserciones de ausencia como `PASSED` y prohibido `RIESGO ACEPTADO` sin `G-10`.

| ID | Criterio verificable | Método | Rol verificador | Evidencia requerida |
|---|---|---|---|---|
| `CA-01` | Paso 0 verificado (subagentes y skills) + commit local inicial limpio de `F00` en `main` con `check-hygiene = 0` | Documental + CLI | Architect / Tester | `F01-T01-task.md`, `git log -n 1`, `check-hygiene` |
| `CA-02` | Dominio puro en `backend/app/domain/` validado bajo `RED → GREEN → REFACTOR` en `tests/unit/` (`≥ 18 pruebas nuevas, 0 fallos`): perfiles, validaciones generales/por perfil sin fuga cruzada, cuota 512 MB / 85 % / 2 GB reserva / 50 MB archivo, RBAC máx. 4 cuentas y `user` borra solo propios | TDD (`pytest`) | Tester | Evidencia cronológica `RED/GREEN` + salida `pytest` |
| `CA-03` | Migraciones Alembic aplican limpiamente (`upgrade head` y `downgrade`/`upgrade` en BD de prueba aislada SQLite), tabla virtual `FTS5` creada y sincronizada, vector local operativo y `seed` idempotente (ejecutar `seed` 2 veces no duplica usuarios ni perfiles) | TDD + Integración | Tester | Salidas Alembic + `pytest tests/integration/` (`≥ 8 pruebas, 0 fallos`) |
| `CA-04` | Adaptador `PostgreSQL + pgvector` implementado tras el mismo puerto (`DocumentRepositoryPort` / `HybridSearchPort`), pruebas de contrato dual preparadas y `.github/workflows/ci.yml` actualizado y parseado (YAML válido) para ejecutar migraciones e integración contra `pgvector/pgvector:pg16` en CI Linux | TDD + Validación CI | Tester + Auditor | Tests de contrato + validación YAML CI |
| `CA-05` | Auth + RBAC funcionando de punta a punta en FastAPI con persistencia real SQLite: login/logout/me/preferences, CRUD de usuarios por `admin`, rechazo del 5.º usuario activo (`409 USER_LIMIT_REACHED`), bloqueo de auto-eliminación del único `admin`, rechazo `403` para `user` en rutas admin y en borrado de documento ajeno (`≥ 12 pruebas de integración, 0 fallos`) | TDD + Integración HTTP | Tester | Evidencia `RED/GREEN` + salida `tests/integration/` |
| `CA-06` | Auditor (riesgo 3) emite revisión previa (`F01-T03-auditor-pre.md` o sección inicial en `reports/audits/F01/F01-T03-auditor.md`) y revisión posterior tras verificación funcional (`READY` o sin bloqueantes): hashing Argon2id, cookies `HttpOnly; SameSite=Lax`, secretos sin fuga, RBAC negativo, `uv audit` y `pnpm audit` sin `CRITICAL`/`HIGH` sin dictamen | Auditoría (riesgo 3) | Auditor | `reports/audits/F01/F01-T03-auditor.md` |
| `CA-07` | Puertos Python (`DocumentRepositoryPort`, `HybridSearchPort`, `OcrPort`, `EmbeddingPort`, `StoragePort`, `LlmProviderPort`) definidos con tipado estricto (`mypy --strict` = 0); `docs/architecture/openapi-v1.json` y `frontend/src/shared/api/schema.ts` generados y sincronizados (`tsc --noEmit` + `eslint` + `pnpm build` en 0) | Contratos + Static checks | Tester | Salidas `mypy`, `ruff`, `tsc`, `eslint`, `build` |
| `CA-08` | Guardia de contrato (`tests/unit/test_contract_guard.py`) compara el hash SHA-256 real del OpenAPI y del esquema TS generados contra `docs/architecture/contracts-manifest.json` (falla positivamente si hay *drift* y pasa en estado sincronizado; `≥ 3 pruebas, 0 fallos`) | TDD (`pytest`) | Tester + Auditor | Evidencia `RED/GREEN` + dictamen en `reports/audits/F01/F01-T04-auditor.md` |
| `CA-09` | Suite global en verde (`pytest`, `vitest`, `ruff`, `mypy`, `tsc`, `eslint`, `pnpm build`), `uv audit` y `pnpm audit` evaluados sin `CRITICAL`/`HIGH` sin dictamen, `check-hygiene.py = 0` (`P4 = 0`), teardown limpio (`0` listeners/procesos, `0` archivos en `%TEMP%`), docs actualizadas y commits locales solo tras reportes completos (sin `git push`) | Higiene + Teardown | Tester + Architect | Evidencias en `reports/implementation/F01/evidence/` + `reports/verification/F01-architect.md` |

---

## 6. Condiciones de cierre de la fase (DoD)

- `F01-T01` a `F01-T04` en `PASSED` por Tester independiente.
- Revisión previa y posterior de Auditor (riesgo 3) cerrada en `reports/audits/F01/` sin hallazgos críticos/altos abiertos ni `RIESGO ACEPTADO` sin `G-10`.
- `openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `contracts-manifest.json` congelados con guardia de hash verde (habilitando el despacho inmediato en paralelo de `F02 Backend` || `F04 Frontend`).
- `ruff`, `mypy`, `tsc`, `eslint`, `pytest`, `vitest`, `pnpm build` y `check-hygiene.py` todos en `0`; teardown en `0`.
- `docs/sdd/tasks.md` y `STATE.md` actualizados; commits locales limpios (sin `git push`); informe de retorno en `reports/verification/F01-architect.md`.
