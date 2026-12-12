# IMP18-T03 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T03` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP18-tabs-modal-backup-naming-count.md`
- **G-11 ESTRICTO:** prohibido tocar/borrar `temporary/` (ni `Remove-Item`).

## Alcance
1. **E2E:** pestañas visibles a 100/125/200/300 % con scroll interno; modal de carpeta sin scroll en 1366/1440 (normal, carpeta e importando) y 360; contador de Biblioteca en filtros/paginación; respaldos `AAAAMMDD-01/-02` visibles y restaurables; tras restore exactamente 1 respaldo visible (preventivo oculto/eliminado) y documentos recuperados; compatibilidad con UUID histórico.
2. **Auditor:** integridad del backup/restore (nombres, preventivo oculto/limpieza, fallo conserva), seguridad/RBAC, a11y/i18n y visual. Reporte `reports/audits/IMP18/IMP18-T03-auditor.md`, sin C/H.
3. **Tester:** Playwright real, CA-01..CA-05 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos, higiene 0, teardown 0 listeners, `temporary/` intacto.
4. **Cierre:** `reports/verification/P05-IMP18-architect.md` (guía para Lino), `STATE.md`, `docs/sdd/tasks.md` y commits locales (0 push).

## Criterios de salida
CA-01..CA-05 PASSED; Auditor sin C/H; suites/Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-11`
