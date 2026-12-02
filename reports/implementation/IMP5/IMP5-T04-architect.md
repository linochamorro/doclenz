# IMP5-T04 — Cierre del Architect — Gate E2E final, capturas y DoD

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T04` · **Riesgo:** 2
- **Rol:** Architect (coordinación y cierre; sin implementar producto ni sustituir al Tester)
- **HEAD:** `019f3bb` (base `52a477b`; fix S04 en `ce60b87`) · **Fecha:** `2026-11-28` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-08`, `CA-09`, `CA-10`)

---

## 1. Resultado

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-08` | `OBS-IMP4-02` + Gate E2E real sin clics en «Imagen», 100 % PASSED | **PASSED** — **57/57** (56 escenarios + capturas) |
| `CA-09` | Capturas renovadas 1440×900 Claro/Oscuro | **PASSED** — 2 PNG del visor; 14 intactas |
| `CA-10` | DoD completo en 0, teardown 0, `temporary/` intacto, 0 push | **PASSED** |

- `run_battery.py` escribe en `reports/implementation/IMP5/evidence/` (o `--evidence-dir`/`DOCLENZ_E2E_EVIDENCE_DIR`); `test_e2e_battery.py` lee lo mismo. **0 escrituras** en `IMP/`/`IMP2/` (73 hashes idénticos).
- 0 clics artificiales `button:has-text('Imagen')`; `A01` auto-carga (`naturalWidth 1190`), `A02` página 2 con SHA distinto, `A03` draft oculto hasta «Guardar lote», `A04` POST 201 antes de DELETE 204, `A05` cita `page=2&chunk=0`, `A06` semántica/híbrida real, `A07` cuota real sin 403, `M01..M05`, `D06`, `D07/D09`, `S04`, `S55`.
- Contador `Fallidos: 2 · Omitidos: 1`; 0 `console.error` de app, 0 `pageerror`, 0 HTTP 5xx.

---

## 2. Incidencias resueltas en T04

- **`DEV-IMP5-T04-01` (S04):** el login fallido perdía el mensaje porque `AuthProvider.login()` activaba `isLoading` y `LoginRoute` desmontaba `LoginView`. Corregido en `ce60b87` (isLoading solo para la resolución inicial de `/me`) con prueba de regresión; S04 PASSED.
- **`AUD-IMP5-T04-01` (dependencia):** `cross-spawn 7.0.6` CRITICAL dev (ESLint). Auditor dictaminó `REMEDIATE`; lockfile actualizado a `7.1.2` (sin dependencia nueva), `pnpm audit` y `--prod` en 0, lint/build intactos.

---

## 3. DoD final

- Backend **626+626** (canónico/invertido), frontend **296/296**.
- `ruff` 0, `mypy --strict` 0 (84), `tsc`/`eslint`/`build` 0.
- Contratos 0 drift/guardia 4/4; `uv audit` 0/72; `pnpm audit` 0.
- `check-hygiene = 0` (P4 = 0), 0 listeners 8000/5173, 0 procesos, `temporary/` intacto, 0 push.
- Capturas: `imp-05-viewer-receipt-items-{light,dark}.png` 1440×900 (95 496 / 95 732 B) con imagen auto-cargada.

---

## 4. Handoff

`P-05-IMP5` queda cerrado y listo para revisión CTO y validación final de Lino antes de `P-05b`. Pendientes no bloqueantes: limpieza de `tests/.tmp`, backfill de embeddings antiguos, benchmark de latencia/cuota, 14 capturas viejas y `LICENSE`, badge y `README` en `P-05b`.

- Architect: `architect` (OpenCode Harness) · `2026-11-28`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto
