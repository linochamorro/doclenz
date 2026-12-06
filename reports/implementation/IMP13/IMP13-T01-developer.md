# IMP13-T01 — Backend: respaldo v2/restore seguro, picker al frente y path policy

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T01` · **Rol:** `developer`
- **Base:** `f780c9c` · **Fecha:** `2026-12-06` · **Estado:** `DONE`
- **Paquete:** `docs/sdd/packages/P-05-IMP13-ux-cards-back-restore-picker.md`
- **Contrato de tarea:** `reports/implementation/IMP13/IMP13-T01-task.md`
- **P4 = 0** · `0` `git commit` / `0` `git push` · Sin Docker, LLM reales ni datos reales.
- **Alcance:** solo `backend/`, `tests/` y artefactos de contrato generados; no se editó `frontend/` salvo `schema.ts` regenerado, ni `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` o `temporary/`.
- **No autoevaluación:** la conformidad final corresponde a `Tester`/`Auditor`.

## 1. Resultado por criterio (TDD RED → GREEN)

| CA | Resultado | Evidencia |
|---|---|---|
| **CA-03** Respaldo v2 + Recuperación | **GREEN** | `evidence/IMP13-T01-backup-v2.txt`, `IMP13-T01-green-focused.txt`, `IMP13-T01-backend-canonical.txt` |
| **CA-06** Picker al frente | **GREEN** | `evidence/IMP13-T01-green-focused.txt`, `IMP13-T01-static.txt` |
| **CA-07** Carpetas de usuario y selector | **GREEN** | `evidence/IMP13-T01-green-focused.txt`, `IMP13-T01-backend-inverted.txt` |
| **Contratos OpenAPI/TS** | **GREEN** | `evidence/IMP13-T01-contracts.txt` |

### RED real (antes del código)

`15 failed, 3 passed` en las suites nuevas de CA-03/CA-06/contratos y
`ImportError: cannot import name 'picked_roots'/'reset_picked_roots'` en CA-07.
Los fallos eran de comportamiento: ZIP sin `database/doclenz.db` ni `files/`,
`/api/v1/settings/backups` y `/api/v1/settings/restore` inexistentes (404), sin anti zip-slip/
zip-bomb/hash, y raíz Tk sin `topmost`/`lift`/`focus_force`/`update`.

### GREEN

`25/25` pruebas nuevas y `791 passed, 3 skipped` en backend canónico e invertido.

## 2. CA-03 — Respaldo v2 y recuperación segura

### Archivos

- `backend/app/modules/settings/backup.py`
- `backend/app/modules/settings/routes.py`
- `backend/app/modules/settings/schemas.py`
- `tests/integration/ingestion/test_imp13_backup_restore.py` (11 pruebas)

### Respaldo (`POST /api/v1/settings/backup`, sin ruptura del contrato existente)

- `safe_columns` se deriva de **todas** las tablas del producto en
  `Base.metadata.tables` e incluye `receipts` y `receipt_items` con sus columnas
  reales; `users.password_hash` sigue excluido de `metadata.json` por seguridad.
- El `.zip` v2 incluye:
  - `metadata.json` (`format_version: 2`) con el volcado saneado por tabla.
  - `manifest.json` (`format_version: 2`) con `objects` (`object_key`,
    `size_bytes`, `sha256`), `database` (`path`, `size_bytes`, `sha256`) y
    `created_at`.
  - `database/doclenz.db`: snapshot binario consistente vía
    `Connection.serialize()` sobre el snapshot WAL de SQLite.
  - `files/` y `files/<storage_rel_path>` para cada original verificado.
- Se conserva la lectura de manifiestos `v1` (listado, descarga y parsing); la
  restauración completa exige snapshot de BD y originales `v2`, por lo que un
  `.zip` v1 responde `422 RESTORE_UNSUPPORTED` sin tocar estado.

### Endpoints (todos `require_admin`; escrituras con `require_cookie_write_origin`)

- `GET /api/v1/settings/backups` → `{backups:[{filename, created_at, size_bytes}]}`
  desde `.backups/`, orden reciente, sin rutas absolutas.
- `GET /api/v1/settings/backups/{filename}/download` → nombre validado por regex
  estricta (sin separadores/`..`), `application/zip`, `nosniff` y
  `Content-Disposition: attachment`.
- `POST /api/v1/settings/restore` (`multipart/form-data`, exactamente uno de
  `file` o `backup_name`) → `{restored_documents, restored_receipts,
  pre_restore_backup}`.

### Seguridad de la restauración

Antes de tocar estado se valida el ZIP completo en staging privado:

- Límites de tamaño de archivo, 10 000 entradas, 2 GiB descomprimidos, 512 MiB
  por entrada y ratio de compresión 500 (anti zip-bomb).
- Rechazo de rutas absolutas, unidades, `\`, `.`/`..` y entradas symlink
  (zip-slip); allowlist de entradas `metadata.json`, `manifest.json`,
  `database/doclenz.db` y `files/*`.
- `manifest.json` + `metadata.json` obligatorios, `format_version` 1/2,
  `objects` únicos con SHA-256/tamaño válidos y correspondencia exacta con las
  entradas `files/`.
- SHA-256/tamaño del snapshot de BD y de todos los objetos.
- `PRAGMA integrity_check` del snapshot, tablas `users`/`documents` presentes y
  coherencia entre `documents.storage_rel_path` y los objetos del manifiesto.
- **Respaldo preventivo automático** (`pre_restore_backup`) antes de sustituir
  nada; si falla, la operación aborta.
- Restauración atómica: `engine.dispose(close=True)`, `os.replace` del snapshot,
  limpieza de `-wal`/`-shm`, restauración de archivos con staging y rollback de
  archivos y BD ante cualquier fallo. Los archivos sobrantes del estado actual
  se apartan para que el estado final coincida con el respaldo.
- Códigos estables: `RESTORE_INVALID_ZIP`, `RESTORE_ZIP_SLIP`,
  `RESTORE_ZIP_BOMB`, `RESTORE_MANIFEST_INVALID`, `RESTORE_HASH_MISMATCH`,
  `RESTORE_UNSUPPORTED`, `RESTORE_INVALID_REQUEST`; `RESTORE_APPLY_FAILED`
  responde `409` con rollback.
- `user` recibe `403` en listado, descarga y restauración. ZIP inválido,
  zip-slip, zip-bomb, manifest inválido o hash corrupto responden `422` sin
  alterar documentos, receipts, ítems ni archivos.

## 3. CA-06 — Selector nativo siempre al frente

Archivo: `backend/app/modules/system/native_picker.py`
Pruebas: `tests/unit/test_imp13_native_picker.py` (3).

- Antes de `filedialog.askdirectory`: `root.withdraw()`,
  `root.attributes("-topmost", True)`, `root.lift()`, `root.focus_force()`,
  `root.update()`.
- En Windows, `SetForegroundWindow` vía `ctypes` sobre `root.winfo_id()` con
  guardas: cualquier API ausente o error del SO se ignora y el picker continúa.
- `root.destroy()` se ejecuta siempre en `finally`; los fallos siguen
  convirtiéndose en `NativePickerError` sin filtrar detalles y sin HTTP 500.
- El comportamiento previo de disponibilidad/fallback headless se conserva
  (`test_imp12_native_picker.py` y `test_imp12_pick_folder_api.py` en verde).

## 4. CA-07 — Carpetas de usuario y registro del selector

Archivos: `backend/app/modules/ingestion/path_policy.py`,
`backend/app/modules/system/routes.py`
Pruebas: `tests/unit/ingestion/test_imp13_path_policy.py` (5) y
`tests/integration/ingestion/test_imp13_pick_folder_policy.py` (2).

- `default_folder_policy()` incorpora, si existen: `home`, `Desktop`,
  `Escritorio`, `Documents`, `Downloads` y `OneDrive`/
  `OneDriveConsumer`/`OneDriveCommercial` (variables de entorno), además de la
  configuración `DOCLENZ_IMPORT_ALLOWED_ROOTS` y las raíces elegidas.
- Registro en memoria acotado a 32 raíces (`deque(maxlen=32)`, lock de hilo),
  con `picked_roots()` y `reset_picked_roots()` para pruebas. Re-registrar una
  carpeta la mueve al extremo reciente.
- `pick-folder` registra la selección **solo** tras validar que es un
  directorio real y que no es raíz de disco, ruta UNC/dispositivo, directorio
  protegido del SO ni symlink/reparse point. Una selección inválida responde
  `200` con `folder_path: null` (nunca 500) y no se autoriza.
- La carpeta autorizada se añade también a la política del `app.state` cuando
  existe, de modo que preview e importación funcionan en la misma sesión.
- `resolve_import_root` mantiene intactas todas las barreras: protegidos,
  raíz de volumen, UNC, streams alternativos y escapes por symlink/reparse.

## 5. Contratos y artefactos regenerados

- `docs/architecture/openapi-v1.json`
- `frontend/src/shared/api/schema.ts`
- `docs/architecture/contracts-manifest.json`

Verificación: `export-contracts.py --check` sin drift; guardia de hashes **4/4**;
**42 operaciones / 42 `operationId` únicos**; suites de contratos y consistencia
`20 passed`.

## 6. Verificación ejecutada

| Comprobación | Comando | Resultado |
|---|---|---|
| Backend canónico | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` (desde `backend/`) | **791 passed, 3 skipped** |
| Backend invertido | `uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` (desde `backend/`) | **791 passed, 3 skipped** |
| Focalizado IMP13 + regresión | suites nuevas + IMP12/settings/folder policy | **63 passed** |
| Ruff | `uv run --project backend ruff check backend <suites nuevas>` | **All checks passed** |
| Mypy strict | `uv run --project backend mypy --strict backend/app` | **91 archivos, 0 errores** |
| Contratos | `export-contracts.py --check` + suites de guardia | **0 drift, 4/4, 42/42 únicos** |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

## 7. Incidencias y observaciones

1. **Alcance concurrente:** durante la tarea otra sesión (`IMP13-T02`) modificó
   `frontend/` y generó evidencias propias. No se tocó ese código; solo se
   regeneró `frontend/src/shared/api/schema.ts` como artefacto contractual.
2. **Normalización de higiene:** se sustituyeron rutas absolutas de host por
   `<PROJECT_ROOT>` en el paquete `P-05-IMP13`, en `IMP13-T01-task.md`,
   `IMP13-T02-task.md` y en evidencias ya existentes de `IMP13-T02`, sin cambiar
   alcance ni resultados.
3. **Incidente de evidencia ajena:** una normalización masiva de texto alcanzó
   por error `reports/implementation/IMP13/evidence/IMP13-T02-viewer-dark-1440-edit.png`
   (binario) y lo dejó inválido. El reporte queda para que `Designer`/`Architect`
   lo regenere; no afecta código, pruebas ni contratos de `IMP13-T01`.
4. **Límites operativos del restore:** archivo `.zip` máximo 1 GiB, 2 GiB
   descomprimidos, 512 MiB por entrada y ratio 500. Un respaldo mayor debe
   tratarse por partes fuera de esta tarea; no se acepta riesgo con `G-10`.
5. **Backups v1:** se listan/descargan y su manifest se lee, pero no se
   restauran porque no contienen snapshot de BD ni originales; responden
   `422 RESTORE_UNSUPPORTED`.

No se realizó commit ni push. La validación independiente queda pendiente de
`Tester`, `Auditor` y del CTO.
