# IMP18-T01 — Cierre del Architect — Nombres de respaldo y preventivo oculto

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T01` · **Riesgo:** 3
- **Base:** `c0f21e0` · **Commit:** `63e5b44` · **Fecha:** `2026-12-11` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-03:** respaldos manuales `doclenz-backup-AAAAMMDD-XX.zip` con fecha local y correlativo ≥2 dígitos desde `01`, calculado dentro de `storage._lock` (5 concurrentes sin colisiones); `backup_id` legible. Patrón/listado/descarga/restore aceptan el UUID histórico `doclenz-backup-<32hex>.zip` sin consumir correlativos diarios.
- **CA-05:** el preventivo de restore se guarda como `.pre-restore-<32hex>.zip`, fuera del patrón público (no listado/descargable), se elimina al completar con éxito (`pre_restore_backup = null`) y se conserva si el restore falla. ZIP v2 con BD/FTS, archivos/hashes y `system_settings` preservado; lock/rollback/anti zip-slip intactos.
- **TDD:** 28 pruebas nuevas (nombres mismo día/cruce, UUID, 5 concurrentes, preventivo oculto/limpieza/fallo); backend **973+973** (+3 skipped); `ruff`/`mypy --strict` (92) 0; contratos 0 drift/guardia 4/4 (43 `operationId`); higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L02` LOW: faltan pruebas deterministas de «UUID + respaldo nuevo → -01», `OSError` al limpiar el preventivo y rama `success.cleaned` (cubiertas parcialmente por Gate/E2E).
- INFO: preventivos conservados sin TTL/barrido; lock solo en proceso.

- Architect: `architect` (OpenCode Harness) · `2026-12-11`
