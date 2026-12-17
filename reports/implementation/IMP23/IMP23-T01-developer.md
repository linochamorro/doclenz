# IMP23-T01 — Developer: provisión OCR/FastEmbed, `503 OCR_MODEL_UNAVAILABLE`, lanzador silencioso, `Detener-DocLenz`, versión `1.0.3` y pruebas

- **Estado:** `DONE`
- **Fecha:** `2026-12-17` · **Base:** `HEAD d8892c9` · **Paquete:** `P-05-IMP23` · **Auditoría base:** `IMP23-clean-install-audit.md` (`H-01`..`H-09`).
- **Gates:** `G-12` cerrado (sin remoto ni push; **sin commit** — revisa y commitea el Architect); sin Docker (`G-7`); sin LLM reales (`G-5`); sin nuevas dependencias (`G-8`); 100 % datos sintéticos; `<CLEAN_INSTALL_ROOT>` no leído/escrito/ejecutado.

## 1. Resumen de entrega

Se implementaron `CA-01`, `CA-02`, `CA-03` y `CA-04` en backend, scripts de distribución y empaquetador, con TDD real RED→GREEN:
- **Modelos OCR + FastEmbed confinados:** `Settings.fastembed_cache_path` lee `FASTEMBED_CACHE_PATH` desde entorno o `.env` (validation_alias) y se propaga a `FastEmbedAdapter`, `make_embedding_adapter`, `embedding_index` y `create_f03_app`. El runtime usa `local_files_only=True`, memoriza indisponibilidad y degrada rápido a `NullEmbeddingAdapter`/léxico sin red; la descarga explícita vive solo en `python -m app.adapters.embeddings.model_assets` (idempotente, respeta `HF_HUB_OFFLINE`, verifica construcción local, salida relativa).
- **`503 OCR_MODEL_UNAVAILABLE`:** `ModelProvisionError` se captura antes del `except Exception` en carga individual, reextracción, `import-folder`, `import-batch` y Evals; nunca se disfraza de `422 UNREADABLE_RECEIPT` ni de `500`. El stream NDJSON emite `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}` y corta limpio sin marcar el archivo como ilegible. `folder_import._BatchProcessor.validate` y `store_stream` propagan la excepción sin tragarla. Respuestas sin `str(exc)`, rutas internas ni stack.
- **Degradación semántica segura:** `query_service.run_query` captura fallos del adaptador y continúa con evidencia léxica (`200`); `search/service.run_search` también protege la rama semántica ante adaptadores que anuncian disponibilidad y fallan.
- **Lanzador silencioso y «Detener DocLenz»:** nuevo `Iniciar-DocLenz.vbs` (`WshShell.Run ..., 0, False`, reenvío de argumentos con comillas seguras para rutas con espacios), `Iniciar-DocLenz.bat` con `-WindowStyle Hidden`, logs en `data/logs/doclenz.log` y truncado/rotación >5 MB (`5242880`), y nuevo `Detener-DocLenz.bat` confinado a `python.exe` con ruta normalizada case-insensitive bajo `backend/.venv/`.
- **Instalador/actualizador:** `install-doclenz.ps1` aplica whitelist exacta+prefijos (9+3), agrega `FASTEMBED_CACHE_PATH` al `.env`, aprovisiona OCR obligatorio y embeddings no fatal, y crea accesos «DocLenz» (`wscript.exe`+VBS) y «Detener DocLenz». `apply-update.ps1` aprovisiona OCR si faltan modelos (fallo ⇒ rollback), añade `FASTEMBED_CACHE_PATH` al `.env` existente preservando líneas/valores, ejecuta embeddings no fatal, migra accesos directos (con overrides `DOCLENZ_DESKTOP_DIR`/`DOCLENZ_PROGRAMS_DIR` para pruebas aisladas) y relanza silencioso vía VBS con fallback al `.bat`.
- **Versión `1.0.3`:** sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`) y `frontend/package.json` (solo versión); `_FALLBACK_VERSION = "1.0.3"`. `build-release.py` valida consistencia de las cuatro fuentes (permite `--version` explícito con fuentes consistentes) y empaqueta los 2 scripts nuevos (payload real: 117 entradas = manifiesto + 116 archivos). `README-INSTALACION.txt` actualizado (modelos locales, internet en instalación/actualización, inicio silencioso, logs, «Detener DocLenz», `1.0.2 → 1.0.3`).

**Nota P4:** `reports/implementation/IMP23/IMP23-T01-task.md` contenía literales que disparaban `check-hygiene` (rutas absolutas de host y placeholders seguidos de `/`). Se normalizaron a placeholders/rutas relativas sin cambiar el contrato para lograr `P4 = 0`.

## 2. Archivos tocados

**Backend**
- `backend/app/adapters/embeddings/fastembed_adapter.py` — resolución de caché env/`.env`, `local_files_only=True`, memorización de indisponibilidad.
- `backend/app/adapters/embeddings/model_assets.py` — nuevo CLI de provisión idempotente.
- `backend/app/core/config.py` — campo `fastembed_cache_path` con `validation_alias="FASTEMBED_CACHE_PATH"`.
- `backend/app/core/version.py` — `_FALLBACK_VERSION = "1.0.3"`.
- `backend/app/modules/ingestion/routes.py`, `folder_import.py` — `503 OCR_MODEL_UNAVAILABLE`, stream, propagación.
- `backend/app/modules/evals/routes.py` — `ModelProvisionError` → `503 OCR_MODEL_UNAVAILABLE`.
- `backend/app/modules/search/query_service.py`, `service.py`, `embedding_index.py`, `app_factory.py` — degradación y propagación de caché configurada.
- `backend/app/modules/settings/updater.py` — 2 scripts nuevos en `UPDATE_WHITELIST_EXACT`.
- `backend/pyproject.toml`, `backend/uv.lock`, `VERSION` — bump `1.0.3` (lock check OK sin upgrades).
- `frontend/package.json` — solo `"version": "1.0.3"`.

**Herramientas de distribución / empaquetado**
- `tools/dist/Iniciar-DocLenz.vbs` (nuevo), `tools/dist/Detener-DocLenz.bat` (nuevo).
- `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/install-doclenz.ps1`, `tools/dist/apply-update.ps1`, `tools/dist/README-INSTALACION.txt`.
- `tools/scripts/build-release.py` — whitelist 9+3, scripts nuevos, validación de versiones fuente.

**Pruebas**
- Nuevos: `tests/unit/test_imp23_embeddings_provisioning.py`, `tests/unit/test_imp23_scripts_and_release.py`, `tests/integration/ingestion/test_imp23_ocr_errors.py`, `tests/integration/search/test_imp23_model_errors.py`, `tests/integration/ingestion/test_imp23_launcher_windows.py`.
- Actualizados sin debilitar: `tests/unit/test_imp20_build_release.py`, `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp22_updater_windows.py`, `tests/integration/ingestion/test_imp22_managed_windows.py` (`1.0.2 → 1.0.3` real), `tests/integration/ingestion/test_imp20_update_api.py`.

**Reportes/evidencias**
- `reports/implementation/IMP23/IMP23-T01-developer.md` y `reports/implementation/IMP23/evidence/IMP23-T01-{tdd-red-green,suites,static,launcher-windows,managed-windows}.txt`.

## 3. TDD RED → GREEN

- **RED:** 9 fallos de comportamiento/colección (6 en ingestion/OCR + 3 en search/evals) y 2 módulos unit sin colectar por falta de `app.adapters.embeddings.model_assets`; detalle y salida en `evidence/IMP23-T01-tdd-red-green.txt`.
- **GREEN:** focalizados 19 unit nuevos + 8 OCR + 3 search/evals + 1 lanzador real + 1 managed real; suites completas canónica e invertida **1169 passed, 5 skipped** cada una.
- **Aritmética:** base 1135 + 34 nuevas pruebas (10+9+8+3+1+2+1) = 1169.

## 4. Pruebas reales Windows (aisladas en `tests/.tmp`)

- **Lanzador silencioso/Detener** (`test_imp23_launcher_windows.py`): **1 passed** en 23.81 s. Arranque con `wscript.exe` + VBS desde ruta con espacios, health `1.0.3`, `MainWindowHandle=0`, log creado en `data/logs/doclenz.log`; `Detener-DocLenz.bat` detuvo solo el `python.exe` del `.venv` aislado y un Python ajeno sobrevivió; segunda parada salió 0 indicando que no había servidor. Evidencia: `evidence/IMP23-T01-launcher-windows.txt`.
- **Actualización gestionada `1.0.2 → 1.0.3`** (`test_imp22_managed_windows.py`): **1 passed** en 62.10 s. Apply `200 restarting` (6.156 s), PID viejo salió con código 0 en 1.344 s, health `1.0.3` en 18.468 s, `MainWindowHandle=0`, log creado, `.env` con líneas/valores previos intactos + `FASTEMBED_CACHE_PATH` añadido una sola vez, accesos directos migrados/creados (`wscript.exe`+VBS y «Detener DocLenz»), datos intactos, staging limpio, sin `update-error.log`, 0 procesos colgados. Estrategia: OCR PP-OCRv6 pre-sembrado en el root aislado desde `data/models/ocr` del repo y `HF_HUB_OFFLINE=1` para que la provisión de embeddings sea no fatal sin red; directorios de accesos directos redirigidos a workdir aislado. Evidencia: `evidence/IMP23-T01-managed-windows.txt`.

## 5. Suites, estáticos y contratos

| Verificación | Resultado | Evidencia |
|---|---|---|
| Suite backend canónica (`unit`, `integration`, `evals`) | **1169 passed, 5 skipped** (674.49 s) | `IMP23-T01-suites.txt` |
| Suite backend invertida (`evals`, `integration`, `unit`) | **1169 passed, 5 skipped** (737.93 s) | `IMP23-T01-suites.txt` |
| `ruff check .` (backend) | **All checks passed!** (exit 0) | `IMP23-T01-static.txt` |
| `mypy --strict` (backend) | **Success: no issues found in 95 source files** | `IMP23-T01-static.txt` |
| `uv lock --check` | OK (76 packages, sin upgrades) | `IMP23-T01-static.txt` |
| `uv audit` | 0 vulnerabilidades conocidas (75 packages) | `IMP23-T01-static.txt` |
| `export-contracts.py --check` | 0 drift, hashes válidos; guardia **4/4** (49 `operationId`) | `IMP23-T01-static.txt` |
| Empaquetado real (`--skip-build`) | 117 entradas = manifiesto + 116 archivos; instalador 4 entradas | `IMP23-T01-static.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** | `IMP23-T01-static.txt` |

## 6. Higiene y teardown

- `check-hygiene.py = 0 findings (P4=0)` tras evidencia/reporte final.
- `temporary/` ausente (`Test-Path temporary == False`); `tests/.tmp/` eliminado al cierre; sin scratch en `%TEMP%`.
- 0 listeners y 0 procesos de prueba al cierre.
- Sin commit ni `git push`; sin tocar `frontend/src/` (salvo bump de `frontend/package.json`), `frontend/vite.config.ts`, `tests/frontend/`, `tests/e2e/`, `docs/sdd/` (paquete P-05-IMP23 solo lectura; únicamente se normalizó P4 en `IMP23-T01-task.md`), `STATE.md`, `reports/audits/`, `reports/verification/`, `dist-releases/`, `.pi/` ni la instalación real del usuario.

## 7. Riesgos / observaciones

1. `tests/e2e/` no se ejecutó ni modificó (fuera del ámbito de T01); el Gate E2E y la regeneración de paquetes `v1.0.3` en `dist-releases/` corresponden a `IMP23-T03`.
2. `test_imp22_managed_windows.py` requiere los modelos OCR del repo para pre-sembrar el root aislado; si faltan, hace `skip` explícito (no descarga red en la prueba).
3. La provisión de embeddings en actualización es best-effort: sin red muestra aviso y deja `FASTEMBED_CACHE_PATH` configurado; DocLenz continúa en modo léxico hasta que exista caché.
4. La normalización P4 de `IMP23-T01-task.md` es solo de placeholders/rutas; conviene que el Architect la confirme al commitear.
