# F04-T03 — Re-verificación del Tester independiente (re-check tras loop correctivo)

- **Fase / tarea:** `F04` / `F04-T03` · **Rol:** Tester independiente (nuevo) · **Fecha:** `2026-11-21` · **P4 = 0**
- **Criterios re-evaluados:** `CA-06` (sumario), `CA-07` (re-check completo)
- **Motivo:** resolución de `T03-TEST-01` (umbral `≥ 5` pruebas de `CA-07`) tras el loop 1/3 del Designer.
- **DICTAMEN FINAL:** `PASSED`
- **Reporte anterior preservado:** `reports/implementation/F04/F04-T03-tester.md` (no modificado). Este archivo es nuevo; no se editan reportes ni pruebas ajenos.
- **Evidencia de reejecución:** resultados reproducidos en este reporte (rutas relativas, P4 = 0).

---

## 1. Verificación de la corrección (CA-07)

Conteo independiente de casos en `tests/frontend/t03-query.test.tsx` mediante búsqueda literal de `it(`: **5 coincidencias** (líneas 46, 59, 80, 103 y 131). Umbral `≥ 5` alcanzado.

La quinta prueba —«muestra el banner de privacidad en inglés y no envía sin confirmación» (línea 131)— aporta cobertura real y no duplica las cuatro previas:

| Aspecto exigido | Aserción en la prueba nueva |
|---|---|
| i18n en `en` | `localStorage["doclenz.locale"] = "en"`; controles en inglés («External assistant (LLM)», «Question», «Ask», «Confirm send») y texto del banner «Only the fragments retrieved for this query will be sent to the external provider.». |
| `mutateAsync` NO invocado antes de confirmar | `expect(mocks.mutate).not.toHaveBeenCalled()` tras pulsar «Ask» en modo LLM. |
| Envío tras confirmación con consentimiento | tras «Confirm send», `expect(mocks.mutate).toHaveBeenCalledWith(expect.objectContaining({ mode: "llm_assisted", external_llm_consent: true }))`. |

El comportamiento es consistente con las cuatro pruebas originales y la suite permanece en 0 fallos. `G-5` sigue sin autorizar: el envío se prueba con `vi.mock` de `useQueryAnswer`, sin llamadas LLM reales ni secretos.

## 2. No-regresión (reejecución independiente)

| Check | Resultado |
|---|---|
| `pnpm typecheck` (frontend/) | exit 0, 0 errores |
| `pnpm lint` (frontend/) | exit 0, 0 errores |
| `pnpm test` (frontend/) | **15 archivos / 55 pruebas / 0 fallos** |
| `pnpm build` (frontend/) | OK (2227 módulos; 15.46 kB CSS; 365.47 kB JS) |
| `pnpm audit` (frontend/) | «No known vulnerabilities found» |
| `python tools/scripts/check-hygiene.py` (raíz) | **0 findings** (P4 = 0) |
| `git diff --exit-code -- frontend/src/shared/api/schema.ts` | exit 0 (`schema.ts` intacto) |
| `linear-gradient`/`radial-gradient`/`dangerouslySetInnerHTML` en `frontend/src` | 0 coincidencias |

Aviso benigno `ExperimentalWarning: localStorage is not available` de Node/jsdom presente en la salida; documentado como `INC-06`, no constituye fallo.

## 3. Alcance del fix

El fix debía limitarse a una prueba nueva, su evidencia y el addendum del Designer. Verificado por marcas de tiempo de modificación (ventana del fix ≈ 19:07–19:08):

| Archivo | ¿Modificado en la ventana del fix? |
|---|---|
| `tests/frontend/t03-query.test.tsx` | SÍ (19:07) — cambio autorizado |
| `reports/implementation/F04/evidence/F04-T03-ca07-fix.txt` | SÍ (19:08) — cambio autorizado |
| `reports/implementation/F04/F04-T03-designer.md` | SÍ (19:08) — addendum append-only autorizado |
| `reports/implementation/F04/F04-T03-tester.md` | NO (19:06, previo al fix) |
| `STATE.md` / `docs/sdd/tasks.md` | NO (17:26 / 17:25) |
| `frontend/src/shared/api/schema.ts` | NO (15:42; diff = 0) |
| `frontend/src/features/query/QueryPanel.tsx` | NO (18:57) |
| `AGENTS.md` | NO (17:25) |
| `backend/**`, Docker, `%TEMP%` | sin escritura; `schema.ts` sin diff |

Nota: con `G-6` pausado en escritura, `git status` muestra toda la ola paralela `F02 || F04` sin confirmar; ello es esperado y no atribuible al fix. No se ejecutaron operaciones de escritura Git. **Sin desviación de alcance.**

## 4. Re-valorización sumaria de CA-06

La suite sigue en 0 fallos (55/55) y no hubo cambios de producto (`frontend/src/**` intacto en la ventana del fix), por lo que se mantiene el `PASSED` previo de `CA-06` (13 pruebas ≥ 8). No se recontaron sus 13 casos, conforme a la instrucción de re-check.

## 5. Cronología y teardown

- Evidencia append-only correcta: archivo nuevo `F04-T03-ca07-fix.txt` y addendum `§8` del reporte del Designer, sin borrar ni reescribir el cuerpo original.
- Teardown: 0 puertos propios en 5173/8000/3000 (todos libres); 0 procesos iniciados por esta verificación que permanezcan activos (el único `node` presente arrancó antes de esta re-verificación y no escucha puertos del proyecto); 0 escrituras en `%TEMP%`.
- Sin escalados, loops adicionales, `NEEDS_CONTEXT`, `BLOCKED`, lectura de `.env`, Docker, servicios externos, remoto/push, aserciones de ausencia ni rutas absolutas del host.

---

## 6. Resolución de T03-TEST-01 (7 campos obligatorios)

### Hallazgo T03-TEST-01 — RESUELTO

- **Identificación:** `T03-TEST-01` · `2026-11-21` · `F04-T03` · verificación (re-check) · criterio `CA-07` · alcance `tests/frontend/t03-query.test.tsx`.
- **Problema:** `CA-07` exigía `≥ 5 pruebas, 0 fallos` y el entregable original tenía 4 casos dedicados en `t03-query.test.tsx` (4 < 5); el comportamiento de la UI ya era correcto.
- **Causa:** se cubrieron los 4 comportamientos funcionales con un caso cada uno y las 3 pruebas de resaltado seguro se asignaron íntegramente a `CA-06`, sin añadir el quinto caso exigido por el umbral numérico.
- **Solución:** el Designer añadió una quinta prueba no redundante («muestra el banner de privacidad en inglés y no envía sin confirmación») que cubre i18n en `en`, la no invocación de `mutateAsync` antes de confirmar y el envío con `mode: 'llm_assisted'` y `external_llm_consent: true` tras confirmar; reejecutó la suite y registró evidencia y addendum append-only.
- **Verificación:** re-check independiente — `it(` = 5 en `t03-query.test.tsx`; suite 15 archivos / 55 pruebas / 0 fallos; typecheck/lint/audit/higiene en 0; build OK; `schema.ts` sin cambios (diff = 0); alcance del fix limitado a prueba + evidencia + addendum. El hallazgo queda cerrado con resultados reproducidos y sin aserciones de ausencia.
- **Pendientes:** ninguno. `CA-07` alcanza el umbral y puede dictaminarse `PASSED`.
- **Aprendizaje candidato:** cuando un criterio fija un mínimo numérico, desglosar el conteo por criterio y comprobar aritméticamente el umbral antes de marcarlo atendido; las pruebas compartidas deben asignarse explícitamente a todos los criterios que alegan cubrir o contarse solo en uno con la debida justificación.

---

## 7. Dictamen final

**`PASSED`** — `CA-06` `PASSED` (13 ≥ 8, 0 fallos; mantenido) y `CA-07` `PASSED` (5 ≥ 5, 0 fallos; corrección verificada). `T03-TEST-01` queda resuelto. El resto de verificaciones (checks en 0, build OK, higiene 0/P4 = 0, `schema.ts` intacto, cero gradientes/`dangerouslySetInnerHTML`, G-5 sin autorizar, alcance del fix conforme, cronología append-only y teardown limpio) son conformes. No se modificaron `STATE.md`, `docs/sdd/tasks.md`, código, pruebas ni reportes ajenos; el dictamen anterior se preserva intacto en `F04-T03-tester.md`.

**Handoff:** retorno al Architect de `F04` con `F04-T03` en `PASSED` para su consolidación en `reports/verification/F04-architect.md`.
