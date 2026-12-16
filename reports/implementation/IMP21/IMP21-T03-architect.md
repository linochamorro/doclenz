# IMP21-T03 — Cierre del Architect — Auditoría, Gate, paquete v1.0.1 y cierre

- **Bloque:** `P-05-IMP21` · **Tarea:** `IMP21-T03` · **Riesgo:** 3
- **HEAD de producto:** `4014b69` (base `db64891`) · **E2E:** `tests/e2e/` en commit de cierre · **Fecha:** `2026-12-15/16` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-01`..`CA-03`, Gate 108/108, ZIPS `v1.0.1`)

## Auditoría independiente
- `reports/audits/IMP21/IMP21-auditor.md` (con §9 Reauditoría final): **READY_WITH_CONCERNS — 0 CRITICAL / 0 HIGH / 0 MEDIUM**.
- `CA-01` CONFORME: `ProfileUpdate` `extra="forbid"`, `null` rechazado en columnas NOT NULL, `email` `""`/`null`→`None`, `{}`→`422 EMPTY_UPDATE`, mass-assignment 422 sin mutar; `PATCH api/v1/auth/me` con `current_user` + CSRF (cookie sin `Origin` 403, sin sesión 401), `USERNAME_TAKEN`/`EMAIL_TAKEN` case-insensitive con pre-check + `IntegrityError`/rollback, sin fugas, `session_version`/`password_hash` intactos, JWT vigente tras cambiar `username` y login nuevo/viejo correctos; 40 pruebas con aserciones reales.
- `CA-02` CONFORME: formulario sobre «Cambiar contraseña», precarga, validación cliente alineada, envío solo de campos permitidos, mapeo ES/EN de errores, estados independientes, `AuthProvider.updateUser` + `keys.me`, Topbar instantáneo, accesibilidad, Claro/Oscuro/360 sin overflow, §23 coherente.
- `CA-03` CONFORME: ZIP `v1.0.1` recalculados y coincidentes; `manifest` `format_version=1`, `app=doclenz`, `version=1.0.1`, 113 archivos exactos, 0 discrepancias, `VERSION=1.0.1`, 0 prohibidos, sin `Generar-Release.bat` ni instalador dentro del update; installer con 4 entradas exactas y payload idéntico; incluye `auth/routes.py`, `auth/schemas.py`, `updater.py` y `frontend/dist`.
- **`L01` LOW cerrado:** el test E2E de actualización real ahora usa los ZIP de `dist-releases/` si existen (verificando bytes/SHA) y, si faltan o con `DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1`, los genera en un workdir aislado; nunca escribe en `dist-releases/`. Revisado por el Auditor en §9.
- INFO: `I01` (narrativa 318 vs 286 px de una captura, overflow 0); `I02` (árbol compartido/`.pi` preexistente) sin impacto. Sin `G-10`.

## Verificación independiente del Tester (HEAD `4014b69`)
- **Gate E2E Human-Like: 108/108 escenarios PASSED — 109 nodos pytest** (`857,22 s`), 0 `pageerror`, 0 HTTP 5xx, 0 muletas, teardown 0 listeners en 8000/5173; `S107` PASSED.
- **`S107` CA-02/CA-01 en vivo:** «Datos de la cuenta» encima de «Cambiar contraseña», precarga admin/user, validaciones cliente sin PATCH, edición real de nombre/usuario/correo, Topbar actualizado al instante sin recargar, persistencia tras recarga, borrado de correo, `USERNAME_TAKEN`/`EMAIL_TAKEN` en UI, `role`/`is_active` 422 sin cambios, 401/403 CSRF/200 con Origin permitido, sesión viva tras cambiar username y login posterior; usuarios sintéticos restaurados en `finally`; ES/EN y Claro/Oscuro/360 sin overflow (4 capturas).
- **Producción `:8000` + actualización real `1.0.0 → 1.0.1`: 4/4 PASSED** (`106,17 s`) usando los ZIP reales de `dist-releases/` copiados a workdir aislado; inspección UI `v1.0.0 → v1.0.1`, aplicación real, `VERSION=1.0.1`, UI «Versión actual: v1.0.1» tras recarga, `.env`, centinela, usuarios y documentos intactos, respaldo preventivo, staging limpio. **Rama forzada sin `dist-releases/`: 4/4 PASSED** (`106,57 s`) generando en workdir.
- **Suites:** backend canónico **1121 passed, 5 skipped** e invertido **1121 passed, 5 skipped**; frontend **771/771** (92 archivos).
- **Estáticos/contratos/auditorías:** `ruff` 0; `mypy --strict` 0 (99); `tsc` 0; `eslint` 0; `build` OK; `uv lock --check` OK; `export-contracts --check` 0 drift; guardia 4/4; **49/49 `operationId`**; `uv audit` 0; `pnpm audit` 0.
- **Higiene/limpieza:** `check-hygiene.py = 0 (P4 = 0)`; `temporary/` y `tests/.tmp/` ausentes; 16 PNG `imp-*` en `docs/images/`; `dist-releases/` intacto y fuera de `git status`; 0 listeners; 0 push.

## Paquetes reales `v1.0.1` en `dist-releases/` (no versionados)
| Archivo | Tamaño | SHA-256 |
|---|---|---|
| `doclenz-update-v1.0.1.zip` | **1 039 829 bytes** | `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e` |
| `doclenz-installer-v1.0.1.zip` | **1 037 470 bytes** | `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead` |

- Update: 114 entradas = `manifest.json` + 113 archivos, `version=1.0.1`, `VERSION=1.0.1`, 0 prohibidos (`data/`, `.env`, `.backups/`, usuarios/comprobantes, pruebas, reportes, `temporary/`, `*.db`, `*.sqlite*`, `__pycache__`), sin `Generar-Release.bat` ni `scripts/install-doclenz.ps1`.
- Installer: 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`), payload idéntico byte a byte, bootstrap de administrador y `uv 0.13.15` + SHA-256. Los ZIP `v1.0.0` previos coexisten en `dist-releases/`.
- Evidencia de verificación `reports/implementation/IMP21/evidence/IMP21-T03-release-verification.txt`.

## Cierre
- `reports/verification/P05-IMP21-architect.md` con guía de actualización para Lino; `STATE.md` y `docs/sdd/tasks.md` actualizados; commits locales limpios; **G-12 sigue cerrado (0 remoto, 0 push)**.

- Architect: `architect` (OpenCode Harness) · `2026-12-16`
