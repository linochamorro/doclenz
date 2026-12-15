# IMP20-T03 — Cierre del Architect — Auditoría, Gate E2E y cierre IMP20

- **Bloque:** `P-05-IMP20` · **Tarea:** `IMP20-T03` · **Riesgo:** 3
- **HEAD final:** `54994d9` (producto `3381cea`) · **Base:** `cae28c4` · **Fecha:** `2026-12-14` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-01`..`CA-04`, Gate 107/107, DoD)

## Auditoría
- `reports/audits/IMP20/IMP20-auditor.md`: **0 CRITICAL / 0 HIGH / 0 MEDIUM** tras Loop 2 (`READY_WITH_CONCERNS`).
- **`M01` MEDIUM (cerrado):** `build-release.py` rechaza symlinks/junctions/reparse mediante `os.scandir` + `resolve`/`is_relative_to`; junction real reproducida por el Auditor → `ReleaseError` y salida vacía.
- **`L01` (cerrado):** `updater.py` exige `VERSION` presente, `files` no vacío y `VERSION.strip() == manifest["version"]`; `UPDATE_MANIFEST_INVALID`.
- **`L03`/`L04`/`L05`/`I02` (cerrados):** sin `DOCLENZ_JWT_SECRET`; detección de repo de desarrollo en ancestros; UI solo declara aplicado con versión confirmada; `apply-update.ps1` reverifica payload.
- **`L06` (cerrado en commit de T03):** `tests/frontend/imp20-t02-loop2.test.tsx` versionado.
- Residuales no bloqueantes: `L02` LOW (uv `latest` sin pin/checksum) → `P-05b`; `I01`/`I03` INFO; 2 skips de symlink en Windows.
- CA-01, CA-02, CA-04 y Frontend/Contratos CONFORMES; CA-03 CONFORME tras `M01`.

## Gate y verificación independiente (HEAD `3381cea`)
- **Gate E2E: 107/107 escenarios PASSED** (108 nodos pytest), 0 `pageerror`, 0 HTTP 5xx, 0 muletas; teardown 0 listeners.
- **`S106` CA-01:** botón/diálogo Eliminar, cancelar/confirmar, `DELETE` 204, refresco de lista y selector, limpieza de selección, 404/422 reales, RBAC 403 y UI sin botón, Origin 8000 OK / ajeno 403, ES/EN/Claro/Oscuro/360.
- **Prueba dedicada producción/update 3/3 PASSED:**
  - **CA-02:** `:8000` sirviendo `frontend/dist` real (index y assets idénticos), deep links SPA, `/api/v1/health`, 404 JSON, `/docs`/`/openapi.json`, traversal 404, CORS/CSRF 8000 + `localhost:8000`, login admin y `v1.0.0`.
  - **CA-03:** `build-release --skip-build` aislado para 1.0.0 y 1.0.1; manifiesto/SHA-256/tamaños reales; 0 prohibidos/`__pycache__`; installer con scripts+payload idéntico; parser PowerShell OK; 0 `Invoke-Expression`.
  - **CA-04:** root aislado 1.0.0 → inspección 1.0.1 por UI → confirmación → `applied`; `VERSION` 1.0.1; `.env`, centinela, usuarios y documentos intactos; respaldo preventivo; staging limpio; manifiesto 1.0.2 vs `VERSION` 1.0.1 y `files: []` → 422 `UPDATE_MANIFEST_INVALID`; RBAC `user` 403 y sin sección.

## DoD
- Backend **1076+1076** (+5 skipped); frontend **745/745** (91 archivos); `ruff`/`mypy --strict` (99)/`tsc`/`eslint`/`build` 0.
- Contratos **0 drift**, guardia **4/4**, **48 `operationId`**; `uv audit` 0; `pnpm audit` **1 LOW** dev (`minimatch`) → `P-05b`.
- Higiene **0 (P4 = 0)**; 0 listeners en 8000/5173; `temporary/` **intacto** (50 entradas); `docs/images/`, `IMP/`, `IMP2/` intactos; sin `dist-releases/` versionado; **0 push**.

## Alcance
- `cae28c4..54994d9`: backend settings/core/main/version + tests; frontend settings/api/docs; tools/scripts/build-release.py y tools/dist; VERSION/.gitignore; E2E (battery S106 + test_imp20_production); reportes y evidencias. Sin dependencias nuevas.

- Architect: `architect` (OpenCode Harness) · `2026-12-14`
