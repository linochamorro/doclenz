# IMP12-T03 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T03` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP12-impeccable-ui-bulk-edit-native-picker.md`
- **Base:** `e1bfcd3` + producto de `IMP12-T01/T02`.

## Alcance
1. **Arnés E2E (`tests/e2e/battery.py`):** nuevos escenarios/ampliaciones para CA-01..CA-06: contraste y bordes en Claro/Oscuro (botones secundarios, inputs, límites del lote), picker nativo con `supported:false` → fallback `webkitdirectory` (y preview si el entorno lo permite), «Revisar» + «Aceptar y guardar todo el lote» arriba/abajo con bloqueo por duplicados, «Volver a Biblioteca» visible, export de seleccionados, edición masiva con checkboxes y refresco, ausencia de «Puntuación», 1440×900 y 360×800 sin overflow. Sin muletas ni clics artificiales.
2. **Auditor:** seguridad de `pick-folder` (sin rutas/stack traces/500), RBAC+CSRF de `bulk-update`, `export.xlsx`, contratos, XSS/i18n y crítica `impeccable` Claro/Oscuro. Reporte `reports/audits/IMP12/IMP12-T03-auditor.md`, sin `CRITICAL`/`HIGH`.
3. **Tester:** Playwright real (Uvicorn+Vite, SQLite aislada), CA-01..CA-06 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos 0 drift/guardia 4/4, higiene 0, teardown 0 listeners. Capturas Claro/Oscuro.
4. **Cierre:** `reports/verification/P05-IMP12-architect.md` con guía para Lino, `STATE.md`, `docs/sdd/tasks.md` y commits locales ordenados (0 push).

## Criterios de salida
CA-01..CA-06 PASSED; Auditor sin C/H; suites y Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-05`
