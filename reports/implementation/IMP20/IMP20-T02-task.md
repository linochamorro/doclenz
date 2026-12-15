# IMP20-T02 — Frontend y UX (`P-05-IMP20`)

- **Paquete:** `docs/sdd/packages/P-05-IMP20-backup-delete-installer-ui-updater.md`
- **Riesgo:** 2 · **Base:** `cae28c4` · **Fecha:** `2026-12-14`
- **Actor:** Designer · **Ámbito exclusivo:** `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md`.

## CA-01 — Eliminar respaldo disponible
- `endpoints.ts`: `deleteBackup(filename)` → `DELETE /api/v1/settings/backups/{filename}` (usa `route`/`encodeURIComponent`).
- `hooks.ts`: `useDeleteBackup()` con `request<void>("DELETE", ...)`; al éxito invalida `keys.backups` y `keys.quota`.
- `SystemTab.tsx`: en cada fila de `Respaldos disponibles`, grupo de acciones con «Descargar» y «Eliminar» (clase destructiva coherente con Biblioteca, contraste ≥3:1 Claro/Oscuro, sin overflow en 360). «Eliminar» abre diálogo de confirmación accesible (`role="dialog"`, `aria-modal`, `useFocusTrap`, Escape cancela) mostrando el nombre exacto `filename`; confirmar invoca `DELETE`, refresca `backups`, limpia `selectedBackup` si coincidía, muestra estado de éxito (`role="status"`) o error (`role="alert"`), y cierra el diálogo. El botón queda deshabilitado mientras borra. Claves ES/EN.
- El diálogo de eliminación debe ser distinto del de «Crear respaldo» y del de restore.

## CA-04 — «Actualización del sistema» (solo `admin`, debajo de Recuperación)
- `endpoints.ts`: `updateStatus()` → GET `/api/v1/settings/update/status`; `updateInspect()` → POST `/api/v1/settings/update/inspect`; `updateApply()` → POST `/api/v1/settings/update/apply`.
- `hooks.ts`:
  - `useUpdateStatus(enabled)` → `GET .../update/status` (`UpdateStatusResponse`: `current_version`, `update_supported`, `last_update_status`).
  - `useInspectUpdate()` → multipart `FormData` con `file`, devuelve `UpdateInspectionResponse`: `valid`, `current_version`, `target_version`, `file_count`, `total_bytes`, `sha256_verified`, `is_same_version`, `is_downgrade`. Errores `ApiError.code` estables (`INVALID_UPDATE_ARCHIVE`, `UPDATE_MANIFEST_INVALID`, `UPDATE_HASH_MISMATCH`, `UPDATE_PROTECTED_PATH`, `UPDATE_TOO_LARGE`).
  - `useApplyUpdate()` → multipart `file` + `confirm="true"`, devuelve `UpdateApplyResponse`: `status` (`"applied"|"restarting"`), `previous_version`, `target_version`, `backup_created`, `restart_required`.
- `SystemTab.tsx` (solo `admin`, `data-testid="settings-update-section"`):
  - Muestra `Versión actual: v{current_version}`. Botón «Seleccionar archivo .zip» con `<input type="file" accept=".zip,application/zip">` (nunca campo de texto de ruta).
  - Al elegir un `.zip`, llama a `inspect` y muestra tarjeta de verificación (`data-testid="update-inspect-card"`): nombre saneado del archivo (nunca rutas), `v{actual} → v{nueva}`, nº de archivos y tamaño legible, texto «Integridad SHA-256 verificada», aviso si es la misma versión (`is_same_version`) o versión anterior (`is_downgrade`).
  - Botón «Aplicar actualización» (deshabilitado sin inspección válida) abre diálogo de confirmación explícito (`useFocusTrap`) que informa: se creará un respaldo preventivo automático y los comprobantes, usuarios y configuraciones locales se conservan intactos. Confirmar ejecuta `apply` con el `File` seleccionado y `confirm=true`.
  - `status === "applied"`: confirmación inmediata con versión nueva y refresco de status.
  - `restart_required === true`: estado «Aplicando actualización y reiniciando DocLenz…» y polling controlado a `/api/v1/health` (p. ej. cada 2 s, máximo ~90 s, cancelable/limpiable al desmontar) hasta que responda 200; luego refetch de status y confirma la nueva versión. Errores estables traducidos ES/EN (`updateErrorKey`), sin `str(exc)` ni rutas.
  - Si `update_supported === false`, muestra aviso y deshabilita la carga.
  - Todo ES/EN, Claro/Oscuro, 360 px sin overflow; estados vacío/carga/error/éxito.

## Pruebas y verificación
- TDD RED→GREEN en `tests/frontend/` (nuevas suites `imp20-t02-*`): delete respaldo (diálogo/cancelar/confirmar/refresco/limpieza de `selectedBackup`, error y rol), actualización (versión actual, inspect multipart, tarjeta, misma versión/downgrade, confirmación con avisos, applied, restarting + polling health → nueva versión, errores de código, `user` no ve sección, 360/EN). Actualiza mocks existentes de `SystemTab` para el nuevo GET status sin debilitar aserciones.
- `pnpm typecheck`, `pnpm lint`, `pnpm build`, `pnpm test` en verde (suite completa); `check-hygiene.py=0`; capturas Claro/Oscuro 1366×768/1440×900/360 con `impeccable` (si el engine no está, procedimiento manual documentado); 0 listeners; `temporary/` intacto; sin commit/push.
- Actualiza `docs/architecture/04-api-and-component-contract.md` (§22 IMP20) antes del handoff.
- Reporte `reports/implementation/IMP20/IMP20-T02-designer.md` + evidencias `reports/implementation/IMP20/evidence/IMP20-T02-*`.

## Contratos backend (para tipos; no edites backend)
- DELETE `/api/v1/settings/backups/{filename}` → `204`; `422 INVALID_BACKUP_NAME`; `404 BACKUP_NOT_FOUND`; `500 BACKUP_DELETE_FAILED`.
- GET status → `{current_version: string, update_supported: boolean, last_update_status: "applied"|"restarting"|"failed"|null}`.
- POST inspect (multipart `file`) → `{valid, current_version, target_version, file_count, total_bytes, sha256_verified, is_same_version, is_downgrade}`; `422` con códigos listados.
- POST apply (multipart `file`, `confirm=true`) → `{status, previous_version, target_version, backup_created, restart_required}`; `422 UPDATE_CONFIRMATION_REQUIRED`.
