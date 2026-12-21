# FINAL-T01 — Developer: sello `v1.0.0` + `README.md` definitivo

- **Paquete:** `docs/sdd/packages/P-05-FINAL-v1-0-0-readme-screenshots-github-release.md` (`CA-01`, `CA-02`).
- **Fecha:** `2026-12-20` · **Base:** `HEAD 155a6ce`.
- **Estado:** `DONE`.

## Archivos

- `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` (solo `version`), `backend/app/core/version.py`.
- `tools/dist/README-INSTALACION.txt`, `README.md`.
- `tests/unit/test_imp20_production_mode.py`, `tests/unit/test_imp20_updater.py`, `tests/unit/test_imp23_scripts_and_release.py`.
- `tests/integration/ingestion/test_imp23b_managed_windows.py`.
- `tests/frontend/imp23-t02-footer.test.tsx`, `tests/frontend/imp22-t02-footer.test.tsx`.
- `reports/implementation/FINAL/FINAL-T01-developer.md` (este reporte).

## CA-01 — Sello definitivo `1.0.0`

- Versión `1.0.0` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json` (solo `version`), `backend/app/core/version.py` (`_FALLBACK_VERSION = "1.0.0"`), `tools/dist/README-INSTALACION.txt` y `README.md`.
- `tools/dist/README-INSTALACION.txt`: instalador limpio `DocLenz v1.0.0`, conserva las referencias históricas `1.0.2`, `1.0.3`, `1.0.4`, `1.0.5`, `1.0.6` y `1.0.7`, y no contiene rutas absolutas del host.
- Pruebas adaptadas sin debilitar: versión de repositorio y fallback a `1.0.0`; asserts del README de instalación actualizados con las referencias históricas y la versión vigente; `test_imp23b_managed_windows.py` conserva la prueba real Windows `managed=True` con target `1.0.0` y versión previa anterior sintética `0.9.9`, manteniendo todas las aserciones de centinela del worker instalado, limpieza de `$job`/`.update-staging`, `MainWindowHandle=0`, `health`, datos, `.env`, respaldos y usuarios intactos.
- Footer: los tests de `imp23-t02-footer.test.tsx` y `imp22-t02-footer.test.tsx` usan la versión vigente `1.0.0`; el fallback de build sigue leyendo `frontend/package.json` sin hardcodes en `frontend/src`. Los fixtures históricos sintéticos de otros tests (p. ej. `imp25-t01-update-autoreload.test.tsx`) no se tocaron.
- Contratos: `export-contracts.py` y `export-contracts.py --check` OK, `0` drift, guardia `4/4` (`test_contract_guard.py`), `49` `operationId` únicos; `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` sin cambios.

## CA-02 — `README.md` definitivo

- Reescrito en español con tono humano y personal de portafolio, con portada visual, 5 badges (Licencia MIT, Versión `1.0.0`, Python 3.12, React + TypeScript, SQLite + `pgvector`; sin badge de Docker) y apertura aprobada literal.
- Sección «Por qué construí este proyecto» con el texto aprobado literal y las 4 viñetas exactas.
- Contenido actualizado: funcionalidades (OCR/clasificación, datos editables, lotes/duplicados, **Búsqueda** con «Buscar en:» de 7 opciones, «Búsqueda exacta (distingue tildes)», Tipo de comprobante, rango de fechas, rango de montos y «Limpiar filtros»; importación por carpeta; biblioteca/exportación; **Panel de evaluaciones (*Evals*)**; respaldos y actualización ZIP con barra `15/40/45-90/100 %`, recarga automática y banner; equipo/RBAC; ES/EN y Claro/Oscuro), tecnología y estructura, requisitos, desarrollo local, modo producción local, instalación Windows (conserva «administrador inicial», «usuario», «nombre visible», «email opcional», «12 caracteres» y «dos veces»), actualización ZIP, generación de paquetes con `--version 1.0.0` y nombres `doclenz-update-v1.0.0.zip`/`doclenz-installer-v1.0.0.zip`, comandos, CI con cuatro trabajos (`check-hygiene`, `sqlite`, `pgvector`, `frontend`), 16 imágenes `docs/images/imp-*` en claro y oscuro, documentación con enlaces relativos y licencia MIT.
- Verificación programática del README: `0` coincidencias de `LLM`, `Docker`, `ingeniería de IA`, `AI Evals`, `wrappers de chat`, `fecha exacta`, `Frase exacta`, `Modo Híbrido`, `Léxico` y `Semántico` (también sin tilde); `6/6` textos aprobados presentes; `35/35` textos obligatorios verificados; `26` enlaces relativos locales existentes (`0` rotos); `16/16` imágenes `docs/images/imp-01-*`..`imp-08-*` en `light` y `dark` existentes; `5` badges.

## Verificación ejecutada

| Comprobación | Resultado |
|---|---|
| `uv lock --check` | OK |
| `export-contracts.py` y `--check` | OK: `0` drift, hashes válidos, `49` `operationId` únicos |
| `pytest` focalizados backend: `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23_scripts_and_release.py`, `test_imp20_build_release.py`, `test_health_and_config.py` | `84 passed, 2 skipped` |
| `pytest tests/unit/test_contract_guard.py` | `4 passed` (guardia `4/4`) |
| `pytest tests/integration/ingestion/test_imp23b_managed_windows.py` | `2 passed` (`110.07 s`, Windows real `managed=True`, ambos casos) |
| `vitest run tests/frontend/imp23-t02-footer.test.tsx` y `imp22-t02-footer.test.tsx` | `2` archivos, `19 passed` |
| `ruff check .` (backend) | `All checks passed!` |
| `mypy --strict` (backend) | `Success: no issues found in 95 source files` |
| Verificación programática README | OK (ver CA-02) |

## Higiene y teardown

- `check-hygiene.py`: `0 findings (P4=0, no secrets or prohibited indexed files)` ejecutado tras crear este reporte.
- `temporary/` y `tests/.tmp/` ausentes; sin carpetas `evidence/` ni archivos sueltos.
- Sin cambios fuera del ámbito autorizado: `frontend/src/` funcional, `tests/e2e/`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `reports/verification/`, `dist-releases/`, `temporary/` y `.pi/` intactos.
- Sin dependencias nuevas, sin Docker, sin servicios externos ni datos reales; 100 % datos sintéticos; sin scratch temporal fuera del proyecto; sin commit, push ni configuración de remoto.
- Sin tocar la instalación real de Lino; el puerto `8000` observado era preexistente del usuario y no fue tocado; los listeners efímeros de la prueba gestionada quedaron cerrados (`0` listeners propios).

## Riesgos

- Sin riesgos bloqueantes. `tests/e2e/` conserva referencias a `1.0.7` y será adaptado por el Tester en `FINAL-T02` según el paquete; `docs/architecture/04-api-and-component-contract.md` mantiene una referencia histórica a `1.0.7` de `IMP25` fuera del ámbito de escritura de esta tarea (queda a criterio del Architect en el cierre).
