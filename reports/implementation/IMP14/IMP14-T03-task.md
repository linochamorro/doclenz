# IMP14-T03 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T03` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP14-evals-query-backup-restore.md`
- **G-11 ESTRICTO:** prohibido borrar/tocar `temporary/` (ni `Remove-Item`); usar `tests/.tmp` o subdirectorio propio puntual.

## Alcance
1. **E2E (`tests/e2e/battery.py`):** adaptar `/search` sin Consulta (búsqueda/filtros/selección/export/Atrás intactos); Evals con explicación, 4 métricas claras, historial `AAAAMMDD-XX` + fecha sin truncar y ejecución real `-01`, `-02`; respaldo sin `system_settings`, restore preserva config local vigente (ruta/cuota) y sobrescribe datos operativos, con advertencia explícita y botones `Cancelar`/`Sí, sobrescribir y restaurar`. 1440×900 y 360×800, Claro/Oscuro, 0 overflow.
2. **Auditor:** integridad backup/restore (todas las tablas operativas, exclusión/preservación de `system_settings`, H01/M01–M04 sin regresión), seguridad, i18n/a11y y critique visual. Reporte `reports/audits/IMP14/IMP14-T03-auditor.md`, sin C/H.
3. **Tester:** Playwright real, CA-01..CA-03 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos, higiene 0, teardown 0 listeners. **No tocar `temporary/`.**
4. **Cierre:** `reports/verification/P05-IMP14-architect.md` (guía para Lino), `STATE.md`, `docs/sdd/tasks.md` y commits locales (0 push).

## Criterios de salida
CA-01..CA-03 PASSED; Auditor sin C/H; suites/Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-07`
