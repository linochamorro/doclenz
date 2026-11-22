# F05-T00 — Verificación independiente (Tester)

- **Fase / tarea:** `P-05a` / `F05-T00` (ingesta por lote desde carpeta local, `RF-02b`, `admin` y `user`) · **Rol:** Tester independiente.
- **Criterios verificados:** `CA-01`, `CA-02`, `CA-03`, `CA-04` (según `docs/sdd/packages/P-05a-integration-batch-e2e.md`).
- **Fecha:** `2026-11-22` · **P4 = 0** (ruta exacta del proyecto solo en memoria; ninguna ruta de host en este reporte ni en evidencias).
- **Dictamen final:** **`PASSED`** (CA-01, CA-02, CA-03 y CA-04 conformes; 0 fallos, 0 regresiones, aritmética verificada por re-collect y reejecución, Auditor sin bloqueantes).
- **Límites respetados:** no se editaron código, pruebas ni reportes ajenos; solo este reporte y las evidencias `F05-T00-tester-*.txt`. Sin Git de escritura, sin `%TEMP%`, sin Docker, sin LLM reales, sin `git push`, sin borrado de `temporary/`. Teardown: 0 listeners propios en `8000`/`5173`, 0 servidores iniciados por este rol, 2 shells de fondo finalizados.

---

## 0. Método y reglas aplicadas

Verificación contra los criterios aprobados del SDD/paquete, **no** contra la interpretación del implementador. Se releyeron íntegramente: `.agents/roles/tester.md`, `AGENTS.md`, `STATE.md`, `docs/sdd/packages/P-05a-integration-batch-e2e.md`, `F05-T00-{task,developer,designer}.md`, `reports/audits/F05/F05-T00-auditor.md` (PRE y POST) y las nueve evidencias previas. Además se inspeccionó el código fuente y las pruebas reales (`path_policy.py`, `folder_import.py`, `schemas.py`, `routes.py`, `validation.py`, `local_ocr.py`, `ImportFolderDialog.tsx`, `importFolder.ts`, `dictionaries.ts`, `styles.css`, `test_folder_path_policy.py`, `test_folder_import_api.py`, `test_ocr_adapter.py`, `f05-t00-import-folder.test.tsx`).

Tooling con workdir correcto: `backend/` para `pytest`/`ruff`/`mypy`; `frontend/` para `vitest`/`tsc`/`eslint`; raíz para `check-hygiene.py`. Toda salida volcada a disco fue normalizada (`<PROJECT_ROOT>`, sin ANSI, sin `/@fs/`). `check-hygiene.py = 0` ejecutado tras **cada** escritura de evidencia y al cierre.

---

## 1. CA-01 — Paso 0 y línea base (`SATISFECHO`, documental)

| Elemento | Verificación independiente | Resultado |
|---|---|---|
| 5 roles | Listado real de `.agents/roles/`: `architect.md`, `auditor.md`, `designer.md`, `developer.md`, `tester.md` | 5/5 presentes |
| 5 skills exigidas | `security-audit`, `browser-qa`, `impeccable`, `performance-review`, `root-cause-diagnosis` presentes (más `ui-ux-pro-max`) | 5/5 presentes |
| 4 subagentes con ruta exacta en memoria | `F05-T00-task.md` §1.2 registra Developer, Designer, Tester y Auditor con contrato+skills+paquete leídos y `0 fallos`; este Tester fue invocado con la ruta exacta solo en memoria | 4/4, sin `NEEDS_CONTEXT` |
| Línea base Git | rama `main`, `HEAD = ecd7feb`, 12 commits limpios; `git diff --exit-code` sobre `main.py`, `openapi-v1.json`, `contracts-manifest.json` y `schema.ts` → `EXIT=0` (sin diff) | conforme |
| Higiene base | `check-hygiene.py = 0 findings` | 0 |
| Gates | sin Docker (`G-7`), LLM reales (`G-5`), push/remoto (`G-12`), borrado de `temporary/` (`G-11`), `%TEMP%` | sin violaciones |

Desglose: `5 + 5 + 4 + 5 = 19` comprobaciones documentales, 0 discrepancias.

---

## 2. CA-02 — `POST /api/v1/documents/import-folder` (`PASSED`)

### 2.1 Aritmética verificada por re-collect

| Archivo | Re-collect (`pytest --collect-only -q`) |
|---:|---:|
| `tests/unit/ingestion/test_folder_path_policy.py` | 18 |
| `tests/integration/ingestion/test_folder_import_api.py` | 14 |
| `tests/unit/ingestion/test_ocr_adapter.py` (aislamiento OCR) | 18 |
| **Total focalizado** | **50** |

- **CA-02 = 18 + 14 = 32 ≥ 14** (margen **+18**). Declaración del Developer (32) confirmada aritméticamente, no aceptada por escrito.
- Suite focalizada reejecutada: **50 passed, 0 failed, 0 skipped, EXIT=0** (`F05-T00-tester-focus.txt`). Coincide con los 50 del GREEN declarado (3 warnings de deprecación de `starlette.testclient`, sin rutas ni secretos).

### 2.2 Cobertura verificada en código y pruebas (no solo en el informe)

| Requisito | Control comprobado | Prueba que lo demuestra |
|---|---|---|
| `admin` y `user` | `Depends(current_user)` sin `require_admin` en `routes.py::import_folder` | `test_user_can_import_and_owns_imported_documents`, `test_admin_imports_mixed_folder...` |
| `uploaded_by = current_user.id` | `uploaded_by=user.id` por documento en `folder_import.py::process` | aserción `uploaded_by` en ambas pruebas anteriores |
| Sin identidad en DTO | `FolderImportRequest` con `extra="forbid"` y solo `folder_path`/`profile_id`/`recursive` | `test_request_rejects_identity_fields_and_missing_profile` (422) |
| Rutas inexistentes / archivo / críticas / UNC / symlink | `resolve_import_root`: `resolve(strict=True)`, rechazo UNC/`\\?\`/`\\.\`/unidad relativa/ADS/raíz, zonas protegidas, allowlist, reparse points; `os.scandir` sin `followlinks` y `O_NOFOLLOW` | `test_missing_folder_and_plain_file_are_rejected`, `test_unsupported_path_forms_are_rejected` (5 formas), `test_unc_device_and_protected_paths_are_rejected`, `test_symlink_root_and_external_entry_are_rejected`, `test_external_symlink_and_intermediate_link_are_rejected` |
| Profundidad / cantidad / tamaño / tiempo | `MAX_IMPORT_DEPTH=5`, `MAX_IMPORT_FILES=200`, `MAX_IMPORT_BATCH_BYTES=512 MiB`, `BATCH_TIMEOUT_SECONDS=600`, `BatchBudget` | `test_recursive_enforces_maximum_depth`, `test_max_files_limit_stops_enumeration_cleanly`, `test_batch_bytes_limit_stops_enumeration_cleanly`, `test_time_budget_is_enforced` |
| *Magic bytes* ≤ 50 MB | `validate_staged_upload` inyectado en `store_stream(..., validate_staged=...)`; `MAX_DOCUMENT_BYTES` | `test_magic_bytes_forged*`, `test_oversized_file_is_failed_without_importing` |
| Cuota 100 % con parada limpia | `used_provider = base_used + publicados`, `StorageQuotaExceeded`/`DiskReserveProtected` → `break`, rollback + borrado en `finally` | `test_quota_exhaustion_stops_cleanly_without_orphans` (0 huérfanos), `test_recovers_after_quota_is_released` |
| Carpeta mixta `continue-on-error` | `FolderImportResponse` con `imported`/`skipped`/`failed` y enum cerrado `FolderImportReason` (17 códigos) | `test_admin_imports_mixed_folder_with_continue_on_error` (2 importados, 1 omitido, 1 fallido) + FTS5 verificado |
| Sin rutas ni `str(exc)` en la respuesta | `_safe_name()` basename, `_item()` con `detail=None`, errores HTTP vía `{"error":{"code"}}` | `test_summary_never_echoes_server_paths_or_exception_text`, `test_missing_file_and_outside_allowlist_are_rejected` |
| Origen de cookie | `require_cookie_write_origin` al inicio del endpoint + middleware global | `test_cookie_write_requires_allowed_origin` (403 sin Origin / 200 con Origin) |

### 2.3 Evidencia cronológica TDD

Marcas de tiempo reales de los archivos de evidencia: RED `10:05` → GREEN `10:10` → REFACTOR `10:20`. El RED muestra 2 errores de recolección por `ModuleNotFoundError: app.modules.ingestion.folder_import` contra el código sin la funcionalidad; el GREEN muestra 50/50. Cronología `RED → GREEN → REFACTOR` corroborada; no se requirió excepción `G-9`.

**Resultado CA-02:** 32/32 pruebas del ámbito en verde, 0 fallos; aritmética `18 + 14 = 32 ≥ 14` verificada. **`PASSED`.**

---

## 3. CA-03 — UI «Importar carpeta» y aislamiento OCR (`PASSED`)

### 3.1 Aritmética frontend verificada

| Comando (workdir `frontend/`) | Resultado | EXIT |
|---|---|---:|
| `pnpm test` | 18 archivos / **79 pruebas**, 0 fallos | 0 |
| `pnpm exec vitest run ../tests/frontend/f05-t00-import-folder.test.tsx` | 1 archivo / **10 pruebas**, 0 fallos | 0 |
| `pnpm typecheck` | 0 errores | 0 |
| `pnpm lint` | 0 errores | 0 |
| `pnpm build` | OK (2233 módulos) | 0 |

- **CA-03 = 10 ≥ 6** (margen **+4**). Declaración del Designer (10) confirmada por ejecución directa del archivo.
- Línea base 69 + 10 = 79; ninguna prueba previa borrada ni debilitada; `t02-library.test.tsx` ampliado con mocks, en verde.

### 3.2 Cualidad verificada en fuentes

- **0 gradientes:** búsqueda de `gradient` en `frontend/src/**/*.{css,ts,tsx}` → 0 coincidencias; `no-gradients.test.ts` en verde.
- **ES/EN:** claves `library.importFolder.*` presentes en `es` y en `en` con `en: Record<TranslationKey, string>` (17 de UI/estados/resumen + 12 razones + `UNKNOWN` en ambos lados); prueba 9 verifica paridad tipada.
- **Claro/Oscuro:** prueba 10; mismo modal bajo ambos temas.
- **Accesible:** `role="dialog"`, `aria-modal="true"`, `aria-labelledby`/`aria-describedby`, foco inicial en la ruta, cierre con Escape y Cancelar, *focus trap* de Tab (`FOCUSABLE`, primero/último enfocable) verificados en `ImportFolderDialog.tsx` y en las pruebas 1–2.
- **Sin fugas:** `safeDisplayName()`, razones por enum i18n, `detail` nunca renderizado; pruebas 5–6 y 8.

### 3.3 Aislamiento del estado global OCR — suite backend en ambos órdenes

| Corrida (workdir `backend/`) | Resultado | EXIT |
|---|---|---:|
| Canónico `../tests/unit ../tests/integration ../tests/evals -q` | **365 passed, 3 skipped, 0 failed** | 0 |
| Invertido `../tests/evals ../tests/integration ../tests/unit -q` | **365 passed, 3 skipped, 0 failed** | 0 |
| Canónico literal del encargo `../tests/unit ../tests/integration -q` | **334 passed, 3 skipped, 0 failed** | 0 |
| Invertido literal del encargo `../tests/integration ../tests/unit -q` | **334 passed, 3 skipped, 0 failed** | 0 |

- Declaración del Developer (365/3 skipped en ambos) **confirmada por reejecución propia** en las dos primeras filas. Las dos últimas cubren textualmente el comando del encargo (sin `evals`): `365 − 31 (evals) = 334`, coherente.
- 4 corridas, **0 fallos**, 0 errores, sin regresiones; desaparecen los 2 fallos históricos de `F03` por orden no canónico. Evidencia: `F05-T00-tester-order.txt` y `F05-T00-tester-order-scope.txt`.
- Causa verificada en `local_ocr.py`: `_engine_loaded` y `_used_ocr` por instancia, `_inference_lock` (RLock) para el motor compartido, `_engine_lock` solo para inicialización; adapter nuevo por documento en `folder_import.py::process`.

**Resultado CA-03:** 10 ≥ 6 frontend y 365/3 + 334/3 backend en ambos órdenes, 0 fallos. **`PASSED`.**

---

## 4. CA-04 — Auditoría PRE y POST (`PASSED`)

| Comprobación | Evidencia | Resultado |
|---|---|---|
| Auditor PRE | `F05-T00-auditor.md` §PRE: conclusión `READY_WITH_CONCERNS`; 10 condiciones (3 `HIGH`, 5 `MEDIUM`, 2 `LOW`), 0 `CRITICAL`, todas `REMEDIATE` | conforme |
| Auditor POST | §POST: conclusión `READY_WITH_CONCERNS`; reejecución propia de 50 pruebas focalizadas (50/50) | conforme |
| 10/10 PRE atendidos | Tabla §POST.1: 9 `ATENDIDO` + `PRE-03` `ATENDIDO CON SEGUIMIENTO`; 0 no atendidos; sin rutas equivalentes abiertas | 10/10 |
| 0 bloqueantes | §POST.4: 0 `CRITICAL`/`HIGH`/`MEDIUM`, 0 `REMEDIATE`, 0 `PROPONER_G10` | 0 |
| Sin `RIESGO ACEPTADO` ni `G-10` | Búsqueda en todos los reportes `F05`: todas las apariciones son negaciones explícitas (`no se solicita G-10`, `sin RIESGO ACEPTADO`) | 0 afirmaciones |
| `POST-01` (timeout OCR cooperativo) | §POST.2: `LOW`, `DEFER` **con seguimiento obligatorio** (4 acciones: documentar topes, reevaluar antes de exposición externa, proponer deadline cooperativo, incluir caso E2E en `F05-T02`); remitido como decisión de diseño fuera del alcance de `F05-T00` | documentado, **no bloquea** |
| `POST-02` (i18n de códigos) | §POST.3: `INFO`, `DEFER`; desajuste 17 códigos backend vs 12 claves UI cae a `UNKNOWN` sin fuga ni texto crudo; alinear en `F05-T01`/`F05-T02` | documentado, **no bloquea** |

**Resultado CA-04:** Auditor PRE y POST `READY_WITH_CONCERNS`, 10/10 PRE atendidos, 0 bloqueantes, seguimientos `DEFER` documentados. **`PASSED`.**

---

## 5. Checks globales reejecutados por el Tester

| Check (workdir) | Resultado | EXIT |
|---|---|---:|
| `uv run ruff check .` (`backend/`) | `All checks passed!` | 0 |
| `uv run mypy --strict` (`backend/`) | `Success: no issues found in 74 source files` | 0 |
| `pnpm test` / `typecheck` / `lint` / `build` (`frontend/`) | 79/79, 0, 0, OK | 0 |
| `git diff --exit-code` de contratos congelados y `main.py` (raíz) | sin diff | 0 |
| `uv run --project backend python tools/scripts/check-hygiene.py` (raíz) | `0 findings (P4=0)` tras focus, backend-checks, frontend, order-scope, order y este reporte | 0 |

`uv audit` y `pnpm audit` no fueron reejecutados por este Tester (no hay dependencias nuevas: `pyproject.toml`/`uv.lock` y `pnpm-lock.yaml`/`package.json` sin diff de esta tarea más allá de lo declarado); el Auditor POST ya registró 0 vulnerabilidades en 72 paquetes y `pnpm audit` limpio en la evidencia `F05-T00-ui-frontend-checks.txt` reejecutada aquí con EXIT 0.

---

## 6. Evidencias propias del Tester (append-only, P4 = 0)

- `reports/implementation/F05/evidence/F05-T00-tester-focus.txt` — re-collect (18/14/18) y suite focalizada 50/50.
- `reports/implementation/F05/evidence/F05-T00-tester-backend-checks.txt` — `ruff` y `mypy --strict`.
- `reports/implementation/F05/evidence/F05-T00-tester-frontend.txt` — `pnpm test` (79/79), archivo CA-03 (10/10), `typecheck`, `lint`, `build`.
- `reports/implementation/F05/evidence/F05-T00-tester-order.txt` — canónico e invertido con `evals` (**365/3 skipped/0 fallos** en ambos).
- `reports/implementation/F05/evidence/F05-T00-tester-order-scope.txt` — canónico e invertido del comando literal del encargo (**334/3 skipped/0 fallos** en ambos).

Todas verificadas sin rutas absolutas del host (se comprobó la ausencia del prefijo de unidad tanto en forma de barras inversas como de barras forwards), sin `/@fs/`, sin códigos ANSI y sin `%TEMP%`.

---

## 7. Incidencias

**0 fallos, 0 regresiones, 0 NO-PASSED y 0 loops.** No hay incidencias que registrar con los 7 campos obligatorios. Únicas desviaciones documentales observadas, **no bloqueantes**: (1) el encargo lista el comando de orden sin `evals` (334) mientras la declaración y el Auditor usan el suite completo con `evals` (365) — ambas corridas se ejecutaron y pasaron; (2) el Designer declaró «28 claves» ES/EN donde el recuento real del bloque `library.importFolder.*` es 29 (17 UI/resumen + 12 razones) — paridad ES/EN intacta y verificada por el tipo `Record<TranslationKey, string>` y la prueba 9; no afecta al umbral `≥ 6`.

---

## 8. Dictamen

| Criterio | Aritmética verificada | Umbral | Fallos | resultado |
|---|---|---:|---:|---|
| `CA-01` | 5 roles + 5 skills + 4 subagentes + 5 comprobaciones de línea base = 19 | documental | 0 | `SATISFECHO` |
| `CA-02` | 18 + 14 = **32** | ≥ 14 | 0 | `PASSED` |
| `CA-03` | frontend **10**; backend 365/3 ×2 + 334/3 ×2 | ≥ 6 | 0 | `PASSED` |
| `CA-04` | PRE + POST `READY_WITH_CONCERNS`; 10/10 PRE atendidos | 0 bloqueantes | 0 | `PASSED` |

**DICTAMEN FINAL: `PASSED`** para `F05-T00` (CA-01, CA-02, CA-03 y CA-04). No se emite `PASSED` sobre aserciones de ausencia aisladas: la atribución `uploaded_by`, el resumen `imported`/`skipped`/`failed`, la indexación FTS5 y la atribución OCR por documento se verificaron como **efectos reales** mediante aserciones positivas. Sin auditor con bloqueantes, sin aritmética sin verificar, sin regresiones y sin `RIESGO ACEPTADO`/`G-10`.

Ruta de este reporte: `reports/implementation/F05/F05-T00-tester.md`.
