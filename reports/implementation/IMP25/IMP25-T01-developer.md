# IMP25-T01 — Developer: `Cache-Control` en `index.html` y bump `1.0.7`

- **Estado:** `DONE`
- **Fecha:** `2026-12-20`
- **Paquete:** `P-05-IMP25` (`CA-03` backend, `CA-05`)
- **Alcance ejecutado:** solo la parte Developer de `IMP25-T01` (sin tocar `tools/`, `frontend/src/` funcional, `tests/e2e/`, `tests/frontend/` ni documentación de otros roles).

## Archivos modificados/creados

- `backend/app/main.py` — `_file_response` añade `Cache-Control: no-cache, no-store, must-revalidate` cuando el archivo es `index.html` (GET y HEAD).
- `tests/unit/test_imp25_static_cache.py` — nueva prueba TDD de `Cache-Control` en índice vs. assets con hash.
- `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json` (solo `version`), `backend/app/core/version.py` (`_FALLBACK_VERSION`), `README.md` (badge y ejemplos de release) — bump a `1.0.7`.
- `tests/unit/test_imp23_scripts_and_release.py`, `tests/unit/test_imp20_production_mode.py`, `tests/unit/test_imp20_updater.py`, `tests/integration/ingestion/test_imp23b_managed_windows.py` — adaptación de aserciones de versión de repo a `1.0.7` sin debilitar cobertura; se conserva el ciclo real `1.0.6 → 1.0.7` y `test_imp23_legacy_bridge.py`.
- `reports/implementation/IMP25/IMP25-T01-developer.md` — este reporte.

## TDD RED → GREEN (`CA-03`)

- **RED:** `tests/unit/test_imp25_static_cache.py` falló antes del cambio (`KeyError: 'cache-control'` en la respuesta de `index.html`).
- **GREEN:** tras añadir la cabecera en `_file_response`, la prueba nueva pasó (1 passed).

## Resultado `Cache-Control`

- `index.html` en raíz, rutas SPA fallback y acceso directo a `index.html` (GET y HEAD): `Cache-Control: no-cache, no-store, must-revalidate`, conservando `X-Content-Type-Options: nosniff`.
- Archivos `assets/*` con hash (GET y HEAD): sin cabecera restrictiva (`no-store`/`no-cache` ausentes), conservando `X-Content-Type-Options: nosniff`.

## Versión `1.0.7`

- Sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `backend/app/core/version.py` y `README.md`.
- `uv lock --check`: OK (exit 0). `tools/` intacto.

## Contratos

- `backend/.venv/Scripts/python.exe -B tools/scripts/export-contracts.py`: exportado y hashes validados.
- `export-contracts.py --check`: 0 drift, guardia 4/4 (`tests/unit/test_contract_guard.py` 4/4), 49 `operationId` en `docs/architecture/openapi-v1.json`; sin cambios en `openapi-v1.json`, `contracts-manifest.json` ni `frontend/src/shared/api/schema.ts`.

## Suites y estáticos

- Focalizados backend (`test_imp25_static_cache.py`, `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23_scripts_and_release.py`): **69 passed**.
- Contratos backend (8 módulos de contratos y guardia): **35 passed**.
- Integración real Windows `managed=True` (`tests/integration/ingestion/test_imp23b_managed_windows.py`, ciclo `1.0.6 → 1.0.7`): **2 passed** (135.09 s).
- `ruff check .` (desde `backend/`): All checks passed.
- `mypy --strict app` (desde `backend/`): 95 archivos OK; prueba nueva incluida en corrida `mypy --strict app tests/unit/test_imp25_static_cache.py`: 96 archivos OK.
- `uv audit`: 0 vulnerabilidades conocidas (75 paquetes).

## Higiene y teardown

- `backend/.venv/Scripts/python.exe -B tools/scripts/check-hygiene.py`: `0` violaciones (`P4 = 0`).
- `temporary/` ausente; `tests/.tmp/` ausente tras las pruebas; sin carpetas `evidence/` ni archivos sueltos.
- Sin listeners propios remanentes; 0 commit y 0 push (`G-12` cerrado). Sin datos reales ni APIs LLM.

## Riesgos

- Ninguno bloqueante. El contrato OpenAPI no cambió, por lo que `schema.ts` permanece intacto.
- Cambios concurrentes de otros roles en `frontend/src/` y `tests/frontend/` no fueron tocados por este rol.
