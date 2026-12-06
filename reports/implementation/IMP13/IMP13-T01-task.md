# IMP13-T01 — Backend: respaldo v2/restore seguro, picker al frente y path policy

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T01` · **Riesgo:** 3
- **Base:** `f780c9c` · **Fecha:** `2026-12-06` · **P4 = 0**
- **Paquete:** `docs/sdd/packages/P-05-IMP13-ux-cards-back-restore-picker.md`

## 1. Respaldo v2 (`settings/backup.py`)
- Añadir a `safe_columns` **todas** las tablas del producto, incluidas `receipts` y `receipt_items` (columnas reales del modelo), y `format_version: 2`.
- Incluir en el `.zip`: `metadata.json`, `manifest.json`, **snapshot binario consistente** `database/doclenz.db` y los originales bajo `files/<storage_rel_path>`; el manifest lleva `objects` con `object_key`, `size_bytes`, `sha256`, más hash/tamaño del snapshot de BD.
- Mantener lectura compatible con `v1`; no romper el endpoint `POST /api/v1/settings/backup` existente.

## 2. Endpoints de respaldo/recuperación (`settings/routes.py`, `schemas.py`)
Todos `require_admin` + `require_cookie_write_origin` en escrituras:
- `GET /api/v1/settings/backups` → lista de `.backups/`: `{filename, created_at, size_bytes}` ordenados recientes; sin rutas absolutas.
- `GET /api/v1/settings/backups/{filename}/download` → descarga `.zip` con nombre validado estrictamente (regex de respaldo, sin separadores/`..`), `nosniff`, `Content-Disposition: attachment`.
- `POST /api/v1/settings/restore` (`multipart/form-data`): `file` opcional o `backup_name` existente (exactamente uno).
  1. Límites de tamaño, número de entradas, tamaño descomprimido y ratio (anti zip-bomb); rechazar symlinks/entradas absolutas/`..` (zip-slip).
  2. Exigir `manifest.json` + `metadata.json` + `database/doclenz.db` + `files/`; verificar SHA-256 y tamaños de todos los objetos y del snapshot; `format_version` 1/2.
  3. **Respaldo preventivo automático** antes de tocar nada; devolver su nombre en `pre_restore_backup`.
  4. Restauración segura/atómica: validar todo en staging, sustituir `doclenz.db` con `engine.dispose()`/checkpoint y `os.replace` (limpiar `-wal`/`-shm`), restaurar archivos con staging y rollback; recargar conexiones; devolver `restored_documents`, `restored_receipts`, `pre_restore_backup`.
  5. `403` para `user`; `422`/`409` para ZIP corrupto/manifest/hash inválido **sin alterar estado**; errores con códigos estables (`RESTORE_INVALID_ZIP`, `RESTORE_ZIP_SLIP`, `RESTORE_ZIP_BOMB`, `RESTORE_MANIFEST_INVALID`, `RESTORE_HASH_MISMATCH`, `RESTORE_UNSUPPORTED`).

## 3. CA-06 picker al frente (`system/native_picker.py`)
- Antes de `askdirectory`: `root.attributes("-topmost", True)`, `root.lift()`, `root.focus_force()`, `root.update()`; en Windows `SetForegroundWindow` vía `ctypes` sobre el HWND de Tk si es posible (con guardas y sin excepciones). `root.destroy()` siempre en `finally`. Mantener fallback sin 500.

## 4. CA-07 path policy (`ingestion/path_policy.py`)
- `default_folder_policy()` incluye, si existen: home y carpetas estándar del usuario en Windows (`Desktop`/`Escritorio`, `Documents`, `Downloads`, `OneDrive` vía variables de entorno conocidas).
- Registro **en memoria acotado** (p. ej. 32) de raíces autorizadas explícitamente por `pick-folder`; `pick-folder` registra solo tras validar que es directorio y no es raíz de disco, UNC, protegido ni reparse/symlink. El registro amplía la allowlist pero **no** salta** las barreras de `resolve_import_root`.
- Mantener bloqueados `SystemRoot`/Windows, Program Files, `/etc|/usr|/var|...`, raíces de disco (letras de unidad), UNC, streams alternativos, symlink/reparse. Añadir reset para pruebas.

## 5. Contratos y TDD
- Regenerar `docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts` y manifiesto: 0 drift, guardia 4/4, `operationId` únicos.
- RED→GREEN: backup v2 contiene receipts/items + DB + archivos y hashes; restore completo e íntegro con respaldo preventivo; 403 user; rechazo zip-slip/zip-bomb/hash inválido sin cambiar estado; picker foreground seguro; Desktop/OneDrive aceptados, unidad de disco/SystemRoot/UNC rechazados, carpeta elegida autorizada y luego usable.
- Backend canónico e invertido, `ruff`, `mypy --strict`, contratos, `check-hygiene.py = 0`.
- Reporte `reports/implementation/IMP13/IMP13-T01-developer.md` + evidencias `IMP13-T01-*`. Sin commit/push.

## Prohibiciones
`frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`; Docker; LLM; datos reales; rutas de host. No te auto-apruebes.

- Architect: `architect` · `2026-12-06`
