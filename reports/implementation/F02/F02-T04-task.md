# F02-T04 — perfiles documentales y corrección de campos

Estado: EN CURSO — depende de F02-T03 PASSED.

## Precondiciones

- F02-T03 tiene dictamen Tester CA-07/CA-08 PASSED; reauditoría de A-01 registrada.
- Respetar literalmente endpoints, permisos y errores de `docs/sdd/packages/P-02-ingestion-ocr-profiles.md` §2.
- No editar frontend, `backend/app/main.py`, OpenAPI/manifest, STATE/tasks ni Git durante el paralelismo F04.

## Alcance

- Exponer CRUD de perfiles documentales sobre cinco perfiles built-in; solo `admin` puede crear perfiles sin límite, actualizar o eliminar. `user` puede listar/consultar, pero toda mutación devuelve 403.
- Borrar perfil con documentos asociados devuelve 409 `PROFILE_IN_USE`.
- Aplicar extracción y validaciones específicas únicamente al perfil asignado, sin contaminación cruzada.
- `PATCH /api/v1/documents/{document_id}/fields` persiste correcciones completas de campos y registra `updated_by`/`updated_at`; devuelve estado/errores de validación según contrato.
- Integración HTTP real usando `create_f02_app()` y SQLite aislada en `tests/.tmp/`.

## Criterios de aceptación

- CA-09: pruebas TDD de CRUD/RBAC/perfil en uso, aislamiento de validaciones y correcciones auditables; al menos 10 pruebas, 0 fallos.
- CA-10: para el cierre de fase, regresión global, `ruff`, `mypy --strict`, `uv audit`, hygiene P4=0 y teardown se verifican después de T04; este criterio no se declara cerrado por la tarea individual.

## Protocolo

Conservar RED → GREEN → REFACTOR en `evidence/`; el Developer registra implementación y verificación focal. Tester independiente emite PASSED/NO-PASSED antes de que Architect cierre la tarea. No se aceptan riesgos sin gate G-10.

## Addendum de cierre — 2026-11-22

Estado: **PASSED**.

- CA-09: Tester independiente PASSED. Suite focal F02: 110 passed, 2 skipped, 0 failed; 13 pruebas de API perfiles reejecutadas por Tester: 13 passed, 0 failed. Suite global F00+F01+F02: 215 passed, 3 skipped, 0 failed (218 recolectadas, incluye `test_contract_guard.py`).
- CRUD de cinco perfiles integrados, creación múltiple admin, user read-only con 403 para mutaciones, 409 `PROFILE_IN_USE`, extracción/validación por perfil, campos permitidos y PATCH con auditoría de usuario/fecha verificados.
- RED inicial: 5 fallos esperados por rutas ausentes; GREEN 11/11. Refinamiento RED: 11 pasaron y 2 fallaron; GREEN final 13/13.
- Calidad final Architect desde `backend/`: Ruff OK, 26 archivos formateados, mypy estricto OK en 44 archivos, `uv audit --locked` sin vulnerabilidades conocidas, hygiene 0/P4=0.
- Warning observado: StarletteDeprecationWarning preexistente por `httpx` con `TestClient`; no genera fallos.

Ver dictamen independiente en `F02-T04-tester.md`. T04 satisface su dependencia; se procede al cierre Architect de fase F02 conforme al CA-10/DoD.
