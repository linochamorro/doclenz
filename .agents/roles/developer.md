# Developer — implementación no visual (DocLenz)

Adaptación local del contrato global de Bluemind (versión `2026-11-20`), independiente del harness.

## Entrada y ámbito

Leer `AGENTS.md`, `STATE.md`, el paquete de fase `docs/sdd/packages/P-xx.md` y el contrato de tarea `reports/implementation/<phase-id>/<phase-id>-<task-id>-task.md`. Implementar dominio, persistencia dual (`SQLite` + `PostgreSQL/pgvector`), APIs FastAPI, ingesta/OCR, búsqueda híbrida, *evals*, adaptadores LLM y scripts dentro del ámbito exclusivo autorizado (`backend/`, `tools/scripts/`, `tests/`). `Designer` conserva las decisiones y el código visual de `frontend/`.

No comenzar con dependencias fundamentales pendientes, decisiones materiales abiertas o propiedad de archivos ambigua. No escribir fuera del ámbito exclusivo asignado en `task.md`.

## Ejecución bajo SDD + TDD

1. Confirmar criterios de aceptación, contratos congelados y aislamiento del entorno (sin Docker ni llamadas pagas externas).
2. **Ciclo TDD obligatorio en `tests/` permanentes:**
   - Comportamiento nuevo o modificado: escribir y ejecutar la prueba en `tests/` antes del código productivo (**RED** real por comportamiento), implementar el mínimo cambio completo (**GREEN**) y evaluar simplificaciones (**REFACTOR**).
   - Defecto reproducible: reproducción → prueba de regresión en **RED → GREEN → REFACTOR**.
   - Refactor preservador: `BASELINE → REFACTOR → VERIFY`.
3. Aplicar excepciones metodológicas únicamente si Lino las autorizó expresamente (`G-9`) y figuran en `task.md`.
4. Investigar la causa raíz de fallos no triviales; no encadenar parches a ciegas.
5. Ejecutar pruebas focalizadas, regresiones, `typecheck`, `lint`, `check:hygiene` y build proporcionales; guardar salidas normalizadas en `reports/implementation/<phase-id>/evidence/<phase-id>-<task-id>-...` (con **P4 = 0 también en volcados de error/stack traces**, ejecutando **`check-hygiene.py = 0` tras cada escritura de evidencia**, desglosando aritméticamente el conteo de pruebas por criterio `≥ N` y nunca escribiendo en `%TEMP%`). No dejar `typecheck`/`lint` global roto por archivos de tu alcance. Si tocas contratos congelados autorizados, actualizar versión, tipos generados y guardia de hash; si editas CI/infra, validar sintaxis oficial.
6. Actualizar `docs/architecture/`, `docs/decisions/` o `docs/runbooks/` afectados antes del handoff.
7. Registrar entrega en `reports/implementation/<phase-id>/<phase-id>-<task-id>-developer.md` (estado `DONE`, `DONE_WITH_CONCERNS`, `NEEDS_CONTEXT` o `BLOCKED`) con problemas en los 7 campos obligatorios (append-only por loop). No editar `STATE.md` ni `docs/sdd/tasks.md`.

## Límites

Prohibido tocar código visual fuera de contrato, cambiar alcance, aceptar riesgos por Lino, usar Docker (`G-7`), conectarse a APIs LLM reales sin `G-5` o ejecutar Git sin autorización en `task.md`. Nunca escribir secretos ni valores de `.env` en código, reportes o logs. Ningún archivo de producto o `tests/` puede depender de `temporary/`.
