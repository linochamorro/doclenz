# F05-T00 — Developer: ingesta por lote desde carpeta (`RF-02b`, `admin` y `user`)

- **Estado:** `DONE` (entregable a verificación independiente; no se emite `PASSED` ni `NO-PASSED`).
- **Fase / tarea:** `P-05a` / `F05-T00` · **Criterios implementados:** `CA-02` (backend) y la mitad backend de `CA-03`/`CA-04` (aislamiento OCR y remediación PRE).
- **Fecha:** `2026-11-22` · **P4 = 0** (la ruta exacta del proyecto se usa solo en memoria; jamás en archivos ni reportes en disco).
- **Gates ejercidos:** `G-2`, `G-3`, `G-4`, `G-6` (sin `push`), `G-8` sin instalaciones nuevas. Sin Docker (`G-7`), LLM reales (`G-5`), `temporary/`, `%TEMP%`, secretos, `RIESGO ACEPTADO` ni `G-10`.
- **Contrato HTTP congelado por el encargo:** sin cambios. `POST /api/v1/documents/import-folder` con `{folder_path, profile_id, recursive?}` y respuesta `{imported, total_found, imported_documents, skipped, failed}`.

---

## 1. Archivos entregados

### Código de producto (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `backend/app/modules/ingestion/path_policy.py` (nuevo) | Confinamiento canónico de `folder_path` (PRE-01/PRE-02): allowlist preferente (variable `DOCLENZ_IMPORT_ALLOWED_ROOTS` o directorio personal), rechazo de UNC, prefijos de dispositivo/namespace extendido, unidad relativa/ADS y raíz de volumen, `resolve(strict=True)`, comprobación de reparse points en cada ancestro, zonas protegidas del SO y `relative_to` sobre la raíz real. `FolderPathError` con códigos estables. |
| `backend/app/modules/ingestion/folder_import.py` (nuevo) | Orquestación del lote: `ImportLimits`/`BatchBudget` (`MAX_IMPORT_FILES=200`, `MAX_IMPORT_BATCH_BYTES=512 MiB`, `MAX_IMPORT_DEPTH=5`, timeout de lote), enumeración `os.scandir` sin `followlinks`, resolución por entrada y lectura con `O_NOFOLLOW`, `store_stream(..., validate_staged=validate_staged_upload)` en orden staging→validar→publicar, cuota/reserva por lote con un solo `used_bytes_provider`, rollback por documento, resumen `continue-on-error` y `uploaded_by=user.id`. Un adapter OCR nuevo por documento. |
| `backend/app/modules/ingestion/schemas.py` (ampliar) | `FolderImportReason` (enum cerrado de 17 códigos), `FolderImportRequest` (`extra="forbid"`, longitudes acotadas, sin campos de identidad), `FolderImportItem` (`name` basename, `reason` enum, `detail` opcional) y `FolderImportResponse`. Modelo Pydantic registrado aquí. |
| `backend/app/modules/ingestion/routes.py` (ampliar) | `POST /api/v1/documents/import-folder` con `current_user` (`admin` y `user`), `require_cookie_write_origin()` (PRE-10), mapeo de errores a códigos estables y política/límites inyectables por `app.state` para pruebas. Sin tocar `upload_document` ni las rutas congeladas. |
| `backend/app/modules/ingestion/validation.py` (ampliar) | `SUPPORTED_EXTENSIONS` público, derivado de `_EXTENSIONS`, para que el enumerador y el validador usen la misma lista sin duplicarla. |
| `backend/app/adapters/ocr/local_ocr.py` (ampliar) | PRE-08: `engine_loaded` pasa a estado por instancia (`_engine_loaded`), `_used_ocr` ya era por instancia; `_inference_lock` serializa la inferencia sobre el motor compartido; `_engine_lock` sigue cubriendo solo la inicialización. |

### Pruebas permanentes

| Archivo | Contenido |
|---|---|
| `tests/unit/ingestion/test_folder_path_policy.py` (nuevo, 18) | Canonicalización y allowlist; 5 formas UNC/dispositivo/unidad/ADS; fuera de allowlist; raíz de volumen; symlink/junction externo e intermedio; enlace interno permitido; enumeración de extensiones, `recursive=false`, profundidad 6, `max_files`, `max_batch_bytes` y presupuesto de tiempo. |
| `tests/integration/ingestion/test_folder_import_api.py` (nuevo, 14) | Lote mixto `continue-on-error`, propiedad del `user`, `401`, archivo/fuera de allowlist, UNC/dispositivo/protegidas, symlink raíz+entrada, `recursive`/profundidad, >50 MB, parada por cuota 100 % sin huérfanos, recuperación tras liberar cuota, `extra="forbid"`, origen de cookie, atribución OCR por documento y resumen sin rutas/`str(exc)`. |
| `tests/unit/ingestion/test_ocr_adapter.py` (ampliar) | La prueba de «no cargar RapidOCR» se ejecuta en intérprete limpio (subprocess) para eliminar dependencia del orden; nueva prueba `test_fresh_adapters_do_not_inherit_ocr_state`. |
| `tests/integration/ingestion/conftest.py` (ampliar) | `folder_root` dedicado y `app.state.import_folder_policy` con allowlist acotada al directorio del fixture. |

**No se modificaron:** `frontend/**`, `backend/app/main.py`, `backend/app/ports/**`, `backend/app/adapters/db/**`, contratos congelados (`openapi-v1.json`, `contracts-manifest.json`, `schema.ts`), `STATE.md`, `docs/sdd/tasks.md`, reportes ajenos, `pyproject.toml`, `uv.lock` ni historial Git.

---

## 2. Desglose aritmético de pruebas por criterio

| Criterio | Archivos y conteo | Suma verificada | Umbral | Resultado |
|---|---|---:|---:|---|
| `CA-02` (backend `RF-02b`) | `test_folder_path_policy.py` = 18 + `test_folder_import_api.py` = 14 | **18 + 14 = 32** | ≥ 14 | 32 ≥ 14 ✔ |
| `CA-03` / PRE-08 (aislamiento OCR) | `test_ocr_adapter.py` = 18 (17 existentes + 1 nueva) | **18** | — | 18/18 en verde ✔ |
| Suite focalizada | 18 + 14 + 18 | **50** | — | 50 ejecutadas, 0 fallos, 0 skips ✔ |
| Suite completa | línea base 332 + 33 nuevas | **365** | — | canónico e invertido: 365/365, 0 fallos ✔ |

Verificado con `pytest --collect-only -q` (18 / 14 / 18; total 50) y con las corridas `red`, `green`, `refactor` y `order`. La suite de `F05-T00` aporta 33 pruebas nuevas: 32 de `CA-02` + 1 de aislamiento OCR.

Cobertura de `CA-02`: `admin` y `user` autorizados; atribución `uploaded_by`; DTO sin identidad; rutas inexistentes, archivo en lugar de carpeta, UNC/dispositivo/unidad alternativa/ADS, raíz de volumen, fuera de allowlist y zonas protegidas; symlink/junction interno (permitido) y externo (rechazado), raíz e intermedia; `recursive=false` y profundidad 6; extensiones y *magic bytes*; ≤50 MB Decimal; cuota 100 % con parada limpia, 0 huérfanos y recuperación; lote mixto con `imported`/`skipped`/`failed`; indexación FTS5 verificada; OCR por documento (PNG→`RapidOCR`, TXT→`PyMuPDF/UTF-8`); resumen sin rutas ni texto de excepción; origen de cookie.

---

## 3. Evidencia TDD (RED → GREEN → REFACTOR)

- **RED:** `F05-T00-red.txt` — se restauran temporalmente las fuentes a `HEAD` y las dos nuevas pruebas fallan en recolección con `ModuleNotFoundError` del módulo de orquestación (2 errores, EXIT=1). Tracebacks normalizados.
- **GREEN:** `F05-T00-green.txt` — `50 passed`, EXIT=0. Se corrigieron tres fallos propios de expectativa/limpieza: (1) la carpeta «fuera de allowlist» estaba dentro del allowlist del fixture; (2) `symlink_to` requiere privilegios en Windows → fallback a junction; (3) la carpeta externa de un test contenía un archivo y `rmdir()` fallaba → `shutil.rmtree()`.
- **REFACTOR:** `F05-T00-refactor.txt` — enum único de razones, helper único de basename, presupuesto inyectable, adaptador por lote con un solo `used_bytes_provider` (evita O(n²)) y estado OCR reducido a dos locks; sin cambios en el contrato.
- **Orden:** `F05-T00-order.txt` — canónico `365 passed / 3 skipped`; invertido `365 passed / 3 skipped`; 0 fallos en ambos. Desaparecen los 2 fallos históricos de F03 por orden no canónico.
- **Checks:** `F05-T00-backend-checks.txt` — ruff 0, mypy --strict 0 (74 archivos), `uv audit` 0 (72 paquetes, sin dependencias nuevas), `check-hygiene.py = 0` tras cada escritura de evidencia.

---

## 4. Atención a las 10 condiciones REMEDIATE del Auditor PRE

| Condición | Cómo se atendió | Evidencia |
|---|---|---|
| **PRE-01 (HIGH)** traversal/lectura arbitraria | Allowlist preferente + rechazo de UNC, prefijos de dispositivo/namespace extendido, unidad relativa/ADS y raíz de volumen; `resolve(strict=True)`; zonas protegidas de Windows (`SystemRoot`, `ProgramFiles`) y POSIX (`etc`, `usr`, `var`, `proc`, `sys`, `dev`, `boot`); comparación `relative_to` sobre la raíz real; sin NUL/controlchars y longitud ≤2048. | `path_policy.py`; tests de formas no soportadas, fuera de allowlist, raíz y protegidas; `test_unc_device_and_protected_paths_are_rejected`. |
| **PRE-02 (HIGH)** symlinks/junctions y TOCTOU | Rechazo de reparse points en la ruta y en cada entrada; resolución de cada entrada con `relative_to(root_real)`; enlace interno permitido, externo (o junction intermedia) rechazado; lectura desde el archivo resuelto con `O_NOFOLLOW`; staging con `O_EXCL`/`O_NOFOLLOW` dentro de la raíz. | `path_policy.py`, `folder_import.py::_read_confined` y `enumerate_candidates`; 4 pruebas de enlace ejecutadas con junction real (0 skips). |
| **PRE-03 (MEDIUM)** DoS por enumeración | `MAX_IMPORT_FILES=200`, `MAX_IMPORT_BATCH_BYTES=512 MiB`, `MAX_IMPORT_DEPTH=5`, timeout de lote y de archivo, con parada limpia y motivo en `failed`. | `ImportLimits`/`BatchBudget`; pruebas de profundidad 6, `max_files`, bytes agregados y presupuesto de tiempo. |
| **PRE-04 (MEDIUM)** reutilizar RF-02 | `validate_staged_upload()` se invoca desde el callback `validate_staged` de `store_stream(...)`; todos los archivos pasan por staging→validar→publicar; firma, ≤50 MB y anti-bombas de PDF/imagen heredados. `SUPPORTED_EXTENSIONS` único. | `folder_import.py::process`; pruebas de *magic bytes* falsificados y >50 MB; 0 objetos publicados sin validar. |
| **PRE-05 (HIGH)** cuota/reserva 2 GB | Presupuesto de lote con `used_bytes_provider = base_used + publicados` (una sola medición), `reserve_bytes` heredado del adaptador (2 GB por defecto), parada limpia al primer `StorageQuotaExceeded`/`DiskReserveProtected`, rollback de BD + borrado de objeto por documento, limpieza en `finally`. | `run_folder_import`; pruebas de parada 100 % sin huérfanos y de recuperación tras liberar cuota; pruebas unitarias de reserva 2 GB ya existentes. |
| **PRE-06 (MEDIUM)** RBAC y mass-assignment | `Depends(current_user)` sin `require_admin` (admin y user); `uploaded_by=user.id` en cada documento; DTO con `extra="forbid"` y sin campos de identidad. | endpoint `import_folder`; pruebas de `user`, de `401` y de rechazo de `uploaded_by` forjado. |
| **PRE-07 (MEDIUM)** resumen sin filtrar | `FolderImportReason` enum cerrado; `name` siempre basename sanitizado; `detail=None`; sin `str(exc)`, rutas ni secretos. | `FolderImportItem`; prueba de resumen sin rutas/`Traceback`/`OSError`; higiene 0 en evidencias. |
| **PRE-08 (HIGH/MEDIUM)** estado global OCR | Instancia de adapter por documento; `_engine_loaded` y `_used_ocr` por instancia; `_inference_lock` para el motor compartido; prueba de subprocess limpio y prueba de aislamiento; suite en ambos órdenes. | `local_ocr.py`, `test_ocr_adapter.py`, `F05-T00-order.txt`. |
| **PRE-09 (LOW)** modal ES/EN, 0 gradientes, a11y | **Coordinado con Designer; fuera de mi ámbito** (`frontend/**` intacto por mi parte). La mitad backend ya está cubierta: el resumen nunca devuelve rutas del servidor (PRE-07) y no hay gradientes ni cadenas visuales en este alcance. | `test_summary_never_echoes_server_paths_or_exception_text`; el Designer entrega el modal y sus pruebas. |
| **PRE-10 (LOW)** protección de origen | `require_cookie_write_origin(request, app_settings)` invocado al inicio del endpoint mutante, además del middleware global `guard_cookie_mutations`. | `routes.py::import_folder`; prueba `Origin` ausente → `403 ORIGIN_NOT_ALLOWED` y `Origin` permitido → `200`. |

---

## 5. Checks finales

| Check | Comando (workdir `backend/`) | Resultado |
|---|---|---|
| Lint | `uv run ruff check app` | `All checks passed!` |
| Lint (alcance propio de pruebas) | `uv run ruff check app <tests propios>` | `All checks passed!` |
| Tipado | `uv run mypy` (`--strict` en `pyproject.toml`) | `Success: no issues found in 74 source files` |
| Suite backend canónica | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | `365 passed, 3 skipped, 0 failed` |
| Suite backend invertida | `uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` | `365 passed, 3 skipped, 0 failed` |
| Auditoría de dependencias | `uv audit --locked` | 0 vulnerabilidades y 0 estados adversos en 72 paquetes |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` tras cada escritura |

Sin listeners propios, sin procesos colgados, sin ficheros en `%TEMP%` y sin escrituras Git.

---

## 6. Incidencias y diagnóstico de causa raíz (7 campos)

| Comportamiento / reproducción | Causa | Impacto | Corrección | Verificación | Superficie | Incertidumbre pendiente |
|---|---|---|---|---|---|---|
| RED inicial: 2 errores de recolección, `ModuleNotFoundError` de `app.modules.ingestion.folder_import`. | Módulos nuevos aún no existían contra `HEAD`. | Bloqueo esperado de la fase RED. | Escribir primero las 32 pruebas de `CA-02`, ejecutar RED real y después implementar el mínimo completo. | `F05-T00-red.txt` → `F05-T00-green.txt` (50 passed). | `tests/unit/ingestion/**`, `tests/integration/ingestion/**` | El Tester debe repetir la verificación de forma independiente. |
| `test_missing_file_and_outside_allowlist_are_rejected` devolvió `200` donde se esperaba `403`. | La carpeta «externa» se creó como hermana de `scan`, dentro del allowlist del fixture (`test_root`). | Expectativa de prueba incorrecta, no fallo de confinamiento. | Crear la carpeta como hermana de `test_root`, fuera de la allowlist. | `403 PATH_OUTSIDE_ALLOWED_ROOT`; 50/50. | `tests/integration/ingestion/test_folder_import_api.py` | Ninguna conocida. |
| 4 pruebas de symlink se omitieron en la primera GREEN. | `Path.symlink_to` requiere privilegio de creación de enlaces simbólicos en Windows. | Los negatives de PRE-02 quedaban sin ejecutar en este entorno. | Fallback a `mklink /J` (junction) cuando `symlink_to` falla; se ajustó la limpieza con `rmdir`/`shutil.rmtree`. | 0 skips en la suite focalizada; enlaces internos y externos verificados. | ambos archivos de pruebas nuevos | Ninguna conocida. |
| Regresión histórica: 2 fallos por orden no canónico de OCR (`F03`). | `engine_loaded` leía `_shared_engine` de clase; `sys.modules` conservaba el motor cargado por otra prueba. | Suite roja en orden invertido y metadatos `ocr_engine` interpolados entre documentos. | `engine_loaded` por instancia, prueba en subprocess limpio, adapter nuevo por documento y `_inference_lock`. | Canónico e invertido: `365 passed / 3 skipped / 0 failed` (`F05-T00-order.txt`). | `app/adapters/ocr/local_ocr.py`, `folder_import.py`, `test_ocr_adapter.py` | El Auditor POST debe confirmar que el motor compartido con lock satisface su criterio de aislamiento. |
| Error de normalización en la primera corrida de línea base: cada carácter se sustituyó por `<PROJECT_ROOT>`. | `(Get-Location).Path.Parent.Path` devolvió una cadena vacía y el patrón vacío coincidía con todo. | Evidencia ilegible (no se escribió a disco). | Usar `Split-Path -Parent` sobre la ruta del directorio de trabajo y reemplazar primero la ruta de `backend/`. | Corridas posteriores con rutas normalizadas y `check-hygiene = 0`. | comandos de evidencia | Ninguna conocida. |
| Preexistente: `ruff` sobre todo `tests/` reporta `I001` en `tests/integration/search/**`. | Orden de imports de F03 ajeno a este alcance. | Ruido si se ejecuta ruff fuera del alcance propio. | No modificar ese alcance; verificar ruff sobre `app/` y los cuatro archivos de prueba tocados. | `All checks passed!` en ambos comandos. | fuera de `F05-T00` | El Tester decide si lo corrige en su propio alcance. |

---

## 7. Límites y handoff

- El endpoint queda registrado en el router de ingesta y, por tanto, disponible en `create_f02_app()` y `create_f03_app()` (usadas por las pruebas). `backend/app/main.py` sigue sin cambios: su montaje y la regeneración única de contratos corresponden a `F05-T01`.
- PRE-09 (modal) se entrega por el Designer; este reporte cubre únicamente la garantía backend de que el resumen no expone rutas del servidor.
- Sin dependencias nuevas: `pyproject.toml` y `uv.lock` permanecen intactos.
- El presupuesto de tiempo se comprueba al admitir cada entrada y cada archivo (parada limpia), no interrumpe una inferencia OCR ya en curso; esa inferencia queda acotada por los topes propios del adapter (`_MAX_PAGES=100`, `_MAX_RENDER_PIXELS=40_000_000`) y serializada por `_inference_lock`. Si el Auditor POST exige un corte duro por archivo, es una decisión de diseño a consultar con el Architect.
- Sin `PASSED`/`NO-PASSED`, sin `RIESGO ACEPTADO` y sin `G-10`; queda para Tester y Auditor POST.
