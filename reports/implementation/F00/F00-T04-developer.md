# F00-T04 — Reporte de Developer

**Estado:** `DONE_WITH_CONCERNS` — runbook y checks Developer completados; smoke/teardown ejecutados por Architect y pendientes de dictamen independiente de Tester  
**Fecha:** `2026-11-21`  
**Riesgo:** `1`  
**Criterios:** `CA-08`, `CA-09`

## 1. Objetivo y alcance

Documentar la línea base de entorno, requisitos de equipo y comandos reproducibles de desarrollo; ejecutar la suite y checks de backend/frontend; registrar la evidencia de smoke HTTP real y teardown ejecutados por Architect por separado.

## 2. Cambios realizados por Developer

- Actualizado `docs/runbooks/development-workflow.md` con matriz mínima/recomendada de hardware, línea base observada, comandos de setup, pruebas, lint, typecheck, build, smoke HTTP y cierre/teardown.
- Requisitos del runbook: mínimo objetivo x64, 2 núcleos, 4 GB RAM, 2 GB libres más la cuota configurada; recomendado 4+ núcleos, 8–16 GB RAM, SSD con 10 GB libres más la cuota; no requiere GPU ni Docker. Estos mínimos de F00 son una línea objetivo de planificación, no una validación cruzada de todos los sistemas; medir compatibilidad adicional en F05.
- Línea base medida: Windows 11 Pro, AMD Ryzen 5 3500U (4C/8T), 9.9 GB RAM, Python 3.12.13 en `backend/.venv`, Node 26.13.0, pnpm 12.15.0 y uv 0.11.22.
- Guardadas salidas normalizadas `reports/implementation/F00/evidence/F00-T04-*` para pruebas y checks.

## 3. Verificación ejecutada por Developer

Comandos lanzados desde los directorios indicados en el runbook:

| Comando | Resultado | Evidencia |
|---|---|---|
| `uv run pytest` (desde `backend/`) | 16 pasadas, 0 fallos; un aviso de deprecación Starlette/httpx | `evidence/F00-T04-backend-pytest.txt` |
| `uv run ruff check app` | 0 errores | `evidence/F00-T04-backend-ruff.txt` |
| `uv run mypy` | 0 errores, 4 archivos | `evidence/F00-T04-backend-mypy.txt` |
| `pnpm test` (desde `frontend/`) | 1 prueba pasada, 0 fallos | `evidence/F00-T04-frontend-test.txt` |
| `pnpm run typecheck` | 0 errores | `evidence/F00-T04-frontend-typecheck.txt` |
| `pnpm run lint` | 0 errores | `evidence/F00-T04-frontend-lint.txt` |
| `pnpm run build` | build Vite completado | `evidence/F00-T04-frontend-build.txt` |

Los outputs persistidos están normalizados a `<PROJECT_ROOT>`; no contienen rutas absolutas del host.

## 4. Smoke y teardown ejecutados por Architect

No atribuyo estas acciones al Developer. Architect informó haber ejecutado desde `backend/` `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` y desde `frontend/` `pnpm dev -- --host 127.0.0.1 --port 5173`, con solicitudes GET a `/api/v1/health` y `/` respectivamente. Evidencias registradas por Architect:

- `evidence/F00-T04-backend-http-smoke.txt`: HTTP 200; `status=ok`, `db_backend=sqlite`, `llm_enabled=False`.
- `evidence/F00-T04-frontend-http-smoke.txt`: HTTP 200; título DocLenz presente.
- Teardown: Architect detuvo sus dos sesiones con Ctrl+C y verificó que no quedaran listeners en los puertos 8000/5173. El Developer no alteró esas evidencias.

El Developer no creó archivos en `%TEMP%`. La verificación integral de teardown e higiene tras todos los reportes queda para Architect/Tester.

## 5. Comandos documentados en el runbook

El runbook incluye los comandos arriba ejecutados y los dos comandos de servidor/solicitud con sus parámetros exactos. También documenta la preparación con `uv sync --project backend --python 3.12` y `pnpm install --frozen-lockfile` bajo G-8; no se repitieron en esta tarea porque las dependencias estaban instaladas y bloqueadas previamente.

## 6. Hallazgos y límites

- Aviso no bloqueante deprecado de Starlette por integración `httpx` en la suite; revisar en una fase posterior, sin ampliar dependencias durante T04.
- Los requisitos mínimos/recomendados son el objetivo aprobado en arquitectura; esta sesión midió solo el equipo indicado y no demuestra rendimiento en la matriz completa.
- No se ejecutó Docker, llamada LLM, remoto, commit ni se leyó `.env`.
- El lanzamiento de smoke por Developer tuvo una ejecución interrumpida antes de producir evidencia utilizable; el reporte conserva como smoke válido únicamente las comprobaciones posteriores ejecutadas y reportadas por Architect, claramente atribuidas.

## 7. Siguiente paso

Tester debe revisar independientemente CA-08/CA-09, repetir los smoke/checks que considere necesarios y emitir `PASSED` o `NO-PASSED`. Architect debe reejecutar `check-hygiene.py` tras este reporte, confirmar P4=0 y validar el teardown final antes del cierre de T04.

---

## Addendum Developer — higiene posterior al reporte (2026-11-21)

Tras guardar este reporte y la evidencia T04, ejecuté `python tools/scripts/check-hygiene.py` desde la raíz del proyecto. Resultado: `0 findings (P4=0, no secrets or prohibited indexed files)`, exit `0`. Salida normalizada: `reports/implementation/F00/evidence/F00-T04-hygiene-post-report.txt`. El dictamen independiente de Tester para CA-08/CA-09 sigue pendiente.
