# P-00 — Fase 0: Entorno, Git, herramientas base e higiene

- **Estado:** `LISTO PARA DESPACHO (AUTORIZADO POR LINO EL 2026-11-21)`
- **Fase del roadmap:** Fase 0 (`F00` en [docs/sdd/tasks.md](../tasks.md))
- **Prioridad:** `P0`
- **Harness asignado:** `Codex`
- **Coordinación:** Architect de fase (retorna al CTO) · Roles autorizados: `Developer`, `Tester`, `Auditor` (`Designer` no participa en `F00`).

---

## 0. Paso previo obligatorio — Verificación de acceso a agentes y skills del harness

Antes de iniciar `F00-T01`, Architect **debe comprobar y declarar expresamente** en el reporte de apertura (y registrar en `STATE.md`):
1. Lectura efectiva de los contratos en `.agents/roles/` (`architect.md`, `developer.md`, `tester.md`, `auditor.md`) y confirmación de si `Codex` puede invocar subagentes independientes para `Developer`, `Tester` y `Auditor`.
2. Lectura/acceso efectivo a las skills asignadas en `.agents/skills/` (para `F00`: especialmente `security-audit` y `root-cause-diagnosis`; y verificar presencia del resto: `browser-qa`, `ui-ux-pro-max`, `impeccable`, `performance-review`).
3. **Invocación correcta y resolución autónoma de ruta/CWD:** los subagentes arrancan en el `workspaceRoot` del harness (no heredan el `cd` del padre). Architect debe pasar siempre en el prompt en memoria de cada subagente la ruta exacta del proyecto (`projects/portfolio/doclenz` o su ruta absoluta de trabajo, recordando que `P4 = 0` aplica a archivos/reportes en disco y nunca a prompts efímeros). Si un probe falla por typo o error de ruta/CWD en la invocación de Architect, debe diagnosticarlo, corregirlo y reintentar autónomamente sin escalar `NEEDS_CONTEXT`. Solo detenerse (`NEEDS_CONTEXT`) si, tras pasar la ruta verificada, existe un bloqueo real de permisos o herramienta del harness.

---

## 1. Objetivo y resultado verificable

Dejar completamente operativo y verificado el esqueleto técnico e higiénico de **DocLenz** sin Docker:
1. Repositorio Git local inicializado (`doclenz`), `.gitignore` estricto y `.env.example` completo (más `.env` local de desarrollo sin claves LLM externas).
2. Entorno Python **3.12** aislado con `uv` en `backend/.venv` (FastAPI + tooling base `pytest`, `ruff`, `mypy`) y esqueleto `frontend/` (Vite + React + TypeScript + Tailwind + `pnpm`, `eslint`, `tsc`, `vitest`) con `typecheck` y `lint` en `0` errores.
3. Script estándar `tools/scripts/check-hygiene.py` (`check:hygiene`) operativo en `0` hallazgos (`P4 = 0` con `\` y `/`, `/@fs/`, secretos, archivos prohibidos en Git) y esqueleto de CI en `.github/workflows/ci.yml` validando sintaxis oficial e incluyendo matriz `SQLite` + servicio `pgvector/pgvector:pg16`.
4. Arranque verificado de `/api/v1/health` en backend y servidor base de frontend con pruebas permanentes iniciales en `tests/` y teardown completo (`0` procesos/puertos activos).

---

## 2. Dependencias y gates de entrada (Checklist DoR)

- **G-1 Alcance y SDD:** `RESUELTO` — Aprobado por Lino el `2026-11-21` (`docs/sdd/`, `docs/architecture/`, `docs/decisions/ADR-001..003`).
- **G-2 Apertura de fase (`F00`):** `RESUELTO` — Aprobado por Lino el `2026-11-21` para ejecución en `Codex`.
- **G-3 Entorno (`.env`):** `RESUELTO PARA F00` — Versionar **solo `.env.example`**; crear `.env` local excluido por `.gitignore` con defaults locales (`DOCLENZ_DB_BACKEND=sqlite`, `LLM_ENABLED=false`, sin claves reales de APIs externas). Nunca escribir valores reales en reportes ni logs.
- **G-4 Base de datos:** `NO APLICA EN F00` (el esquema y migraciones inician en `F01`; en `F00` solo se declara la configuración de `DOCLENZ_DB_BACKEND=sqlite` por defecto y el esqueleto CI).
- **G-5 Servicios externos / APIs LLM:** `NO AUTORIZADO / PENDIENTE` — Sin llamadas externas ni claves reales.
- **G-6 Git / GitHub:** `AUTORIZADO (LOCAL)` — Autorizado `git init` local (rama `main`, nombre de repositorio `doclenz`) y commits locales tras cumplir la regla **«sin reportes, no hay commit»** y `check:hygiene = 0`. **Prohibido `git push` o crear remoto en `F00`** (la publicación remota corresponde a `G-12` o autorización expresa posterior).
- **G-6b Archivos de agentes/IA en GitHub:** `ABIERTO (PERMITIDO SUBIR)` — Se versionan `AGENTS.md`, `STATE.md`, `.agents/`, `docs/sdd/`, `reports/`; por ello **P4 = 0 es obligatorio** desde el primer commit.
- **G-7 Docker / herramientas pesadas:** `NO AUTORIZADO` — Prohibido instalar o ejecutar Docker localmente.
- **G-8 Instalación de dependencias:** `AUTORIZADO PARA F00` — Instalación acotada a Python 3.12 aislado con `uv` (`backend/.venv`) y dependencias base de `backend/` y `frontend/` (`pnpm`). No instalar dependencias pesadas de OCR/embeddings todavía si no se usan en `F00` (se incorporan en `F02`/`F03` según corresponda para mantener Fase 0 ligera y rápida).

---

## 3. Ámbito exclusivo de archivos (sin colisión con otros harnesses)

| Área | Rutas de escritura exclusivas | Rol propietario | ¿Compartido en escritura? |
|---|---|---|---|
| Entorno y Git | `.gitignore`, `.env.example`, `.env` (no versionado), `.github/workflows/ci.yml` | Developer | No |
| Backend base | `backend/pyproject.toml`, `backend/uv.lock`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/core/config.py` | Developer | No |
| Frontend base | `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/tsconfig*.json`, `frontend/vite.config.ts`, `frontend/eslint.config.*`, `frontend/src/*` (esqueleto mínimo) | Developer | No |
| Higiene y scripts | `tools/scripts/check-hygiene.py`, `package.json` raíz ligero (opcional solo para scripts de conveniencia si aporta claridad) | Developer | No |
| Pruebas permanentes | `tests/unit/test_health_and_config.py`, `tests/unit/test_check_hygiene.py`, `tests/frontend/` (smoke mínimo de arranque) | Developer | No |
| Documentación técnica | `docs/runbooks/development-workflow.md` (actualizar con los comandos exactos verificados) | Developer | No |
| Reportes de fase | `reports/implementation/F00/F00-Txx-<rol>.md` + `evidence/`, `reports/audits/F00/`, `reports/verification/F00-architect.md` | Roles de `F00` | No |

- **Permisos tácticos implícitos de Architect (sin retorno al CTO):** ajustes menores de higiene/tooling (`ruff`, `mypy`, `eslint`, `tsc`, normalización de rutas P4, comentarios internos, configuración de `pytest`/`vitest`) que no alteren SDD, ADRs ni gates; registrar siempre en reportes y `STATE.md`.
- **No tocar en `F00`:** no implementar modelos de BD, auth, OCR, búsqueda ni pantallas definitivas de producto (corresponden a `F01`–`F04`).

---

## 4. Tareas de la fase (avanza autónomamente tras cada `PASSED`)

| ID | Tarea | Depende de | Rol | Riesgo | Criterios de aceptación |
|---|---|---|---|---:|---|
| `F00-T01` | Inicializar Git local (`main`, repo `doclenz`), `.gitignore` estricto (`.env`, `.env.*` salvo `.env.example`, `.venv/`, `node_modules/`, `data/`, `*.db`, `*.sqlite*`, `.local/`, `temporary/`, caches) y `.env.example` + `.env` local (defaults SQLite y `LLM_ENABLED=false`) | Verificación paso 0 | Developer | 2 | `CA-01`, `CA-02` |
| `F00-T02` | Configurar `backend/` con Python 3.12 aislado vía `uv` (`FastAPI`, `pydantic-settings`, `pytest`, `ruff`, `mypy`) + endpoint `/api/v1/health` bajo TDD, y `frontend/` con Vite + React + TypeScript + Tailwind vía `pnpm` (`eslint`, `tsc`, `vitest`), dejando `typecheck` y `lint` en `0` errores | `F00-T01` | Developer | 2 | `CA-03`, `CA-04` |
| `F00-T03` | Implementar `tools/scripts/check-hygiene.py` bajo TDD en `tests/unit/test_check_hygiene.py` (detecta rutas absolutas de host `\` y `/`, `/@fs/`, patrones de secretos reales y archivos prohibidos en Git, distinguiendo el catálogo upstream `.agents/skills/ui-ux-pro-max/data/` únicamente en sus ejemplos sintéticos documentados) + `.github/workflows/ci.yml` (sintaxis validada, matriz `SQLite` + servicio `pgvector/pgvector:pg16`) + revisión de Auditor | `F00-T02` | Developer + Auditor | 2 | `CA-05`, `CA-06`, `CA-07` |
| `F00-T04` | Registrar línea base reproducible de hardware/entorno en `docs/runbooks/development-workflow.md` con comandos exactos verificados; comprobar arranque real de `/api/v1/health` y dev/build de `frontend/`, suite completa en verde y teardown limpio (`0` procesos/puertos activos) | `F00-T03` | Developer + Tester | 1 | `CA-08`, `CA-09` |

---

## 5. Criterios de aceptación y verificación

> Métricas no frágiles (`≥ N pruebas, 0 fallos, sin eliminar aserciones previas`). Prohibido usar `%TEMP%` y prohibido `PASSED` con aserciones de ausencia.

| ID | Criterio verificable | Método | Rol verificador | Evidencia requerida |
|---|---|---|---|---|
| `CA-01` | Confirmación explícita de acceso a agentes/subagentes y skills del harness `Codex` registrada antes de `F00-T01` | Documental | Architect / Tester | Registro en `F00-T01-task.md` y `STATE.md` |
| `CA-02` | `git status` inicializado en rama `main`; `.env` local existe y está ignorado por Git (`git check-ignore .env` positivo); `.env.example` documenta todas las variables base sin secretos reales | Documental + CLI | Tester + Auditor | Salida normalizada en `reports/implementation/F00/evidence/` |
| `CA-03` | `backend/` corre sobre Python 3.12 aislado en `backend/.venv` (sin alterar Python 3.14 global); `/api/v1/health` devuelve `200` con `{status, db_backend, llm_enabled}` validado bajo `RED → GREEN → REFACTOR` (`≥ 3 pruebas, 0 fallos`) | TDD (`pytest`) | Tester | Evidencia cronológica `RED/GREEN` + salida `pytest` |
| `CA-04` | `frontend/` compila (`pnpm build`), pasa `tsc --noEmit`, `eslint` y prueba base `vitest` (`≥ 1 prueba, 0 fallos`) en `0` errores; backend pasa `ruff check` y `mypy` en `0` errores | TDD + Static checks | Tester | Salidas `ruff`, `mypy`, `tsc`, `eslint`, `vitest`, `build` |
| `CA-05` | `tools/scripts/check-hygiene.py` detecta positivamente rutas absolutas `\` y `/`, `/@fs/`, secretos y archivos prohibidos (probado con fixtures temporales bajo `tests/unit/test_check_hygiene.py`, `≥ 5 pruebas, 0 fallos`) y sobre el repositorio real devuelve código de salida `0` | TDD (`pytest`) + CLI | Tester + Auditor | Evidencia `RED/GREEN` + ejecución real `check-hygiene` = `0` |
| `CA-06` | `.github/workflows/ci.yml` pasa validación sintáctica YAML/GitHub Actions e incluye `check-hygiene`, `ruff`/`mypy`, `tsc`/`eslint`/`build`, `pytest` en `SQLite` y job preparado con servicio `pgvector/pgvector:pg16` | Documental + validador sintáctico | Tester + Auditor | Salida de validación YAML + revisión `F00-T03-auditor.md` |
| `CA-07` | Auditor emite dictamen en `reports/audits/F00/F00-T03-auditor.md` sobre `.gitignore`, `.env.example`, `check-hygiene`, dependencias (`pip-audit`/`pnpm audit` sin `CRITICAL`/`HIGH` sin dictamen) y `P4 = 0`, sin hallazgos bloqueantes ni etiquetas `RIESGO ACEPTADO` sin `G-10` | Auditoría | Auditor | `reports/audits/F00/F00-T03-auditor.md` |
| `CA-08` | `docs/runbooks/development-workflow.md` documenta comandos exactos probados y línea base local de entorno; arranque real de backend (`/api/v1/health`) y build/arranque de frontend verificados de forma independiente | Integración smoke | Tester | Salida HTTP real + verificación de runbook |
| `CA-09` | Teardown limpio confirmado (`0` servidores/puertos propios activos, `0` artefactos en `%TEMP%`), todos los reportes oficiales presentes antes de cualquier commit local («sin reportes, no hay commit») y `P4 = 0` | Higiene + Teardown | Tester + Architect | Evidencia de puertos/procesos + `git log`/`git status` |

---

## 6. Condiciones de cierre de la fase (DoD)

- `F00-T01` a `F00-T04` con dictamen `PASSED` independiente de Tester en `reports/implementation/F00/F00-Txx-tester.md`.
- Dictamen de Auditor en `reports/audits/F00/F00-T03-auditor.md` sin bloqueantes.
- `ruff`, `mypy`, `tsc`, `eslint`, `pytest`, `vitest`, `frontend build` y `check-hygiene.py` todos en `0`.
- Teardown verificado (`0` procesos/puertos propios activos; `0` archivos en `%TEMP%`).
- `docs/sdd/tasks.md` y `STATE.md` actualizados; commits locales solo con reportes completos (sin `git push`).
- Informe consolidado de retorno en `reports/verification/F00-architect.md` usando la plantilla oficial.
