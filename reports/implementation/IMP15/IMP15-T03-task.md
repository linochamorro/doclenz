# IMP15-T03 — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T03` · **Riesgo:** 3
- **Paquete:** `docs/sdd/packages/P-05-IMP15-ocr-sunat-formats-date-dupes-ux.md`
- **G-11 ESTRICTO:** prohibido tocar/borrar `temporary/` (ni `Remove-Item`).

## Alcance
1. **E2E:** duplicados sin `Cargar nuevamente`/`Eliminar del lote`, con `Conservar ambos`/`Reemplazar anterior`, `Volver a cargar`/`Eliminar` de fila y bloqueo/desbloqueo del lote; fechas de texto sin icono, fecha completa visible y validación inválida; regresión de importación/OCR y parser con fixtures sintéticos SUNAT (6 arquetipos). 1440×900 y 360×800, Claro/Oscuro.
2. **Auditor:** regresiones del OCR/parser (sin datos reales, sin falsos positivos/negativos nuevos), EXIF/seguridad, a11y/i18n de fechas y duplicados. Reporte `reports/audits/IMP15/IMP15-T03-auditor.md`, sin C/H.
3. **Tester:** Playwright real, CA-01..CA-03 PASSED, Gate completo, backend canónico/invertido, vitest, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos, higiene 0, teardown 0 listeners, `temporary/` intacto.
4. **Cierre:** `reports/verification/P05-IMP15-architect.md` (guía para Lino), `STATE.md`, `docs/sdd/tasks.md` y commits locales (0 push).

## Criterios de salida
CA-01..CA-03 PASSED; Auditor sin C/H; suites/Gate en verde; `temporary/` intacto; árbol limpio salvo `.pi/`; pausa para CTO y Lino antes de `P-05b`.

- Architect: `architect` · `2026-12-07`
