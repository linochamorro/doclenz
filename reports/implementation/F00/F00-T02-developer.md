# F00-T02 — Reporte de Developer

**Estado:** `DONE_WITH_CONCERNS`  
**Fecha:** `2026-11-21`  
**Riesgo:** `2`  
**Criterios:** `CA-03`, `CA-04`

## 1. Alcance entregado

- Backend con Python 3.12.13 aislado en `backend/.venv`, FastAPI, pydantic-settings, pytest, Ruff y mypy.
- `GET /api/v1/health` devuelve estado, backend de BD y flag LLM desde configuración local.
- Tres pruebas permanentes en `tests/unit/test_health_and_config.py`.
- Frontend base con React 19, TypeScript, Vite, Tailwind 4, ESLint, Vitest y scripts de `lint`, `typecheck`, `test`, `build`.
- Prueba de humo permanente en `tests/frontend/App.test.tsx`.
- No se añadieron modelos/migraciones, auth, OCR, embeddings, LLM, Docker, remoto ni pantallas de producto.

## 2. Evidencia de TDD y correcciones de tooling

### Backend

1. **Intento diagnóstico inicial (no cuenta como RED):** una invocación incorrecta combinó `--directory backend` y `--project backend`, produciendo warning de directorio de proyecto y error de colección `ModuleNotFoundError: app`; no se recolectaron pruebas de comportamiento. Se corrigió la ejecución al contexto backend. Ver `evidence/F00-T02-backend-red.txt`.
2. **RED válido:** tres pruebas recolectadas; dos fallaron con 404 real para `/api/v1/health`, una de configuración pasó. Ver `evidence/F00-T02-backend-red-behavior.txt`.
3. **GREEN:** endpoint/configuración añadidos; tres pruebas pasaron. Ver `evidence/F00-T02-backend-green.txt`.
4. **REFACTOR/revisión:** se consolidó la configuración tipada y el payload de salud tipado; Ruff/mypy y la suite final se volvieron a ejecutar, sin cambiar los contratos. No hubo lógica adicional de producto.

### Frontend

1. **RED de prueba inicial descartado como evidencia conductual:** la expectativa literal `<h1>DocLenz</h1>` fallaba después de agregar clases CSS al h1. Era un selector demasiado estricto. Se corrigió a una aserción semántica que acepta atributos/classes y exige el h1 `DocLenz`; `evidence/F00-T02-frontend-test.txt` preserva el intento anterior.
2. **RED válido corregido:** contra el placeholder `<p>Starting</p>`, el test semántico falla por ausencia del encabezado requerido. Ver `evidence/F00-T02-frontend-red-corrected.txt`.
3. **GREEN:** shell mínima implementada con `<main>` y `<h1>DocLenz</h1>`; prueba Vitest final 1/1 pasa. Ver `evidence/F00-T02-frontend-test-final.txt`.
4. **REFACTOR/revisión:** se mantuvo el componente deliberadamente mínimo; `typecheck`, lint y build se repitieron y quedaron limpios.

## 3. Comandos y resultados

| Comprobación | Resultado |
|---|---|
| Python backend | `Python 3.12.13` en `backend/.venv` |
| Pytest backend | `3 passed, 0 failed` |
| Ruff | `All checks passed` |
| Mypy | `Success: no issues found in 4 source files` |
| Node / pnpm | `v26.13.0` / `12.15.0` |
| Vitest | `1 passed, 0 failed` |
| TypeScript | `tsc --noEmit`, código `0` |
| ESLint | `eslint src`, código `0` |
| Build | `tsc --noEmit && vite build`, build Vite completado |

Versiones del frontend verificadas: React 19, TypeScript 5.9.3, ESLint 10.15.0, Vite 7.3.8 y Vitest 4.1.12. Se permitió únicamente el script de instalación requerido por `esbuild` mediante `frontend/pnpm-workspace.yaml`; no se habilitaron otros scripts de paquetes.

Evidencias normalizadas: `reports/implementation/F00/evidence/F00-T02-*`.

## 4. Hallazgos y consideraciones

- `TestClient` imprime un aviso de deprecación de Starlette sobre `httpx`; no afecta el resultado. Revisar al actualizar dependencias, sin instalar extras no requeridos en F00.
- La primera invocación de uv y la primera aserción frontend fueron errores de tooling/test selector, preservados explícitamente y no contabilizados como RED válido.
- Los temporales de tooling se dirigieron a directorios `.tmp` locales bajo `backend/` y `frontend/`, nunca a `%TEMP%`.
- Evidencia antigua de Vitest contenía una ruta local absoluta; se normalizó a `<PROJECT_ROOT>/frontend` en los dos archivos de evidencia correspondientes. La revisión P4 posterior debe cubrir todos los artefactos T02.
- Sin llamadas externas de aplicación, Docker, remoto, commit o push. No se imprimió `.env` ni se manejaron claves reales.

## 5. Criterios y siguiente paso

- `CA-03`: evidencia de Developer satisface 3 pruebas, health 200, Python 3.12, Ruff y mypy; pendiente dictamen independiente de Tester.
- `CA-04`: evidencia de Developer satisface frontend test/build/typecheck/lint; pendiente dictamen independiente de Tester.
- Estado de entrega: `DONE_WITH_CONCERNS` hasta revisión de Tester, principalmente por el aviso deprecado y la limpieza/normalización de cachés locales.
