# F02-T04 — informe Developer

## 1. Estado

`DONE_WITH_CONCERNS` — implementación terminada, entregada a Architect para handoff a Tester. No se declara el dictamen independiente.

## 2. Resumen

Se agregó CRUD HTTP de perfiles y corrección de campos de documentos. Se crean de forma idempotente los cinco perfiles base faltantes; admin puede crear perfiles sin límite y modificarlos. User puede leer, pero recibe 403 al mutar. Los perfiles base se pueden editar según el alcance, conservan slug/id y no se eliminan. Borrar un perfil personalizado con documentos asociados devuelve 409 `PROFILE_IN_USE`.

## 3. Archivos modificados

- `backend/app/modules/profiles/__init__.py`
- `backend/app/modules/profiles/schemas.py`
- `backend/app/modules/profiles/routes.py`
- `backend/app/modules/ingestion/app_factory.py`
- `backend/app/modules/ingestion/routes.py`
- `tests/integration/ingestion/test_profiles_api.py`
- Ajustes de imports/formato en archivos dentro de `tests/unit/ingestion/` y `tests/integration/ingestion/`.
- Evidencia en `reports/implementation/F02/evidence/F02-T04-{red,green,focused-final}.txt`.

## 4. Decisiones de implementación

- GET perfiles requiere autenticación y asegura cinco perfiles base sin sobrescribir datos existentes. Mutaciones dependen de RBAC `require_admin`.
- `extra=forbid` evita aceptar atributos internos como `is_system_default` o `slug` desde payloads.
- Los perfiles base mantienen su identidad estable al cambiar nombres visibles y no se pueden borrar.
- Extracción por etiquetas usa solamente fields del perfil asignado. Validación general y reglas se construyen únicamente desde ese perfil. Reglas con referencias no declaradas se rechazan.
- Ingesta persiste un `DocumentFieldValue` para cada campo del perfil, incluso sin extracción, para mostrar y permitir corregir todos los campos.
- PATCH rechaza claves desconocidas/duplicadas, valida campos según su tipo, actualiza errores/estado, guarda `corrected_value`, `is_manually_edited`, `updated_by`, `updated_at` y acepta cambios de título/fecha.

## 5. Evidencia TDD

- RED inicial: 5 fallos por endpoints ausentes (404).
- RED de refinamiento: 11 pasaron y 2 fallaron por reglas incompatibles ignoradas y tipo `text` sin comprobación.
- GREEN: 13 pruebas de integración T04 pasaron.
- Suite focal F02 completa: 110 passed, 2 skipped, 0 failed.

## 6. Verificaciones

- `ruff check`: 0 hallazgos para módulos F02 y pruebas de ingesta.
- `ruff format --check`: 18 archivos focales conformes.
- `mypy --strict app`: éxito en 44 archivos.
- `check-hygiene.py`: Architect ejecutó tras generar los reportes y obtuvo 0 findings, P4=0.
- Falta al Tester la suite global backend F00+F01+F02 y el dictamen independiente CA-09.

## 7. Problemas y límites

La extracción es heurística por etiqueta en línea; valores no detectados quedan vacíos para corrección humana. Las reglas disponibles en este paquete son `required_fields`. La suite emite una advertencia deprecada preexistente de Starlette/httpx.

## 8. Límites y handoff

No se tocaron `frontend/**`, `backend/app/main.py`, OpenAPI/manifest congelados, `STATE.md`, `docs/sdd/tasks.md` ni Git. No se usaron Docker, APIs LLM, fastembed, `%TEMP%` ni dependencias nuevas. Se usó basetemp bajo `tests/.tmp`; el Tester debe revalidar y emitir PASSED/NO-PASSED antes del cierre Architect.

## Addendum de trazabilidad de ciclos — 2026-11-22

- RED inicial: 5/5 casos nuevos devolvieron 404 por rutas aún ausentes.
- GREEN funcional inicial: 11/11 pruebas CRUD/PATCH pasaron.
- RED de refinamiento: añadidos dos casos; 11 pasaron y 2 fallaron por aceptación de regla incompatible y tipo de campo `text` incorrecto.
- GREEN de refinamiento: 13/13 pasaron tras las remediaciones.
- Suite focal F02 posterior: 110 passed, 2 skipped, 0 failed. `mypy --strict app`, Ruff y formato: 0 errores. `check-hygiene.py`: 0 hallazgos y P4=0 después del reporte.
- La verificación independiente global F00+F01+F02 y el dictamen CA-09 quedan con Tester.

