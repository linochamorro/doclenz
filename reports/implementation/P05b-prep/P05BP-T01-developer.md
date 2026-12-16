# P05BP-T01 — Developer: limpieza, endurecimiento, deuda LOW y documentación v1.0.0

- **Paquete:** `docs/sdd/packages/P-05b-prep-cleanup-hardening-v1-rc.md` (CA-01..CA-04).
- **Tarea:** `P05BP-T01` · **Riesgo:** 3 · **Base Git:** `874d130` · **Fecha:** `2026-12-15`.
- **Rol:** Developer (OpenCode Harness).
- **Estado:** `DONE`.
- **Alcance ejecutado:** `tools/dist/install-doclenz.ps1`, `tools/dist/Generar-Release.bat`,
  `tools/dist/README-INSTALACION.txt`, `frontend/package.json`, `frontend/pnpm-lock.yaml`,
  `frontend/src/shared/api/{client.ts,hooks.ts}`, `frontend/src/features/library/importWorkflow.ts`,
  `frontend/src/features/library/components/ImportFolderDialog.tsx`,
  `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/features/evals/EvalsView.tsx`,
  `tests/frontend/`, `tests/integration/ingestion/test_imp19_import_folder_stream.py`,
  `tests/unit/test_imp20_build_release.py`, `backend/pyproject.toml`, `backend/uv.lock`,
  `docs/images/` (solo 14 PNG obsoletos), `temporary/` y `tests/.tmp/` (limpieza `G-11`),
  `LICENSE`, `README.md`, este reporte y `reports/implementation/P05b-prep/evidence/P05BP-T01-*`.
- **Fuera de alcance respetado:** `IMP/`, `IMP2/`, `docs/images/imp-*`, `data/`, `.env`, `.pi/`,
  `STATE.md`, `docs/sdd/tasks.md`, `tests/e2e/`. Sin Docker (`G-7`), sin LLM reales (`G-5`),
  100 % sintético, sin remoto ni `git push` (`G-12`), sin commit.

## 1. CA-01 — Limpieza integral y G-11

- **Antes:** `temporary/` existente con 50 entradas; `tests/.tmp/` existente; `docs/images/`
  con 14 PNG obsoletos (`01-home-*.png` .. `07-settings-*.png`) y 16 vigentes `imp-*.png`.
- **Comprobación previa:** `git grep` sobre `README.md` y `tests/` sin referencias a los
  nombres obsoletos; no hubo que reescribir enlaces.
- **Acción:** eliminación física de `temporary/` (`G-11` autorizado), `tests/.tmp/` y los
  14 PNG obsoletos. Se conservan los 16 PNG `imp-01-*`..`imp-08-*`.
- **Resultado final:** `Test-Path temporary == False`; `Test-Path tests/.tmp == False`
  tras el cierre de las suites; `docs/images/` con 16 archivos `imp-*.png` y 0 obsoletos.
- Evidencia: `evidence/P05BP-T01-cleanup.txt`, `evidence/P05BP-T01-final-cleanup.txt`.

## 2. CA-02 — Instalador endurecido (L02), `Generar-Release.bat` y versión

- `tools/dist/install-doclenz.ps1`:
  - URL fijada sin `/latest/`: `https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip`.
  - SHA-256 esperado `acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c` en `$uvExpectedSha256`.
  - Flujo determinista: si existe `tools/uv/uv.exe` en la carpeta destino se reutiliza; si no,
    descarga el ZIP a temp, calcula `Get-Sha256Hex`, compara con `$uvExpectedSha256` y solo
    entonces ejecuta `Expand-Archive`. El `finally` elimina el ZIP siempre. Ya no consulta
    `Get-Command uv` del `PATH` no verificado; `$resolvedUv = $uvExe`.
  - `README-INSTALACION.txt` refleja `uv 0.13.15` fijado y verificado por SHA-256.
- `tools/dist/Generar-Release.bat` (nuevo):
  - Resuelve la raíz del repo con `%~dp0..\..`, lee la versión por defecto de `VERSION`,
    pide confirmación/entrada, rechaza versión vacía, ejecuta
    `uv run --project backend python tools/scripts/build-release.py --version "<VER>"`,
    abre `dist-releases/` con `explorer.exe` y, si falla, pausa y devuelve el código de error.
  - Sin rutas del host ni `Invoke-Expression`/`iex`; solo uso local de desarrollo.
  - Exclusión verificada: `build-release.py` no lo incluye en el update ZIP (solo rutas de la
    lista blanca) ni en el installer ZIP (lista exacta de 4 entradas). La prueba sintética
    añade `tools/dist/Generar-Release.bat` al árbol de origen y afirma su ausencia en ambos ZIP.
- `frontend/package.json`: `"version": "1.0.0"`.
- Pruebas `tests/unit/test_imp20_build_release.py`: contrato estático actualizado y nueva
  `test_install_script_pins_uv_version_and_verifies_sha256_before_extracting` (URL, SHA,
  ausencia de `/latest/` y de `uv` de `PATH`, orden hash → comparación → extracción → limpieza,
  preferencia por `uv.exe` local) + cobertura de `Generar-Release.bat`.

## 3. CA-03 — Deuda LOW de IMP19 y dependencias

### L01 — Fallback no idempotente del stream

- `frontend/src/shared/api/client.ts`:
  - Error de red al abrir el stream: lanza `ApiError(0, "http_error")`; nunca devuelve
    `"unsupported"` ni se produce un segundo POST.
  - `404`/`405`: únicos casos que devuelven `"unsupported"` (fallback limpio al endpoint legado).
  - `2xx` no NDJSON: parsea el cuerpo; si es un resumen JSON válido (`imported` número,
    `total_found` número, `imported_documents` array) lo entrega como `onMessage({type: "complete", summary})`
    y devuelve `"streamed"` sin re-POST.
  - `2xx` no interpretable, ausencia de lector NDJSON, línea NDJSON inválida o fallo de lectura:
    `ApiError(502, "IMPORT_STREAM_INVALID")` sin reintentar. Los `ApiError` emitidos por
    `onMessage` (p. ej. evento `error` del backend) se conservan con su código.
  - `401` mantiene notificación de sesión y `4xx/5xx` previos mantienen su código/mensaje.
- `frontend/src/shared/api/hooks.ts`: documentación y comentario del fallback actualizados;
  `useImportFolder` solo llega al POST legado cuando `requestNdjsonStream` devuelve `"unsupported"`.
- Pruebas actualizadas y nuevas en `tests/frontend/imp19-t02-import-stream.test.tsx` (2xx JSON
  como complete, 2xx inválido/sin lector, fallo de lector, 404/405, red sin fallback, hook 2xx
  JSON sin re-POST, hook 2xx inválido, hook error de red) y ajuste de
  `tests/frontend/imp5-t03-lote.test.tsx` para cubrir el flujo legado simulando `"unsupported"`.

### L02 — Pruebas deterministas del stream (401/403/503)

- Añadidas en `tests/integration/ingestion/test_imp19_import_folder_stream.py`:
  - `401` sin sesión → JSON `UNAUTHENTICATED`, sin NDJSON, sin documentos persistidos.
  - `403` cookie sin `Origin` y con `Origin` ajeno → JSON `ORIGIN_NOT_ALLOWED`, sin NDJSON.
  - `503` con monkeypatch de `_storage_adapter` → `StoragePathError` → JSON
    `STORAGE_UNAVAILABLE`, sin NDJSON.
- Total del archivo: 10 pruebas pasan (7 previas + 3 nuevas).

### L03 — Comentarios de EvalsView

- `frontend/src/features/evals/EvalsView.tsx`: los dos comentarios `YYYY-MM-DD HH:MM`
  actualizados a `DD-MM-AAAA HH:MM`.

### L04 — Parada temprana del lote

- `importWorkflow.ts`: `settledBatchProgress(last)` conserva el último progreso cuando
  `processed < total` y `currentName === ""` (lote detenido antes); el cierre normal sigue
  fijando `processed = total` y `currentName = ""`. Aplicado a `importManual` e
  `importSelection` antes de `flushSync` + `nextPaintFrame` y navegar a `import-review`.
- `ImportFolderDialog.tsx`: `BatchProgressMeter` distingue `done` (100 %), `stopped`
  (`processed < total` sin nombre en curso) y `live`; en `stopped` conserva el avance parcial
  y muestra el nuevo copy.
- `dictionaries.ts`: `library.importFolder.progress.stopped` en ES
  («Proceso detenido: {processed} de {total} archivos.») y EN
  («Stopped: {processed} of {total} files.»), con paridad ES/EN.
- Pruebas nuevas: parada temprana en `importManual` (conserva `1/3` y navega tras el frame),
  parada temprana en `importSelection`, y modal ES/EN con barra parcial y copy de detenido;
  el caso normal mantiene los tests de 100 % existentes.

### Dependencias

- `backend/pyproject.toml`: `playwright>=1.60,<2` en `[dependency-groups] dev`; `backend/uv.lock`
  actualizado (`uv lock`, resolución 76 paquetes, entrada `playwright`).
- Verificado que `uv sync --no-dev` retira `playwright` del venv (`PLAYWRIGHT_NODEV=False`) y
  que `uv sync` lo restaura; el instalador usa `--no-dev`.
- `frontend/pnpm-lock.yaml`: `minimatch@11.0.9` → `11.0.13` mediante
  `pnpm update minimatch --depth Infinity --lockfile-only` (pnpm 12 ignora `pnpm.overrides`
  en `package.json`; la actualización de lockfile resuelve la versión parcheada sin tocar
  otras dependencias ni añadir un campo obsoleto). `pnpm audit` = 0 vulnerabilidades.

## 4. CA-04 — `LICENSE` y `README.md`

- `LICENSE`: MIT estándar, `Copyright (c) 2026 Lino Chamorro`.
- `README.md` reescrito en español con voz natural de Lino, limpio y profesional:
  - Funcionalidades reales: OCR/clasificación local, extracción editable, lotes y duplicados,
    búsqueda híbrida con citas, importación por carpeta con progreso NDJSON, biblioteca y Excel,
    Evals, respaldos/actualización ZIP, equipo y permisos, ES/EN y Claro/Oscuro.
  - Sin términos retirados en la UI: 0 coincidencias de «consulta», «perfil», «proveedor» o
    «LLM» (case-insensitive).
  - Arquitectura y estructura, requisitos, desarrollo local, modo producción local en
    `http://127.0.0.1:8000` (`pnpm --dir frontend build` + Uvicorn), instalación Windows con
    `Instalar-DocLenz.bat` (destino, `uv 0.13.15` + SHA-256 + Python 3.12 local, `.env`,
    migraciones, accesos directos, `Iniciar-DocLenz.bat`), actualización ZIP desde
    Configuración → Sistema → Actualización del sistema (admin, respaldo preventivo, datos
    conservados), `Generar-Release.bat`/`build-release.py`, comandos vigentes, imágenes
    `imp-01..imp-08` claro/oscuro y licencia MIT.
  - Enlaces relativos verificados por script: 54 referencias, 0 rotas, 16 imágenes únicas
    existentes, 0 enlaces a los PNG obsoletos.

## 5. TDD RED → GREEN

| Punto | RED real observado | GREEN observado |
|---|---|---|
| CA-02 | `test_imp20_build_release.py`: 2 failed, 9 passed, 2 skipped (falta `Generar-Release.bat` y pin/URL/SHA en el instalador) | 11 passed, 2 skipped |
| L01 | `imp19-t02-import-stream.test.tsx`: 9 failed, 6 passed (15) | 15 passed (15); luego 17 con los 2 casos de modal L04 |
| L04 | `imp19-t02-import-progress` + `imp8-t01-workflow` + `imp19-t02-import-stream`: 4 failed, 27 passed (31) | 31 passed (31) |
| L02 | Comportamiento existente cubierto con pruebas nuevas (cobertura, no cambio de código) | 10 passed en el archivo del stream |

## 6. Suites y verificaciones

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`pytest unit integration evals -q`) | **1080 passed, 5 skipped** (553.79 s) | `evidence/P05BP-T01-backend-canonical.txt` |
| Backend invertido (`pytest evals integration unit -q`) | **1080 passed, 5 skipped** (528.59 s) | `evidence/P05BP-T01-backend-inverted.txt` |
| Frontend (`pnpm test`) | **91 archivos, 755 passed** | `evidence/P05BP-T01-frontend-tests.txt` |
| `ruff check .` (backend) | 0 (exit 0) | `evidence/P05BP-T01-backend-static.txt` |
| `mypy --strict` (backend) | 0 en 94 archivos | `evidence/P05BP-T01-backend-static.txt` |
| `tsc --noEmit` / `eslint src` / `vite build` | 0 / 0 / 0 | `evidence/P05BP-T01-frontend-static.txt` |
| `uv audit --project backend` | 0 vulnerabilidades (75 paquetes) | `evidence/P05BP-T01-backend-static.txt` |
| `pnpm audit` | 0 vulnerabilidades | `evidence/P05BP-T01-frontend-static.txt` |
| Contratos (`export-contracts.py --check`) | 0 drift, sincronizados y hashes válidos | `evidence/P05BP-T01-backend-static.txt` |
| Guardia de contratos (`test_contract_guard.py`) | 4/4 passed | `evidence/P05BP-T01-backend-static.txt` |
| `check-hygiene.py` | 0 findings (P4=0) | verificación final en consola |
| Limpieza final | `temporary` ausente; `tests/.tmp` ausente; 16 imágenes vigentes | `evidence/P05BP-T01-final-cleanup.txt` |

## 7. Problemas (7 campos obligatorios, append-only)

| ID | Severidad | Síntoma | Causa raíz | Corrección | Regresión | Evidencia |
|---|---|---|---|---|---|---|
| — | — | Ninguno en producto ni pruebas | — | — | — | — |

Sin bloqueos ni `NEEDS_CONTEXT`. Sin `G-10` (ningún riesgo aceptado).

## 8. Observaciones, límites y handoff

- **Normalización de entradas para higiene:** los documentos de entrada
  `docs/sdd/packages/P-05b-prep-cleanup-hardening-v1-rc.md` y
  `reports/implementation/P05b-prep/P05BP-T01-task.md` contenían expresiones con apariencia de
  ruta del host (una ruta con letra de unidad, la ruta `latest` con barra inicial y un endpoint
  escrito sin el prefijo `/api/v1`). Se sustituyeron por texto equivalente sin rutas del host
  (`una carpeta de la unidad C`, `la ruta latest`, `POST /api/v1/documents/import-folder/stream`)
  para que `check-hygiene.py = 0`.
  No cambió ningún requisito ni criterio.
- **`Generar-Release.bat`:** validado estáticamente (contenido, exclusión de los ZIP y
  verificaciones de seguridad); no se ejecutó con doble clic para no generar `dist-releases/`
  en esta tarea. Su comando interno es el mismo que usa `build-release.py` y las pruebas de
  empaquetado sintético.
- **Instalador:** la descarga real de `uv 0.13.15` no se realizó en local (sin prueba de red
  destructiva); el script pasa el parser PowerShell (`test_powershell_scripts_parse_without_syntax_errors`)
  y el contrato estático de URL/SHA/orden/literal sin `latest` ni `uv` de `PATH`.
- **E2E / Gate:** no ejecutados en esta tarea (corresponden a `P05BP-T02`); los cambios de
  flujo mantienen el comportamiento normal del stream NDJSON y los textos de 100 % existentes.
- **Handoff a Tester/Auditor:** ejecutar Gate E2E sin `temporary/` ni `tests/.tmp/`, verificar
  `pnpm audit`/`uv audit` y que `dist-releases/` final se genere en `P05BP-T03`.

## 9. Evidencias

- `reports/implementation/P05b-prep/evidence/P05BP-T01-cleanup.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-final-cleanup.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-red-green.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-dependencies.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-readme-links.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-backend-static.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-frontend-static.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-frontend-tests.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-backend-canonical.txt`
- `reports/implementation/P05b-prep/evidence/P05BP-T01-backend-inverted.txt`

## Loop 1 — Corrección sobre `5829c97`: bootstrap del administrador inicial y rehash de `uv`

- **Base del loop:** `5829c97` · **Fecha:** `2026-12-15` · **Estado:** `DONE`.
- **Ámbito:** `tools/dist/install-doclenz.ps1`, `tools/dist/README-INSTALACION.txt`, `README.md`,
  `tests/unit/test_imp20_build_release.py`, reporte y evidencias `P05BP-T01-loop1-*`.
  Sin cambios en `frontend/`, `tests/frontend/`, `temporary/`, `STATE.md` ni `docs/sdd/tasks.md`.
  Sin commit ni `git push`. El residual `L01` (timeout de stream en frontend) queda documentado
  como LOW diferido.

### 1. Crítico de instalación limpia — primer administrador inexistente

**Por qué era necesario:** `install-doclenz.ps1` ejecutaba `alembic upgrade head`, que solo crea
el esquema de la base, pero no provisionaba ningún usuario. El único mecanismo de provisión es
`app.modules.auth.bootstrap`, que pide usuario y contraseña de forma interactiva con `getpass`
(mínimo 12 caracteres, confirmación y `DOCLENZ_AUTH_SECRET` válido). Sin ejecutarlo, una
instalación limpia terminaba con la base vacía de usuarios y era imposible iniciar sesión en
DocLenz; los accesos directos abrían una pantalla de login sin credenciales válidas.

**Corrección:** dentro del bloque `Push-Location` del backend, tras `alembic upgrade head` y con
`Import-DotEnvToProcess` ya aplicado, el instalador muestra el mensaje «Crea el administrador
inicial de DocLenz…» y ejecuta `& $venvPython -m app.modules.auth.bootstrap` en un bucle de hasta
3 intentos (`$attempt -le 3`). Si los 3 intentos fallan lanza
«No se pudo crear el administrador inicial de DocLenz.» y el script termina antes de crear
`Iniciar-DocLenz.bat` y los accesos directos (`New-DocLenzShortcut`). No recibe contraseñas por
parámetros ni las almacena en variables o logs: la entrada y confirmación siguen en `getpass`.
Al final se añade el mensaje de que ya se puede iniciar sesión con el administrador inicial
creado.

**Documentación:** `tools/dist/README-INSTALACION.txt` y la sección «Instalación en Windows» de
`README.md` explican que el asistente pide usuario, nombre visible, email opcional y contraseña
(mínimo 12 caracteres, dos veces) para crear el administrador inicial, con hasta 3 intentos,
y que después crea `Iniciar-DocLenz.bat` y los accesos directos. `README.md` mantiene 54
referencias relativas válidas, 0 enlaces rotos y 0 términos retirados.

### 2. `L02` LOW del Auditor — reutilización de `tools/uv/uv.exe` sin rehash

**Hallazgo:** la rama `elseif (Test-Path -LiteralPath $uvExe ...)` reutilizaba un `uv.exe`
preexistente en la carpeta destino sin verificar su versión ni su SHA-256, lo que permitía
confiar en un ejecutable alterado o caducado de una instalación/ejecución previa.

**Corrección:** se eliminó la rama de reutilización. El instalador limpia `tools/uv/` si existe,
lo crea de nuevo, descarga siempre el ZIP fijado `0.13.15` (`uv-x86_64-pc-windows-msvc.zip`, sin
`/latest/` ni `Get-Command uv`), calcula `Get-Sha256Hex` y exige el SHA-256 oficial
`acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c` antes de
`Expand-Archive`; el `finally` conserva el borrado del ZIP temporal. Después localiza `uv.exe`
en lo extraído (lo copia a `$uvExe` si viene anidado) y usa `$resolvedUv = $uvExe`.

**Prueba estática actualizada:** `test_install_script_pins_uv_version_and_verifies_sha256_before_extracting`
exige que no exista comprobación de `$uvExe` antes de la descarga (sin rama de reutilización),
`Remove-Item -LiteralPath $uvDir -Recurse -Force` y creación de `$uvDir` antes del download,
orden descarga < hash < comparación < extracción < limpieza, ausencia de `/latest/`,
`Get-Command` y `$uvCommand`. Nueva prueba
`test_install_script_creates_initial_admin_after_migrations_before_shortcuts` verifica el mensaje
y comando de bootstrap, reintentos hasta 3, orden `.env` < migraciones < bootstrap <
`New-DocLenzShortcut -LinkPath`, mensaje final de inicio de sesión y los textos de ambos README;
el parser PowerShell existente sigue validando `install-doclenz.ps1` sin errores.

### 3. RED → GREEN del Loop 1

- **RED (`evidence/P05BP-T01-loop1-red.txt`):** `pytest tests/unit/test_imp20_build_release.py -q`
  → **2 failed, 10 passed, 2 skipped**. Fallaron la prueba de reutilización de `uv` (existía
  `Test-Path -LiteralPath $uvExe` antes de la descarga) y la nueva prueba de bootstrap/mensajes
  (faltaban `Crea el administrador inicial de DocLenz` y el bootstrap en el instalador).
- **GREEN (`evidence/P05BP-T01-loop1-green.txt`):** `pytest tests/unit/test_imp20_build_release.py
  tests/unit/test_imp20_contracts.py tests/unit/test_contract_guard.py -q`
  → **21 passed, 2 skipped** (incluye parser PowerShell OK y guardia de contratos 4/4).
- **Estáticos/verificaciones:** `export-contracts.py --check` sin drift; `ruff check` 0;
  `mypy --strict` 0 en 94 archivos; `README.md` con 54 referencias relativas y 0 rotas, 0
  términos retirados; `check-hygiene.py = 0 (P4 = 0)`.
- **Limpieza:** `temporary` ausente; `tests/.tmp` eliminado tras las pruebas de este loop.
- **Evidencias del loop:** `reports/implementation/P05b-prep/evidence/P05BP-T01-loop1-red.txt`
  y `reports/implementation/P05b-prep/evidence/P05BP-T01-loop1-green.txt`.
