# IMP14-T01 — Cierre del Architect — IDs de Evals y respaldo sin configuraciones

- **Bloque:** `P-05-IMP14` · **Tarea:** `IMP14-T01` · **Riesgo:** 3
- **Base:** `9890183` · **Commits:** `2f1f446` · **Fecha:** `2026-12-07` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-02 IDs `AAAAMMDD-XX`:** `EvalRun.id` = fecha UTC + correlativo diario (mínimo 2 dígitos), consulta de ids del día y reintento acotado (5) ante colisión de PK; UUID históricos legibles sin parseo. Pruebas de secuencia `01→02→10`, cambio de día, colisión y UUID.
- **CA-03 respaldo/restore:** `metadata.json` excluye `system_settings` e incluye todas las tablas operativas (users, profiles/fields, documents/pages/chunks/field_values, receipts/items, eval_runs y casos); el snapshot SQLite conserva FTS/vectores y la tabla local. El restore captura la fila `system_settings` vigente antes del dispose y la reinserta tras `os.replace`, preservando `storage_path`, cuota y flags locales; archivos en la raíz vigente. Se mantienen v2, preventivo, lock, zip-slip/bomb y rollback (H01/M01–M04 verdes).
- **TDD:** 10 pruebas nuevas; backend **815+815** (+3 skipped); `ruff`/`mypy --strict` (96) 0; contratos 0 drift/guardia 4/4 (42 `operationId`); higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `M01` MEDIUM (Auditor): la reaplicación de `system_settings` queda fuera de la ventana de rollback; un fallo ahí podría dar 500 (recuperable con el preventivo).
- `L02` LOW: el reintento de IDs solo captura `IntegrityError`, no `OperationalError` (database is locked).

- Architect: `architect` (OpenCode Harness) · `2026-12-07`
