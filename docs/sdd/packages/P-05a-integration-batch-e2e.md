# P-05a — Fase Final (Bloque 1): Carga por lote desde carpeta (`RF-02b`), integración global, Gate E2E Human-Like intenso y benchmark

- **Estado:** `LISTO PARA DESPACHO (AUTORIZADO POR LINO EL 2026-11-22)`
- **Fase del roadmap:** Fase Final — Bloque 1 (`F05-T00` a `F05-T03` en [docs/sdd/tasks.md](../tasks.md))
- **Prioridad:** `P0`
- **Harness asignado:** `OpenCode` (1 solo harness integrador para `backend/` + `frontend/` + `README.md` + E2E)
- **Coordinación:** Architect de `F05` (retorna al CTO al cerrar `F05-T03` para abrir la pausa obligatoria de **pruebas exploratorias de Lino `F05-T04`**) · Roles autorizados: `Developer`, `Designer`, `Tester`, `Auditor` (**riesgo 3: Auditor PRE y POST obligatorio en `F05-T00`**).

---

## 0. Paso previo obligatorio — Verificación de acceso, proactividad y reglas vigentes (`2026-11-22`)

1. **Verificación de agentes y skills (Paso 0):** confirmar y registrar en `reports/implementation/F05/F05-T00-task.md` y `STATE.md` el acceso operativo a `.agents/roles/{architect,developer,designer,tester,auditor}.md`, invocación independiente de subagentes pasando **siempre** la ruta exacta del proyecto en memoria (`projects/portfolio/doclenz` o su ruta absoluta; `P4 = 0` aplica solo a archivos/reportes en disco), y acceso a `.agents/skills/{security-audit,browser-qa,impeccable,performance-review,root-cause-diagnosis}/`.
2. **Protocolo de Proactividad Obligatoria:** agotar equivalentes locales ya presentes antes de declarar `NEEDS_CONTEXT` (p. ej. `playwright.exe` global ya detectado o Chromium/Edge local; `uv audit`, `pnpm audit`, `js-yaml`).
3. **3 reglas operativas activas (`2026-11-22`):** desglose aritmético de pruebas por criterio `≥ N`, normalización P4 a `<PROJECT_ROOT>` también en stack traces/volcados de error, y **`check-hygiene.py = 0` tras cada escritura de evidencia o reporte**.

---

## 1. Objetivo y resultado verificable

Dejar **DocLenz** completamente integrado de punta a punta, verificado con una batería **E2E Human-Like intensa** (cubriendo todos los módulos y los errores humanos más frecuentes) y listo para las **pruebas exploratorias manuales de Lino (`F05-T04`)**:
1. **`RF-02b` (Ingesta por lote desde carpeta local del sistema):** backend `POST /api/v1/documents/import-folder` habilitado para **`admin` y `user`** (decisión de Lino `2026-11-22`) con todas las guardas de seguridad de rutas/symlinks/cuota/50 MB/*magic bytes* + OCR + indexación híbrida + resumen `imported`/`skipped`/`failed`, y modal/pestaña «Importar carpeta» en Biblioteca (`frontend/`), con doble revisión de Auditor (riesgo 3) y aislamiento del estado global OCR de `F02`.
2. **Integración global real (`backend/app/main.py` + `frontend/`):** todos los routers montados (`F01` + `F02` + `RF-02b` + `F03`), regeneración única de `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y `docs/architecture/contracts-manifest.json` (`test_contract_guard.py` verde), descarga autenticada verificada en vivo (`INFO-01`), mejoras de accesibilidad de `F04` (*focus trap* en diálogos y sidebar móvil `inert` cuando está cerrado) y CI dual (`SQLite` + `pgvector/pgvector:pg16`) verificado.
3. **`README.md` natural en la voz de Lino + Gate E2E Human-Like INTENSO sin muletas (`tests/e2e/`):**
   - `README.md` redactado con **tono humano y natural como si lo escribiera Lino** (prohibidas frases robóticas de proceso interno como *«queda pendiente de autorización de humano»*, *«Gate G-xx»* o *«dictamen de Tester»*).
   - Arranque literal con los comandos del `README.md` y cuentas del `seed`, sin `page.route`, overrides ni muletas, ejecutando **≥ 20 escenarios E2E intensos** en modo `continue-on-failure` (todos los flujos + errores humanos más frecuentes) y generando **capturas reales Claro y Oscuro en `docs/images/`**.
4. **Benchmark real medido** (CPU/RAM/tiempos de OCR, búsqueda híbrida, lote de carpeta y *Evals*) documentado en arquitectura y `README.md`.

---

## 2. Dependencias y gates de entrada

- **Precondiciones cerradas:** `F00`, `F01`, `F02`, `F03` y `F04` cerradas conformes (12 commits limpios en `main` hasta `ecd7feb`, 332 backend + 69 frontend pruebas en verde, `check-hygiene = 0`).
- **G-2 (`P-05a`):** `RESUELTO` (2026-11-22) para `F05-T00` a `F05-T03`. **NO ejecutar `F05-T05` ni `F05-T06` (`G-11`/`G-12`) en este bloque**: detener y retornar al CTO/Lino al cerrar `F05-T03` para la pausa exploratoria `F05-T04`.
- **G-3 (`.env` local) y G-4 (SQLite local + Alembic + seed):** `RESUELTOS`.
- **G-5 (APIs LLM reales) y G-7 (Docker):** `NO AUTORIZADOS`.
- **G-6 (Git local):** `AUTORIZADO LOCAL EN MAIN` — commits locales limpios por tarea cerrada cumpliendo «sin reportes, no hay commit» y `check-hygiene = 0`. **Prohibido `git push` o crear remoto.**
- **G-6b (Archivos IA en GitHub):** `ABIERTO (P4 = 0 obligatorio)`.
- **G-8 (`F05`):** `AUTORIZADO ACOTADO PARA PLAYWRIGHT` — usar `playwright` / `@playwright/test` si falta en el entorno local del proyecto para ejecutar `tests/e2e/` contra navegador real (reutilizando Chromium/Edge ya presente cuando sea posible, sin instalar Docker ni paquetes ajenos; auditar con `pnpm audit`/`uv audit`).

---

## 3. Ámbito exclusivo de archivos (`P-05a`)

| Área | Rutas de escritura | Rol propietario |
|---|---|---|
| Backend `RF-02b` e integración | `backend/app/modules/ingestion/**`, `backend/app/adapters/ocr/**` (aislamiento estado global), `backend/app/main.py`, `backend/pyproject.toml`, `backend/uv.lock` | Developer |
| Contratos unificados | `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `tools/scripts/export-contracts.py` | Developer |
| Frontend `RF-02b`, integración y a11y | `frontend/src/**`, `frontend/package.json`, `frontend/pnpm-lock.yaml` | Designer / Developer |
| Pruebas permanentes | `tests/unit/**`, `tests/integration/**`, `tests/frontend/**`, `tests/e2e/**` | Developer / Designer / Tester (evidencias) |
| CI, docs, README y capturas | `.github/workflows/ci.yml`, `README.md`, `docs/images/*.png`, `docs/architecture/{00-overview,04-api-and-component-contract}.md`, `docs/runbooks/development-workflow.md` | Developer / Designer |
| Reportes y estado | `reports/implementation/F05/**`, `reports/audits/F05/**`, `reports/verification/F05a-architect.md`, `docs/sdd/tasks.md`, `STATE.md` | Roles de `F05` |

---

## 4. Tareas del bloque (`F05-T00` a `F05-T03`)

| ID | Tarea | Depende de | Rol | Riesgo | Criterios |
|---|---|---|---|---:|---|
| `F05-T00` | **Ingesta por lote desde carpeta local (`RF-02b`, `admin` y `user`):** `POST /api/v1/documents/import-folder` (`folder_path`, `profile_id`, `recursive=false`, bloqueo de directorios críticos del SO como Windows/System32/etc/proc, anti-symlinks, profundidad máx. 5, *magic bytes* ≤ 50 MB, cuota/reserva 2 GB con parada limpia al 100 %, OCR + indexación híbrida + resumen `imported`/`skipped`/`failed`, `uploaded_by = current_user.id`) + UI «Importar carpeta» en Biblioteca (`frontend/`, *Mesa de trabajo Navy*, 0 gradientes, ES/EN) + aislamiento estado global OCR `F02` + **Auditor PRE y POST (riesgo 3)** | Paso 0 | Developer + Designer + Auditor | 3 | `CA-01`, `CA-02`, `CA-03`, `CA-04` |
| `F05-T01` | **Integración global `backend/` + `frontend/`:** montar todos los routers (`F01`+`F02`+`RF-02b`+`F03`) en `backend/app/main.py`, regenerar `openapi-v1.json` + `frontend/src/shared/api/schema.ts` + `contracts-manifest.json` (`test_contract_guard.py` verde), alinear cliente frontend a API real (sin mocks), verificar descarga autenticada (`INFO-01`), aplicar *focus trap* en diálogos y sidebar móvil `inert` (`F04`), y actualizar/validar `.github/workflows/ci.yml` dual (`SQLite` + `pgvector/pgvector:pg16`) | `F05-T00` | Developer + Designer + Tester | 3 | `CA-05`, `CA-06`, `CA-07` |
| `F05-T02` | **`README.md` (tono humano en voz de Lino) + Gate E2E Human-Like INTENSO sin muletas (`tests/e2e/`, `continue-on-failure`):** arrancar literalmente con los comandos del `README.md` y cuentas del `seed`, ejecutar **≥ 20 escenarios reales** cubriendo todos los módulos y errores humanos frecuentes, corregir con TDD cualquier fallo real encontrado y generar **capturas reales Claro y Oscuro en `docs/images/`** enlazadas en `README.md` | `F05-T01` | Developer + Designer + Tester | 3 | `CA-08`, `CA-09`, `CA-10` |
| `F05-T03` | **Benchmark medido de rendimiento/recursos + entrega para pruebas exploratorias de Lino (`F05-T04`):** medir tiempos/RAM/CPU en OCR, búsqueda híbrida, ingesta por lote y *Evals*, documentar matriz mínima/recomendada en `README.md` y `00-overview.md`, verificar teardown limpio y entregar guía de pruebas exploratorias para Lino en `reports/verification/F05a-architect.md` | `F05-T02` | Developer + Tester | 2 | `CA-11`, `CA-12` |

---

## 5. Criterios de aceptación y verificación

| ID | Criterio verificable | Método | Verificador | Evidencia |
|---|---|---|---|---|
| `CA-01` | Paso 0 verificado (acceso de `OpenCode` a los 5 roles y skills `security-audit`, `browser-qa`, `impeccable`, `performance-review`, `root-cause-diagnosis`) | Documental | Architect / Tester | `F05-T00-task.md` |
| `CA-02` | `POST /api/v1/documents/import-folder` bajo `RED → GREEN → REFACTOR` (`≥ 14 pruebas backend, 0 fallos`): habilitado para `admin` y `user`, rechaza rutas inexistentes/archivo/críticas del SO/symlinks fuera de raíz, respeta `recursive` y profundidad máxima, aplica *magic bytes* ≤ 50 MB y cuota 100 % con parada limpia, procesa carpeta mixta en `continue-on-error` devolviendo `imported`/`skipped`/`failed`, indexa en OCR + búsqueda híbrida y atribuye `uploaded_by` correctamente | TDD + Integración | Tester | Evidencia `RED/GREEN` + `pytest` |
| `CA-03` | UI «Importar carpeta» en Biblioteca bajo TDD (`≥ 6 pruebas frontend, 0 fallos`, 0 gradientes, ES/EN, Claro/Oscuro, accesible) + aislamiento del estado global OCR de `F02` (suite backend pasa en orden canónico e invertido) | TDD (`vitest` + `pytest`) | Tester | Evidencia `RED/GREEN` + `vitest`/`pytest` |
| `CA-04` | Auditor PRE y POST (riesgo 3) sobre `RF-02b` (path traversal, bloqueo rutas SO, anti-symlinks, DoS por cantidad/profundidad/tamaño, cuota, RBAC `admin`/`user`) sin bloqueantes ni `RIESGO ACEPTADO` sin `G-10` | Auditoría (riesgo 3) | Auditor | `reports/audits/F05/F05-T00-auditor.md` |
| `CA-05` | `backend/app/main.py` monta toda la API v1 (`health`, `auth`, `users`, `documents` + `import-folder`, `profiles`, `settings`, `search`, `query`, `evals`); `export-contracts.py --check` y `test_contract_guard.py` en verde; cliente frontend conectado a contratos reales con descarga autenticada funcionando en vivo (`INFO-01`) | Integración + Contratos | Tester | Salidas `export-contracts`, `pytest`, `vitest`, `pnpm build` |
| `CA-06` | Mejoras de accesibilidad de `F04` verificadas (*focus trap* en diálogos `aria-modal` y sidebar móvil `inert`/no enfocable al estar cerrado; `≥ 4 pruebas, 0 fallos`) + `.github/workflows/ci.yml` actualizado y parseado (YAML válido) incluyendo `SQLite`, `pgvector/pgvector:pg16`, `frontend` y `check-hygiene.py` | TDD + Validación CI | Tester | Evidencia `vitest` + validación YAML |
| `CA-07` | Suite backend completa (en orden canónico y orden invertido sin fallos), suite frontend completa, `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit` y `pnpm audit` todos en `0` | Regresión integral | Tester | Evidencias en `reports/implementation/F05/evidence/` |
| `CA-08` | `README.md` sigue `readme-github.md` (portada línea 1, badges, tabla de estructura fiel, inicio local literal sin Docker, tabla de comandos, galería agrupada, hardware, arquitectura/ADRs, licencia MIT) **redactado con tono humano natural en voz de Lino**, cero frases robóticas internas (sin «pendiente de autorización de humano», «Gate G-xx», «Tester/Architect») y mención natural del desarrollo asistido con IA | Revisión documental | Architect + Tester | Revisión directa de `README.md` |
| `CA-09` | **Gate E2E Human-Like INTENSO sin muletas (`tests/e2e/`, `continue-on-failure`):** arrancando literalmente con los comandos del `README.md` y cuentas del `seed`, **≥ 20 escenarios E2E reales en navegador** cubriendo todos los módulos Y los errores humanos frecuentes (login erróneo, 5.º usuario rechazado, URL protegida por `user`, archivo > 50 MB, formato falsificado *magic bytes*, carpeta inexistente/sistema/vacía/mixta/`recursive`, borrado ajeno `403` vs propio `204`, perfil en uso `409`, campos inválidos → corrección + `F5`, búsqueda `"Suiza Labs"` + término inexistente + rango invertido + cita al visor, consulta local + LLM sin consentimiento bloqueado, cuota < 512 MB + 85 %/100 % + recuperación tras borrar, *Evals* `user` solo lectura vs `admin` ejecución, ES/EN y Claro/Oscuro persistentes tras `F5`, escritorio `1440×900` y móvil `390×844` con 0 errores inesperados de consola) | E2E Human-Like (Playwright) | Tester | Evidencia Playwright completa en `reports/implementation/F05/evidence/` |
| `CA-10` | Capturas reales Claro y Oscuro generadas durante la corrida real en `docs/images/` (portada + flujos clave incluida importación de carpeta, visor/citas, búsqueda, *Evals* y configuración), verificadas legibles y enlazadas correctamente en `README.md` | QA Visual | Designer + Tester | Archivos `docs/images/*.png` + inspección enlaces |
| `CA-11` | Benchmark real medido en local (tiempos y uso de memoria en OCR, búsqueda híbrida, importación por lote de carpeta y corrida *Evals*) registrado en `docs/architecture/00-overview.md` y `README.md` sin extrapolar resultados no medidos | Benchmark medido | Tester | Evidencia en `reports/implementation/F05/evidence/F05-T03-benchmark.txt` |
| `CA-12` | `check-hygiene.py = 0 (P4 = 0)`, teardown completo (`0` listeners en `8000`/`5173`, `0` procesos propios, `0` archivos en `%TEMP%`), commits locales limpios en `main` (sin `git push`), `tasks.md` y `STATE.md` actualizados y guía clara de arranque para pruebas exploratorias de Lino (`F05-T04`) en `reports/verification/F05a-architect.md` | Higiene + Teardown | Tester + Architect | `reports/verification/F05a-architect.md` |

---

## 6. Condiciones de cierre de `P-05a` (pausa obligatoria antes de `P-05b`)

- `F05-T00` a `F05-T03` en `PASSED` por Tester independiente (con desglose aritmético por criterio) y Auditor PRE+POST en `F05-T00` sin bloqueantes.
- Gate E2E Human-Like intenso (`≥ 20` escenarios reales incluyendo errores humanos frecuentes) `PASSED` sin muletas.
- `README.md` en tono natural humano (voz de Lino), `docs/images/*.png` reales Claro/Oscuro, benchmark medido, `check-hygiene = 0`, teardown `0` y commits locales sin push.
- **DETENERSE AQUÍ** y retornar al CTO/Lino con `reports/verification/F05a-architect.md` (incluyendo guía de pruebas exploratorias para Lino). No iniciar `F05-T05` ni ejecutar `G-11`/`G-12`.
