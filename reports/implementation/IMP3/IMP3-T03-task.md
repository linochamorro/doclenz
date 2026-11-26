# IMP3-T03 — Gate E2E Human-Like real + DoD en 0 + parada para Lino

- **Bloque:** `P-05-IMP3` (autorizado en Pi Harness, 2026-11-25) · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP3-batch-review-igv-limits.md` · **Criterio:** `CA-06`
- **Roles:** Tester + Developer · Tester verifica independiente → `IMP3-T03-tester.md`; Architect entrega `reports/verification/P05-IMP3-architect.md`
- **Depende de:** `IMP3-T02` (PASSED, commit `8aabce4`)
- **Estado:** `EN CURSO — Paso 0 verificado` · **Fecha:** `2026-11-25`
- **P4 = 0** (ruta exacta del proyecto solo en prompts en memoria; datos 100 % sintéticos)

---

## 1. Paso 0 — Verificación obligatoria

Contratos y skills leídos (roles + skills). Pi Harness tiene acceso operativo real a invocación de subagentes independientes (sin suplantar a Tester).

Ámbito de escritura exclusivo (T03): `tests/e2e/` (battery E2E), `reports/verification/P05-IMP3-architect.md`, `STATE.md`, `docs/sdd/tasks.md`.

Línea base: Git 25 commits limpios en `main` (hasta commit de cierre T02), sin push; `check-hygiene.py = 0`; `temporary/` intacto (G-11); sin Docker/G-7, LLM reales/G-5, dependencias nuevas/G-8, `%TEMP%`.

---

## 2. Alcance (CA-06)

### 2.1 Gate E2E Human-Like real (`tests/e2e/battery.py`, `continue-on-failure`, 0 muletas)
Ampliar `SCENARIOS` con ≥ 3 escenarios nuevos cubriendo:
1. **IGV(18.00):** subir comprobante sintético con `IGV(18.00): S/ 42.07`, verificar en visor que `IGV` muestra `42.07` y **no** aparece alerta `TOTAL_MISMATCH`.
2. **Advertencia multi-archivo:** en `DropZone`, soltar varios archivos, verificar aviso visible de que solo se cargará 1 documento; verificar límites del lote en `ImportFolderDialog` (200 archivos, 50 MB, 512 MB, 5 niveles).
3. **Página `/import-review`:** flujo Importar carpeta con carpeta sintética mixta (limpio + con alerta + ilegible) → apertura automática de `/import-review` → correcto solo `Editar`; alerta `Aceptar`+`Editar` (probar ambos); ilegible/fallido muestra estado y motivo traducido.

Requisitos del gate:
- Todas las peticiones a procesos reales (Uvicorn + Vite) arrancados con comandos del README.
- **0 muletas:** sin `page.route`, `context.route`, mocks, overrides ni credenciales demo. Cuentas del seed aislado.
- Barrido `continue-on-failure` entre etapas independientes.
- Reejecutar **todos los escenarios previos** + los ≥ 3 nuevos; **100 % PASSED**.
- 100 % datos sintéticos (sin archivos reales ni privados).

### 2.2 DoD completo y parada obligatoria
- Backend en orden canónico e invertido: `0 failed`.
- Frontend: `0 failed`.
- E2E: `0 failed` (100 % PASSED).
- `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256 `4/4`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` tras cada escritura de evidencia.
- Teardown: `0` listeners en 8000/5173, `0` archivos en `%TEMP%`, `temporary/` intacto (G-11).
- `0` push (G-12).
- Entregar `reports/verification/P05-IMP3-architect.md` con **guía de prueba para Lino** (§5).
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; commit local en `main` (sin push).
- **Detenerse** al cerrar IMP3-T03 para validación de Lino antes de `P-05b`.

---

## 3. Límites (PROHIBIDO en P-05-IMP3)
100 % datos sintéticos; NO `F05-T05`; NO borrar `temporary/` (G-11); NO `git push` ni remoto (G-12); NO dependencias nuevas (G-8); NO Docker (G-7); NO APIs LLM reales (G-5); NO `%TEMP%`; NO rutas de host absolutas en código/reportes/evidencias; NO `RIESGO ACEPTADO` sin `G-10`; commits solo con reportes completos y `check-hygiene = 0`.

---

## 4. Criterios de aceptación (CA-06)
| ID | Criterio | Verifica | Reporte |
|---|---|---|---|
| `CA-06` | Gate E2E Human-Like real (`continue-on-failure`, 0 muletas) cubriendo `IGV(18.00)`, advertencia multi-archivo, límites de lote, `/import-review` (previos + ≥ 3 nuevos, 100 % `PASSED`) | Tester | `IMP3-T03-tester.md` |

---

## 5. DoD de la tarea (cierre Architect)
- Tester `PASSED` en `IMP3-T03-tester.md` (re-collect y reejecución, aritmética real, barrido continue-on-failure).
- `reports/verification/P05-IMP3-architect.md` con guía de prueba para Lino (§5).
- `check-hygiene.py = 0` tras cada escritura; DoD completo en 0.
- Commit local en `main` (sin push).
- Actualizar `docs/sdd/tasks.md` y `STATE.md`; **detenerse** para validación de Lino antes de `P-05b`.
