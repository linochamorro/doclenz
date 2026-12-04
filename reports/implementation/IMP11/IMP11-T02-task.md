# IMP11-T02 — Contrato de tarea — Auditoría, Gate E2E Human-Like y cierre

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T02` · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP11-pan-zoom-single-save-upload-date.md`
- **Base:** `e611c05` + producto de `IMP11-T01` · **Fecha:** `2026-12-03`
- **Metodología:** verificación independiente sin muletas; sin `PASSED` con fallos de arnés sin resolver.

## 1. Alcance

1. **Arnés E2E (`tests/e2e/battery.py`):** actualizar los escenarios de `IMP10` que esperaban «Guardar y confirmar» al flujo de botón único `Guardar`; añadir cobertura real de `CA-01` (drag-to-pan con zoom > 100, cursor/estado y scroll), `CA-02` (guardar en lote → `Editado` → `Guardar lote` confirma todo) y `CA-03` (fecha de carga en visor, Biblioteca y Excel exportado). Sin clics artificiales ni aserciones de ausencia como PASSED.
2. **Auditor independiente:** a11y (cursor/pointer, foco, aria), i18n ES/EN, temas Claro/Oscuro, responsive 360 px, contratos 0 drift/guardia 4/4, seguridad/higiene y regresiones de `IMP10`; reporte en `reports/audits/IMP11/IMP11-T02-auditor.md` con `CRITICAL`/`HIGH` explícitos.
3. **Tester independiente:** Playwright CLI real sobre Uvicorn + Vite con SQLite aislada, 0 mocks; CA-01..CA-03 en vivo; Gate E2E completo; `pytest` canónico e invertido; `vitest`; `tsc`; `eslint`; `pnpm build`; `ruff`; `mypy --strict`; `uv audit`; `pnpm audit`; contratos; `check-hygiene.py = 0`; teardown 0 listeners en 8000/5173; 0 `pageerror` y 0 HTTP 5xx.
4. **Cierre:** `reports/verification/P05-IMP11-architect.md` con guía corta de validación para Lino, actualización de `STATE.md` y `docs/sdd/tasks.md`, commits locales ordenados.

## 2. Criterios de salida

- `CA-01` a `CA-03` `PASSED` por Tester independiente con evidencia real.
- Auditor sin `CRITICAL`/`HIGH`.
- Backend canónico e invertido, frontend, Gate E2E, lint/typecheck/build, audits, contratos y higiene en verde.
- `temporary/` intacto (`G-11`), `0` push (`G-12`), árbol limpio salvo `.pi/`.
- Pausa para revisión del CTO y validación manual de Lino antes de `P-05b`.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
