# F04-T04 — Cierre del Architect

- **Fase / tarea:** `F04` / `F04-T04` · **Riesgo:** 2 · **Fecha:** `2026-11-21`
- **Estado de F04:** implementación y verificación propias **COMPLETAS**; cierre de fase **PENDIENTE DE GATE EXTERNO**
- **Criterios:** `CA-08 PASSED` · `CA-09 READY_WITH_CONCERNS` (sin bloqueantes en F04) · `CA-10 NO-PASSED` (causa externa a F04)
- **Dictámenes:** `reports/audits/F04/F04-T04-auditor.md`, `reports/implementation/F04/F04-T04-tester.md`

## 1. Revisión de Architect

- Inspección directa de `EvalsView.tsx` (cuatro grupos de métricas sobre `EvalsMetrics`, `<th scope="col">`, ejecución condicionada a `canRunEvals`) y `SystemTab.tsx` (helpers puros `quotaStatus`/`validateQuotaInput`, mínimo 512 MB, alerta 85 %, bloqueo 100 %, reserva 2 GB, LLM solo lectura por `G-5`).
- Sin gradientes en CSS/TSX; `schema.ts` sin diff; cambios de F04 confinados a su ámbito (`git status --short` revisado).
- Auditoría ejecutada por rol independiente: 21/21 pares de contraste `>= 4.5:1`; 0 `CRITICAL`/`HIGH` en `pnpm audit`; sin `RIESGO ACEPTADO` ni `G-10`.

## 2. Bloqueo externo (`T04-HYGIENE-EXTERNAL`)
- `check-hygiene.py` devuelve **3 findings** en la comprobación final, todos en `reports/implementation/F02/evidence/` (`F02-T02-api-diagnostic-2.txt`, `F02-T02-red-api-behavior.txt` y `F02-T02-red-api-router.txt`, `host path`).
- Aparecieron progresivamente (1 durante la auditoría, 2 durante la verificación del Tester y 3 al cierre) porque F02 sigue escribiendo evidencia. **Ninguno es imputable a F04**; F04 aporta 0 hallazgos propios.
- El Tester emitió `NO-PASSED` para CA-10 de forma correcta: usar la ajenidad como excepción sería una aserción de ausencia prohibida y dejaría el gate DoD en rojo.
- **Acción requerida (CTO / Architect de F02):** regenerar esas dos evidencias con `<PROJECT_ROOT>` o rutas relativas y repetir `check-hygiene.py` hasta `0 findings` de forma estable. **No se modifica F02 desde F04** (ámbito disjunto, regla anti-colisión).
- Tras la corrección, un **Tester nuevo** debe emitir en append-only el re-check de CA-10 y el dictamen global de `F04-T04`.

## 3. Concern no bloqueante de F04 (Auditor)
- `LOW`: diálogos sin *focus trap*; sidebar móvil cerrado con enlaces aún enfocables.
- `INFO`: descarga por ancla sin Bearer explícito (a verificar en F05).
- `DEFER`: token Bearer en almacenamiento local, bajo el contrato F01 previamente aprobado.
- Ninguno altera la dirección visual aprobada ni requiere `G-10`. Se registran como `READY_WITH_CONCERNS`, sin bloquear el cierre una vez resuelto el gate externo.

## 4. Resultados propios de F04

| Check | Resultado |
|---|---|
| `pnpm typecheck` / `pnpm lint` | 0 errores |
| `pnpm test` | 17 archivos / 69 pruebas / 0 fallos |
| `pnpm build` | 2231 módulos, OK |
| `pnpm audit` | 0 vulnerabilidades |
| `check-hygiene.py` | 3 findings, **todos F02**; 0 en F04 |
| `schema.ts` | sin modificaciones |
| Teardown | 0 procesos/puertos propios, 0 en `%TEMP%` |

## 5. Regla anti-bucle
Sin loops correctivos en T04 (el diseñador entregó `DONE` a la primera con 14/14 ≥ 6 y desglose aritmético por criterio). El único `NO-PASSED` tiene causa externa y no consume el límite de 3 loops sobre un mismo defecto de F04.

**Siguiente:** retorno al CTO mediante `reports/verification/F04-architect.md` con el bloqueo externo derivado.

---

## 6. Addendum de cierre — `2026-11-22` (directiva CTO)

- El CTO estabilizó el gate de higiene en **0 findings** y mantuvo a Codex (F02) en pausa.
- **Re-check de CA-10** ejecutado por un **Tester independiente nuevo**: `check-hygiene.py = 0 findings` (tres ejecuciones estables, exit 0), `git diff --exit-code -- frontend/src/shared/api/schema.ts` exit 0, teardown 0 (0 listeners propios, 0 archivos en `%TEMP%`), 0 cambios imputables a F04 fuera de su ámbito y `G-6` pausado sin operaciones de escritura Git.
- Hallazgo `T04-HYGIENE-EXTERNAL` → **RESUELTO** (7 campos obligatorios, sin `G-10`, sin `RIESGO ACEPTADO` y sin excepción `G-9`).
- **Dictamen final:** `CA-10 PASSED` · `F04-T04 PASSED` global (CA-08 `PASSED`, CA-09 `READY_WITH_CONCERNS` sin bloqueantes, CA-10 `PASSED`).
- Evidencia: §8 añadido en modo append-only a `reports/implementation/F04/F04-T04-tester.md`, preservando íntegras las secciones §1–§7 y el `NO-PASSED` original.
- **Estado final de la tarea:** `CERRADA / PASSED`. `STATE.md` y `docs/sdd/tasks.md` no fueron editados por F04.
