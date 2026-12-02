# IMP8-T02 — Encargo de tarea (Auditoría, Gate E2E Human-Like y cierre)

- **Bloque:** `P-05-IMP8` · **Tarea:** `IMP8-T02` · **Riesgo:** 2
- **Base Git:** cierre de `IMP8-T01` · **Fecha:** `2026-12-02`
- **Cobertura:** `CA-01`..`CA-04` en vivo + regresión + DoD.
- **P4 = 0** · Sin `git push` (`G-12`) · Sin borrar `temporary/` (`G-11`).

## 1. Secuencia
1. **Auditor independiente:** a11y (foco, `aria-live`, teclado, contraste Claro/Oscuro), i18n ES/EN, responsive 360/1440, seguridad/higiene, ausencia de regresiones en flujos de carga/importación/duplicados. Reporte `reports/audits/IMP8/IMP8-T02-auditor.md`, sin `CRITICAL`/`HIGH`.
2. **Tester independiente:** Playwright CLI real (Uvicorn+Vite, SQLite aislada, 0 mocks) verificando:
   - `CA-01`: Subir comprobante abre el explorador y sube al visor; Importar carpeta abre el modal desde Inicio; Buscar navega y enfoca `#search-query`.
   - `CA-02`: una sola etiqueta de progreso, fases 0–35 / 35–92 / 100, sin texto duplicado, nombre saneado y 100 % antes de navegar.
   - `CA-03`: razón social/direcciones/nombre/descripción completos en edición y lectura, 0 overflow en 1440×900 y 360×800, Claro/Oscuro, ES/EN.
   - `CA-04`: modal sin «Seleccionar archivos», solo carpeta con nota, subcarpetas, resumen, progreso real y ruta manual; duplicados y regreso a `/import-review` intactos.
   - Regresión: Gate E2E completo 100 %, backend canónico e invertido, frontend, `ruff`/`mypy --strict`/`tsc`/`eslint`/`build`, contratos 0 drift/guardia 4/4, `uv audit`/`pnpm audit` 0, higiene 0, teardown 0 listeners, `temporary/` e `IMP/`/`IMP2/` intactos, 0 push.

## 2. Entregables
- `reports/implementation/IMP8/IMP8-T02-{tester,architect}.md`, `reports/audits/IMP8/IMP8-T02-auditor.md`, evidencias `IMP8-T02-*`.
- `reports/verification/P05-IMP8-architect.md` con guía corta de validación para Lino.
- `docs/sdd/tasks.md` y `STATE.md` actualizados; commits locales ordenados, sin push.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
