# P-05-IMP4 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP4` — Renovación UX de carga, flujo Borrador/Confirmado, Visor visual con imagen/PDF y Revisión de lote.
**Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md` · **Tareas:** `IMP4-T01`..`IMP4-T04`.
**Harness:** `Pi Harness` (único, `agentScope: "project"`) · **Fecha:** `2026-11-27` · **HEAD final:** `0b87845` · **P4 = 0**.

---

## 1. Estado de las tareas del bloque

| ID | Tarea | Veredicto | Reporte verificable |
|---|---|---|---|
| `IMP4-T01` | Backend: migración dual `review_status`, aislamiento de borradores, `/preview`, `confirm-batch` + Auditor PRE/POST | `PASSED (CA-01/02/03)` | `reports/implementation/IMP4/IMP4-T01-architect.md` |
| `IMP4-T02` | Contratos + barra de progreso + `DropZone` + Visor lectura/edición con imagen | `PASSED (CA-04/05/06)` | `reports/implementation/IMP4/IMP4-T02-architect.md` |
| `IMP4-T03` | ImportFolderDialog sin Perfil + `/import-review` + Guardar lote | `PASSED (CA-07)` | `reports/implementation/IMP4/IMP4-T03-architect.md` |
| `IMP4-T04` | Gate E2E Human-Like real + capturas + DoD + parada para Lino | `NO-PASSED (CA-08/CA-09)` | `reports/implementation/IMP4/IMP4-T04-architect.md` |

**Resultado del bloque `P-05-IMP4`:** `IMP4-T01`, `IMP4-T02`, `IMP4-T03` = PASSED. `IMP4-T04` = NO-PASSED (Gate E2E 39/44 nodos, 5 fallos: S19, S36, S40, S30, `test_e2e_screenshots`).

---

## 2. Evidencia de `IMP4-T04` (Gate E2E, tester independiente)

- Ejecución: `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` (procesos reales Uvicorn 8000 + Vite 5173, `continue-on-failure`, 0 muletas, SQLite aislado en `tests/.tmp`, seed `admin`/`user` sintético, 100 % datos sintéticos).
- Evidencia normalizada: `reports/implementation/IMP4/evidence/IMP4-T04-e2e-final.txt` (P4 = 0, rutas de host → `<PROJECT_ROOT>`, sin secretos, sin `/@fs/`).
- Conteo aritmético: 42 escenarios + S30 (capturas) + `test_e2e_screenshots` = 44 nodos → **39 PASSED / 5 FAILED**.
- Fallos (causa común): `review_status = "confirmed"` del backend no se refleja en el visor frontend; no se renderizan "Editar"/"Eliminar" ni modo solo-lectura de `ReceiptEditor` al abrir un documento confirmado. S30 y `test_e2e_screenshots` fallan como consecuencia.
- `check-hygiene.py`: **0 findings (P4=0)**.
- Teardown: **0 listeners** en 8000/5173; `temporary/` intacto (G-11); `IMP2/evidence/` no sobrescrito; 0 push (G-12).
- Veredicto: **CA-08 = NO-PASSED**, **CA-09 = NO-PASSED** (no se emite PASSED con fallos bloqueantes).

---

## 3. Calidad global del bloque (Parte 1 ya verificada por el Architect)

- Frontend: `pnpm test` **223 passed / 223, 0 failed** (30 archivos); `typecheck`, `lint`, `build` = 0 errores.
- Backend: 0 failed en orden canónico e invertido (verificado en sesiones previas del bloque).
- `check-hygiene.py = 0` (P4=0); `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256 4/4, `uv audit`, `pnpm audit` en 0 (sesiones previas del bloque).

---

## 4. Límites respetados (G-5 a G-12)

- Sin `git push` ni remoto (G-12). Solo commits locales en `main`.
- `temporary/` intacto (no borrado; G-11). Borrado físico pendiente de `P-05b` previa autorización de Lino.
- Sin APIs LLM reales (G-5), sin Docker (G-7), sin dependencias nuevas (G-8), sin `%TEMP%`.
- 100 % datos sintéticos en pruebas, capturas y reportes.
- No se sobrescribió `reports/implementation/IMP2/evidence/`.
- El tester no editó código de producto ni pruebas permanentes.

---

## 5. Guía de validación para Lino (§5) — `IMP4-T04` / cierre de `P-05-IMP4`

**Contexto:** el bloque `P-05-IMP4` está listo para cierre salvo `IMP4-T04` (Gate E2E NO-PASSED por 5 fallos de sincronización del visor). Conforme al plan aprobado por Lino/CTO, se **detiene aquí para validación de Lino antes de abrir `P-05b`**.

### 5.1 Qué validar (en orden de prioridad)

1. **Gate E2E sobre HEAD `0b87845`:** re-ejecutar `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` y confirmar si los 5 fallos (S19, S36, S40, S30, `test_e2e_screenshots`) persisten o son flakiness de sincronización del navegador. El E2E ha mostrado resultados variables entre ejecuciones (33/42 → 40/42 → 39/44 en esta sesión).
2. **Causa raíz del visor:** confirmar que al abrir un documento confirmado (`review_status = "confirmed"` vía API) el frontend muestra los botones "Editar" y "Eliminar" y activa modo solo-lectura de `ReceiptEditor`. Inspeccionar `frontend/src/features/viewer/DocumentView.tsx` (línea ~62 `reviewStatus`, `isConfirmed`, `editMode`) y `ReceiptEditor.tsx` (modo `read`, `onEdit`/`onDelete`).
3. **Frontend (Parte 1):** verificar `cd frontend && pnpm test` → 223/223; `typecheck`/`lint`/`build` → 0 errores (ya verificado por el Architect en `0b87845`).
4. **Higiene:** `uv run --project backend python tools/scripts/check-hygiene.py` → 0 findings (P4=0) (ya verificado).
5. **Teardown:** 0 listeners en 8000/5173 tras ejecutar; `temporary/` intacto; `IMP2/evidence/` intacto.

### 5.2 Criterios de aceptación para cerrar `P-05-IMP4`

- `IMP4-T04`: CA-08 y CA-09 = PASSED requiere **42/42 escenarios + S30 + capturas = 100 % PASSED** + `check-hygiene = 0` + teardown 0.
- Si Lino considera que los 5 fallos son flakiness/residuales y acepta el estado actual, se puede cerrar `P-05-IMP4` con reservas documentadas y pasar a `P-05b`.
- Si Lino requiere 100 % PASSED, `IMP4-T04` queda `BLOCKED` hasta que el defecto del visor se resuelva (límite anti-bucle agotado; se requiere decisión de diseño/recursos de Lino).

### 5.3 Siguiente paso tras validación de Lino

- **Abrir `P-05b`** (`F05-T05` Auditoría final global + pulidos menores + `G-11` borrado físico `temporary/` + `G-12` publicación GitHub `doclenz`) — previa autorización de Lino.
- Pendientes menores anotados para `P-05b`: restaurar 5 evidencias de `IMP2-T03` (verificado intacto), mover `playwright` a grupo `dev` en `backend/pyproject.toml`/`uv.lock`, erratas en `README.md`, `LICENSE` MIT, badge CI.

---

## 6. Firma

- Architect: `architect` (Pi Harness, `agentScope: "project"`)
- Fecha: `2026-11-27`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto
