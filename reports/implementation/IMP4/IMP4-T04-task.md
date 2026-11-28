# IMP4-T04 — Gate E2E Human-Like real + renovación de capturas + DoD en 0 + parada para Lino

- **Bloque:** `P-05-IMP4` (autorizado en Pi Harness, 2026-11-26) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Criterios:** `CA-08`, `CA-09`
- **Roles:** Developer + Tester · Tester verifica independiente → `IMP4-T04-tester.md`; Architect entrega `reports/verification/P05-IMP4-architect.md`
- **Depende de:** `IMP4-T03` (PASSED, commit `2f04be8` + cierre `c745d33` posterior)
- **Estado:** `PASSED (CA-08/CA-09) — HEAD 6e9b034; detenido para revisión CTO y validación de Lino` · **Fecha:** `2026-11-27`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

Contratos, roles y skills leídos (developer, designer, tester, auditor con `agentScope: "project"`). Todos los 4 agentes locales disponibles.

### 1.1 Declaración de acceso operativo real — OpenCode Harness (`2026-11-27`, cierre IMP4-T04)

Se confirma de forma explícita:

- **Contratos de rol:** los cinco contratos existen y son legibles en `.agents/roles/` (`architect.md`, `developer.md`, `designer.md`, `tester.md`, `auditor.md`); se leyeron íntegramente antes de tocar archivos.
- **Subagentes independientes:** el harness invoca sesiones hijas reales y aisladas (agente `general` con el contrato de rol en el prompt en memoria). `Developer` y `Tester` se ejecutan en sesiones separadas, sin suplantación: el Architect no aplica sus cambios ni emite el dictamen de pruebas. La ruta exacta del proyecto se pasa solo en el prompt en memoria; `P4 = 0` se mantiene en todo archivo/reporte en disco.
- **Skills:** las seis skills asignadas están instaladas en `.agents/skills/` y expuestas por el harness (`browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review`, `security-audit`, `ui-ux-pro-max`), con sus `SKILL.md` legibles.
- **Resultado:** sin `NEEDS_CONTEXT`; se procede al Paso 1.

Ámbito de escritura exclusivo (T04):
- `tests/e2e/` (adaptar escenarios al flujo draft → confirmado + añadir nuevos)
- `docs/images/` (renovar capturas de Biblioteca y Visor Claro/Oscuro con nuevo visor con imagen real)
- `reports/verification/P05-IMP4-architect.md` (guía de validación para Lino)
- `STATE.md`, `docs/sdd/tasks.md`

Línea base: Git 29 commits limpios en `main` (hasta cierre T03), sin push; `check-hygiene.py = 0`; `temporary/` intacto (G-11); sin Docker/G-7, LLM reales/G-5, dependencias nuevas/G-8, `%TEMP%`; NO sobreescribir `reports/implementation/IMP2/evidence/`.

---

## 2. Alcance (CA-08 y CA-09)

### 2.1 Gate E2E Human-Like real (CA-08)
Actualizar y ampliar `tests/e2e/battery.py` (`continue-on-failure`, 0 muletas):
- Adaptar escenarios afectados al nuevo flujo `draft` → *Guardar* → `confirmed` (sin relajar aserciones).
- Añadir nuevos escenarios reales cubriendo:
  1. **Subida individual:** barra de progreso visible → apertura directa en modo borrador (sin *Descargar original*, oculto aún en Biblioteca) → pulsar *Guardar* → aparece en Biblioteca y al reabrir se muestra en **modo lectura** con **imagen real** a la izquierda, *Descargar original*, *Editar* y *Eliminar* (que redirige a `/library`).
  2. **Imagen ilegible (`UNREADABLE_RECEIPT`):** apertura de vista de alerta mostrando la imagen local + botón *Volver a cargar* + 0 filas en BD.
  3. **Carga por lote** (`Importar carpeta` sin selector de perfil + barra de progreso) → `/import-review` ordenado con miniaturas, *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote* confirmando todos en Biblioteca.
- Todas las peticiones a procesos reales (Uvicorn + Vite) arrancados con comandos del README.
- **0 muletas:** sin `page.route`, `context.route`, mocks, overrides ni credenciales demo.
- Barrido `continue-on-failure` entre etapas independientes.
- Reejecutar **todos los escenarios previos** + los nuevos; **100 % PASSED**.
- 100 % datos sintéticos.

### 2.2 Renovación de capturas (CA-08)
- Renovar capturas afectadas en `docs/images/` (al menos Biblioteca y Visor Claro/Oscuro mostrando el nuevo visor con imagen real + modo lectura).
- Verificar que `run_battery.py` escribe evidencias en `reports/implementation/IMP4/evidence/` (nunca sobreescribiendo `IMP2/evidence/`).

### 2.3 DoD completo y parada obligatoria (CA-09)
- Backend en orden canónico e invertido: `0 failed`.
- Frontend: `0 failed`.
- E2E: `0 failed` (100 % `PASSED`).
- `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256 `4/4`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` tras cada escritura de evidencia.
- Teardown: `0` listeners en 8000/5173, `0` archivos en `%TEMP%`, `temporary/` intacto (G-11).
- `0` push (G-12).
- Entregar `reports/verification/P05-IMP4-architect.md` con **guía de prueba para Lino** (§5).
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; commit local en `main` (sin push).
- **Detenerse** al cerrar IMP4-T04 para validación de Lino antes de `P-05b`.

---

## 3. Límites (PROHIBIDO en P-05-IMP4)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas; NO `RIESGO ACEPTADO` sin `G-10`; el `tester` NUNCA edita código ni `tests/`; NO sobreescribir `reports/implementation/IMP2/evidence/`; commits solo con reportes completos y `check-hygiene = 0`.

---

## 4. Criterios de aceptación (CA)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-08` | Gate E2E Human-Like real (`continue-on-failure`, 0 muletas) cubriendo flujo borrador/confirmado, imagen ilegible, visor con imagen + modo lectura y revisión por lote con miniaturas (100 % `PASSED`) + capturas renovadas | Tester | `IMP4-T04-tester.md` |
| `CA-09` | `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)`, teardown `0`, `temporary/` intacto (G-11), `0` push (G-12) y sin sobreescribir `IMP2/evidence/` | Tester / Architect | `reports/verification/P05-IMP4-architect.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Tester `PASSED` en `IMP4-T04-tester.md` (re-collect y reejecución, aritmética real, barrido continue-on-failure).
- `reports/verification/P05-IMP4-architect.md` con guía de prueba para Lino (§5).
- `check-hygiene.py = 0` tras cada escritura; DoD completo en 0.
- Commit local en `main` (sin push).
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; **detenerse** para validación de Lino antes de `P-05b`.
