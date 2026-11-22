# F04-T04 — Dictamen del Tester independiente (cierre de fase)

- **Fase / tarea:** `F04` / `F04-T04` · **Rol:** Tester independiente · **Fecha:** `2026-11-21`
- **Criterios:** `CA-08`, `CA-09`, `CA-10` · **Modo:** append-only · **P4 = 0**
- **Evidencia propia:** `reports/implementation/F04/evidence/F04-T04-tester-checks.txt`

## DICTAMEN FINAL: **NO-PASSED**

**Causa única:** `check-hygiene.py` reejecutado por este Tester devuelve **`FAIL`, 2 findings** (exit 1; ver addendum §7: la primera ejecución dio 1 y, por escritura concurrente del harness F02, pasó a 2), por lo que **`CA-10`/DoD no puede cerrarse** (`P4 ≠ 0`). Los findings están en `reports/implementation/F02/evidence/F02-T02-red-api-{router,behavior}.txt` (Harness 1 / F02), **ajenos al ámbito de F04**; **F04 no tiene hallazgos propios de higiene, código, pruebas ni seguridad**. El Auditor ya había emitido `NOT_READY` exactamente por este mismo extremo y el estado **no ha mejorado**: sigue sin resolverse (y se ha incrementado).

No se emite `PASSED` porque la cláusula de cierre exige `check-hygiene.py = 0`; hacerlo sería validar un gate en rojo con una aserción de ausencia («el finding es de otro»), prohibida por el contrato de rol.

---

## 1. CA-08 — Panel Evals y Configuración — **`PASSED`**

Reejecución independiente de `pnpm test` desde `frontend/`: **17 archivos / 69 pruebas / 0 fallos** (exit 0).

Verificación aritmética del desglose declarado por el Designer (aprendizaje de `F04-T03`):

| Criterio | Archivo | Pruebas `it(...)` contadas | Umbral | Aritmética |
|---|---|---:|---:|---|
| `CA-08` — Evals | `tests/frontend/t04-evals.test.tsx` | **7** | — | 7 |
| `CA-08` — Configuración | `tests/frontend/t04-settings.test.tsx` | **7** | — | 7 |
| **`CA-08` total** | — | **14** | **≥ 6** | **7 + 7 = 14 ≥ 6** (margen +8) |

Recuento confirmado leyendo los títulos de los 14 casos: cuatro grupos de métricas + historial, vacío/carga/error, ejecución solo admin, aviso de solo lectura para `user` y detalle de corrida (Evals); pestañas accesibles con flechas, ocultación de pestaña Sistema a `user`, cuota mínima 512 MB, alerta 85 %/bloqueo 100 %, idioma/tema/contraseña, respaldo con confirmación y LLM solo lectura (Configuración). Coincide con la declaración del Designer; ninguna prueba debilitada ni borrada (línea base 55 → 69).

## 2. CA-09 — Auditoría de seguridad — **`READY_WITH_CONCERNS` (sin bloqueantes en F04)**

El Auditor emitió `NOT_READY` **únicamente** por `AUD-F04-T04-01` (higiene de F02). Reejecutado el mismo comando, el extremo **no ha cambiado** (sigue en 1 finding). Sobre `frontend/` no hay bloqueantes: sin XSS/`dangerouslySetInnerHTML`, RBAC visual coherente, sesión/CSRF sin verificaciones desactivadas, cero gradientes, accesibilidad básica y contraste AA recalculado (21/21 pares ≥ 4.5:1), `pnpm audit` sin `CRITICAL`/`HIGH`. Permanecen tres `LOW` + un `INFO` no bloqueantes (`AUD-F04-T04-02/03/04`, `INFO-01`), ninguno con `G-10`/`RIESGO ACEPTADO`. En cuanto se resuelva el finding externo, el dictamen del Auditor pasaría a `READY_WITH_CONCERNS` tal como él mismo declaró.

## 3. CA-10 — Higiene y DoD — **`NO-PASSED`**

| Check (reejecutado por este Tester) | Resultado |
|---|---|
| `pnpm typecheck` (frontend/) | `tsc --noEmit` → **0 errores** |
| `pnpm lint` (frontend/) | `eslint src` → **0 errores** |
| `pnpm test` (frontend/) | **17 archivos / 69 pruebas / 0 fallos** |
| `pnpm build` (frontend/) | **OK** — 2231 módulos, CSS 18.69 kB, JS 384.53 kB |
| `pnpm audit` (frontend/) | **`No known vulnerabilities found`** — 0 CRITICAL/HIGH |
| `python tools/scripts/check-hygiene.py` (raíz) | **`FAIL`, 2 findings**, exit **1** → **P4 ≠ 0** ← bloqueante (1 en la 1.ª ejecución; 2 en la 2.ª/3.ª por escritura concurrente de F02) |
| `git diff --exit-code -- frontend/src/shared/api/schema.ts` | salida vacía, exit **0** → sin diff |
| `linear-gradient`/`radial-gradient`/`dangerouslySetInnerHTML` en `frontend/src` | **0 coincidencias** |
| `git status --short` | sin cambios imputables a F04 fuera de su ámbito |
| Teardown | 0 servidores/puertos propios, 0 procesos propios persistentes, 0 escrituras en `%TEMP%` |

**Resultado exacto de higiene (última ejecución):** `FAIL: reports/implementation/F02/evidence/F02-T02-red-api-behavior.txt: host path` · `FAIL: reports/implementation/F02/evidence/F02-T02-red-api-router.txt: host path` · `check-hygiene: 2 findings` · exit `1`. Ver addendum §7.

Sobre `git status --short`: los cambios en `frontend/**`, `tests/frontend/**`, `docs/architecture/05-ui-design-direction.md` y `reports/{implementation,audits}/F04/**` están dentro del ámbito F04. Los cambios en `AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md`, `backend/**`, `docs/sdd/packages/P-02*`, `reports/**/F02/**` y `tests/{unit,integration}/ingestion/` corresponden al Harness 1 / CTO en paralelismo; no se identificó ninguno imputable a F04 fuera de su ámbito.

## 4. Cronología TDD

`RED` (19:14:40, 2 suites sin cargar por import-failure, 0 pruebas, exit 1) → `GREEN` (19:16:46, 14/14) → `REFACTOR` (19:17:58, 69/69). Orden cronológico real y consistente con los tres archivos de evidencia; no se detectó inversión ni reescritura de pruebas.

---

## 5. Hallazgo (7 campos, append-only)

### `T04-HYGIENE-EXTERNAL`

- **Identificación:** `T04-HYGIENE-EXTERNAL` · `2026-11-21` · `F04-T04` · gate CA-10/DoD · alcance `reports/implementation/F02/evidence/F02-T02-red-api-router.txt` ( externo a F04 ) · severidad `MEDIUM` (bloqueante de cierre, sin exposición de secretos).
- **Problema:** `python tools/scripts/check-hygiene.py` devuelve `FAIL: reports/implementation/F02/evidence/F02-T02-red-api-behavior.txt: host path` y `FAIL: reports/implementation/F02/evidence/F02-T02-red-api-router.txt: host path` · `check-hygiene: 2 findings` · exit 1 (1 finding en la primera ejecución). `P4 ≠ 0`, por lo que `CA-10` no puede cerrarse. El primero coincide con `AUD-F04-T04-01` del Auditor; el estado no ha mejorado desde su `NOT_READY`.
- **Causa:** valores `WindowsPath(...)` con la raíz del host en evidencias crudas de **F02 (Harness 1)**. La causa es ajena a F04: este harness no escribió esos archivos y no tiene permiso para corregirlos (ámbito exclusivo F04). No hay ningún hallazgo de higiene, código, pruebas ni seguridad imputable a F04 en esta tarea.
- **Solución:** regenerar/curar esa evidencia F02 sustituyendo la raíz del host por `<PROJECT_ROOT>` y reejecutar `check-hygiene.py` hasta `0 findings`, registrándolo en los reportes de F02. Derivar por Architect al responsable de F02; **no** corregir desde F04 ni declarar `RIESGO ACEPTADO` (sin `G-10`).
- **Verificación:** reejecución propia del script desde la raíz → salida y exit transcriptos en `evidence/F04-T04-tester-checks.txt` §[1]. Para el re-check: exigir `check-hygiene: 0 findings` y exit 0, y confirmar que el diff de F04 sigue limpio y las 69 pruebas en verde.
- **Pendientes:** **SÍ** — resolución por F02 antes del cierre. Una vez en 0, un Tester (preferiblemente distinto, preservando independencia) emitirá un re-check append-only con `PASSED` de `CA-10` y el dictamen global de `F04-T04`.
- **Aprendizaje candidato:** en paralelismo multi-harness, un gate global de higiene puede quedar en rojo por evidencia de otro harness; el Tester debe reejecutar y reportar el hallazgo con su procedencia sin asumir la corrección ni usar la ajenidad como excepción para dar `PASSED`.

---

## 6. Límites y handoff

No se editaron código, pruebas ni reportes ajenos; solo este dictamen y su evidencia. Sin Git de escritura, Docker, `%TEMP%`, secretos ni rutas absolutas del host (`P4 = 0`). No se modificaron `STATE.md` ni `docs/sdd/tasks.md`. Cadena de cierre: **CA-08 `PASSED` · CA-09 `READY_WITH_CONCERNS` (sin bloqueantes F04) · CA-10 `NO-PASSED` por `T04-HYGIENE-EXTERNAL` ⇒ dictamen global `NO-PASSED`**. Toda la ejecución propia de F04 está conforme; el único impedimento es externo y debe resolverse antes del retorno del Architect al CTO.

## 7. Addendum — evolución del gate de higiene durante la verificación (append-only)

Ejecución 1 (inicio de la verificación): `check-hygiene: 1 findings` — `F02-T02-red-api-router.txt`. Coincide con el Auditor.

Ejecución 2 (inmediatamente tras escribir el reporte y la evidencia del Tester) y ejecución 3 (confirmación): `check-hygiene: 2 findings` — `F02-T02-red-api-router.txt` **y** `F02-T02-red-api-behavior.txt`, exit 1 en ambas. El segundo archivo apareció mientras el harness F02 seguía escribiendo su evidencia en paralelo.

**Resultado exacto vigente: `FAIL`, 2 findings, exit 1.** El cambio no altera el dictamen: en ambos estados hay findings externos a F04 y `P4 ≠ 0`, por lo que `CA-10` sigue en `NO-PASSED`. El re-check exigirá `check-hygiene: 0 findings` con exit 0 **estable** (recomendación: ejecutarlo dos veces tras finalizar F02 para descartar escritura concurrente), además de `schema.ts` sin diff y 69/69 pruebas en verde. Los archivos propios de este Tester no introdujeron ningún finding nuevo.

---

## 8. Addendum — Re-check final de CA-10 y cierre de F04 (append-only)

- **Fecha:** `2026-11-22` · **Rol:** Tester independiente (nuevo, distinto del emisor del dictamen original) · **Modo:** append-only · **P4 = 0**
- **Alcance:** exclusivamente `CA-10` (higiene/DoD) y el dictamen global de `F04-T04`. No se reejecutó la suite completa; se preservan íntegramente las secciones §1–§7 y el `NO-PASSED` original como evidencia histórica.
- **Ejecución:** desde la raíz del proyecto, con rutas relativas; sin Git de escritura (`G-6` pausado), sin Docker, sin secretos y sin escritura en el directorio temporal del sistema.

### 8.1 Comandos y resultados exactos

| # | Comando (raíz del proyecto) | Salida exacta | Exit |
|---|---|---|---:|
| 1 | `python tools/scripts/check-hygiene.py` (1.ª ejecución) | `check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)` | `0` |
| 2 | `python tools/scripts/check-hygiene.py` (2.ª ejecución, estabilidad) | `check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)` | `0` |
| 3 | `git diff --exit-code -- frontend/src/shared/api/schema.ts` | salida vacía (sin diff) | `0` |
| 4 | `git status --short` | sin cambios imputables a F04 fuera de su ámbito exclusivo (detalle §8.2) | `0` |
| 5 | Teardown — listeners en 5173/8000/3000 | `listeners_5173_8000_3000=0` (y `listeners_now=0`) | — |
| 6 | Teardown — procesos persistentes propios | `0` propios; los `node.exe` detectados son `app-server` de Codex (Harness 1 / F02), ajenos a este Tester y sin listener propio; el `python.exe` efímero de la comprobación ya finalizó | — |
| 7 | Teardown — archivos nuevos en `%TEMP%` (ventana de 15 min) | `recent_temp_files_last_15min=0` | — |

El gate de higiene se ejecutó dos veces de forma consecutiva con el mismo resultado (`0 findings`, exit `0`), descartando la escritura concurrente que en `2026-11-21` hizo pasar de 1 a 2 y luego a 3 findings.

### 8.2 Comprobación de ámbito

`git status --short` muestra cambios en `frontend/**` (`index.html`, `package.json`, `pnpm-lock.yaml`, `vite.config.ts`, `src/App.tsx`, `src/styles.css`, `src/features/`, `src/shared/**` salvo `schema.ts`, `src/types/`), `tests/frontend/**`, `docs/architecture/05-ui-design-direction.md`, `reports/audits/F04/**`, `reports/implementation/F04/**` y `reports/verification/F04-architect.md`: **todos dentro del ámbito exclusivo F04**. Los restantes (`AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md`, `docs/decisions/**`, `docs/sdd/packages/P-02*`, `backend/**`, `tests/{unit,integration}/**`, `reports/**/F02/**`) corresponden a gobernanza del CTO y al Harness 1 / F02. **0 cambios imputables a F04 fuera de su ámbito.** No se ejecutó ninguna operación Git de escritura.

### 8.3 Resolución de `T04-HYGIENE-EXTERNAL` (7 campos obligatorios)

- **Identificación:** `T04-HYGIENE-EXTERNAL` · `2026-11-22` · `F04-T04` · gate `CA-10`/DoD · alcance `reports/implementation/F02/evidence/**` (externo a F04) · severidad `MEDIUM` → **RESUELTO** (confirmado por re-check independiente).
- **Problema:** en `2026-11-21`, `check-hygiene.py` devolvió `FAIL`, 2 findings (y 3 en el cierre del Architect) por rutas del host en evidencias de F02, con `P4 ≠ 0`, lo que bloqueaba `CA-10`. En el re-check de `2026-11-22` la salida exacta es `check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)`, exit `0`, en dos ejecuciones consecutivas: el gate está en verde y es estable.
- **Causa:** valores de ruta del host en evidencia cruda generada por el Harness 1 / F02, ajena a F04. El CTO/F02 normalizó esa evidencia; este Tester no escribió en `reports/implementation/F02/**` ni en `backend/**` (ámbito disjunto, regla anti-colisión).
- **Solución:** regeneración/normalización de la evidencia F02 a rutas relativas o `<PROJECT_ROOT>`, ejecutada por el CTO/F02, sin intervención de F04. No se aplicó `RIESGO ACEPTADO`, ni `G-10`, ni excepción `G-9`.
- **Verificación:** §8.1 (higiene `0 findings`/exit `0` ×2, `git diff` de `schema.ts` exit `0`, 0 listeners, 0 procesos propios, 0 archivos nuevos en `%TEMP%`) y §8.2 (ámbito limpio). El `NO-PASSED` original se conserva sin alterar; queda supersedido por este re-check.
- **Pendientes:** **NO**. Hallazgo cerrado. No se consumió el límite anti-bucle de 3 loops: el defecto nunca fue imputable a F04 y no requirió corrección en su ámbito.
- **Aprendizaje candidato:** en olas paralelas, un gate global de higiene puede quedar en rojo por evidencia de otro harness; el cierre exige re-check con un Tester nuevo, ejecutar el gate dos veces para descartar escritura concurrente y preservar el dictamen anterior como evidencia histórica en modo append-only. Ya propuesto al CTO en `reports/verification/F04-architect.md` §6; aquí queda confirmado en la práctica.

### 8.4 Dictamen final

- **`CA-10`: `PASSED`.** El dictamen se apoya en resultados positivos verificados (salida exacta `0 findings` con exit `0` en dos ejecuciones, exit `0` en el diff de `schema.ts`, 0 listeners, 0 procesos propios y 0 archivos nuevos en el directorio temporal), no en una aserción de ausencia ni en la ajenidad del hallazgo original.
- **`F04-T04`: `PASSED` (global).** Cadena: `CA-08` `PASSED` (14 pruebas = 7 + 7 ≥ 6; 69/69 en verde) · `CA-09` `READY_WITH_CONCERNS` sin bloqueantes en F04 (concerns `LOW`/`INFO`/`DEFER`, sin `G-10`) · `CA-10` `PASSED`. Con `F04-T01`..`F04-T03` ya en `PASSED`, la fase `F04` queda completa y conforme para su consolidación.
- **Límites:** no se editaron código, pruebas, `STATE.md`, `docs/sdd/tasks.md`, `schema.ts` ni reportes de otros roles. Único archivo modificado: este dictamen, en modo append-only. Sin Git de escritura, Docker, APIs LLM, secretos, rutas absolutas del host ni escritura en `%TEMP%` (`P4 = 0`).
