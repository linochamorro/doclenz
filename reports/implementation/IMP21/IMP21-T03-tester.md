# IMP21-T03 — Tester independiente: verificación en vivo `P-05-IMP21`

- **Bloque:** `P-05-IMP21` · **Tarea:** `IMP21-T03` · **Fecha:** `2026-12-15`
- **Rol:** Tester independiente (sesión hija, sin suplantación)
- **HEAD verificado:** `4014b69` (base `db64891`) · **Dictamen:** **`CONFORME`**
- **Alcance de escritura:** únicamente `tests/e2e/battery.py`, `tests/e2e/test_imp20_production.py`, este reporte y evidencias `reports/implementation/IMP21/evidence/IMP21-T03-tester-*`. No se tocó producto, `tests/frontend`, `tests/unit`, `tests/integration`, `STATE.md`, `docs/sdd`, `dist-releases`, `temporary`, `docs/images` (restaurado a HEAD) ni auditorías. Sin commit ni push (`G-12` cerrado).
- **Datos:** 100 % sintéticos; sin Docker ni LLM reales; sin `page.route`/mocks de API. Playwright real sobre Uvicorn + Vite (batería) y Uvicorn producción `:8000` (dedicadas).

## 1. Resultado por criterio de aceptación

| CA | Resultado | Evidencia principal |
|---|---|---|
| `CA-01` — `PATCH api/v1/auth/me` (backend, contratos, seguridad y sesión) | **CONFORME / PASSED** | `IMP21-T03-tester-results.json` (`S107`), `IMP21-T03-tester-static.txt` |
| `CA-02` — «Datos de la cuenta» en Configuración → Personal (UI, Topbar, ES/EN, Claro/Oscuro, 360) | **CONFORME / PASSED** | `IMP21-T03-tester-results.json` (`S107`), 4 capturas `IMP21-T03-tester-account-*.png` |
| `CA-03` — Versión `1.0.1` y actualización real `1.0.0 → 1.0.1` con paquetes reales | **CONFORME / PASSED** | `IMP21-T03-tester-imp21-ca03-real-update.json`, `IMP21-T03-tester-ca03-release.json`, capturas `IMP21-T03-tester-imp21-update-*.png` |

### 1.1 `CA-01` y `CA-02` en vivo — escenario nuevo `S107`

`tests/e2e/battery.py` añade `S107` (PASSED en Gate en `21.31 s`; recheck focal sobre el árbol final PASSED en `22.66 s`). Verifica con API y UI reales:

- **Estructura y precarga (admin y user):** al entrar en Configuración → Personal, «Datos de la cuenta» está **encima** de «Cambiar contraseña» (geometría `accountTop < passwordTop` y orden DOM), con labels visibles «Nombre visible», «Usuario», «Correo electrónico» y botón «Guardar datos»; campos precargados con los valores reales de cada usuario.
- **Validación cliente sin PATCH (admin y user):** nombre vacío, usuario corto, usuario con espacio y correo inválido muestran errores accesibles y no emiten ninguna petición `PATCH` (`patches_during_validation = 0` en 4 casos por usuario; validación EN «Display name is required.» observada sin PATCH).
- **Edición real:** `admin` cambia `display_name` a `Admin Perfil E2E`, `username` a `admin.imp21` y `email` a `admin.nuevo@doclenz.test` (con espacios recortados); `PATCH api/v1/auth/me` responde `200`; el Topbar muestra el nuevo nombre **al instante sin recargar**; persiste tras `reload`; borrar el correo con vacío devuelve `email = null` y persiste tras recargar. `user` edita `display_name` (`Usuario Perfil E2E`), `username` (`user.imp21`) y `email` (`user.imp21@doclenz.test`) con `200`, refresco inmediato del Topbar y persistencia tras recarga.
- **Conflictos en UI:** `user` intenta usuario `ADMIN` (variante de mayúsculas del admin existente) → `409 USERNAME_TAKEN` y mensaje «Ese nombre de usuario ya está en uso.»; con correo de admin en mayúsculas → `409 EMAIL_TAKEN` y mensaje «Ese correo electrónico ya está en uso.»; campos conservados y usuario sin cambios parciales.
- **Seguridad en vivo:** `PATCH` sin sesión → `401`; `user` envía `role: "admin"`, `is_active: false` y payload combinado con `display_name` → `422` y sigue `role=user`, `is_active=true`, sin cambios parciales; con cookie de sesión y sin `Origin` → `403 ORIGIN_NOT_ALLOWED`; con `Origin` ajeno → `403`; con `Origin` permitido (`http://127.0.0.1:8000`) → `200`; tras cambiar `username`, el token previo sigue sirviendo `GET api/v1/auth/me` y la sesión de navegador sigue válida; login con el username anterior falla `401` y con el nuevo funciona `200` (admin y user). La contraseña no se modificó; los usuarios sintéticos y sus valores originales se restauraron en `finally` (verificado `GET me` y `GET api/v1/users` idénticos al baseline, y login con credenciales originales).
- **ES/EN, Claro/Oscuro y 360 px:** 4 combinaciones (`1440x900` claro ES, `1440x900` oscuro EN, `360x800` claro ES, `360x800` oscuro EN) con `overflow = 0`, textos/labels/botón correctos en ambos idiomas y capturas `IMP21-T03-tester-account-{1440x900-light-es,1440x900-dark-en,360x800-light-es,360x800-dark-en}.png`.
- En S107 no hubo `pageerror` ni HTTP 5xx añadidos (solo 401/409 esperados de los rechazos y del arranque sin sesión).

### 1.2 `CA-03` — actualización real `1.0.0 → 1.0.1` con paquetes de `dist-releases/`

Se adaptó `tests/e2e/test_imp20_production.py` sin debilitar aserciones: la build por defecto ahora se espera `1.0.1` y la siguiente `1.0.2`; se añadió `test_imp21_ca03_real_release_update_100_to_101_8000`, que copia los ZIP reales a un workdir aislado bajo `tests/.tmp` (sin modificar los originales), sobre un root aislado con `VERSION` inicial `1.0.0`, backend/alembic/frontend dist/tools/apply-update/.env, centinela en `data/` y usuarios/comprobantes sintéticos.

| Paquete real (`dist-releases/`) | Bytes | SHA-256 real = esperado |
|---|---:|---|
| `doclenz-update-v1.0.1.zip` | `1 039 829` | `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e` |
| `doclenz-installer-v1.0.1.zip` | `1 037 470` | `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead` |

Verificado en ejecución real (`IMP21-T03-tester-imp21-ca03-real-update.json`):

- **Update ZIP:** `manifest.version = 1.0.1`, `VERSION` empaquetado `1.0.1\n`, `114` entradas = `manifest.json` + `113` archivos (`2 084 342` B), todos los SHA-256/tamaños del manifiesto coinciden, `0` entradas prohibidas, `auth` y `updater` incluidos.
- **Installer ZIP:** exactamente `4` entradas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`, `scripts/install-doclenz.ps1`), payload idéntico byte a byte al update (mismo SHA-256), `0` prohibidos, bootstrap de administrador y `uv 0.13.15` con SHA-256 pinneado presentes. Parser PowerShell: `PARSE_OK install-doclenz.ps1` y `PARSE_OK apply-update.ps1`.
- **UI de actualización:** inspección `v1.0.0 → v1.0.1` (`valid=true`, `sha256_verified=true`, `113 archivos`, sin avisos de misma versión/bajada); diálogo de confirmación con respaldo preventivo; aplicación real `POST api/v1/settings/update/apply` con `previous_version=1.0.0`, `target_version=1.0.1`, `backup_created=true`, `restart_required=false`; banner «Actualización aplicada. Nueva versión: v1.0.1.» y `VERSION` del root pasa a `1.0.1\n`; tras recarga la UI muestra «Versión actual: v1.0.1» y en 360 px oscuro EN «Current version: v1.0.1» con `overflow = 0`.
- **Integridad de datos:** `.env` y centinela `data/centinela-sintetico.txt` con bytes idénticos; usuarios (`GET api/v1/users`), documentos (`GET api/v1/documents`) y comprobante sintético (`GET api/v1/documents/{id}`) idénticos al baseline; respaldo preventivo `doclenz-backup-20261215-01.zip` válido (`metadata.json`, `testzip() = None`); `staging` limpio; `.update-status.json = applied`; `0 pageerror` y `0` HTTP 5xx; los ZIP originales de `dist-releases/` permanecen intactos.

También se reejecutaron las dedicadas completas (`4 passed in 118.62 s`):

- **Producción `:8000`:** sirve `frontend/dist` idéntico (`index.html` sha256 `658780f0d45de125472517dd14b60d51559c29c303cb3124701f4cae8033c39d`), `assets` reales JS/CSS, rutas SPA, API/OpenAPI/docs no interceptados, traversal sin fuga, CORS/CSRF; UI muestra «Versión actual: v1.0.1»; `0 pageerror`/`0` 5xx.
- **Builder/instalador:** build por defecto `1.0.1` (`114` entradas, `113` archivos) y siguiente `1.0.2`; installers de `4` entradas con payload idéntico; `0` prohibidos; parser PowerShell OK.
- **Actualización aislada `1.0.1 → 1.0.2`:** aplica real y deja `VERSION = 1.0.2`; conserva `.env`, centinela, usuarios y documentos; rechaza hash manipulado, rutas `data/`/`.env`, manifiesto incoherente/`files: []`, sin confirmación y origen ajeno; RBAC de `user` sin sección de sistema y `403` en status/inspect/apply; `0 pageerror`/`0` 5xx.

## 2. Gate E2E Human-Like (0 muletas)

```powershell
$env:DOCLENZ_E2E_EVIDENCE_DIR = 'reports/implementation/IMP21/evidence'
$env:DOCLENZ_E2E_EVIDENCE_STEM = 'IMP21-T03-tester'
$env:DOCLENZ_IMP21_EVIDENCE_PREFIX = 'IMP21-T03-tester'
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Valor real |
|---|---|
| Resultado pytest | **109 passed** en `857.22 s` (`0 failed`) |
| Escenarios de batería | **108 / 108 PASSED** (`0 FAILED`) + `S30` + `test_e2e_screenshots` = `109` nodos |
| `S107` (nuevo IMP21) | PASSED (`21.31 s`) |
| `pageerror` | **0** |
| HTTP 5xx | **0** en `184` eventos de red registrados |
| Capturas | `16 / 16` (`2` del visor renovadas y luego restauradas a HEAD; `14` preexistentes verificadas) |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |
| Muletas | `0` mocks / overrides / rutas que sustituyan APIs. Se mantiene el `page.route` preexistente de `S88` solo para el asset estático `login-hero.png` (fallback del hero, no intercepta API) |
| `temporary/` | ausente antes y después del Gate |

Evidencias: `IMP21-T03-tester-gate-pytest.txt`, `IMP21-T03-tester-results.{json,txt}`, `IMP21-T03-tester-console.{json,txt}`, `IMP21-T03-tester-green.txt`.

## 3. Suites, estáticos, contratos y auditorías

| Comprobación | Resultado real | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **1121 passed, 5 skipped** (`613.94 s`) | `IMP21-T03-tester-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **1121 passed, 5 skipped** (`527.63 s`) | `IMP21-T03-tester-backend.txt` |
| Frontend completo (`pnpm test`) | **92 archivos / 771 passed** (`124.30 s`) | `IMP21-T03-tester-frontend-tests.txt` |
| `ruff check .` (cwd `backend`) | **0** (`All checks passed!`) | `IMP21-T03-tester-static.txt` |
| `mypy --strict backend/app tools/scripts` | **0** en `99` archivos | `IMP21-T03-tester-static.txt` |
| `tsc --noEmit` (`pnpm typecheck`) | **0** | `IMP21-T03-tester-static.txt` |
| `eslint src` (`pnpm lint`) | **0** | `IMP21-T03-tester-static.txt` |
| `pnpm build` (`tsc` + `vite build`) | **OK** (solo warning preexistente de chunk > 500 kB) | `IMP21-T03-tester-build.txt` |
| `uv lock --check` | **0** (`76` paquetes) | `IMP21-T03-tester-static.txt` |
| `uv audit --project backend` | **0** vulnerabilidades (`75` paquetes) | `IMP21-T03-tester-static.txt` |
| `pnpm --dir frontend audit` | **0** vulnerabilidades | `IMP21-T03-tester-static.txt` |
| `export-contracts.py --check` | **0 drift** | `IMP21-T03-tester-static.txt` |
| Guardia de contrato | **4/4 passed** | `IMP21-T03-tester-static.txt` |
| `operationId` únicos | **49/49** (`update_me` en `PATCH api/v1/auth/me`; `ProfileUpdate` `additionalProperties=false`) | `IMP21-T03-tester-static.txt` |
| Focal guardia + contratos IMP20/IMP21 + perfil | **105 passed** | `IMP21-T03-tester-static.txt` |

Nota de alcance: `ruff` canónico del backend y de `tools/scripts` está en `0`. Los archivos legados de `tests/e2e` fuera del ámbito de `backend` conservan deuda preexistente de lint (no introducida por `S107`; los dos hallazgos propios detectados se corrigieron: cierre de closure en `B023` y `.encode()` en `UP012`). Auditoría independiente de `IMP21`: `READY_WITH_CONCERNS` con `0 CRITICAL / 0 HIGH / 0 MEDIUM` (no bloqueante; sin `G-10`).

## 4. Ajustes del arnés (sin debilitar garantías)

- `tests/e2e/test_imp20_production.py`: expectativas de versión actualizadas a la build por defecto `1.0.1` y siguiente `1.0.2`; nuevo test real `1.0.0 → 1.0.1` con los paquetes de `dist-releases/`; `VERSION` del root aislado escrita con `write_bytes` (LF exacto, sin traducción CRLF de Windows); se mantuvieron todas las aserciones de producción, inspección, rechazos, CSRF, RBAC e integridad.
- `tests/e2e/battery.py`: nuevo escenario `S107` con restauración en `finally` de ambos usuarios sintéticos (username/display/email), espera explícita del refresco del Topbar tras recarga (sin debilitar la aserción) y sin tocar otros escenarios.
- Ningún fallo fue defecto de producto. No se requirió loop de producto ni `G-10`.

## 5. Higiene, teardown y evidencias

- `check-hygiene.py`: **0 findings (`P4 = 0`)**, verificado tras las últimas escrituras de evidencia/reporte.
- `temporary/`: **ausente** (`Test-Path temporary == False`), no recreado en ningún momento (`G-11`).
- `tests/.tmp/`: **eliminado** al cierre (workdirs de suites, Gate, dedicadas y recheck focal eliminados).
- `docs/images/`: `16` PNG `imp-*` restaurados a HEAD (0 modificaciones pendientes). Evidencias históricas `IMP12`/`IMP13` restauradas a HEAD tras el Gate; salidas legadas ajenas al prefijo `IMP21-T03-tester-*` retiradas de `reports/implementation/IMP21/evidence/`.
- `dist-releases/`: `4` ZIP presentes; `doclenz-update-v1.0.1.zip` y `doclenz-installer-v1.0.1.zip` intactos (mismos tamaños/SHA-256) y fuera de `git status`.
- `0` listeners en `8000`/`5173`; `HEAD` sigue en `4014b69`; **0 push**.
- Evidencias normalizadas en `reports/implementation/IMP21/evidence/`:
  - Gate: `IMP21-T03-tester-gate-pytest.txt`, `IMP21-T03-tester-results.{json,txt}`, `IMP21-T03-tester-console.{json,txt}`, `IMP21-T03-tester-green.txt`, `IMP21-T03-tester-account-*.png` (4).
  - Producción/actualización: `IMP21-T03-tester-ca0{2,3,4}-*.json`, `IMP21-T03-tester-imp21-ca03-real-update.json`, capturas `IMP21-T03-tester-{prod-system,update-*,imp21-update-*}*.png`.
  - Suites/estáticos: `IMP21-T03-tester-backend.txt`, `IMP21-T03-tester-frontend-tests.txt`, `IMP21-T03-tester-static.txt`, `IMP21-T03-tester-build.txt`, `IMP21-T03-tester-summary.txt`.

## 6. Dictamen

**`CONFORME`** — `P-05-IMP21` sobre HEAD `4014b69` (base `db64891`) cumple `CA-01`, `CA-02` y `CA-03` en verificación independiente con Playwright CLI real y 0 muletas: backend canónico/invertido **1121+1121** (`5 skipped`), frontend **771/771** (`92` archivos), Gate E2E **108/108 escenarios** (`109` nodos, `0 pageerror`, `0` HTTP 5xx, teardown `0` listeners), producción/actualización **4/4** (incluida la actualización real **`1.0.0 → 1.0.1`** con los ZIP de `dist-releases/` de SHA-256 esperados), estáticos/contratos/auditorías en verde (`49/49 operationId`, guardia `4/4`, `0 drift`, `uv/pnpm audit 0`), higiene **0** (`P4=0`) y cierre limpio sin `temporary/` ni `tests/.tmp/`, sin commit ni push. **0 defectos de producto; 0 bloqueos.**


## 7. Loop mínimo de cierre `L01` (append-only, 2026-12-16)

**Motivo:** hallazgo `L01` LOW del Auditor: la prueba E2E de actualización real `1.0.0 → 1.0.1` dependía de que existieran los ZIP en `dist-releases/` (ignorado por Git) y fallaría en un clon limpio/CI sin empaquetar antes. **Sin cambios de producto**; solo `tests/e2e/test_imp20_production.py`, este reporte y evidencias `IMP21-T03-loop-L01-*`.

### 7.1 Cambio E2E (`tests/e2e/test_imp20_production.py`)

- Nuevo helper `_resolve_imp21_release_packages(workdir)`:
  - Si `dist-releases/doclenz-update-v1.0.1.zip` y `dist-releases/doclenz-installer-v1.0.1.zip` existen, los copia al workdir aislado, exige los bytes/SHA-256 reales esperados (`1 039 829` B / `a53acfec…341e` y `1 037 470` B / `8ccd4358…4ead`) y verifica al final que los originales no cambiaron.
  - Si faltan (clon limpio/CI) o se fuerza con `DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1`, ejecuta `build-release.py --skip-build --version 1.0.1 --output-dir <workdir>/generated-releases` y usa esos equivalentes aislados. Comprueba que las rutas generadas quedan bajo el workdir (nunca en `dist-releases/` del repo) y valida manifiesto `1.0.1`, `VERSION` empaquetado `1.0.1\n`, SHA-256/tamaños, `0` entradas prohibidas, `4` entradas exactas del installer, payload idéntico y parser PowerShell antes de aplicar.
  - El test nunca escribe en `dist-releases/` del repo.
- Se mantienen intactas todas las aserciones de aplicación real `1.0.0 → 1.0.1`: inspección UI `v1.0.0 → v1.0.1`, aplicación real, `VERSION` final `1.0.1`, UI «Versión actual: v1.0.1» tras recarga, 360 px EN oscuro, preservación de `.env`, centinela, usuarios y documentos, respaldo preventivo y `staging` limpio.

### 7.2 Reejecución completa de `tests/e2e/test_imp20_production.py`

| Rama ejecutada | Resultado | Evidencia |
|---|---|---|
| ZIP reales de `dist-releases/` | **4 passed** en `106.17 s` | `IMP21-T03-loop-L01-production.txt`, `IMP21-T03-loop-L01-real-update.json` |
| Sin `dist-releases/` forzada (`DOCLENZ_IMP21_FORCE_NO_DIST_RELEASES=1`) | **4 passed** en `106.57 s` | `IMP21-T03-loop-L01-nodist.txt`, `IMP21-T03-loop-L01-nodist-imp21-ca03-real-update.json` |

- **Rama real:** `package_source = dist-releases`, update `1039829` B SHA-256 `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e`, installer `1037470` B SHA-256 `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead`; `VERSION` final `1.0.1`; `.env`, centinela, usuarios y documentos preservados; respaldo preventivo y `staging` limpio; `0 pageerror`/`0` 5xx.
- **Rama sin `dist-releases/`:** `package_source = generated-forced-absence`, `forced_absence = true`, `generated_in_workdir = true`, `repo_dist_releases_untouched = true`; update generado `1039828` B SHA-256 `fa9ecfa7b34beaeb074b7f1520e031ad40456b8e9c340441d2fa53ff9974568c`, installer generado `1037468` B con payload idéntico, `4` entradas, `0` prohibidos, manifiesto `1.0.1`; aplicación real deja `VERSION = 1.0.1`, preserva `.env`, centinela, usuarios y documentos, crea respaldo preventivo `doclenz-backup-20261216-01.zip` y deja `staging` limpio; `0 pageerror`/`0` 5xx. Los ZIP reales de `dist-releases/` permanecen intactos con los SHA-256 esperados.
- Evidencias adicionales de la rama forzada: `IMP21-T03-loop-L01-nodist-ca0{2,3,4}-*.json` y capturas `IMP21-T03-loop-L01-nodist-*`; resumen `IMP21-T03-loop-L01-summary.txt`.

### 7.3 Higiene y dictamen del loop

- `check-hygiene.py`: **0 findings (`P4 = 0`)**, sin falsos positivos por variables JS en `battery.py`.
- `tests/.tmp/`: **ausente** al cierre; `temporary/`: **ausente**; `docs/images/` y `dist-releases/` intactos y fuera de cambios; `0` listeners; sin commit ni push; `HEAD = 4014b69`.
- **Dictamen del loop:** **`CONFORME`** — `L01` mitigado; la prueba E2E de actualización real es autosuficiente y pasa **4/4** tanto con los ZIP reales como en la rama sin `dist-releases/`. Sin defectos de producto ni bloqueos.
