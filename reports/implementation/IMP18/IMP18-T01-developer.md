# IMP18-T01 — Developer: nombres `AAAAMMDD-XX` y respaldo preventivo oculto/limpio

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T01` · **Riesgo:** 3
- **Rol:** Developer (sesión hija independiente, sin suplantación)
- **Base Git:** `c0f21e0` · **Fecha:** `2026-12-11` · **P4 = 0**
- **Alcance:** `backend/app/modules/settings/backup.py`, `backend/app/modules/settings/schemas.py`,
  `tests/unit/test_imp18_backup_name_pattern.py`,
  `tests/integration/ingestion/test_imp18_backup_names.py`,
  `tests/integration/ingestion/test_imp18_pre_restore_backup.py`,
  `tests/integration/ingestion/test_imp13_backup_restore.py`,
  `tests/integration/ingestion/test_imp14_backup_settings.py`, contratos generados
  (`docs/architecture/openapi-v1.json`, `frontend/src/shared/api/schema.ts`,
  `docs/architecture/contracts-manifest.json`), este reporte, las evidencias `IMP18-T01-*` y la
  normalización de higiene del contrato de tarea (ver §9).
- **Fuera de alcance:** `frontend/` (salvo `schema.ts` generado), `tests/e2e/`, `tests/frontend/`,
  `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` y `temporary/` (`G-11`). Sin commit ni `git push`.
  Sin autoaprobación.
- **Estado:** `DONE_WITH_CONCERNS` (backend completo y verde; dos handoffs de otros ámbitos en §6).

## 1. `CA-03` — nombres `doclenz-backup-AAAAMMDD-XX.zip`

**Antes:** `backup_id = uuid4().hex` y `artifact_name = doclenz-backup-<32hex>.zip`; el patrón
público solo aceptaba ese UUID.

**Ahora:**

| Elemento | Comportamiento |
|---|---|
| `_backup_day_stamp()` | `datetime.now().strftime("%Y%m%d")` (fecha **local** del equipo). |
| `_next_daily_sequence()` | Lee `.backups/`, filtra solo nombres diarios del mismo día y devuelve `max + 1`; empieza en `1`. |
| `_allocate_daily_backup_name()` | Bajo `storage._lock` produce `doclenz-backup-YYYYMMDD-NN.zip` con `NN` de **2+ dígitos** (`01`, `02`, …, `10`, `100`) y evita colisiones con `.part` existentes. |
| `_write_backup_artifact()` | Toda la asignación de nombre + escritura + `testzip` + publicación (`os.link` con fallback `os.replace`) ocurre **dentro de `storage._lock`**; `O_EXCL` y verificación previa evitan pisar otro respaldo. |
| `backup_id` | Se deriva del nombre (`YYYYMMDD-NN`, p. ej. `20261211-01`), legible en la confirmación de la UI. |
| `BACKUP_NAME_PATTERN` | `^doclenz-backup-(?:\d{8}-\d{2,}|[0-9a-f]{32})\.zip$`: acepta el formato nuevo **y** el UUID histórico. |

Listado, descarga y `restore` usan el mismo patrón, por lo que los archivos históricos
`doclenz-backup-<32hex>.zip` siguen visibles, descargables y restaurables. Los UUID no consumen
correlativos diarios: el contador solo mira nombres diarios del día.

## 2. `CA-05` — respaldo preventivo interno, invisible y con limpieza

**Antes:** `restore` llamaba a `create_local_backup`, dejando un segundo ZIP visible
(`doclenz-backup-<uuid>.zip`) que aparecía en «Respaldos disponibles».

**Ahora:**

1. `_create_pre_restore_backup()` escribe el preventivo como `.pre-restore-<32hex>.zip` (y su
   `.part`), con el mismo contenido v2 (metadata, manifest, snapshot SQLite, archivos y hashes).
2. El patrón público no coincide con `.pre-restore-*`: no aparece en
   `GET /api/v1/settings/backups` y `resolve_backup_artifact` responde `BACKUP_NAME_INVALID`
   (`422`) si se intenta descargar o restaurar por nombre.
3. Si el restore y la verificación posterior terminan con éxito, el archivo se elimina y la API
   devuelve `pre_restore_backup = None`.
4. Si el restore falla (validación, apply, rollback), el preventivo **se conserva** para
   diagnóstico/recuperación.
5. Si la eliminación física fallara tras un restore exitoso (`OSError`), se conserva y se
   devuelve su nombre interno para diagnóstico; nunca queda descargable. Si ya no existía, se
   trata como limpieza correcta (`None`).

Se mantienen sin cambios: formato v2, snapshot SQLite + FTS/vectores, manifiesto de archivos y
hashes, preservación de `system_settings` local, `_RESTORE_LOCK`, validaciones anti zip-slip,
anti zip-bomb, límites de entradas/bytes, rollback de BD y archivos, RBAC `admin`, CSRF y
`require_cookie_write_origin`.

## 3. Contrato `RestoreResponse.pre_restore_backup`

`str` → `str | None` en `schemas.py`. Contratos regenerados con
`tools/scripts/export-contracts.py`:

- `docs/architecture/openapi-v1.json`: `pre_restore_backup` pasa a `anyOf [string, null]`.
- `frontend/src/shared/api/schema.ts`: `"pre_restore_backup": string | null`.
- `contracts-manifest.json`: hashes actualizados; `--check` sin drift y guardia 4/4.

Consecuencia conocida en frontend (handoff, §6 `H01`): `SystemTab.tsx` interpola el valor en
`t(..., { backup: restoreResult.pre_restore_backup })`, tipado `string | number`. Al ser el
contrato honestamente nullable, `tsc` marca **1 error TS2322** en esa línea. No se tocó
`frontend/` por la prohibición explícita del contrato de tarea.

## 4. TDD RED → GREEN

- **RED real (evidencia `IMP18-T01-red.txt`):** se restauró temporalmente `backup.py` de HEAD
  (GREEN guardado aparte con SHA-256 verificado) y se ejecutaron las 28 pruebas nuevas:
  **13 failed, 15 passed**. Fallos por comportamiento: patrón sin formato diario, ausencia de
  `_backup_day_stamp`, nombres UUID en lugar de `-01`/`-02`, cruce de día imposible, colisiones
  concurrentes con UUID, `pre_restore_backup` no nulo, preventivo no oculto (0 `.pre-restore-*`)
  y preventivo no conservado al fallar (los tests nuevos no podían verlo oculto).
- **GREEN focalizado (evidencia `IMP18-T01-green.txt`):** **56 passed** (28 nuevas + 28 de
  regresión IMP13/IMP14 y patrón).
- **REFACTOR:** se extrajo `_BackupPayload` + `_write_backup_artifact()` para que respaldo manual
  y preventivo compartan exactamente la misma escritura atómica; `create_local_backup` solo
  añade el nombre diario y el hash final.
- **Pruebas nuevas (28):**
  - `tests/unit/test_imp18_backup_name_pattern.py` (21): acepta diarios `-01`/`-100` y UUID;
    rechaza 1 dígito, `.pre-restore-`, `.part`, traversal, mayúsculas y vacío; separa ambos
    formatos; fecha local de 8 dígitos.
  - `tests/integration/ingestion/test_imp18_backup_names.py` (4): mismo día `-01`/`-02` con
    `backup_id` legible; cruce de día `20261211-01/02` → `20261212-01`; UUID histórico
    listado/descargado/restaurado con `pre_restore_backup is None`; **5 respaldos concurrentes**
    en hilos con sesiones independientes → `-01`..`-05` sin colisiones.
  - `tests/integration/ingestion/test_imp18_pre_restore_backup.py` (3): **1 respaldo → borrar
    documentos → restore → exactamente 1 respaldo visible** y documentos recuperados;
    preventivo oculto no listado/descargable con ZIP v2 válido (BD + archivo); fallo de restore
    conserva el preventivo oculto.
- **Pruebas existentes ajustadas (sin debilitar):** `test_imp13_backup_restore.py` y
  `test_imp14_backup_settings.py` aceptan el patrón nuevo y esperan `pre_restore_backup is None`
  con 0 `.pre-restore-*.zip` tras un restore exitoso (antes exigían un preventivo visible).

## 5. Suites y verificaciones

Desglose aritmético: línea base `P-05-IMP17` **945** + **28** pruebas nuevas = **973 passing**;
los **3 skipped** son preexistentes.

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **973 passed, 3 skipped, 0 failed** | `IMP18-T01-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **973 passed, 3 skipped, 0 failed** | `IMP18-T01-backend.txt` |
| GREEN focalizado | **56 passed** | `IMP18-T01-green.txt` |
| `ruff check` (backend) | 0 | `IMP18-T01-quality.txt` |
| `mypy --strict` (backend) | 0 en 92 archivos | `IMP18-T01-quality.txt` |
| `export-contracts.py --check` | 0 drift | `IMP18-T01-quality.txt` |
| Guardia + consistencia de rutas | 8 passed (guardia 4/4) | `IMP18-T01-quality.txt` |
| `operationId` únicos | 43/43 (sin cambios) | `IMP18-T01-quality.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP18-T01-quality.txt` |

## 6. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| `H01` | MEDIA (handoff de ámbito) | `pnpm exec tsc --noEmit` falla con 1 error TS2322 en `src/features/settings/components/SystemTab.tsx(788,19)`: `string \| null` no asignable a `string \| number`. | El contrato pasó a `pre_restore_backup: str \| None` (correcto según `CA-05`) y la UI aún interpola el valor sin fallback. | No corregido aquí: `frontend/` está prohibido salvo `schema.ts` generado. Handoff a `IMP18-T02`: usar `restoreResult.pre_restore_backup ?? ""` (y, opcionalmente, copy sin nombre cuando sea `None`). El backend ya no devuelve preventivos visibles, así que el caso normal es `None`. | `tests/frontend` actuales siguen compilando (usan strings); el fallo es de `tsc` global. | `IMP18-T01-quality.txt` |
| `H02` | MEDIA (handoff de Gate) | `tests/e2e/battery.py` aún valida `doclenz-backup-[0-9a-f]{32}.zip` y convierte `pre_restore_backup` a `str`, por lo que esperaría el comportamiento anterior. | El Gate E2E se actualiza en la fase de verificación (`IMP18-T03`); `tests/e2e/` está prohibido en este contrato. | No modificado. Handoff a `IMP18-T03`: aceptar `doclenz-backup-AAAAMMDD-XX.zip` en la fila visible y tolerar `pre_restore_backup = None` (no concatenar `str(None)`). El backend y los tests de integración ya cubren el comportamiento. | Backend 973/973 canónico e invertido; focal 56/56. | `IMP18-T01-backend.txt` |

Sin bloqueos, sin `NEEDS_CONTEXT` y sin riesgos aceptados (`G-10` no aplica).

## 7. Límites y handoff (sin autoaprobación)

- Solo se tocó backend, `tests/` y los tres artefactos de contrato generados.
- No se tocaron `tests/e2e/`, `tests/frontend/`, `STATE.md`, `docs/sdd/tasks.md` ni
  `docs/images/`.
- `temporary/` permanece intacto (`G-11`); no se ejecutó ningún `Remove-Item` sobre él.
- Sin commit ni `git push` (`G-6`/`G-12`). Sin Docker ni LLM reales; 0 datos reales.
- **Árbol compartido:** `frontend/src/styles.css` y otras rutas de `IMP18-T02` aparecen
  modificadas por otro subagente; no son cambios de esta tarea y no se tocaron.

## 8. Evidencias

En `reports/implementation/IMP18/evidence/`:

- `IMP18-T01-red.txt` — RED real (`13 failed, 15 passed`) con la versión previa de `backup.py`.
- `IMP18-T01-green.txt` — GREEN focal (`56 passed`) y cobertura nueva.
- `IMP18-T01-backend.txt` — canónico e invertido (`973 passed, 3 skipped`).
- `IMP18-T01-quality.txt` — `ruff`, `mypy --strict`, contratos (0 drift, guardia 4/4, 43
  `operationId`), `tsc` (handoff `H01`) y `check-hygiene.py = 0`.

## 9. Nota de higiene sobre el contrato de tarea

`check-hygiene.py` marcó `IMP18-T01-task.md` por dos menciones de la ruta de respaldos escritas
sin el prefijo de API, que el escáner interpreta como ruta de host. Se normalizaron a la ruta
completa de la API sin cambiar el contenido funcional del contrato. También se reescribió la
evidencia RED sin volcados crudos para mantener **P4 = 0**.

## 10. Addendum — estado final de `H01` (append-only)

`H01` quedó resuelto en el árbol compartido por `IMP18-T02` (fuera de mi ámbito): la UI de
restauración ahora distingue el caso `None` con copy propia («cleaned») y un fallback, por lo
que `pnpm exec tsc --noEmit` termina con **0 errores**. El backend seguía devolviendo el contrato
nullable correcto y no se modificó `frontend/` desde esta tarea (solo `schema.ts` generado).

`H02` sigue vigente como handoff a `IMP18-T03` porque `tests/e2e/` está prohibido en este
contrato: el Gate debe aceptar `doclenz-backup-AAAAMMDD-XX.zip` y tolerar
`pre_restore_backup = None`.
