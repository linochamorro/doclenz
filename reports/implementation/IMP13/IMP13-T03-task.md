# IMP13-T03 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T03` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP13-ux-cards-back-restore-picker.md`

## Alcance
1. **E2E (`tests/e2e/battery.py`):** actualizar etiquetas y flujos; nuevos escenarios para cards del visor (lectura/edición, 1440/360, Claro/Oscuro), ausencia de «Proveedor LLM», respaldo v2 + descarga + recuperación con respaldo preventivo (admin) y 403 user, export único en Búsqueda (0 deshabilitado, ≥1 solo seleccionados), «← Atrás» universal con restauración exacta de filtros/página de Búsqueda y regreso al lote, y path policy (Escritorio/carpeta autorizada vs raíz/protegida). Sin muletas.
2. **Auditor:** seguridad de restore (zip-slip/zip-bomb/manifest/hash, RBAC admin, respaldo preventivo, integridad SQLite, atomicidad), path_policy (sin bypass), picker foreground, contratos y critique `impeccable` Claro/Oscuro. Reporte `reports/audits/IMP13/IMP13-T03-auditor.md` sin C/H.
3. **Tester:** Playwright real (Uvicorn+Vite, SQLite aislada), CA-01..CA-07 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos, higiene 0, teardown 0 listeners.
4. **Cierre:** `reports/verification/P05-IMP13-architect.md` (guía para Lino), `STATE.md`, `docs/sdd/tasks.md` y commits locales (0 push).

## Criterios de salida
CA-01..CA-07 PASSED; Auditor sin C/H; suites/Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-06`
