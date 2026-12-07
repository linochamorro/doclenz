# IMP14-T01 — Backend: ID de Evals AAAAMMDD-XX y respaldo sin configuraciones

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T01` · **Riesgo:** 3
- **Base:** `9890183` · **Fecha:** `2026-12-07` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/` (ni `Remove-Item` sobre él). Usa `tests/.tmp`/tmp propios de pytest.
- **Paquete:** `docs/sdd/packages/P-05-IMP14-evals-query-backup-restore.md`

## 1. CA-02 — ID `AAAAMMDD-XX` (`backend/app/modules/evals/`)
- Generar `EvalRun.id` como `YYYYMMDD-NN` (fecha UTC actual; `NN` incremental por día, mínimo 2 dígitos: `01`, `02`, … `10`).
- Cálculo seguro ante corridas simultáneas: consultar ids del día y reintentar ante colisión de PK (rollback+recalcular, límite acotado); sin duplicados.
- Mantener compatibilidad de lectura de corridas históricas UUID (listado y detalle sin parsear el id).
- TDD: secuencia `01`, `02`, `10`; cruce de día; colisión/concurrencia simulada; UUID histórico listado.

## 2. CA-03 — Respaldo/restore sin `system_settings`
- `_safe_columns`/metadata **excluyen `system_settings`** (configuración local no se exporta como dato a sobrescribir), manteniendo en metadata todas las tablas operativas: `users`, `document_profiles`, `profile_fields`, `documents`, `document_pages`, `document_chunks`, `document_field_values`, `receipts`, `receipt_items`, `eval_runs`.
- El snapshot SQLite sigue incluyendo FTS/vectores y la tabla `system_settings` (integridad), pero al restaurar se **preserva la fila vigente** del equipo actual (id, `storage_path`, cuota, flags locales): capturarla antes del `dispose` y reaplicarla en la sesión nueva tras `os.replace`; los archivos se restauran en el `storage_path` vigente.
- Mantener v2, respaldo preventivo, anti zip-slip/zip-bomb, lock, rollback y 403/422/409.
- TDD: ZIP no contiene metadata de `system_settings` pero sí receipts/items/eval_runs; backup con `storage_path`/cuota distintos → restore conserva los locales vigentes y sobrescribe datos operativos; archivos restaurados en la raíz actual; regresiones H01/M01–M04 siguen verdes.
- Contratos: regenerar si cambia algún schema (0 drift, guardia 4/4, `operationId` únicos).

## 3. Verificación
- Backend canónico e invertido, `ruff` (config y por defecto en suites nuevas), `mypy --strict`, contratos, `check-hygiene.py = 0`.
- Reporte `reports/implementation/IMP14/IMP14-T01-developer.md` + evidencias `IMP14-T01-*`. Sin commit/push.

## Prohibiciones
`frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; Docker; LLM; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-07`
