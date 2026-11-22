# F02-T01 — Verificación independiente de Tester

**Estado:** PASSED  
**Fecha:** 2026-11-21  
**Fase/tarea:** F02 / F02-T01  
**Alcance:** suite backend previa F00/F01 más F02 ingestion/settings, guard de contrato OpenAPI y regresión de higiene.

## Criterios revisados

- **CA-01 — PASSED:** el task report registra el paso 0, la ruta exacta de proyecto transmitida en prompts en memoria y la verificación de acceso a roles/skills. Los cambios de ejecución de F02 permanecen en su ámbito autorizado; se observaron cambios paralelos F04/CTO fuera de este encargo y no se tocaron.
- **CA-02 — PASSED:** la suite independiente cubrió almacenamiento, cuotas, settings admin-only, respaldo e integridad con **96 passed, 2 skipped, 0 failed**. Los dos casos omitidos requieren symlink/junction real no disponible en este Windows; las pruebas conservan cobertura simulada determinista. La comprobación enfocada de test_contract_guard.py más test_hygiene_openapi_regression.py dio **6 passed, 0 failed**.
- **CA-03 — PASSED:** Auditor completó PRE y POST con READY_WITH_CONCERNS, sin hallazgos bloqueantes bajo P-02. La preocupación MEDIUM sobre ventanas distintas del snapshot de metadatos y verificación del manifest quedó documentada como recomendación, no se descartó ni se aceptó como riesgo.
- **Higiene global/P4 — PASSED en esta verificación:** check-hygiene.py devolvió **0 hallazgos, P4=0**. Evidencia: evidence/F02-T01-tester-hygiene.txt. La corrida de Auditor había visto cuatro artefactos F04 antes de esta verificación; ya no aparecen en el estado actual del árbol.
- **Teardown — PASSED:** no quedan procesos pytest/uv del encargo activos y pytest retiró sus directorios basetemp dedicados bajo tests/.tmp/. No se usó %TEMP%, Docker, APIs externas ni escritura Git.

## Ejecución independiente

Desde la raíz del proyecto:

```powershell
uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration/ingestion -q --basetemp tests/.tmp/pytest-f02-t01-tester-recovery
uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit/test_contract_guard.py tests/unit/ingestion/test_hygiene_openapi_regression.py -q --basetemp tests/.tmp/pytest-f02-t01-guard-recovery
uv run --project backend python tools/scripts/check-hygiene.py
```

Resultados: **96 passed, 2 skipped**; **6 passed**; higiene **exit 0 / 0 hallazgos**. La suite emitió una advertencia deprecada de Starlette/httpx, sin fallo. No se modificaron pruebas ni código durante la verificación.

## Dictamen

**PASSED para F02-T01.** Cumple los criterios de esta tarea y la auditoría POST no tiene bloqueantes. La recomendación MEDIUM sobre consistencia concurrente del backup permanece documentada. No se emite dictamen sobre tareas T02–T04 ni sobre archivos ajenos a F02.
