# `P-05b-prep` — Auditoría independiente `F05-T05` pre-release

- **Paquete:** `docs/sdd/packages/P-05b-prep-cleanup-hardening-v1-rc.md` (`CA-01`..`CA-05`).
- **Base:** `874d130` · **HEAD auditado:** `5829c97` (`P05BP-T01`).
- **Fecha:** `2026-12-15` · **Rol:** Auditor independiente.
- **Modo:** solo lectura + reporte/evidencias en `reports/audits/P05b-prep/`. Sin cambios en producto, tests, `STATE.md`, `data/`, `.env`, `IMP/`, `IMP2/` ni `docs/images/`. Sin commit ni `git push`.
- **Gates:** `G-11` respetado al inicio (`temporary/` y `tests/.tmp/` ausentes; `Test-Path = False`); durante la auditoría un Tester concurrente recreó `tests/.tmp/` y dejó una evidencia propia no normalizada; el Auditor no tocó ninguno de los dos (ver `I02`). `G-12` cerrado (sin remoto/push); sin Docker, sin LLM reales, datos sintéticos.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad |
|---|---|
| `CRITICAL` | **0** |
| `HIGH` | **0** |
| `MEDIUM` | **0** |
| `LOW` | **2** (`L01`, `L02`) |
| `INFO` | **2** (`I01`, `I02`) |

**Dictamen final: `READY_WITH_CONCERNS`.** Cero `CRITICAL` / `HIGH` / `MEDIUM`; no se invoca `G-10`. Todos los criterios auditados (`CA-01`, `CA-02`, `CA-03`, `CA-04` y seguridad global `CA-05`) quedan **conformes** con dos residuales `LOW` no bloqueantes: `L01` (la parada por presupuesto de tiempo no emite el evento `progress` de parada y el frontend aún forza el 100 % en ese caso concreto) y `L02` (el instalador reutiliza un `tools/uv/uv.exe` preexistente sin revalidar su hash). La deuda `IMP19-L01`..`IMP19-L04` está remediada según el contrato de `P05BP-T01`; `pnpm audit` y `uv audit` están en 0. En el árbol compartido, un Tester concurrente recreó `tests/.tmp/` y generó `P05BP-T02-frontend-tests.txt` con una ruta del host (`I02`); fuera del HEAD y del alcance del Auditor, debe normalizarse/limpiarse antes del commit de cierre.

---

## 2. Método y cobertura

1. Lectura de `AGENTS.md`, `STATE.md`, paquete `P-05b-prep-cleanup-hardening-v1-rc.md`, `reports/implementation/P05b-prep/P05BP-T01-developer.md` y `.agents/roles/auditor.md`.
2. Revisión estática de `git show --name-status 5829c97`, diff de dependencias/lockfiles, código en contexto de `tools/dist/*`, `tools/scripts/build-release.py`, `backend/app/modules/settings/updater.py`, `backend/app/modules/ingestion/folder_import.py`, `frontend/src/shared/api/{client,hooks}.ts`, `importWorkflow.ts`, `ImportFolderDialog.tsx`, `EvalsView.tsx`, `dictionaries.ts`, `README.md`, `LICENSE`, `.gitignore`, CI y pruebas nuevas.
3. Comprobaciones ejecutadas por el Auditor (sin escribir en producto/tests/estado):
   - `ruff check .` = 0; `mypy --strict` = 0 (94 archivos); `tsc --noEmit` = 0; `eslint src` = 0.
   - Frontend focal (`imp19-t02-import-stream`, `imp19-t02-import-progress`, `imp8-t01-workflow`, `imp5-t03-lote`) = **4 archivos, 47 passed**.
   - `export-contracts.py --check` = sincronizados y hashes válidos (0 drift); `test_contract_guard.py` = **4/4 passed**.
   - `uv lock --check --project backend` = up-to-date; `uv sync --no-dev --dry-run` muestra que desinstalaría `playwright`.
   - `pnpm --dir frontend audit` = 0 vulnerabilidades; `uv audit --project backend` = 0 vulnerabilidades (75 paquetes, 76 resueltos).
   - Parser PowerShell OK en `install-doclenz.ps1` y `apply-update.ps1`.
   - `Test-Path temporary = False` al inicio y al cierre; `Test-Path tests/.tmp = False` al inicio, pero un Tester concurrente lo recreó durante la auditoría (ver `I02`; el Auditor no lo creó ni lo borró).
   - Verificación de enlaces/imágenes de `README.md` por script: 33 referencias, 0 rotas; 16 imágenes `imp-*` existentes.
   - `check-hygiene.py`: 0 findings antes de escribir el reporte; tras escribir, los archivos del Auditor no generan findings, pero el escaneo global devuelve 1 finding en la evidencia concurrente del Tester (`I02`).
4. **Cobertura limitada declarada:** no se re-ejecutaron las suites completas backend/frontend, el Gate E2E ni `pnpm build`, ni las pruebas pytest que crean `tests/.tmp/` (prohibido recrearlo por `G-11` y por el mandato de solo lectura); corresponden a Tester/Architect. Las pruebas nuevas se revisaron estáticamente y la evidencia del Developer se contrastó con el código. `README` se contrastó contra el código/configuración real.

Evidencias: `reports/audits/P05b-prep/evidence/P05b-prep-audit-{cleanup,static,dependencies,readme,installer,hygiene}.txt`.

---

## 3. Hallazgos (7 campos obligatorios)

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `CORROBORATED` | `backend/app/modules/ingestion/folder_import.py:548-570`; `frontend/src/features/library/importWorkflow.ts:46-51`; `tests/frontend/imp19-t02-import-progress.test.tsx:170-214`; `tests/frontend/imp8-t01-workflow.test.tsx:494-530` | Si el presupuesto de tiempo (`BATCH_TIMEOUT_SECONDS = 600`) se agota al inicio de una iteración, `stream_folder_import` añade el fallo y hace `break` sin emitir un `progress` con `current_name: ""`. El último `progress` recibido tiene `processed < total` y `current_name` no vacío (el del archivo anterior/siguiente). `settledBatchProgress` solo conserva el avance parcial si `currentName === ""`; en ese caso fuerza `processed = total` y `currentName = ""`, y el medidor anuncia «Lote procesado al 100 % (N archivos).» antes de navegar. | Condición de parada demasiado estrecha en `settledBatchProgress` combinada con la ausencia de evento de parada en la rama `ImportLimitExceeded` de `check_time()` (las ramas cuota/disco sí emiten `processed < total` con `current_name: ""`). | Copy transitorio incorrecto (100 % con N = candidatos y sin texto «Proceso detenido») solo en la ruta de timeout; el resumen de `/import-review` es correcto y no hay pérdida de datos ni problema de seguridad. Residual de bajo impacto. | En `settledBatchProgress`, como solo se invoca al liquidar la importación, conservar el parcial cuando `last.total > 0 && last.processed < last.total` y normalizar `currentName: ""` (para mostrar `library.importFolder.progress.stopped`); alternativamente, en backend emitir un `progress` final con `processed = index - 1` y `current_name: ""` antes del `break` por `ImportLimitExceeded`. Añadir prueba con último `progress` de `currentName` no vacío y `processed < total`. | `REMEDIATE` (no bloqueante; sin `G-10`) |
| `L02` | `LOW` | `CORROBORATED` | `tools/dist/install-doclenz.ps1:254-273` | Si en la carpeta destino ya existe `tools/uv/uv.exe`, el instalador omite la descarga y la verificación SHA-256 y reutiliza ese binario. | Optimización de reutilización sin revalidar el binario local; solo el ZIP descargado se verifica contra `$uvExpectedSha256`. | Un actor local con escritura previa en la carpeta elegida podría colocar un `uv.exe` arbitrario que se ejecutaría al instalar si el usuario elige esa carpeta. Requiere acceso local y selección de un destino no limpio; la descarga normal sí está fijada y verificada. | Verificar también el hash/versión de un `uv.exe` existente, rechazarlo si no coincide, o limitar la reutilización a una carpeta creada por el propio instalador (y documentar/eliminar la confianza implícita). | `REMEDIATE` (no bloqueante; sin `G-10`) |
| `I01` | `INFO` | `CORROBORATED` | Raíz del árbol de trabajo; `git show --name-status 5829c97` | `IMP/` e `IMP2/` no existen en el árbol de trabajo actual y no están versionados; el commit auditado no contiene entradas para ellos. `.pi/` aparece como no versionado preexistente (`?? .pi/`). `data/` y `.env` sí existen, están ignorados y no están en el índice. | Estado del árbol compartido previo/al margen de `P05BP-T01`; no hay evidencia en el commit de borrado de `IMP/`/`IMP2/`. | Ninguno en el repositorio versionado ni en el producto; observación de cobertura para que CTO/Lino confirmen si esas carpetas debían estar presentes en esta copia. | Confirmar el estado esperado de `IMP/`/`IMP2/` con CTO/Lino; no requiere cambio de producto. | `DEFER` (confirmación informativa) |
| `I02` | `INFO` | `CORROBORATED` | `reports/implementation/P05b-prep/evidence/P05BP-T02-frontend-tests.txt:3`; `tests/.tmp/` | Artefactos no versionados de un Tester concurrente: `P05BP-T02-frontend-tests.txt` contiene la ruta absoluta del host en la cabecera de Vitest y `tests/.tmp/` fue recreado durante la auditoría; `check-hygiene.py` global devuelve 1 finding por ese archivo. | Ejecución concurrente de `P05BP-T02`; fuera del HEAD `5829c97` y fuera del alcance de escritura del Auditor (`reports/audits/P05b-prep/`). | No afecta al código versionado ni a los archivos del Auditor; impide `check-hygiene = 0` en el árbol compartido y deja `tests/.tmp/` presente. | El Tester/Architect debe normalizar esa evidencia (sin ruta del host) y eliminar `tests/.tmp/` antes del commit de cierre. | `DEFER` (corresponde a Tester/Architect; no modificar desde Auditor) |

---

## 4. Veredictos por criterio de aceptación

### `CA-01` — Limpieza integral y `G-11`: **CONFORME**

- `temporary/` ausente (`Test-Path = False`) al inicio y al cierre; `tests/.tmp/` ausente al inicio (`Test-Path = False`), pero fue recreado durante la auditoría por un Tester concurrente (`I02`); el Auditor no lo creó ni lo borró.
- `docs/images/` contiene exactamente **16 PNG** vigentes `imp-01..imp-08` claro/oscuro y **0** de los 14 obsoletos `01-home-*`..`07-settings-*`.
- `README.md` y `tests/` sin referencias a los nombres obsoletos (0 coincidencias de imágenes; solo menciones textuales en documentación/paquete).
- `git show --name-status 5829c97` solo contiene altas/modificaciones/bajas dentro del alcance declarado (`LICENSE`, `README`, `backend/pyproject.toml`, `backend/uv.lock`, 14 PNG obsoletos, paquete, `frontend/package.json`, `frontend/pnpm-lock.yaml`, 5 fuentes frontend, reportes/evidencias P05BP-T01, tests y 3 archivos `tools/dist/`). Sin eliminaciones fuera de alcance en el commit. Observación `I01` sobre `IMP/`/`IMP2/`/`.pi/` como estado de árbol no versionado.
- `data/` y `.env` presentes, ignorados, no versionados.

### `CA-04` — Documentación v1.0.0 (`LICENSE` + `README.md`): **CONFORME**

- `LICENSE` MIT estándar en raíz, `Copyright (c) 2026 Lino Chamorro`.
- `README.md`: 33 referencias relativas verificadas, **0 rotas**; las 16 imágenes `imp-*` existen; 0 enlaces a los PNG obsoletos; 0 rutas del host/secretos.
- **0 referencias a funciones retiradas** (`consulta`, `perfil`, `proveedor`, `LLM`, `Perfiles`, `Proveedor`, case-insensitive): 0 coincidencias.
- Exactitud técnica contrastada: modo producción en `127.0.0.1:8000` sirviendo `frontend/dist` con fallback SPA y API v1 (`backend/app/main.py`, `DOCLENZ_FRONTEND_DIST`, health); instalador con `Instalar-DocLenz.bat`/`install-doclenz.ps1` y pasos reales (destino `%LOCALAPPDATA%\DocLenz`, manifiesto/SHA-256, `uv 0.13.15` verificado, Python 3.12, `uv sync --no-dev`, `.env`, Alembic, accesos directos); actualización ZIP desde Configuración → Sistema con admin, respaldo preventivo y rollback; `Generar-Release.bat`/`build-release.py` y contenido de ambos ZIP; comandos del proyecto existentes y funcionales; 4 jobs de CI; bootstrap con mínimo 12 caracteres; límites de lote; 1 admin + 3 usuarios; `VERSION 1.0.0` y `frontend/package.json` en `1.0.0`.
- Sin erratas graves detectadas.

### `CA-02` — Instalador endurecido (`L02` de IMP20) y release: **CONFORME** (residual `L02` LOW)

- `tools/dist/install-doclenz.ps1`:
  - `uv` fijado a **`0.13.15`** con URL explícita sin `/latest/`: `https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip`.
  - SHA-256 esperado `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c`; **verificado contra GitHub API** del release `0.13.15` (asset `uv-x86_64-pc-windows-msvc.zip`, id `869648563`, `digest: sha256:acd56d3...`) — **coincide exactamente**.
  - El hash se calcula y compara **antes** de `Expand-Archive` (`install-doclenz.ps1:258-265`); un fallo lanza error y aborta; `finally` elimina siempre el ZIP temporal.
  - Sin `Invoke-Expression`/`iex`, sin `Get-Command uv` de `PATH`; `$resolvedUv = $uvExe`; parser PowerShell OK.
  - Instalación aislada en destino (`tools/uv`, `tools/python`, `tools/uv-cache`, `backend/.venv`); `.env` solo si no existe con `DOCLENZ_AUTH_SECRET` aleatorio de 32 bytes vía `RandomNumberGenerator`, sin secretos fijos, `LLM_ENABLED=false`, `LLM_PROVIDER=disabled`.
  - `L02` LOW: reutilización de `tools/uv/uv.exe` preexistente sin revalidar hash (ver §3).
- `tools/dist/Generar-Release.bat`: pide versión con default de `VERSION`, rechaza vacía, ejecuta `uv run --project backend python tools/scripts/build-release.py --version "%VER%"`, abre `dist-releases/` y maneja error con pausa/`exit /b 1`. **Excluido** de ambos ZIP: `build-release.py` no lo incluye en la whitelist de update ZIP y el installer ZIP tiene exactamente 4 entradas; test sintético añade `Generar-Release.bat` al origen y afirma ausencia en update e installer.
- `build-release.py` y `updater.py`: sin cambios en `874d130..5829c97` (no figuran en el diff); sin regresiones observadas en junctions/reparse (`os.scandir`, `_is_link_or_reparse`), whitelist/prohibidos, SHA-256/tamaño reales, `VERSION`↔manifiesto, rutas protegidas, staging confinado y rollback.

### `CA-03` — Deuda `IMP19` y dependencias: **CONFORME** (residual `L01` LOW)

- **`IMP19-L01`** — `frontend/src/shared/api/client.ts`: `requestNdjsonStream` solo devuelve `"unsupported"` en `404`/`405`; un `2xx` no-NDJSON con resumen JSON válido entrega `complete` y devuelve `"streamed"` sin re-POST; un `2xx` inválido/sin lector/lectura fallida/fallo de NDJSON lanza `ApiError(502, "IMPORT_STREAM_INVALID")`; error de red lanza `ApiError(0, "http_error")` sin segundo POST; `401` notifica sesión y `4xx/5xx` conservan código/mensaje. `useImportFolder` (`hooks.ts:401-473`) solo cae al POST legado cuando el helper devuelve `"unsupported"`. Pruebas reales en `tests/frontend/imp19-t02-import-stream.test.tsx` (helper y hook, 2xx JSON/inválido, fallo de lector, 404/405, red, error estable) y `imp5-t03-lote.test.tsx` ajustado al flujo legado.
- **`IMP19-L02`** — `tests/integration/ingestion/test_imp19_import_folder_stream.py:166-235`: pruebas nuevas 401 (`UNAUTHENTICATED` sin documentos), 403 cookie sin `Origin` y con `Origin` ajeno (`ORIGIN_NOT_ALLOWED`), y 503 con `_storage_adapter` parcheado (`StoragePathError` → `STORAGE_UNAVAILABLE`); `_assert_json_error_without_stream` verifica `application/json`, ausencia de NDJSON y ausencia de eventos `progress`/`complete`.
- **`IMP19-L03`** — `frontend/src/features/evals/EvalsView.tsx:8,152`: comentarios actualizados a `DD-MM-AAAA HH:MM`; sin restos `YYYY-MM-DD HH:MM`.
- **`IMP19-L04`** — `importWorkflow.ts:46-51` + `ImportFolderDialog.tsx:105-150` + `dictionaries.ts:345-350,1240-1244`: parada con `processed < total` y `currentName === ""` conserva avance parcial, muestra `Proceso detenido: {processed} de {total} archivos.` / `Stopped: {processed} of {total} files.`, y no anuncia 100 %; pruebas en `imp19-t02-import-stream.test.tsx`, `imp19-t02-import-progress.test.tsx` e `imp8-t01-workflow.test.tsx`. Residual `L01` LOW para la rama de timeout del backend (no emite `current_name: ""`); ver §3.
- **Dependencias:**
  - `backend/pyproject.toml:26-32` mueve `playwright>=1.60,<2` a `[dependency-groups] dev`; `backend/uv.lock` coherente (`playwright 1.66.0` solo en dev); `uv lock --check` OK; `uv sync --no-dev --dry-run` confirma que `playwright` se desinstalaría en modo no-dev (el instalador y `apply-update.ps1` usan `--no-dev`).
  - `frontend/pnpm-lock.yaml`: `minimatch` en `11.0.13` (≥ `11.0.10`) en paquete y snapshots; 0 restos de `11.0.9`.
  - **Dictamen explícito `pnpm audit`:** **0 vulnerabilidades** (0 `CRITICAL`, 0 `HIGH`, 0 `MEDIUM`, 0 `LOW`); lockfile coherente; no se requiere `G-10`.
  - **`uv audit --project backend`:** **0 vulnerabilidades** (75 paquetes; 76 resueltos).

### `CA-05` — Seguridad global `F05-T05` y calidad: **CONFORME** (residuales `L01`/`L02` LOW)

- **Higiene/P4:** `python tools/scripts/check-hygiene.py` = **0 findings (P4 = 0)** antes de escribir este reporte y las evidencias. Tras escribirlos, los archivos del Auditor (`reports/audits/P05b-prep/P05b-prep-auditor.md` y `evidence/P05b-prep-audit-*`) no producen findings; el escaneo global devuelve **1 finding** en `reports/implementation/P05b-prep/evidence/P05BP-T02-frontend-tests.txt:3` (artefacto no versionado del Tester concurrente, fuera del HEAD y del alcance del Auditor; ver `I02`). Debe quedar en 0 antes del commit de cierre.
- **Secretos:** 0 secretos reales en contenido versionado; `.env.example` con `DOCLENZ_AUTH_SECRET` vacío y LLM apagado; `.env` local ignorado y no versionado (no impreso).
- **Git/Gates:** sin remoto (`git remote -v` vacío) y sin push (`G-12`); `.gitignore` cubre `dist-releases/`, `temporary/`, `**/temporary/`, `.tmp/` (verificado con `git check-ignore` para `tests/.tmp/foo`), `/data/` y `.env`; `git ls-files` sin `temporary/`, `tests/.tmp/`, ZIPs, `docs/images/0x-*`, `data/` ni `.env`; `data/` y `.env` locales no tocados.
- **Dependencias:** sin paquetes sospechosos; solo `playwright`/`greenlet` en dev backend y bump de `minimatch` en lock frontend.
- **Calidad:** `ruff` 0, `mypy --strict` 0 (94 archivos), `tsc` 0, `eslint` 0, contratos 0 drift / guardia 4/4, `uv lock --check` OK. Las pruebas nuevas tienen aserciones observables y no de ausencia débil; no se detectó debilitamiento de las pruebas existentes revisadas.
- **Cobertura limitada:** el Gate E2E y las suites completas corresponden a `P05BP-T02` (Tester/Architect) y no se ejecutaron aquí para no recrear `tests/.tmp/` ni escribir `frontend/dist`.

---

## 5. Dictamen final

**`READY_WITH_CONCERNS`** - **0 `CRITICAL`, 0 `HIGH`, 0 `MEDIUM`**; 2 `LOW` (`L01`, `L02`) y 2 `INFO` (`I01`, `I02`). Los `LOW` son residuales no bloqueantes y sus recomendaciones son `REMEDIATE`; no se invoca `G-10`. `CA-01`, `CA-02`, `CA-03`, `CA-04` y la seguridad global (`CA-05`) del HEAD `5829c97` quedan **conformes**. No se detectaron secretos reales, rutas del host en archivos versionados (`P4 = 0`), remoto/push ni `temporary/`; `tests/.tmp/` y la evidencia con ruta del host son artefactos concurrentes del Tester (`I02`) que Tester/Architect deben normalizar/limpiar antes del commit de cierre.

---

## 6. Reauditoría final acotada sobre `ac2c8b0` (delta `5829c97..ac2c8b0`)

- **Fecha:** `2026-12-15` · **HEAD auditado:** `ac2c8b0` · **Base anterior:** `5829c97`.
- **Delta revisado:** solo `tools/dist/install-doclenz.ps1`, `tools/dist/README-INSTALACION.txt`, `README.md`, `tests/unit/test_imp20_build_release.py`, reporte/evidencias `P05BP-T01-loop1-*` y actualización de `P05BP-T01-developer.md`. Sin cambios en frontend, `backend/app`, `build-release.py`, `updater.py`, `temporary/` ni `docs/images/`.
- **Modo:** solo lectura + actualización de `reports/audits/P05b-prep/`; sin commit/push; `temporary/` ausente (`Test-Path = False`).

### 6.1 Bootstrap del administrador inicial: **CONFORME**

- `tools/dist/install-doclenz.ps1:312-340`: `Import-DotEnvToProcess` carga `<destino>/.env`; con `Push-Location` en `backend/` se ejecuta `& $venvPython -m alembic upgrade head` y después `& $venvPython -m app.modules.auth.bootstrap` en un bucle de hasta 3 intentos (`$attempt -le 3`), con mensaje de reintento y `throw` si los 3 fallan.
- El bootstrap ocurre antes de crear `Iniciar-DocLenz.bat` y de `New-DocLenzShortcut` (`:342-356`): un fallo no deja accesos directos.
- No se pasan contraseñas por parámetros ni se capturan en variables/logs; `backend/app/modules/auth/bootstrap.py` usa `getpass` para contraseña y confirmación (mínimo 12 caracteres, dos veces), readable en la consola heredada de `Instalar-DocLenz.bat` (Windows PowerShell 5.1 / `msvcrt`).
- Ruta definitiva: `$destination = GetFullPath($selected)` y `.env` escribe la URL SQLAlchemy con backend `sqlite+pysqlite` apuntando a la BD en `data/doclenz.db` del destino (ruta absoluta ya resuelta), `DOCLENZ_AUTH_SECRET` aleatorio de 32 bytes (64 hex) y la ruta de almacenamiento en `data/documents` del destino; `Import-DotEnvToProcess` y el `env_file` de `config.py` leen el mismo `.env` raíz; `normalize_sqlite_url` acepta la ruta absoluta Windows y alembic/bootstrap abren la misma BD. Sin `%LOCALAPPDATA%` literal en el `.env`.
- `README.md` y `tools/dist/README-INSTALACION.txt` describen usuario, nombre visible, email opcional y contraseña ≥12 caracteres escrita dos veces, con hasta 3 intentos, y confirman que se puede iniciar sesión al terminar.
- Observación informativa: si los 3 intentos de bootstrap fallan, queda una instalación parcial sin accesos directos (el instalador no revierte automáticamente el destino); recuperable borrando la carpeta y repitiendo la instalación. No es un defecto funcional del flujo exitoso ni bloquea el CA.

### 6.2 `L02` del Auditor (reutilización de `uv.exe`): **CERRADO**

- `tools/dist/install-doclenz.ps1:254-274`: si existe `$uvDir` se elimina y recrea; se descarga **siempre** el ZIP fijado `0.13.15` (`uv-x86_64-pc-windows-msvc.zip`, sin `/latest/`), se verifica SHA-256 `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c` (coincide con el digest oficial del asset verificado en GitHub API) **antes** de `Expand-Archive`; el `finally` elimina siempre el ZIP; después localiza/copia `uv.exe` extraído y usa `$resolvedUv = $uvExe`. Sin `Get-Command` ni rama de reutilización previa. Parser PowerShell OK.
- Prueba estática actualizada (`tests/unit/test_imp20_build_release.py:495-529`) verifica ausencia de `Test-Path $uvExe` antes de la descarga, `Remove-Item`/`New-Item` de `$uvDir` antes de descargar, y orden descarga < hash < comparación < extracción < limpieza.
- **Hallazgo nuevo `L03` (LOW):** `Remove-Item -LiteralPath $uvDir -Recurse -Force` sobre un `tools/uv` preexistente que fuera junction/symlink en Windows PowerShell 5.1 podría seguir el reparse point y borrar contenido del destino enlazado. Requiere que el usuario elija una carpeta destino con un reparse point preexistente (amenaza local, sin elevación, mismo modelo de confianza del destino que el antiguo `L02`). Fix recomendado: comprobar atributos `ReparsePoint` en `$uvDir`/`$toolsDir` y rechazar el enlace o eliminarlo sin recursión antes de recrear; no bloquea la instalación limpia en una carpeta nueva vacía. Recomendación: `REMEDIATE` (LOW no bloqueante, sin `G-10`).

### 6.3 README y README-INSTALACION: **CONFORME**

- `README.md` actualizado: 0 enlaces rotos, 16 imágenes `imp-*` existentes, 0 términos retirados (`consulta`, `perfil`, `proveedor`, `LLM`, `Perfiles`), sin rutas del host/secretos (`check-hygiene.py = 0`). Coherente con bootstrap interactivo, descarga y verificación siempre de `uv 0.13.15`, `:8000` y actualización ZIP; eliminada la frase de reutilización de `tools/uv/uv.exe`.
- `tools/dist/README-INSTALACION.txt` coherente y coincide byte a byte con el empaquetado en el installer ZIP.

### 6.4 Pruebas y estáticos: **CONFORME**

- `ruff check .` = 0; `mypy --strict` = 0 (94 archivos); `export-contracts.py --check` = sincronizados y hashes válidos (0 drift); `test_contract_guard.py` = **4/4 passed**.
- Pruebas focales seguras de `test_imp20_build_release.py` (sin fixture que cree `tests/.tmp/`): **4 passed, 10 deselected**, incluidas las dos pruebas nuevas/actualizadas de instalador, contrato estático `tools/dist` y parser PowerShell (`install-doclenz.ps1`/`apply-update.ps1` OK). No se ejecutó la suite completa ni el Gate E2E (corresponden a Tester/Architect).
- `test_imp20_build_release.py`: las aserciones nuevas no son débiles; cubren orden de operaciones, ausencia de reutilización y contenido de ambos README. No se debilitaron pruebas existentes.

### 6.5 Paquetes finales `v1.0.0` en `dist-releases/`: **CONFORMES Y APTOS PARA LA PRUEBA DE INSTALACIÓN LIMPIA DE LINO**

- `doclenz-update-v1.0.0.zip` (1 037 324 bytes; SHA-256 `778addcb7bd5bd5d14a14013112db43e479cf48ab6c88cb9efea89383fa5bb77`): 114 entradas = `manifest.json` + 113 archivos; manifiesto exacto con `format_version: 1`, `app: doclenz`, `version: 1.0.0`; `VERSION` empaquetado `1.0.0\n` y coherente con el manifiesto; 0 discrepancias de SHA-256/tamaño; 0 rutas prohibidas (`data`, `.env`, `.backups`, `tests`, `reports`, `temporary`, `.git`, `.venv`, `node_modules`, `.agents`, `.pi`, `IMP`, `IMP2`, `docs/sdd`, `*.db/sqlite*`); sin `Generar-Release.bat` ni `build-release.py`; todas las entradas coinciden byte a byte con el árbol/HEAD `ac2c8b0` (incluido `frontend/dist` construido).
- `doclenz-installer-v1.0.0.zip` (1 034 937 bytes; SHA-256 `e53ebc666da7a8508dbd909605a773ff958d0938d85384a89516a99f12cb1260`): 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.0.zip`); payload idéntico byte a byte al update ZIP; los 3 archivos de instalador coinciden con `tools/dist/` de `ac2c8b0`; el script contiene `app.modules.auth.bootstrap` y `uv 0.13.15` + SHA-256; el README contiene el bootstrap. `dist-releases/` está ignorado (`.gitignore:33`) y ausente de `git status`.
- Los paquetes corresponden a `VERSION 1.0.0` y al contenido de HEAD `ac2c8b0`; son **aptos** para la instalación limpia de Lino en una carpeta nueva de la unidad C: (con la cautela `L03` de no elegir una carpeta con reparse points preexistentes).

### 6.6 Hallazgos finales y dictamen de la reauditoría

| Severidad | Hallazgos finales |
|---|---|
| `CRITICAL` | **0** |
| `HIGH` | **0** |
| `MEDIUM` | **0** |
| `LOW` | **2**: `L01` (timeout de stream, LOW diferido documentado; sin cambios de frontend) y `L03` (nuevo: `Remove-Item` recursivo sobre `$uvDir` si hubiera reparse point; `REMEDIATE` no bloqueante) |
| `INFO` | `I01` (IMP/IMP2 ausentes del árbol, no versionados) y observación de instalación parcial si fallan los 3 intentos de bootstrap; `I02` de la ronda previa queda **resuelto** (`check-hygiene.py = 0`, Tester normalizó su evidencia) |

- `L02` (reutilización de `uv.exe` sin rehash) queda **CERRADO**.
- **Higiene/contratos:** `check-hygiene.py` = **0 findings (P4 = 0)**; contratos 0 drift / guardia 4/4; `temporary/` ausente; `dist-releases/` no versionado; sin remoto/push. Nota concurrente: durante la reauditoría un proceso ajeno de pruebas recreó `tests/.tmp/` (`imp20-prod-ca04-*`); el Auditor no lo creó ni lo borró y debe quedar ausente antes del commit de cierre.
- **Dictamen final: `READY_WITH_CONCERNS`** — **0 `CRITICAL`, 0 `HIGH`, 0 `MEDIUM`**; `L01` LOW diferido y `L03` LOW nuevo no bloqueante. Paquetes `v1.0.0` verificados y aptos para la prueba de instalación limpia de Lino; sin `G-10` invocado.

Evidencias de esta reauditoría: `reports/audits/P05b-prep/evidence/P05b-prep-audit-final-{scope,installer,readme,tests,packages}.txt`.
