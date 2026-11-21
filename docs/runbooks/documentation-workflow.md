# Runbook — Flujo documental y actualización de `STATE.md`

**Vigente:** 2026-11-21

## 1. Reglas de mantenimiento documental

- **`docs/sdd/`:** `constitution.md`, `spec.md` y `plan.md` solo cambian con aprobación de Lino (vía CTO). `tasks.md` lo actualiza Architect al cerrar cada tarea/fase.
- **`docs/architecture/` y `docs/decisions/`:** Developer o Designer actualizan los contratos afectados antes de pasar la tarea a Tester; Architect valida la coherencia antes de cerrar.
- **`STATE.md` (raíz del proyecto):** único estado operativo visible y neutral al harness. Se actualiza al despachar fase (CTO), al cerrar cada tarea, ante bloqueos (`BLOCKED`/`GATE`/`NEEDS_CONTEXT`) y en cada relevo de sesión (sección §5 estrictamente *append-only*, el más reciente arriba).
- **`reports/` (4 categorías cerradas, *append-only*):**
  1. `reports/intake/`
  2. `reports/implementation/<phase-id>/<phase-id>-<task-id>-{task,developer,designer,tester,architect}.md` + `evidence/`
  3. `reports/audits/<phase-id>/<phase-id>-<task-id>-auditor.md`
  4. `reports/verification/<phase-id>-architect.md`

## 2. Higiene obligatoria (`P4 = 0` y prohibición de `%TEMP%`)

- Bajo `G-6b` abierto, todos los archivos de `docs/`, `.agents/` y `reports/` se publicarán en GitHub.
- **Nunca** escribir rutas absolutas del host (con `\` ni `/`), rutas `/@fs/` ni secretos reales en código, reportes o evidencias. Usar siempre `<PROJECT_ROOT>` o rutas relativas.
- **Nunca** escribir evidencias o archivos scratch en `%TEMP%`. Lo permanente va en `reports/implementation/<phase-id>/evidence/`; lo efímero va únicamente en `temporary/`.
- Toda incidencia relevante se registra con los 7 campos obligatorios (identificación, problema, causa, solución, verificación, pendientes y aprendizaje candidato) dentro del reporte del rol.
