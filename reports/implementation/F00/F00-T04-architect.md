# F00-T04 — Cierre de Architect

**Estado:** `PASSED`  
**Fecha:** `2026-11-21`  
**Criterios:** CA-08, CA-09.

- Runbook actualizado con requisitos mínimos/recomendados de hardware, línea base medida de esta máquina, comandos exactos de checks y desarrollo, smoke y teardown. La matriz de hardware universal queda como objetivo a ampliar en F05.
- Backend smoke HTTP real: `/api/v1/health` respondió 200 (`status=ok`, SQLite, LLM desactivado). Frontend Vite `/` respondió 200 y mostró título DocLenz. Evidencia en `evidence/F00-T04-*-http-smoke.txt`.
- Checks Developer y Tester: backend 16 pruebas; Ruff/mypy limpios; frontend 1 prueba, typecheck, lint y build correctos. Un aviso Starlette/httpx no bloqueante queda documentado.
- Developer y Tester verificaron cierre de sus servidores; Architect detuvo sus sesiones con Ctrl+C y comprobó que no había listeners propios en puertos 8000/5173.
- No se escribieron archivos en `%TEMP%`; temporales y evidencias permanecieron bajo el proyecto. Tester confirma ausencia de listeners después de sus sesiones.
- Verificación final Architect tras todos los reportes: `check-hygiene.py` = 0 findings, P4=0; Git permanece en `main`, sin commits ni remoto. No se hizo commit porque no era necesario para cerrar F00 y se respeta «sin reportes, no hay commit».

Evidencia relacionada: `F00-T04-{developer,tester}.md`, `evidence/F00-T04-*` y `docs/runbooks/development-workflow.md`.
