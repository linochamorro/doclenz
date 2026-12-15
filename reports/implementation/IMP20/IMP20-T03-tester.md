# IMP20-T03 — Tester independiente: verificación en vivo de `CA-01`..`CA-04`

| Campo | Valor |
|---|---|
| **Proyecto** | DocLenz |
| **Paquete** | `P-05-IMP20` (eliminar respaldo, producción local en `:8000`, empaquetador/instalador y actualización ZIP) |
| **Tarea** | `IMP20-T03` — parte Tester |
| **HEAD verificado** | `152fe5f` (`fix(IMP20-T01): stamp release version into packaged VERSION file`) |
| **Base del paquete** | `cae28c4` |
| **Fecha** | `2026-12-14` |
| **Alcance de escritura** | `tests/e2e/battery.py` (`S106`), `tests/e2e/test_imp20_production.py` (nuevo), este reporte y `reports/implementation/IMP20/evidence/` |
| **Dictamen** | **`CONFORME`** (`CA-01`..`CA-04` PASSED en vivo, 0 defectos de producto) |

> Datos 100 % sintéticos. Playwright CLI real con Chromium `msedge` headless; 0 `page.route`/`context.route`, 0 mocks y 0 overrides. Workdirs aislados exclusivamente bajo `tests/.tmp/` (eliminados al terminar); `temporary/` no se tocó (`G-11`). Las rutas del host se normalizan a `<PROJECT_ROOT>`/`<HOST_PATH>`; no se usó `%TEMP%`.

---

## 1. Cómo se ejecutó

```powershell
# Gate Human-Like existente + S106 (CA-01)
$env:DOCLENZ_E2E_EVIDENCE_DIR='reports/implementation/IMP20/evidence'
$env:DOCLENZ_E2E_EVIDENCE_STEM='IMP20-T03-e2e'
uv run --project backend python -m pytest -c backend/pyproject.toml tests/e2e/test_e2e_battery.py -q

# Producción :8000, release builder e instalador, actualización aislada (CA-02..CA-04)
$env:DOCLENZ_IMP20_EVIDENCE_DIR='reports/implementation/IMP20/evidence'
uv run --project backend python -m pytest -c backend/pyproject.toml tests/e2e/test_imp20_production.py -q
```

- **Gate E2E:** `108 passed` en `771.20 s` = **107/107 escenarios** (`106` `Sxx` + `S30`) y `test_e2e_screenshots`; el Gate previo de 106 escenarios se mantuvo **100 % PASSED** sin debilitar aserciones y se añadió `S106`.
- **Pruebas dedicadas:** `3 passed` en `71.45 s`. Cada prueba arranca y detiene su propio Uvicorn real en `127.0.0.1:8000`, con workdir aislado y teardown propio.
- Evidencias: `IMP20-T03-e2e-*` (Gate/S106), `IMP20-T03-tester-production-pytest.txt` (3/3), JSON/screenshots por criterio y `IMP20-T03-tester-teardown-*`.

## 2. Adaptación del Gate existente

| Archivo | Cambio | Motivo |
|---|---|---|
| `tests/e2e/battery.py` | Escenario nuevo `S106` (`CA-01`) al final, sin modificar escenarios previos | Verifica en la batería real el borrado de respaldo, diálogo, errores, CSRF, RBAC, ES/EN, Claro/Oscuro y 360 px |
| `tests/e2e/test_imp20_production.py` | Nuevo archivo dedicado | `CA-02` (producción `:8000`), `CA-03` (generador/instalador) y `CA-04` (inspección + aplicación real sobre root aislado), con teardown propio |

`tests/e2e/test_e2e_battery.py` no requirió cambios: su parametrización toma automáticamente `SCENARIOS` y añade `S30` + `test_e2e_screenshots` (108 nodos). No se tocó código de producto, `tests/frontend`, `tests/unit`, `tests/integration`, `STATE.md`, `docs/sdd/`, `temporary/`, `IMP/`, `IMP2/` ni `docs/images/` (las 2 capturas del visor que renueva la batería se restauraron a HEAD).

## 3. Resultado por criterio

### CA-01 — Eliminar respaldo (`S106`): **PASSED**

| Verificación | Resultado observado |
|---|---|
| Respaldos sintéticos reales | `4` creados vía `POST /api/v1/settings/backup` + `1` creado con cookie desde `Origin: http://127.0.0.1:8000` |
| Botones por fila | Cada fila de `[data-testid="settings-backups"]` tiene `.backup-actions` con «Descargar {filename}» y «Eliminar {filename}» (ES/EN) |
| Diálogo | `[data-testid="settings-delete-backup-dialog"]`, `role="dialog"`, `aria-modal="true"`, nombre exacto «Eliminar respaldo» / «Delete backup», foco inicial dentro, `filename` exacto |
| Cancelar / Escape | Ambos cierran sin borrar; el `.zip` y la fila siguen existiendo |
| Confirmar | `DELETE /api/v1/settings/backups/{filename}` real → **204**; lista refrescada y `.zip` eliminado del disco |
| Selector «Respaldo local» | Conserva la selección al borrar otro respaldo y la limpia (`value=""`) al borrar el seleccionado; la opción eliminada desaparece |
| Mensaje de éxito | `Respaldo eliminado: {filename}` en `role="status"` (`[data-testid="delete-backup-success"]`) |
| Error controlado UI | Archivo borrado externamente antes de confirmar → `DELETE` **404**, alerta traducida «El respaldo ya no existe.» |
| Errores API | Nombre inválido `no-es-un-respaldo.zip` y `.pre-restore-20260101-01.zip` → **422 `INVALID_BACKUP_NAME`**; inexistente válido `doclenz-backup-20990101-99.zip` → **404 `BACKUP_NOT_FOUND`** |
| RBAC `user` | `DELETE` → **403** y archivo intacto; UI sin pestaña Sistema ni botones de borrado |
| Origin/CSRF | Con cookie: `POST /backup` desde `Origin: http://127.0.0.1:8000` → **200** (`Access-Control-Allow-Origin` correcto); `DELETE` desde origen ajeno → **403 `ORIGIN_NOT_ALLOWED`** sin borrar; `DELETE` desde `:8000` → **204** y archivo eliminado |
| ES/EN, Claro/Oscuro, 360 | `1440x900` Claro ES, `1366x768` Oscuro EN, `360x800` Claro ES y `360x800` Oscuro EN con `overflow = 0` (página y diálogo) |
| Contraste destructivo | Texto de «Eliminar»: **4.83:1** (Claro) y **6.18:1** (Oscuro), ≥ 3:1 |
| 5xx / pageerror | 0 HTTP 5xx nuevo en `S106`; 0 `pageerror` |

Capturas: `IMP20-T03-tester-backup-settings-{1440x900-light-es,1366x768-dark-en,360x800-light-es,360x800-dark-en}.png` y `IMP20-T03-tester-backup-delete-dialog-{1440x900-light-es,360x800-dark-en}.png`.

### CA-02 — Producción local en `127.0.0.1:8000` sirviendo `frontend/dist`: **PASSED**

Uvicorn real en `127.0.0.1:8000` con `DOCLENZ_FRONTEND_DIST=<PROJECT_ROOT>/frontend/dist`, `DOCLENZ_APP_ROOT` en `tests/.tmp/imp20-prod-ca02-<uuid>` (aislado, eliminado), SQLite y almacenamiento aislados, secreto sintético y CORS `:8000`/`localhost:8000`.

| Verificación | Resultado observado |
|---|---|
| `/`, `/library`, `/login` (SPA) | **200** `text/html`; cuerpo idéntico byte a byte a `frontend/dist/index.html` real (`sha256 4e0db7c8…cac3`) |
| Assets | `assets/index-CyqKS09i.js` (**200**, `text/javascript; charset=utf-8`, 592 969 B) y `assets/index-CVmCDmhK.css` (**200**, `text/css; charset=utf-8`, 59 960 B), bytes idénticos a `dist`; `/favicon.svg` **200** `image/svg+xml` |
| API | `/api/v1/health` **200** JSON `{status:"ok",db_backend:"sqlite",llm_enabled:false}`; `/api/v1/inexistente` **404** JSON (no HTML) |
| Docs/OpenAPI | `/openapi.json` **200** JSON con `paths` y `/api/v1/settings/update/status`; `/docs` **200** HTML Swagger; `/redoc` **200**; ninguno interceptado por el fallback SPA |
| Traversal | `/../package.json`, `/%2e%2e/package.json`, `/assets/%2e%2e/%2e%2e/package.json`, `/%2e%2e/%2e%2e/VERSION`, `/..%2fpackage.json`, `/%5c..%5cpackage.json` y ruta profunda a `backend/pyproject.toml` → **404 JSON** sin fuga; `/%252e%252e/package.json` **404 JSON** sin fuga; `HEAD /` **200** vacío con `Content-Length` correcto |
| CORS | `Access-Control-Allow-Origin` + `Allow-Credentials: true` para `http://127.0.0.1:8000` y `http://localhost:8000` |
| CSRF con cookie | `PATCH /api/v1/auth/me/preferences` con `Origin` `:8000` → **200** y con `Origin` `localhost:8000` → **200**; origen ajeno → **403 `ORIGIN_NOT_ALLOWED`** |
| Mutaciones reales con cookie | `POST /api/v1/settings/backup` `:8000` → **200**; `DELETE` con origen ajeno → **403** sin borrar; `DELETE` con `:8000` → **204** |
| Navegador real | Login `admin` sintético en `http://127.0.0.1:8000` con la app completa; deep link `/library` carga el shell; `Configuración → Sistema` muestra `Versión actual: v1.0.0`; 0 `pageerror`, 0 HTTP 5xx |

Captura: `IMP20-T03-tester-prod-system-1440-light.png`.

### CA-03 — Generador real e instalador Windows: **PASSED**

Ejecución real: `uv run --project backend python tools/scripts/build-release.py --skip-build --output-dir <aislado>` para `1.0.0` y `--version 1.0.1 --skip-build --output-dir <aislado>`.

| Verificación | Resultado observado |
|---|---|
| Artefactos | `doclenz-update-v1.0.0.zip` (1 034 948 B), `doclenz-installer-v1.0.0.zip` (1 031 837 B), `doclenz-update-v1.0.1.zip` (1 034 945 B), `doclenz-installer-v1.0.1.zip` (1 031 834 B) |
| Manifiesto | Claves exactas `format_version=1`, `app="doclenz"`, `version`, `built_at` ISO UTC `Z`, `files[{path,sha256,size}]`; `114` entradas = `manifest.json` + `113` archivos; `2 063 820` B descomprimidos; SHA-256 y tamaño reales de cada entrada verificados; `manifest.json` no se auto-lista |
| `VERSION` empaquetado | `1.0.0\n` en el ZIP `1.0.0`; `1.0.1\n` en el ZIP `1.0.1` (sellado por `--version`) |
| Prohibidos / caché | 0 entradas prohibidas (`data/`, `.env`/`.env.*` salvo `.env.example`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `IMP/`, `IMP2/`, `*.db`, `*.sqlite*`), 0 `__pycache__`/`.pyc`; todo dentro de la lista blanca |
| Instalador | Exactamente `Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt` y `doclenz-update-v<VER>.zip`; payload idéntico byte a byte (SHA-256 `90a4c8d6…b58b` para 1.0.0 y `a9c82d60…ce17` para 1.0.1) |
| PowerShell | Parser de PowerShell: `PARSE_OK install-doclenz.ps1`, `PARSE_OK apply-update.ps1`; 0 `Invoke-Expression`/`iex` en scripts y `.bat` |
| Higiene del paquete | 0 rutas del host, 0 secretos en entradas de texto de ambos ZIP y en `tools/dist` |

Evidencia: `IMP20-T03-tester-ca03-release.json`.

### CA-04 — Inspeccionar + Aplicar actualización real sobre root aislado: **PASSED**

Root aislado `tests/.tmp/…/app-root` con: `VERSION` `1.0.0`; `backend/` copia completa actual (`alembic.ini`, `alembic/`, `pyproject.toml`, `uv.lock`); `frontend/dist/` real; `tools/dist/apply-update.ps1` e `Iniciar-DocLenz.bat`; `.env` sintético con `DOCLENZ_TEST_MARKER=…`; `data/centinela-sintetico.txt`; `data/documents/.backups/`; SQLite inicializada con `alembic upgrade head` + seed sintético y usuario/comprobante de prueba (`factura_pdf`) cargado. Servidor de producción aislado en `:8000` con `DOCLENZ_APP_ROOT` apuntando a ese root (nunca al repo real).

| Flujo | Resultado observado |
|---|---|
| Inspección `v1.0.1` | `POST /api/v1/settings/update/inspect` **200**; tarjeta `update-inspect-card` con `doclenz-update-v1.0.1.zip`, `v1.0.0 → v1.0.1`, `113 archivos`, `Integridad SHA-256 verificada`; `valid=true`, `sha256_verified=true`, `is_same_version=false`, `is_downgrade=false`; «Aplicar actualización» habilitado |
| Mismo ZIP `v1.0.0` | Inspección **200** `is_same_version=true`; aviso `update-same-version-warning` visible («misma versión»), sin aviso de downgrade |
| ZIP manipulado | Hash alterado en `backend/app/main.py` → **422 `UPDATE_HASH_MISMATCH`**; alerta UI traducida de SHA-256; sin tarjeta; botón Aplicar deshabilitado |
| ZIP con `data/` | → **422 `UPDATE_PROTECTED_PATH`**; alerta UI de rutas protegidas; `VERSION`, `.env`, centinela y staging sin cambios |
| ZIP con `.env` | → **422 `UPDATE_PROTECTED_PATH`**; alerta UI; `VERSION`, `.env`, centinela y staging sin cambios |
| Sin confirmación | `POST /api/v1/settings/update/apply` con `confirm=false` → **422 `UPDATE_CONFIRMATION_REQUIRED`**; sin cambios ni respaldo |
| Origen ajeno | `apply` con `confirm=true` desde origen ajeno → **403 `ORIGIN_NOT_ALLOWED`**; sin cambios |
| Confirmación | Diálogo `settings-update-confirm-dialog` (`role="dialog"`, `aria-modal="true"`, nombre «Confirmar actualización del sistema», foco dentro) con aviso de respaldo preventivo y conservación de comprobantes/usuarios/configuraciones; cancelar no aplica |
| Aplicación real | `apply` **200** `{status:"applied", previous_version:"1.0.0", target_version:"1.0.1", backup_created:true, restart_required:false}`; banner `Actualización aplicada. Nueva versión: v1.0.1.`; `Versión actual: v1.0.1` tras refetch y tras recarga completa; 360×800 Oscuro EN: `Current version: v1.0.1`, `overflow=0` |
| Disco | `VERSION` = `1.0.1`; `.env` idéntico (SHA-256 `deeff5e0…19e1`, marcador preservado); centinela de `data/` idéntico; respaldo preventivo `doclenz-backup-20261214-01.zip` en `data/documents/.backups/` (ZIP válido con `metadata.json`); `.update-staging` limpio; `.update-status.json` = `applied` |
| Datos preservados | `GET /api/v1/users`, `GET /api/v1/documents` y `GET /api/v1/documents/{id}` idénticos antes/después; `GET /api/v1/settings/update/status` = `{current_version:"1.0.1", update_supported:true, last_update_status:"applied"}` |
| RBAC `user` | `GET status`, `POST inspect`, `POST apply` → **403**; UI sin pestaña Sistema ni sección «Actualización del sistema», sin petición a `update/status` |
| Errores de página / servidor | Admin: 0 `pageerror`, 0 HTTP 5xx (4 console errors esperados por los 4xx reales de inspección); user: 0 `pageerror`, 0 HTTP 5xx |

Evidencia: `IMP20-T03-tester-ca04-update.json` y capturas `IMP20-T03-tester-update-{before,inspect-card,applied,applied-360x800-dark-en,user-no-section}-*.png`.

## 4. Gate E2E Human-Like y prueba dedicada

| Métrica | Valor |
|---|---|
| Escenarios de batería | **107 / 107 PASSED** (`106` escenarios `Sxx` + `S30`; incluye los 106 previos + `S106`) |
| Nodos pytest Gate | **108 / 108 PASSED** (`107` parametrizados + `test_e2e_screenshots`) |
| Duración Gate | `771.20 s` |
| Pruebas dedicadas producción/update | **3 / 3 PASSED** (`71.45 s`) |
| `pageerror` | **0** en Gate y 0 en pruebas dedicadas |
| HTTP 5xx | **0** en Gate y 0 en pruebas dedicadas |
| Capturas `docs/images` | 2 renovadas por Gate + 14 verificadas; **restauradas a HEAD** (30 archivos idénticos al baseline) |
| Muletas | 0 (`page.route`, `context.route`, mocks y overrides: 0) |
| Teardown | `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdirs `imp20-*` eliminados |

## 5. Suites, estáticos, contratos y auditorías

| Verificación | Resultado |
|---|---|
| Backend canónico (`tests/unit`, `integration`, `evals`) | **1071 passed, 3 skipped** (`457.61 s`) |
| Backend invertido (`tests/evals`, `integration`, `unit`) | **1071 passed, 3 skipped** (`445.76 s`) |
| Frontend (`pnpm --dir frontend test`) | **742 / 742** (90 archivos) |
| `ruff check backend/app tools/scripts tests/unit/test_imp20_*.py tests/integration/ingestion/test_imp20_*.py tests/e2e/test_imp20_production.py` | **0** (`All checks passed!`) |
| `mypy --strict backend/app tools/scripts` | **0** (99 archivos) |
| `pnpm --dir frontend typecheck` | **0** |
| `pnpm --dir frontend lint` | **0** |
| `pnpm --dir frontend build` | OK (warning preexistente de chunk > 500 kB) |
| `export-contracts.py --check` | **0 drift** («Contratos sincronizados y hashes válidos») |
| `tests/unit/test_contract_guard.py` | **4 / 4 passed** |
| `operationId` | **48** operaciones, **48** únicas (`delete_backup`, `get_update_status`, `inspect_update`, `apply_update` incluidas) |
| `uv audit` (backend) | **0** (75 resueltos, 74 paquetes sin vulnerabilidades) |
| `pnpm audit` (frontend) | **1 LOW** (`minimatch`, dev) heredado; deuda de `P-05b`, sin `G-10` |
| `check-hygiene.py` | **0 findings (P4 = 0)** |

## 6. Higiene, teardown y separación de activos

- `check-hygiene.py = 0` tras escribir este reporte y todas las evidencias.
- 0 listeners en `8000`/`5173`; 0 workdirs `imp20-*` remanentes en `tests/.tmp/`; ningún puerto auxiliar quedó abierto.
- `temporary/` **intacto** (47 archivos con hashes idénticos al baseline); sin `Remove-Item` sobre `temporary/`.
- `docs/images/` restaurado a baseline (30 archivos idénticos); `IMP/`, `IMP2/` sin cambios; `dist-releases/` no existe en el repo.
- Evidencias normalizadas sin rutas absolutas del host ni secretos; datos y respaldos 100 % sintéticos.
- Sin commit ni `git push`.

## 7. Observaciones

1. **Conteo backend real `1071` (no `1070`):** el Loop 1 de `IMP20-T01` añadió 1 prueba (`test_build_release_with_explicit_version_rewrites_packaged_version`); por eso las suites canónica e invertida dan `1071 passed, 3 skipped` en `152fe5f`. Queda registrado el número exacto observado.
2. **`pnpm audit` LOW (`minimatch`, dev):** preexistente y diferido a `P-05b` sin `G-10`; no es regresión de `IMP20`.
3. **`CA-04` en modo aplicado directo:** el servidor aislado usó `DOCLENZ_MANAGED_RESTART=0`, por lo que `apply` devolvió `status:"applied"` y la UI refrescó `Versión actual: v1.0.1` sin reinicio; la rama `restarting` + polling está cubierta por las pruebas de frontend del Designer.
4. **Console errors esperados:** en la UI de `CA-04` el navegador registró 4 errores de consola por respuestas reales `422` de inspección (ZIP manipulado, `data/`, `.env` y sin confirmación); 0 `pageerror` y 0 HTTP 5xx.

## 8. Dictamen

**`CONFORME`** — `CA-01`, `CA-02`, `CA-03` y `CA-04` **PASSED** en vivo con Playwright CLI real (0 muletas), Gate E2E **107/107 escenarios** (108 nodos pytest, 106 previos intactos + `S106`), 0 `pageerror`, 0 HTTP 5xx, pruebas dedicadas 3/3, backend **1071+1071** (3 skipped), frontend **742/742**, estáticos/contratos/auditorías en verde (salvo `pnpm audit` LOW dev heredado), higiene **0** y teardown completo. Sin commit ni push.

---

## 9. Re-verificación final (`3381cea`) — append-only

| Campo | Valor |
|---|---|
| **HEAD re-verificado** | `3381cea` (`fix(IMP20): harden release walk, manifest version check and restart confirmation`) sobre `152fe5f` |
| **Fecha** | `2026-12-14` |
| **Cambios verificados** | `M01` (scandir + rechazo symlinks/junctions/reparse), `L01` (`VERSION` obligatorio/coincidente y `files` no vacío), `L03` (sin `DOCLENZ_JWT_SECRET`), `L04` (instalador rechaza subcarpetas de repo de desarrollo), `L05` (UI solo declara `applied` si status confirma versión objetivo), `I02` (reverificación SHA-256 del payload en `apply-update.ps1`) |
| **Alcance de escritura** | `tests/e2e/battery.py` (`S106`, prefijo de capturas configurable), `tests/e2e/test_imp20_production.py` (pruebas L01/L03/L04/I02 y prefijo `IMP20-T03-final`), este reporte y evidencias `IMP20-T03-final-*` |
| **Dictamen final** | **`CONFORME`** |

> Sin commit ni `git push`. No se tocó producto, `temporary/`, `IMP/`, `IMP2/` ni `docs/images/` (restaurado tras el Gate). Datos 100 % sintéticos; workdirs aislados en `tests/.tmp/` eliminados al finalizar.

### 9.1 Gate E2E completo: **PASSED**

- **107 / 107 escenarios PASSED** (`S106` incluido) y **108 / 108 nodos pytest** (`108 passed in 775.56 s`), **0 `pageerror`**, **0 HTTP 5xx**.
- `S106` (`CA-01`) PASSED con capturas `IMP20-T03-final-backup-*`; teardown de la batería: `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir eliminado.
- Evidencias: `IMP20-T03-final-e2e-{results.json,results.txt,console.json,console.txt,green.txt}` y `IMP20-T03-final-gate-pytest.txt`.

### 9.2 Pruebas dedicadas producción/update: **PASSED** (`3 passed in 72.82 s`)

- **`:8000` sirviendo `frontend/dist` real:** `index.html` servido idéntico al real (`sha256 debe5b40…a723`); assets `assets/index-wXpOXjbp.js` (593 050 B, `text/javascript`) y `assets/index-CVmCDmhK.css` (59 960 B, `text/css`); SPA, API JSON/404, docs/OpenAPI, traversal sin fuga, CORS `:8000`/`localhost:8000`, CSRF con cookie (`200/204` permitidos, origen ajeno `403`), login admin real y `Versión actual: v1.0.0`; 0 `pageerror`/5xx.
- **ZIP v1.0.1 nuevo (con L01):** inspección **200** y tarjeta `v1.0.0 → v1.0.1`, **113 archivos**, `2 067 570` B, `sha256_verified=true`; `apply` real **200** `status="applied"`, `backup_created=true`; `VERSION` final `1.0.1`; `.env` y centinela idénticos; respaldo preventivo `doclenz-backup-20261214-01.zip`; `.update-staging` limpio; usuarios, documentos y comprobante intactos.
- **Manifiesto L01 — `VERSION` incoherente:** ZIP con `manifest.version="1.0.2"` y `VERSION` `1.0.1` → **422 `UPDATE_MANIFEST_INVALID`** en inspección UI, alerta de manifiesto, sin tarjeta, botón deshabilitado, sin cambios en `VERSION`/`.env`/centinela ni staging.
- **Manifiesto L01 — `files: []`:** ZIP solo con manifiesto vacío → **422 `UPDATE_MANIFEST_INVALID`** en inspección UI, mismas garantías de no-cambio.
- **CA-03 en `3381cea`:** generador real con `--skip-build` y `--version 1.0.1`; update `1.0.0` = `1 035 900` B y update `1.0.1` = `1 035 898` B; manifiesto/SHA-256/tamaños y payload del instalador idénticos; `PARSE_OK install-doclenz.ps1` y `PARSE_OK apply-update.ps1`; **0** `Invoke-Expression`; `DOCLENZ_JWT_SECRET`/`jwtSecret` ausentes (`L03`); `Test-DevelopmentFolderOrAncestor` presente (`L04`); `Assert-PayloadMatchesArchive` presente (`I02`); 0 rutas del host ni secretos en los ZIP.
- Evidencias: `IMP20-T03-final-ca02-production.json`, `IMP20-T03-final-ca03-release.json`, `IMP20-T03-final-ca04-update.json`, capturas `IMP20-T03-final-{prod-system,update-before,update-inspect-card,update-applied,update-applied-360x800-dark-en,update-user-no-section}*.png` y `IMP20-T03-final-production-pytest.txt`.

### 9.3 Suites, estáticos, contratos y auditorías

| Verificación | Resultado |
|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **1076 passed, 5 skipped** (`457.16 s`) |
| Backend invertido (`evals`, `integration`, `unit`) | **1076 passed, 5 skipped** (`460.81 s`) |
| Frontend (`pnpm --dir frontend test`) | **745 / 745** (91 archivos) |
| `ruff check` (backend/app, tools/scripts, tests IMP20 + e2e IMP20) | **0** (`All checks passed!`) |
| `mypy --strict backend/app tools/scripts` | **0** (99 archivos) |
| `tsc --noEmit` | **0** |
| `eslint src` | **0** |
| `pnpm --dir frontend build` | OK (warning preexistente chunk > 500 kB; asset `index-wXpOXjbp.js` 593.05 kB) |
| `export-contracts.py --check` | **0 drift** |
| `tests/unit/test_contract_guard.py` | **4 / 4 passed** |
| `operationId` | **48** operaciones, **48** únicas |
| `uv audit` (backend) | **0** (75 resueltos, 74 paquetes) |
| `pnpm audit` (frontend) | **1 LOW** (`minimatch`, dev) heredado de `P-05b`, sin `G-10` |
| `check-hygiene.py` | **0 findings (P4 = 0)** |

Los `5 skipped` de backend corresponden a los 2 skips reales documentados de symlinks locales sin privilegios en Windows (Loop 2 `M01`) más los 3 skips preexistentes de la suite. Frontend `745` incluye las 3 pruebas nuevas `L05` (`imp20-t02-loop2`).

### 9.4 Higiene y teardown final

- `port 8000/5173 listeners: 0`; 0 workdirs `imp20-*` remanentes en `tests/.tmp/`.
- `temporary/` **intacto**: **50 entradas** (47 archivos + 3 directorios) con hashes idénticos al baseline `IMP20-T03-final-teardown-baseline.txt`; nunca se ejecutó `Remove-Item` ni borrado sobre `temporary/`.
- `docs/images/` restaurado: **30 entradas** idénticas al baseline; evidencias históricas `IMP12`/`IMP13` restauradas a HEAD; `IMP/`/`IMP2/` sin cambios.
- `dist-releases/` no existe en el repo; `check-hygiene.py = 0 (P4 = 0)`.
- Evidencia de teardown: `IMP20-T03-final-teardown-final.txt`.

### 9.5 Dictamen final

**`CONFORME`** — `3381cea` mantiene `CA-01`..`CA-04` en verde en vivo, Gate **107/107 escenarios** (108 nodos), dedicadas producción/update **3/3**, manifiestos L01 inválidos rechazados con **422 `UPDATE_MANIFEST_INVALID`**, ZIP `v1.0.1` válido aceptado y aplicado, backend **1076+1076** (5 skipped), frontend **745/745**, estáticos/contratos/auditorías en verde (salvo `pnpm audit` LOW dev heredado), higiene **0** y teardown completo. Sin commit ni push.
