# P05BP-T02 — Tester independiente: verificación integral de `P-05b-prep` sobre `5829c97`

| Campo | Valor |
|---|---|
| **Proyecto** | DocLenz |
| **Paquete** | `P-05b-prep` (`docs/sdd/packages/P-05b-prep-cleanup-hardening-v1-rc.md`) |
| **Tarea** | `P05BP-T02` — parte Tester independiente |
| **HEAD verificado** | `5829c97` (`chore(P05BP-T01): cleanup G-11, pin uv, close IMP19 debt and document v1.0.0`) |
| **Base** | `874d130` |
| **Fecha** | `2026-12-15` |
| **Alcance de escritura** | Este reporte y `reports/implementation/P05b-prep/evidence/P05BP-T02-*` (no se editó producto, tests ni `tests/e2e/`) |
| **Dictamen** | **`CONFORME`** (`0` defectos de producto; suites, estáticos, contratos, auditorías, Gate E2E 107/107 y producción/actualización 3/3 en verde) |

> Datos 100 % sintéticos. Playwright CLI real con Chromium `msedge` headless; 0 mocks y 0 sustituciones de API. Workdirs aislados en `tests/.tmp/` (eliminados al cierre); `temporary/` no existió en ningún momento (`G-11`). `G-12` respetado: sin remoto, sin push y sin commit. Evidence normalizada sin rutas del host ni secretos; `%TEMP%` no se usó para evidencias.

---

## 1. Estado de partida

| Comprobación | Resultado observado |
|---|---|
| `git rev-parse HEAD` / `HEAD~1` | `5829c97` / `874d130` |
| `Test-Path temporary` | `False` |
| `Test-Path tests/.tmp` | `False` |
| `docs/images/` | `16` PNG `imp-*` (`imp-01`..`imp-08` claro/oscuro), `0` obsoletos; agregado SHA-256 `2216666c…f5eb5` |
| `git status` | Sin cambios de producto ni tracked; solo `.pi/` preexistente como no versionado |
| Escenarios de la batería | `106` escenarios `S00`..`S106` + `S30` + `test_e2e_screenshots` = `108` nodos pytest (`107` escenarios de batería) |

## 2. Suites, estáticos, contratos y auditorías

| Verificación | Resultado real |
|---|---|
| Backend canónico (`tests/unit tests/integration tests/evals -q`, `PYTHONPATH=backend`) | **1080 passed, 5 skipped** (`561.17 s`) — 5 skipped = 3 preexistentes + 2 symlinks locales |
| Backend invertido (`tests/evals tests/integration tests/unit -q`, `PYTHONPATH=backend`) | **1080 passed, 5 skipped** (`519.39 s`) |
| Frontend (`pnpm --dir frontend test`) | **755 passed / 91 archivos** (`104.58 s`) |
| Frontend focalizado L01/L04 (`imp19-t02-import-stream`, `imp19-t02-import-progress`, `imp8-t01-workflow`) | **31 passed / 3 archivos** |
| Backend L02 (`tests/integration/ingestion/test_imp19_import_folder_stream.py`) | **10 passed** (incluye 401, 403 Origin ajeno y 503 storage no disponible antes de abrir stream) |
| `ruff check .` (en `backend/`) | **0** (`All checks passed!`) |
| `mypy --strict backend/app tools/scripts` | **0** (`99` archivos) |
| `pnpm --dir frontend run typecheck` (`tsc --noEmit`) | **0** |
| `pnpm --dir frontend run lint` (`eslint src`) | **0** |
| `pnpm --dir frontend run build` | **OK** (`tsc` + `vite build`; `assets/index-DDRCc7y3.js` 593.87 kB, warning preexistente de chunk > 500 kB) |
| Contratos (`export-contracts.py --check`) | **0 drift** («Contratos sincronizados y hashes válidos») |
| Guardia de contratos (`tests/unit/test_contract_guard.py`) | **4 / 4 passed** |
| `operationId` OpenAPI | **48** operaciones, **48** únicas, **0** duplicadas |
| `uv audit --project backend` | **0** vulnerabilidades (`75` paquetes; `76` resueltos) |
| `pnpm --dir frontend audit` | **0** vulnerabilidades (remediado `minimatch`) |
| `check-hygiene.py` | **0 findings (P4 = 0)** antes y después de escribir este reporte |

Evidencias: `P05BP-T02-{backend-canonical,backend-inverted,frontend-tests,frontend-l01-l04,l02-stream-tests,ruff,mypy,tsc,eslint,build,contracts-check,contract-guard,operationids,uv-audit,pnpm-audit}.txt`.

## 3. Gate E2E Human-Like (`P05BP-T02-*`)

Ejecutado con el árbol limpio (sin `temporary/` ni `tests/.tmp/` al arrancar):

```powershell
$env:DOCLENZ_E2E_EVIDENCE_DIR = 'reports/implementation/P05b-prep/evidence'
$env:DOCLENZ_E2E_EVIDENCE_STEM = 'P05BP-T02'
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Valor real |
|---|---|
| Resultado pytest | **108 passed** en `973.36 s` (`0 failed`) |
| Escenarios de batería | **107 / 107 PASSED** (`106` `Sxx` + `S30`; `107` `PASSED`, `0` `FAILED`) |
| `test_e2e_screenshots` | PASSED (`16` capturas; solo `imp-05-viewer-receipt-items-{light,dark}.png` renovadas y luego restauradas a HEAD) |
| `pageerror` | **0** (`results.json` y `console.json`) |
| HTTP 5xx | **0** en `172` eventos de red registrados |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |
| Sin `temporary/` | El arnés usa exclusivamente `tests/.tmp/e2e-*`; `Test-Path temporary == False` antes y después |
| Muletas | 0 mocks / 0 overrides / 0 `context.route` / 0 rutas que sustituyan APIs. Nota: el escenario preexistente `S88` aborta el asset estático `login-hero.png` con `page.route` para verificar el fallback real del hero (no intercepta API ni datos) |

Evidencias: `P05BP-T02-gate-pytest.txt`, `P05BP-T02-results.{json,txt}`, `P05BP-T02-console.{json,txt}`, `P05BP-T02-green.txt`, `P05BP-T02-gate-summary.txt`.

## 4. Producción `:8000` y actualización (dedicadas IMP20)

```powershell
$env:DOCLENZ_IMP20_EVIDENCE_DIR = 'reports/implementation/P05b-prep/evidence'
$env:DOCLENZ_IMP20_EVIDENCE_PREFIX = 'P05BP-T02'
uv run --project backend python -m pytest -c backend/pyproject.toml tests/e2e/test_imp20_production.py -q
```

**3 passed en `99.43 s`**:

| Prueba | Resultado observado |
|---|---|
| `ca02` — producción `:8000` sirviendo `frontend/dist` | `index.html` servido idéntico al `dist` real; `2` assets JS/CSS correctos; SPA `/`, `/library`, `/login`; API/OpenAPI/docs no interceptados; traversal sin fuga; CORS `:8000`/`localhost:8000`; CSRF con cookie (`200/204` permitidos y `403` origen ajeno); `0 pageerror`, `0 HTTP 5xx` |
| `ca03` — release builder e instalador | Parse OK de `install-doclenz.ps1` y `apply-update.ps1`; update `1.0.0` = `114` entradas (`113` archivos + manifiesto), `1 037 324 B`, `VERSION=1.0.0\n`; installer `4` entradas exactas con payload idéntico; `0` prohibidos, `0` `__pycache__` |
| `ca04` — inspección y aplicación sobre root aislado | `v1.0.0 → v1.0.1` aplicado real; `VERSION` final `1.0.1`; `.env`, centinela, usuarios y documentos preservados; respaldo preventivo `doclenz-backup-20261215-01.zip`; staging limpio; manifiestos L01 inválidos (`version` incoherente y `files: []`) rechazados; `0 pageerror` admin/user y `0 HTTP 5xx` (`6` console errors esperados por 4xx reales) |

Evidencias: `P05BP-T02-production-pytest.txt`, `P05BP-T02-ca0{2,3,4}-*.json`, `P05BP-T02-production-summary.txt`, capturas `P05BP-T02-{prod-system,update-before,update-inspect-card,update-applied,update-applied-360x800-dark-en,update-user-no-section}*.png`.

## 5. Comprobaciones específicas de `P-05b-prep`

### 5.1 `tools/dist/install-doclenz.ps1` y asset oficial de `uv`

- Parser PowerShell: `PARSE_OK install-doclenz.ps1`, `PARSE_ERRORS=0`.
- URL fijada: `https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip` (sin `/latest/`).
- SHA-256 esperado fijado: `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c`.
- Orden verificado en script: `Invoke-WebRequest` → `Get-Sha256Hex` → comparación (`if ($actualUvSha256 -ne $uvExpectedSha256)` lanza error) → `Expand-Archive` → limpieza garantizada del ZIP en `finally`; sin `Invoke-Expression`/`iex`; reutiliza `tools/uv/uv.exe` local si existe.
- **Descarga real del asset oficial** (temporal en `tests/.tmp`, eliminado): `16 060 919` B, SHA-256 real calculado `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c` → **coincide exactamente** con el pin. No se instaló `uv` ni se modificó el repo.

Evidencia: `P05BP-T02-install-script.txt`.

### 5.2 `Generar-Release.bat` y paquetes generados (aislados)

- `tools/dist/Generar-Release.bat` presente; resuelve la raíz con `%~dp0..\..`, lee la versión de `VERSION`, ejecuta `uv run --project backend python tools/scripts/build-release.py --version "%VER%"`, abre `dist-releases` con `explorer.exe`; sin `Invoke-Expression` ni rutas del host.
- Ejecución real: `build-release.py --skip-build --version 1.0.0 --output-dir tests/.tmp/...` (aislado; sin `dist-releases/` en el repo).
- `doclenz-update-v1.0.0.zip`: `1 037 324 B`, `114` entradas = `manifest.json` + `113` archivos, claves de manifiesto `app/built_at/files/format_version/version` (`format_version=1`, `app=doclenz`, `version=1.0.0`), `VERSION` empaquetado `1.0.0\n`, `0` desajustes SHA-256/tamaño, `0` entradas prohibidas, `0` fuera de lista blanca.
- `doclenz-installer-v1.0.0.zip`: `1 034 544 B`, exactamente `4` entradas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, payload update), payload idéntico byte a byte (SHA-256 `7490b411…5da6`), `0` prohibidos.
- `Generar-Release.bat` **no aparece** en ninguno de los dos ZIP (`False` en ambos).

Evidencias: `P05BP-T02-release-artifacts.json` y `P05BP-T02-ca03-release.json`.

### 5.3 `README.md` y `LICENSE`

- Script de verificación: `33` enlaces totales (`28` relativos, `5` externos), **0 enlaces relativos rotos**, **0 anclas rotas**, `16` imágenes únicas referenciadas (todas `imp-*` existentes), `0` PNG obsoletos referenciados.
- Términos retirados (case-insensitive): `proveedor llm` = 0, `consulta` = 0, `perfil` = 0, `perfiles` = 0; 0 caracteres de control.
- Coherencia con producción `:8000` (`6` menciones), `Instalar-DocLenz.bat` (`4`), `Generar-Release.bat` (`2`), «Actualización del sistema» (`1`), `0.13.15` (`1`), `LICENSE`/MIT.
- `LICENSE` MIT con `Copyright (c) 2026 Lino Chamorro`.

Evidencia: `P05BP-T02-readme-links.txt`.

### 5.4 Deuda LOW `L01`–`L04`

- **L01/L04:** cubiertos por suite frontend completa **755/755** y focalizada **31/31** (`imp19-t02-import-stream`, `imp19-t02-import-progress`, `imp8-t01-workflow`), incluyendo 502 `IMPORT_STREAM_INVALID` sin re-POST, fallback solo 404/405, 2xx JSON sin re-POST y parada temprana que conserva avance parcial con copy ES/EN.
- **L02:** cubierto por backend `10/10` en `test_imp19_import_folder_stream.py` (401, 403 Origin ajeno, 503 storage antes de abrir stream) y por la suite backend completa `1080 passed`.

## 6. Higiene, teardown y limpieza final

- `temporary/`: **no existe** (`Test-Path temporary == False`), no se recreó durante suites, Gate ni dedicadas (`G-11`).
- `tests/.tmp/`: eliminado al terminar (workdirs de suites, Gate y dedicadas eliminados).
- `docs/images/`: restaurado a HEAD tras el Gate; `16` archivos `imp-*`, agregado SHA-256 idéntico al baseline.
- Evidencias históricas `IMP12`/`IMP13` tocadas por escenarios preexistentes: restauradas a HEAD; salidas legadas no `P05BP-T02-*` del Gate eliminadas de `P05b-prep/evidence`.
- `dist-releases/`: no existe en el repo.
- Listeners `8000`/`5173`: **0**.
- `check-hygiene.py`: **0 findings (P4 = 0)**.
- Sin commit, sin `git push`, sin remoto; sin Docker ni LLM reales.

## 7. Dictamen

**`CONFORME`** — `P-05b-prep` sobre `5829c97` (base `874d130`) cumple: estado de partida limpio, backend **1080+1080** (5 skipped), frontend **755/755**, estáticos/contratos/auditorías en verde (`uv audit 0`, `pnpm audit 0`, `48/48 operationId`), Gate E2E **107/107 escenarios** (`108` nodos, `0 pageerror`, `0 HTTP 5xx`, teardown 0 listeners y sin `temporary/`), producción `:8000`/actualización **3/3**, instalador fijado a `uv 0.13.15` con SHA-256 real verificado, `Generar-Release.bat` excluido de ambos ZIP, README/licencia válidos, higiene **0** y limpieza final completa.

---

## 8. Re-verificación final acotada sobre `ac2c8b0` (append-only)

| Campo | Valor |
|---|---|
| **HEAD re-verificado** | `ac2c8b0` (delta `5829c97..ac2c8b0`) |
| **Fecha** | `2026-12-15` |
| **Alcance de escritura** | Solo esta sección y evidencias `reports/implementation/P05b-prep/evidence/P05BP-T02-final2-*` |
| **Delta real** | `README.md`, `tools/dist/README-INSTALACION.txt`, `tools/dist/install-doclenz.ps1`, `tests/unit/test_imp20_build_release.py`, reporte/evidencias Developer. **0 cambios** en `backend/app` ni `frontend/src` (el runtime mantiene la evidencia del Gate 107/107 y suites 1080+1080 / 755 sobre `5829c97`) |
| **Dictamen** | **`CONFORME`** |

### 8.1 Instalador y parser

- `install-doclenz.ps1` revisado sobre el delta:
  - Bootstrap: `& $venvPython -m app.modules.auth.bootstrap` tras `alembic upgrade head` (dentro de `Push-Location $backendDir`) y antes de `Iniciar-DocLenz.bat`/`New-DocLenzShortcut`; bucle `$attempt -le 3` y error final si los 3 intentos fallan. No se pasan ni almacenan contraseñas en variables/parámetros/logs (`bootstrap` interactivo usa `getpass`).
  - `uv`: elimina `tools/uv` si existe (`Remove-Item -LiteralPath $uvDir -Recurse -Force`), lo recrea y **siempre** descarga `https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip`; verifica SHA-256 oficial `acd56d3a…b5c6c` con `Get-Sha256Hex` y lanza error si difiere; solo entonces `Expand-Archive`; `finally` borra siempre el ZIP. Sin `/latest/`, sin `Get-Command`, sin `Invoke-Expression`/`iex`; ya no hay reutilización ciega de `uv.exe`.
- Parser PowerShell: `PARSE_OK install-doclenz.ps1`, `PARSE_OK apply-update.ps1` (`0` errores).
- Focal: `test_imp20_build_release.py` + `test_imp20_contracts.py` + `test_contract_guard.py` → **21 passed, 2 skipped** (`7.10 s`).
- `export-contracts.py --check`: **0 drift** («Contratos sincronizados y hashes válidos»).

Evidencias: `P05BP-T02-final2-install-parser.txt`, `P05BP-T02-final2-focal-tests.txt`, `P05BP-T02-final2-contracts-check.txt`.

### 8.2 Paquetes finales en `dist-releases/`

Verificación independiente de los ZIP ya generados en `dist-releases/`:

| Artefacto | Resultado |
|---|---|
| `doclenz-update-v1.0.0.zip` | `1 037 324 B`, SHA-256 `778addcb…5bb77`; manifiesto con claves exactas `format_version=1`, `app=doclenz`, `version=1.0.0`, `built_at` ISO UTC válido; `114` entradas = `manifest.json` + `113` archivos (`2 072 125 B` descomprimidos); `0` desajustes SHA-256/tamaño; `0` duplicados; `0` prohibidos; `0` fuera de lista blanca; `VERSION` = `1.0.0\n`; **sin `Generar-Release.bat`** |
| `doclenz-installer-v1.0.0.zip` | `1 034 937 B`, SHA-256 `e53ebc66…b1260`; exactamente `4` entradas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, payload update); payload idéntico byte a byte (`sha256 778addcb…5bb77`); `0` prohibidos; sin `Generar-Release.bat`; `scripts/install-doclenz.ps1` empaquetado **idéntico** al del repo y contiene bootstrap (tras migraciones, antes de accesos directos, 3 intentos), pin `uv 0.13.15` + SHA-256, borrado/recreación de `tools/uv`, hash antes de `Expand-Archive` y sin `/latest/`; `README-INSTALACION.txt` documenta administrador inicial y 3 intentos |
| `README.md` | `33` enlaces (`28` relativos, `5` externos), **0 enlaces/anclas rotos**, `16` imágenes `imp-*` existentes y `0` obsoletas; términos retirados en `0`; documenta administrador inicial (usuario, nombre visible, email opcional, 12 caracteres dos veces, hasta 3 intentos, «ya puedes iniciar sesión con el administrador inicial que creaste»); no dice «reutiliza `tools/uv/uv.exe`» |
| `dist-releases/` en Git | Ignorado por `.gitignore`; `git status --porcelain dist-releases` = `0` líneas |

Evidencias: `P05BP-T02-final2-packages.txt`, `P05BP-T02-final2-readme.txt`, `P05BP-T02-final2-readme-admin.txt`.

### 8.3 Dedicada producción/actualización

`DOCLENZ_IMP20_EVIDENCE_PREFIX=P05BP-T02-final2 uv run --project backend python -m pytest -c backend/pyproject.toml tests/e2e/test_imp20_production.py -q` → **3 passed en `75.27 s`**:

- `ca02`: producción `:8000` sirviendo `frontend/dist` real; `index_matches_real_dist=True`, `2` assets; `0 pageerror`, `0 HTTP 5xx`.
- `ca03`: builder/instalador actualizados: update `114` entradas (`113` archivos), installer `4` entradas, `0` prohibidos, parser PowerShell OK.
- `ca04`: actualización real aislada `1.0.0 → 1.0.1`, usuarios/documentos/`.env`/centinela preservados, manifiestos L01 inválidos rechazados; `0 pageerror` admin/user y `0 HTTP 5xx`.

Evidencias: `P05BP-T02-final2-production-pytest.txt`, `P05BP-T02-final2-ca0{2,3,4}-*.json`, `P05BP-T02-final2-production-summary.txt` y capturas `P05BP-T02-final2-{prod-system,update-*}*.png`.

### 8.4 Cierre de limpieza

- `temporary/`: ausente (`Test-Path temporary == False`).
- `tests/.tmp/`: eliminado al terminar (`Test-Path tests/.tmp == False`).
- `docs/images/`: `16` PNG `imp-*`, agregado SHA-256 `2216666c…f5eb5` idéntico al baseline; sin cambios tracked.
- Listeners `8000`/`5173`: **0**.
- `check-hygiene.py`: verificado en cierre (`P05BP-T02-final2-hygiene.txt`).
- Sin commit ni push; `dist-releases/` permanece generado e ignorado por Git (no aparece en `git status`).

### 8.5 Dictamen final acotado

**`CONFORME`** — `ac2c8b0` mantiene el runtime de `5829c97` y endurece correctamente el instalador (bootstrap del administrador inicial con hasta 3 intentos tras migraciones y antes de lanzador/accesos directos, sin almacenar contraseñas; `uv` siempre recreado y verificado por SHA-256 antes de extraer). Focal **21 passed (2 skipped)**, parser PowerShell OK, contratos 0 drift, paquetes finales válidos en `dist-releases/` con `VERSION=1.0.0`, `0` prohibidos y sin `Generar-Release.bat`, README sin enlaces/anclas rotos y con administrador inicial documentado, dedicada producción/actualización **3/3**, `temporary/` y `tests/.tmp/` ausentes, 0 listeners y sin commit/push.
