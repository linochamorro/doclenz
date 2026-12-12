# IMP18-T01 — Backend: nombres AAAAMMDD-XX y respaldo preventivo oculto/limpio

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T01` · **Riesgo:** 3
- **Base:** `c0f21e0` · **Fecha:** `2026-12-11` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/` (ni `Remove-Item` sobre él).
- **Paquete:** `docs/sdd/packages/P-05-IMP18-tabs-modal-backup-naming-count.md`

## 1. CA-03 nombres de respaldo
- Nuevo nombre manual **`doclenz-backup-AAAAMMDD-XX.zip`** (fecha local, correlativo entero ≥2 dígitos empezando en `01` por día), calculado **dentro de `storage._lock`** para evitar colisiones; `backup_id` devuelto legible (`AAAAMMDD-XX` o el nombre completo, coherente con la UI).
- Patrón de nombre acepta el formato nuevo **y** el UUID histórico `doclenz-backup-[0-9a-f]{32}.zip`; listado, descarga y restore históricos intactos.
- TDD: dos respaldos el mismo día → `-01`, `-02`; cruce de día reinicia; nombres históricos se listan/descargan/restauran; sin colisiones concurrentes.

## 2. CA-05 respaldo preventivo invisible y limpieza
- El respaldo preventivo de `restore` se guarda con prefijo/carpeta interna (p. ej. `.pre-restore-<uuid>.zip`) que **no** aparece en `GET /api/v1/settings/backups` ni es descargable por nombre.
- Si la restauración **termina con éxito**, eliminar ese archivo automáticamente; si falla, conservarlo para diagnóstico/rollback.
- Ajusta `RestoreResponse.pre_restore_backup` a `str | None` si hace falta: devolver `None` cuando ya se limpió; mantén compatibilidad de UI (regenera contratos si cambia).
- TDD: crear 1 respaldo → borrar documentos → restaurar → `GET /api/v1/settings/backups` devuelve **exactamente 1** y los documentos vuelven; un fallo de restore conserva el preventivo oculto; el ZIP preventivo incluye BD/archivos válidos.
- Mantén v2, lock, anti zip-slip/zip-bomb, rollback, preservación de `system_settings` y RBAC/CSRF.

## 3. Verificación
- Backend canónico e invertido, `ruff`, `mypy --strict`, contratos 0 drift/guardia 4/4, `check-hygiene.py = 0`.
- Reporte `reports/implementation/IMP18/IMP18-T01-developer.md` + evidencias `IMP18-T01-*`. Sin commit/push.

## Prohibiciones
`frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; Docker; LLM; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-11`
