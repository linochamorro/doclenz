# IMP16-T02 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP16` · **Tarea:** `IMP16-T02` · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP16-login-split-single-dupes-storage-picker-bulk-fix.md`
- **G-11 ESTRICTO:** prohibido tocar/borrar `temporary/` (ni `Remove-Item`).

## Alcance
1. **E2E:** Login 2 columnas con hero/fallback y 360 sin overflow (Claro/Oscuro); duplicado individual con alerta, dos decisiones, bloqueo de Guardar y reemplazo seguro (admin/usuario RBAC); ruta de almacenamiento readOnly + `Cambiar` (headless `supported:false` → aviso; cambio con confirmación y PATCH); bulk-edit sin `document_ids: []`, sin error+éxito simultáneos, refresco y cierre. Regresión completa.
2. **Auditor:** RBAC del reemplazo individual y `storage_path`, seguridad, a11y/i18n/Claro/Oscuro, impeccable del Login. Reporte `reports/audits/IMP16/IMP16-T02-auditor.md`, sin C/H.
3. **Tester:** Playwright real, CA-01..CA-04 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos, higiene 0, teardown 0 listeners, `temporary/` intacto.
4. **Cierre:** `reports/verification/P05-IMP16-architect.md` (guía para Lino), `STATE.md`, `docs/sdd/tasks.md` y commits locales (0 push).

## Criterios de salida
CA-01..CA-04 PASSED; Auditor sin C/H; suites/Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-09`
