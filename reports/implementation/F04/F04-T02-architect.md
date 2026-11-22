# F04-T02 — Cierre del Architect

- **Fase / tarea:** `F04` / `F04-T02` · **Riesgo:** 2 · **Estado:** `PASSED` · **Fecha:** `2026-11-21`
- **Criterios:** `CA-04 PASSED` (14 pruebas ≥ 8), `CA-05 PASSED` (8 pruebas ≥ 6)
- **Tester independiente:** `reports/implementation/F04/F04-T02-tester.md`

## 1. Coordinación ejecutada

Dos subagentes con **ámbitos de escritura disjuntos** y una interfaz congelada de antemano:
- **Developer:** `frontend/src/shared/api/{endpoints,hooks}.ts`, `frontend/src/shared/domain/{quotas,rbac,upload}.ts` + 12 pruebas de dominio (`F04-T02-developer.md`).
- **Designer:** vistas `auth`, `team`, `library`, `viewer`, rutas en `App.tsx`, estilos, i18n + 10 pruebas de UI (`F04-T02-designer.md`).
- Sin colisiones: ningún archivo compartido escrito por ambos; la interfaz de hooks/dominio se fijó en ambos prompts antes del despacho.

## 2. Revisión de Architect (no sustituye a Tester)

- Inspección directa de `App.tsx`, `DocumentView.tsx` y `QuotaBar.tsx`: `RequireAuth` envuelve todas las vistas con datos; `canDeleteDocument` gating del botón eliminar con diálogo `alertdialog` (foco + Escape); barra de cuota con `role="progressbar"`, `aria-valuenow` y marca 85 %.
- `git diff --exit-code -- frontend/src/shared/api/schema.ts` → exit 0.
- Escaneo de `linear-gradient|radial-gradient|dangerouslySetInnerHTML` en `frontend/src` → 0 coincidencias.

## 3. Resultados verificados por Tester

| Check | Resultado |
|---|---|
| `pnpm typecheck` / `pnpm lint` | 0 errores |
| `pnpm test` | 11 archivos / 37 pruebas / 0 fallos |
| `pnpm build` | 2220 módulos, OK |
| `pnpm audit` | 0 vulnerabilidades |
| Higiene | 0 hallazgos nuevos en F04 (línea base F02 en reducción: 7 → 2 → 1) |
| Teardown | 0 procesos/puertos propios, 0 en `%TEMP%` |

## 4. Decisiones y observaciones registradas

1. **Portada pública:** `/` es un placeholder sin datos; el resto de superficies (`/documents/:id`, `/library`, `/team`, `/profiles`, `/evals`, `/settings`) están tras `RequireAuth`. El Tester lo evaluó como **conforme** y lo registró como observación no bloqueante: no expone información y preserva la navegabilidad del shell verificado en T01. No se modifica para no invalidar la evidencia T01.
2. **Diálogo de borrado propio:** implementado con `role="alertdialog"`, `aria-modal`, foco inicial y cierre con Escape; el botón de confirmación llama a `useDeleteDocument` y el RBAC se aplica también en backend (F01).
3. **Cuota:** `quotaLevel` es fail-closed (cuota inválida o agotada => `blocked`) y `validateUpload` rechaza tanto > 50 MiB como la subida que excedería la cuota proyectada.
4. **Sin escalados:** sin loops correctivos, `NEEDS_CONTEXT`, `BLOCKED` ni decisión material pendiente de Lino.

**Siguiente:** `F04-T03` — perfiles/reglas (solo admin edita), búsqueda híbrida con resaltado seguro y citas, consulta local determinista + LLM opcional con consentimiento explícito y toggle inmediato (`G-5` permanece no autorizado).
