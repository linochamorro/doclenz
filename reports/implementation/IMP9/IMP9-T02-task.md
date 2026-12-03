# IMP9-T02 — Auditoría ligera, Gate E2E y cierre del correctivo

- **Bloque:** `P-05-IMP9` · **Riesgo:** 2 · **Base:** cierre de `IMP9-T01` · **P4 = 0** · Sin push.

## Secuencia
1. **Auditor independiente:** sesión de 8 h (cookie/`expires_in`, sin debilitar HttpOnly/SameSite/`sv`/CSRF), redirección tras login sin bucles ni open-redirect, restauración de «Seleccionar archivos» (a11y, i18n, resumen por origen, sin romper carpeta/progreso/duplicados) e higiene/P4. Reporte `reports/audits/IMP9/IMP9-T02-auditor.md`, sin `CRITICAL`/`HIGH`.
2. **Tester independiente:** Playwright real:
   - `POST /api/v1/auth/login` con `expires_in=28800` y cookie 8 h; expiración simulada → login → vuelve a `/import-review` con el lote restaurado.
   - Modal con ambos orígenes: archivos múltiples sin aviso de carpeta; carpeta con nota; resumen y límites; progreso, duplicados y regreso intactos.
   - Gate E2E completo 100 %, backend canónico/invertido, frontend, `ruff`/`mypy`/`tsc`/`eslint`/`build`, contratos 0 drift/guardia 4/4, `uv audit`/`pnpm audit` 0, higiene 0, teardown 0, `temporary/` e `IMP/`/`IMP2/` intactos, 0 push.
3. **Cierre:** `reports/verification/P05-IMP9-architect.md` con guía corta, `docs/sdd/tasks.md` y `STATE.md`.

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
