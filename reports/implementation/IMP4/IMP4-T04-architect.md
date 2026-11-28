# IMP4-T04 — Cierre del Architect (Parte 2 de 2) — Gate E2E y cierre de P-05-IMP4

**Tarea:** `IMP4-T04` — Gate E2E Human-Like real + renovación de capturas + DoD en 0 + parada para Lino.
**Bloque / paquete:** `P-05-IMP4` · `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Criterios:** `CA-08`, `CA-09`.
**Rol:** Architect (orquestador, revisión directa de código y cierre documental).
**Fecha:** `2026-11-27` · **HEAD confirmado:** `0b87845` (`git rev-parse --short HEAD`) · **P4 = 0**.

---

## 1. Resumen ejecutivo

Esta sesión (Parte 2) cerró la verificación independiente del Gate E2E Human-Like sobre HEAD `0b87845` y preparó el cierre documental del bloque `P-05-IMP4`.

Resultado del Gate E2E (tester independiente, `tests/e2e/test_e2e_battery.py`, procesos reales Uvicorn+Vite, `continue-on-failure`, 0 muletas, SQLite aislado en `tests/.tmp`, 100 % sintético), evidencia en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-final.txt`:

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 | 42 | 37 | 5 |
| S30 (capturas CA-07) | 1 | 0 | 1 |
| `test_e2e_screenshots` | 1 | 0 | 1 |
| **Total nodos** | **44** | **39** | **5** |

**Escenarios FAILED (5):** S19, S36, S40, S30, `test_e2e_screenshots`.

**Causa raíz común (inspección directa de código, Architect Loop 2):** al abrir un documento confirmado (`review_status = "confirmed"` verificado vía API real), el visor frontend no resuelve `reviewStatus` como `"confirmed"`, por lo que no renderiza los botones **"Editar"** ni **"Eliminar"** y no activa el modo solo-lectura de `ReceiptEditor`. Los fallos son de sincronización/mapeo de `review_status` en `frontend/src/features/viewer/DocumentView.tsx` y `ReceiptEditor.tsx`; `test_e2e_screenshots` falla como consecuencia de S30 (no llega a capturar).

Este defecto de sincronización del visor ya lleva **12+ loops sin progreso real** (documentado en `STATE.md`); por aplicación del **límite anti-bucle inteligente** (máximo 3 loops sin progreso real → `BLOCKED`) y del plan del bloque aprobado por Lino/CTO ("detenerse al cerrar IMP4-T04 para validación final de Lino antes de P-05b"), **no se prosigue con más loops de corrección**. Se detiene para revisión de CTO y validación de Lino.

---

## 2. Verificaciones de calidad (Parte 1, ya verificadas por el Architect)

| Verificación | Resultado | Exit |
|---|---|---|
| `cd frontend && pnpm test` | 223 passed / 223 total, 30 archivos, 0 failed | 0 |
| `cd frontend && pnpm run typecheck` | 0 errores | 0 |
| `cd frontend && pnpm run lint` | 0 errores | 0 |
| `cd frontend && pnpm run build` | 0 errores | 0 |
| `uv run --project backend python tools/scripts/check-hygiene.py` | 0 findings (P4=0) | 0 |

Los 5 archivos de prueba frontend actualizados en la Parte 1 (`imp-t03-receipts-ui`, `imp2-t02-clean-viewer`, `t02-viewer`, `f05-t01-download`, `f05-t01-a11y`) más `imp4-t02-visor-diseno` (13/13 verde) se commitearon en `0b87845` sin tocar producto ni relajar cobertura.

---

## 3. Teardown y límites

- Puertos 8000 y 5173: **0 listeners activos** (solo conexiones `TIME_WAIT`, procesos Uvicorn/Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP/evidence/` y `reports/implementation/IMP2/evidence/`: **restauradas a HEAD** (sin cambios accidentales del arnés).
- `reports/implementation/IMP4/evidence/_imp2_evidence_snapshot/` y archivos `*.raw.txt`/`*_raw.txt`: **eliminados**.
- `git push`: **no ejecutado** (G-12).
- No se usaron APIs LLM reales (G-5), ni Docker (G-7), ni dependencias nuevas (G-8).
- `check-hygiene.py = 0` tras cada escritura de evidencia y tras los reportes.

---

## 4. Veredicto de criterios

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 39/44 nodos PASSED · 5/44 FAILED (S19, S36, S40, S30, test_e2e_screenshots). No alcanza 100 % PASSED (requerido 42/42 + S30 + capturas). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed, frontend 0 failed, ruff/mypy/tsc/eslint/build/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)". |

**No se emite `PASSED` con fallos bloqueantes** (regla del addendum). No hay `git push` (G-12). El tester **no editó** código de producto (`backend/`, `frontend/`) ni pruebas permanentes (`tests/`).

---

## 5. Incidencias (append-only)

| ID | Severidad | Descripción | Causa raíz | Solución | Verificación | Alcance |
|---|---|---|---|---|---|---|
| IMP4-T04-INC-01 | Alta | Gate E2E no alcanza 42/42 sobre HEAD `0b87845`: S19, S36, S30, S40 fallan esperando botón "Editar"/"Eliminar"; `test_e2e_screenshots` falla (0 capturas). | `review_status = "confirmed"` del backend no se refleja en el visor frontend (`DocumentView` no activa modo read ni renderiza "Editar"/"Eliminar"); defecto de sincronización/mapeo en `frontend/src/features/viewer/`. | No se aplica corrección en esta sesión por **límite anti-bucle inteligente** (12+ loops sin progreso real). Se detiene para revisión de CTO y validación de Lino antes de `P-05b`. | Tester independiente: 39/44 PASSED, 5/44 FAILED (evidencia `IMP4-T04-e2e-final.txt`). | `frontend/src/features/viewer/DocumentView.tsx`, `ReceiptEditor.tsx` y `tests/e2e/battery.py` (arzén, no editable por tester). |
| IMP4-T04-INC-02 | Media | `reports/implementation/IMP4/IMP4-T04-tester.md` no tiene la sección final append-only del tester sobre `0b87845` (el tester escribió solo `e2e-final.txt` antes de la interrupción por rate-limit). | Interrupción del subagente tester (HTTP 429) tras escribir la evidencia. | El Architect documenta el veredicto basado en `e2e-final.txt` en `IMP4-T04-architect.md` y `P05-IMP4-architect.md`; no se suplantó el veredicto independiente del tester. | Evidencia `IMP4-T04-e2e-final.txt` normalizada (P4=0). | `reports/implementation/IMP4/`. |

---

## 6. Estado de entrega

`DONE_WITH_CONCERNS` (bloqueado por CA-08/CA-09 NO-PASSED). Entregable real de esta sesión: evidencia del Gate E2E (`e2e-final.txt`), reportes de cierre de bloque y este reporte, commit listo (pendiente del Architect tras verificación de reportes). **No se ejecutó `git commit` ni `git push` en esta parte hasta que el Architect verifique todos los reportes.** Esta sesión **NO** ejecuta más loops de corrección; se detiene para revisión de CTO y validación de Lino antes de `P-05b`.

---

## 7. Firma

- Architect: `architect` (Pi Harness, `agentScope: "project"`)
- Fecha: `2026-11-27`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto
