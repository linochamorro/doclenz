# IMP13-T01 — Cierre del Architect — Respaldo v2/restore, picker al frente y path policy

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T01` · **Riesgo:** 3
- **Base:** `f780c9c` · **Commits:** `1f4b371` y loop `6630dd2` · **Fecha:** `2026-12-06` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-03 respaldo v2:** todas las tablas (incluidas `receipts`/`receipt_items`), snapshot binario `database/doclenz.db`, originales `files/*` y `manifest.json` con SHA-256/tamaños; `format_version: 2`, lectura v1. `metadata.json` sin `password_hash`.
- **Endpoints admin + CSRF:** listado en `.backups/`, descarga con nombre validado y `nosniff`, y `POST settings/restore` por archivo o respaldo local con límites, anti zip-slip/symlink/zip-bomb, allowlist, manifest/hash, `PRAGMA integrity_check`, coherencia de objetos, **respaldo preventivo**, restauración con `engine.dispose`/`os.replace`/rollback, `403` a `user` y `422/409` sin alterar estado.
- **CA-06 picker al frente:** `-topmost`, `lift`, `focus_force`, `update`, `SetForegroundWindow` (Windows) y `destroy` en `finally`; sin 500.
- **CA-07 path policy:** home + Desktop/Escritorio/Documents/Downloads/OneDrive; registro en memoria acotado a 32 de raíces elegidas por `pick-folder`; protegidos, raíz de disco, UNC, ADS y reparse/symlink siguen bloqueados.
- **Contratos:** 42 operaciones, 0 drift, guardia 4/4, `operationId` únicos.
- **TDD:** 39 pruebas (25 + 14 del loop); backend **805+805** (+3 skipped); `ruff`/`mypy --strict` 0 (91).

## Loop 1 (Auditor `H01` HIGH)
- **Defecto:** el barrido de sobrantes movía la BD y archivos ajenos si `storage_path` era el directorio de la BD (500 + pérdida).
- **Fix:** solo se apartan objetos `Document.storage_rel_path` obsoletos vía `_object_path`; se excluyen BD, sidecars, `.backups`, staging y ajenos. En el mismo loop: metadata bidireccional (`M01`), `OSError`→422 (`M02`), lock `RESTORE_BUSY` (`M03`), fallback sin hardlinks (`M04`), nombres Windows (`L02`), cierre de snapshot (`L04`) y ruff (`L06`). Regresión dedicada y corroboración en vivo del Tester.

## Residuales (`P-05b`, sin `G-10`)
- `R-M01` MEDIUM: reconciliar `system_settings.storage_path` al restaurar respaldos antiguos.
- `R-M03` MEDIUM: el lock serializa restauraciones, no escrituras ya despachadas.
- `L01/L03/L05` y foreground real del picker pendiente de validación manual.

- Architect: `architect` (OpenCode Harness) · `2026-12-06`
