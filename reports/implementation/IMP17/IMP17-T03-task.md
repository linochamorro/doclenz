# IMP17-T03 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T03` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP17-ux-polish-sticky-viewer-view-all-date-filter.md`
- **G-11 ESTRICTO:** prohibido tocar/borrar `temporary/` (ni `Remove-Item`).

## Alcance
1. **E2E:** Login sin scroll en 1440×900/1366×768 con copy nuevo y 360; modal de carpeta ancho sin scroll; visor sticky en escritorio (imagen fija al bajar por datos, zoom/pan) y no sticky en móvil; «Aplicar» ausente tras éxito de bulk; «Ver todos» en Biblioteca/Búsqueda con 1000 y scroll, selección/export/lote; filtro de fechas con `document_date` desfasado y `issue_date` en rango (texto+rango en léxico/semántico/híbrido). Claro/Oscuro.
2. **Auditor:** rendimiento/seguridad de `page_size=1000` (payload, memoria, abuso), consistencia de fechas, RBAC, a11y/i18n y visual. Reporte `reports/audits/IMP17/IMP17-T03-auditor.md`, sin C/H.
3. **Tester:** Playwright real, CA-01..CA-07 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos, higiene 0, teardown 0 listeners, `temporary/` intacto.
4. **Cierre:** `reports/verification/P05-IMP17-architect.md` (guía para Lino), `STATE.md`, `docs/sdd/tasks.md` y commits locales (0 push).

## Criterios de salida
CA-01..CA-07 PASSED; Auditor sin C/H; suites/Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-10`
