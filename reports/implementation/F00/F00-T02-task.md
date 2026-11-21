# F00-T02 — Contrato de tarea

**Estado:** `IN_PROGRESS`  
**Fecha:** `2026-11-21`  
**Propietario:** `Developer`  
**Riesgo:** `2`  
**Criterios:** `CA-03`, `CA-04` de `docs/sdd/packages/P-00-foundation-env.md`.

## Alcance

### Backend

- Configurar `backend/` con Python 3.12 aislado en `backend/.venv` mediante `uv`, sin alterar Python global.
- Instalar solo dependencias base autorizadas: FastAPI, pydantic-settings, pytest, ruff y mypy.
- Implementar configuración local y endpoint `GET /api/v1/health` que responda 200 con `status`, `db_backend`, `llm_enabled`.
- Crear al menos 3 pruebas permanentes en `tests/unit/test_health_and_config.py`; demostrar RED antes de código, GREEN y REFACTOR con salidas.
- `ruff check` y `mypy` en cero errores.

### Frontend

- Configurar `frontend/` con Vite, React, TypeScript y Tailwind vía pnpm; incluir ESLint, tsc, Vitest y scripts `lint`, `typecheck`, `test`, `build`.
- Crear al menos una prueba permanente en `tests/frontend/`; demostrar RED/GREEN/REFACTOR.
- `pnpm exec tsc --noEmit`, ESLint, Vitest y build sin errores.

## Exclusiones y controles

- No modelos/migraciones, auth/RBAC, OCR, embeddings, lógica F01-F04 ni pantallas definitivas.
- No Docker, llamadas LLM, remoto Git, commits ni pruebas sobre datos reales.
- No usar `%TEMP%`; dirigir temporales de herramientas a una ubicación local ignorada dentro del proyecto si es necesario y limpiar al terminar.
- Mantener rutas y evidencia normalizadas (P4=0). No imprimir `.env` ni secretos.
- Escribir `F00-T02-developer.md` y evidencias en `reports/implementation/F00/evidence/`. Developer no modifica `STATE.md` ni `docs/sdd/tasks.md`.

## Verificación independiente

Tras la entrega del Developer, Tester debe reejecutar las suites y comandos CA-03/CA-04 de forma independiente y emitir `PASSED`/`NO-PASSED` en su reporte. Architect no sustituye al Tester.
