# F00-T04 — Reporte de Tester

**Estado:** PASSED — CA-08 y CA-09
**Fecha:** 2026-11-21
**Rol:** Tester independiente

## CA-08 — PASSED

- Revisé `docs/runbooks/development-workflow.md`: contiene comandos exactos de backend/frontend, smoke HTTP, requisitos mínimos y recomendados, y límites de las mediciones de hardware.
- Repetí desde el directorio documentado `uv run uvicorn ...`; `/api/v1/health` respondió HTTP 200 con `status=ok`, SQLite y LLM desactivado. Detuve el servidor con Ctrl+C.
- Repetí `pnpm dev`; `/` respondió HTTP 200 y el HTML incluyó el título DocLenz. Detuve Vite con Ctrl+C.
- Verifiqué suite backend: 16 pasadas, 0 fallos (un aviso Starlette/httpx); Ruff y mypy sin errores. Frontend: prueba, typecheck, lint y build finalizaron correctamente. Las salidas independientes están en `evidence/F00-T04-tester-*`.
- Alcance de hardware: los valores mínimos y recomendados son una base documentada, no una matriz ya validada en todos los sistemas; el runbook lo declara expresamente.

## CA-09 — PASSED

- Las dos sesiones iniciadas por Tester se detuvieron explícitamente. Tras el teardown no quedó listener en los puertos 8000 ni 5173.
- No escribí artefactos en `%TEMP%`; las evidencias, temporales de pytest y outputs permanecieron dentro del proyecto. La evidencia previa de Architect/Developer registra su propio teardown y la afirmación de no uso de `%TEMP%`.
- Ejecuté `check-hygiene.py` después de añadir este reporte: 0 hallazgos, P4=0. No se realizó commit ni push; el estado Git observado corresponde a rama main sin commits, por lo que se cumple «sin reportes, no hay commit».

## Dictamen

CA-08 `PASSED`; CA-09 `PASSED`. Sin hallazgos bloqueantes en este alcance. La línea base observada se limita al equipo documentado y no demuestra compatibilidad universal.
