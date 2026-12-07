# IMP14-T01 — Backend: ID de Evals `AAAAMMDD-XX` y respaldo sin configuraciones locales

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T01` · **Rol:** `developer`
- **Base:** `9890183` · **Fecha:** `2026-12-07` · **Estado:** `DONE`
- **Paquete:** `docs/sdd/packages/P-05-IMP14-evals-query-backup-restore.md`
- **Contrato de tarea:** `reports/implementation/IMP14/IMP14-T01-task.md`
- **P4 = 0** · `0` `git commit` / `0` `git push` · Sin Docker, LLM reales ni datos reales.
- **Alcance:** `backend/` y `tests/` (más este reporte y sus evidencias). No se editó `frontend/`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`.
- **G-11:** `temporary/` no fue leído, modificado ni eliminado; todas las pruebas usan `tests/.tmp` propio de pytest.
- **No autoevaluación:** la conformidad final corresponde a `Tester`, `Auditor` y CTO.

## 1. Resultado por criterio (TDD RED → GREEN)

| CA | Resultado | Evidencia |
|---|---|---|
| **CA-02** ID de corrida `AAAAMMDD-XX` (secuencia, cambio de día, colisión acotada, histórico UUID) | **GREEN** | `evidence/IMP14-T01-red.txt`, `IMP14-T01-green-focused.txt`, `IMP14-T01-backend-canonical.txt` |
| **CA-03** Respaldo operativo sin `system_settings` + restore que preserva la configuración local (`R-M01`) | **GREEN** | `evidence/IMP14-T01-red.txt`, `IMP14-T01-green-focused.txt`, `IMP14-T01-backend-inverted.txt` |
| **Contratos** (0 drift, guardia 4/4, `operationId` únicos) | **GREEN sin regeneración** | `evidence/IMP14-T01-contracts.txt` |

### RED real (antes del código productivo)

`9 failed, 1 passed` en las 10 pruebas nuevas (`IMP14-T01-red.txt`):

- `ModuleNotFoundError: app.modules.evals.ids` en generador, colisión y límite acotado.
- `execute_eval_run` y `POST /api/v1/evals/runs` devolvían UUID en lugar de
  `AAAAMMDD-01`; no cumplían `^\d{8}-\d{2,}$`.
- `metadata.json` exportaba la clave `system_settings`.
- Tras restaurar un respaldo con otra raíz/cuota, `system_settings` quedaba con los
  valores del respaldo (`documents` en lugar de `nueva-raiz`; 2 GiB en lugar de 6 GiB).

La única prueba ya verde era la de compatibilidad histórica: listar y consultar
corridas con id UUID funcionaba porque los endpoints nunca parsean el id.

### GREEN

`10/10` pruebas nuevas; `815 passed, 3 skipped` en backend canónico e invertido
(+10 respecto de la línea base `805`).

## 2. CA-02 — ID diario `AAAAMMDD-XX`

### Archivos

- `backend/app/modules/evals/ids.py` (nuevo)
- `backend/app/modules/evals/service.py`
- `tests/evals/test_eval_run_ids.py` (7 pruebas)

### Implementación

- `next_eval_run_id(session, now=None)` toma la fecha **UTC** (`YYYYMMDD`), consulta
  solo los ids del día (`id LIKE 'YYYYMMDD-%'`) y calcula el mayor correlativo
  válido con `EVAL_RUN_ID_PATTERN = ^(?P<day>\d{8})-(?P<sequence>\d{2,})$`,
  rellenando a **mínimo 2 dígitos** (`01`, `02`, …, `10`, `100`).
- Los UUID históricos quedan fuera del filtro y del parseo: listado
  (`GET /api/v1/evals/runs`) y detalle (`GET /api/v1/evals/runs/{run_id}`) los devuelven tal cual.
- `execute_eval_run` calcula el id y hace `flush`; ante `IntegrityError` de clave
  primaria (dos corridas simultáneas) ejecuta `rollback`, recalcula y reintenta con
  `MAX_EVAL_RUN_ID_ATTEMPTS = 5`. Al agotar el límite propaga el `IntegrityError`
  sin duplicar filas. La corrida se ejecuta una sola vez aunque haya reintentos.
- `EvalRun.id` sigue siendo `String(36)`; no hay migración ni cambio de esquema.

### Pruebas

1. Secuencia con relleno: `01` → `02` → `10`.
2. Cambio de día UTC: `20261207-04` y `20261208-01` con ids previos y un UUID.
3. Servicio: dos corridas consecutivas producen `<hoy>-01` y `<hoy>-02`.
4. Colisión simulada: dos choques de PK y tercer intento exitoso; una sola fila por id.
5. Límite acotado: cinco colisiones → `IntegrityError` y sin residuos.
6. Histórico UUID listado y consultado por detalle.
7. Formato del id devuelto por `POST /api/v1/evals/runs` (`^\d{8}-\d{2,}$`, prefijo del día).

## 3. CA-03 — Respaldo/restore sin configuraciones locales

### Archivos

- `backend/app/modules/settings/backup.py`
- `tests/integration/ingestion/test_imp14_backup_settings.py` (3 pruebas)

### Respaldo

- `_safe_columns()` omite `system_settings` mediante `_EXCLUDED_METADATA_TABLES`;
  `metadata.json` conserva todas las tablas operativas: `users`,
  `document_profiles`, `profile_fields`, `documents`, `document_pages`,
  `document_chunks`, `document_field_values`, `receipts`, `receipt_items`,
  `eval_runs` y `eval_case_results`, con `users.password_hash` todavía saneado.
- El snapshot SQLite **no** se recorta: mantiene la tabla `system_settings`, las
  tablas FTS5 y los vectores, para que la restauración sea íntegra.
- El manifiesto v2, los archivos originales en `files/`, el respaldo preventivo,
  el lock `_RESTORE_LOCK`, los límites anti zip-slip/zip-bomb, los códigos
  `403/409/422/501` y el rollback no cambian.

### Restauración

- Antes del `session.close()` y `bind.dispose(close=True)` se captura la fila
  local vigente de `system_settings` (`id`, `storage_path`, `quota_bytes`,
  `llm_enabled`, `llm_provider`, `semantic_enabled`) con
  `_capture_system_settings`.
- Tras `os.replace` del snapshot y la restauración de archivos, `_reapply_local_settings`
  crea la tabla si faltara (`checkfirst`), elimina las filas del respaldo e
  inserta la configuración capturada en una sesión nueva. Así sobreviven ruta de
  almacenamiento, cuota y flags locales aunque el respaldo provenga de otro equipo
  (`R-M01`), y los archivos se colocan en el `storage_path` vigente porque el
  adaptador de storage es el actual.
- El fallo de aplicación sigue revirtiendo BD y archivos con el snapshot de
  rollback (`RESTORE_APPLY_FAILED`, `409`).

### Pruebas

1. `metadata.json` sin `system_settings`, pero con `receipts`, `receipt_items`,
   `eval_runs` y `eval_case_results`; snapshot con `system_settings` y
   `document_chunks_fts` intactos.
2. Respaldo creado con raíz/cuota A → se cambia la configuración local a raíz B y
   4 GiB con un documento extra → restore: se conservan raíz B, 4 GiB y
   `semantic_enabled=False`; se restauran `document-1`, receipt e ítem; el
   documento extra desaparece; el archivo queda en la raíz B; respaldo preventivo
   en `B/.backups`.
3. Respaldo con cuota 2 GiB → configuración local a 6 GiB → restore conserva 6 GiB
   y la ruta local, sobrescribiendo solo lo operativo.

### Regresiones de respaldo/restore

`tests/integration/ingestion/test_imp13_backup_restore.py` sigue en verde (25
pruebas), incluidos `H01` (restore con `storage_path` igual al directorio de la
BD), `M01`–`M04` (metadata vs snapshot, conflictos de ZIP, lock y fallback de
hardlinks). `test_settings_api.py` y `test_quota_api.py` también verdes.

## 4. Contratos

No cambió ningún schema: `EvalRun.id` continúa siendo un `string`, por lo que
`docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y
`contracts-manifest.json` no se regeneraron. Verificación: `0 drift`, guardia de
hashes **4/4** y **42 operaciones / 42 `operationId` únicos**.

## 5. Verificación ejecutada

| Comprobación | Comando | Resultado |
|---|---|---|
| Backend canónico | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration tests/evals -q` | **815 passed, 3 skipped** |
| Backend invertido | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/evals tests/integration tests/unit -q` | **815 passed, 3 skipped** |
| Focalizado | nuevas (10) + `test_imp13_backup_restore.py` (25) | **35 passed** |
| Ruff (config del proyecto) | `uv run --project backend ruff check backend <suites nuevas>` | **All checks passed** |
| Ruff por defecto en suites nuevas | `uv run --project backend ruff check --isolated <suites nuevas>` | **All checks passed** |
| Mypy estricto | `uv run --project backend mypy --strict backend/app tools/scripts` | **96 archivos, 0 errores** |
| Contratos | `export-contracts.py --check` + `test_contract_guard.py -v` | **0 drift, 4/4** |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Conteo por criterio: **CA-02 ≥ 7** (7 pruebas) y **CA-03 ≥ 3** (3 pruebas), más
las 25 regresiones de respaldo que se mantienen verdes.

## 6. Evidencias

- `reports/implementation/IMP14/evidence/IMP14-T01-red.txt`
- `reports/implementation/IMP14/evidence/IMP14-T01-green-focused.txt`
- `reports/implementation/IMP14/evidence/IMP14-T01-backend-canonical.txt`
- `reports/implementation/IMP14/evidence/IMP14-T01-backend-inverted.txt`
- `reports/implementation/IMP14/evidence/IMP14-T01-static.txt`
- `reports/implementation/IMP14/evidence/IMP14-T01-contracts.txt`
- `reports/implementation/IMP14/evidence/IMP14-T01-hygiene.txt`

Todas las evidencias están normalizadas (`<PROJECT_ROOT>`/`<VENV>`), sin rutas
absolutas del host ni secretos.

## 7. Incidencias y observaciones

1. **Alcance concurrente:** otra sesión de `IMP14-T02` (Designer) modificó
   `frontend/` y generó evidencias propias en la misma carpeta. No se tocó ese
   código ni sus artefactos; el árbol queda compartido tal como estaba.
2. **Ruff local:** con la versión instalada (`0.17.6`) el comando literal de CI
   (`ruff check backend/app tools/scripts tests/unit tests/integration`) reporta
   hallazgos **preexistentes** en suites bajo `tests/` por el orden de imports y
   reglas nuevas, no por esta tarea (los ficheros modificados no aparecen en la
   salida). La invocación canónica del proyecto `ruff check backend <suites nuevas>`
   y el modo por defecto aislado sobre las suites nuevas están en verde.
3. **Compatibilidad de IDs:** no se migran ids UUID existentes ni se reescriben;
   convivirán con `AAAAMMDD-XX` en la misma tabla sin cambios de esquema.
4. **Concurrencia real:** SQLite serializa las escrituras; el reintento acotado
   cubre la colisión de PK. La prueba simula el choque de forma determinista, no
   con hilos reales, para evitar flakiness en CI.
5. **Sin `RIESGO ACEPTADO`** ni `G-10`; los residuales quedan para la revisión de
   `Tester`/`Auditor`.

No se realizó commit ni push. La validación independiente queda pendiente de
`Tester`, `Auditor` y del CTO.
