# `IMP23B-T02` — Auditoría independiente del cierre `P-05-IMP23b` (updater forward-compatible y paquetes `1.0.3`/`1.0.4`)

- **Fecha:** `2026-12-17` · **Auditor:** independiente (OpenCode Harness) · **Paquete:** `docs/sdd/packages/P-05-IMP23b-forward-compatible-updater.md` (`CA-01`..`CA-03`)
- **Base auditada:** `HEAD 6b11c4e` (`feat(IMP23b): prefix tools/dist whitelist and execute verified payload worker`), producto `IMP23B-T01` sobre `0913c59`.
- **Alcance de Auditor:** verificación independiente de código real, estáticos, pruebas focales, paquetes en `dist-releases/` (no versionados), higiene y cierre. No implementa correcciones, no edita producto/tests/docs, no hace commit ni push, no lee/escribe/ejecuta `<CLEAN_INSTALL_ROOT>`.
- **Gates:** `G-12` cerrado (sin remoto ni `git push`); sin Docker (`G-7`); sin LLM reales (`G-5`); datos sintéticos; `temporary/` ausente; sin `G-10`; ningún hallazgo marcado como `RIESGO ACEPTADO`.
- **Cobertura:** `SUFFICIENT` sobre el alcance estático/técnico y de paquetes de `P-05-IMP23b`; el Gate E2E completo, las suites backend/frontend completas y la prueba real final en copia limpia corresponden al Tester concurrente y se revisaron por evidencia/diseño de pruebas sin reejecutar el Gate. El Auditor no reejecutó las pruebas reales Windows de `IMP23B-T01` (2 casos) para no duplicar el Tester; sí revisó su código, su evidencia normalizada y ejecutó las pruebas focales unitarias/API.

---

## 1. Resumen ejecutivo

| Severidad | Cantidad | IDs |
|---|---:|---|
| `CRITICAL` | **0** | — |
| `HIGH` | **0** | — |
| `MEDIUM` | **0** | — |
| `LOW` | **2** | `L01`, `L02` |
| `INFO` | **3** | `I01`, `I02`, `I03` |
| **Total** | **5** | — |

- **Objetivo `0 CRITICAL / 0 HIGH / 0 MEDIUM`: CUMPLIDO.**
- **Veredicto por criterios:** `CA-01` CONFORME · `CA-02` CONFORME · `CA-03` CONFORME (alcance de Auditor: paquetes, árbol Git y evidencia real `1.0.3 -> 1.0.4` revisada; resto del ciclo final a cargo del Tester concurrente).
- **Paquetes independientemente recalculados** (exactamente 2 en `dist-releases/`, ignorados por Git):
  - `doclenz-update-v1.0.4.zip` — **1 049 636 B**, SHA-256 `cbb978e4c7183bd7ce413e8645c9a0e68b12b4706a82b4d81bee2eb88b3857d6`; manifiesto `version=1.0.4`, `format_version=1`, `app=doclenz`; `VERSION=1.0.4`; **118 entradas = manifiesto + 117 archivos**; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; ausentes `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1`; presente `tools/dist/README-INSTALACION.txt`; `updater.py` y `apply-update.ps1` nuevos idénticos a `HEAD 6b11c4e`.
  - `doclenz-installer-v1.0.3.zip` — **1 047 897 B**, SHA-256 `33afb3afbc07c670c088f3ef1fd559a1dd9c562772290e37b3efa06b608097fc`; 4 entradas exteriores exactas (`Instalar-DocLenz.bat`, `README-INSTALACION.txt`, `scripts/install-doclenz.ps1`, `doclenz-update-v1.0.3.zip`); payload embebido `1.0.3` con 118 entradas/117 archivos, 117/117 hashes/tamaños correctos, 0 prohibidos/excluidos, unica diferencia de archivos frente al payload `1.0.4` = `VERSION`; manifiesto solo difiere en `version`/`built_at`; script exterior con bootstrap/uv pin/OCR/FastEmbed/whitelist `tools/dist/`/VBS y Detener, sin `Invoke-Expression`.
- **Estáticos:** `ruff` 0, `mypy --strict` 0 (95 archivos), `tsc` 0, `eslint` 0, `vite build` 0, `uv lock --check` OK (76 paquetes), `uv audit` 0 (75 paquetes), `pnpm audit` 0, `export-contracts.py --check` 0 drift, guardia 4/4, 49 `operationId` únicos, parser Windows PowerShell 5.1 `PARSE_OK` en ambos scripts y 0 `Invoke-Expression`, `check-hygiene.py` **0 findings (P4=0)**.
- **Pruebas focales propias:** 140 passed, 2 skipped (unit updater/build-release/scripts/legacy-bridge + integración API de actualización), 0 failed.
- **Dictamen de Auditor:** **`READY_WITH_CONCERNS`** (0 `CRITICAL`/`HIGH`/`MEDIUM`; solo `L01`/`L02` LOW e `I01`–`I03` INFO no bloqueantes, todos `DEFER`, sin `G-10`).

---

## 2. Método y cobertura

1. **Lectura previa obligatoria:** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, paquete `P-05-IMP23b`, `IMP23B-T01-task.md`, `IMP23B-T01-developer.md`, `IMP23B-T02-task.md`, evidencias `IMP23B-T01-{tdd-red-green,real-windows,suites,static,hygiene}.txt` y `IMP23B-T02-release-verification.txt`.
2. **Código real en `HEAD 6b11c4e` (solo lectura):** diff completo `0913c59..6b11c4e` de producto (`backend/app/modules/settings/updater.py`, `tools/dist/apply-update.ps1`, `tools/dist/install-doclenz.ps1`, `tools/scripts/build-release.py`), tests nuevos/modificados y archivos completos relevantes; revisión de constantes, orden de validaciones, confinamiento del worker, flujo de verificación antes del lanzamiento, limpieza/rollback del worker y empaquetado/legacy bridge.
3. **Sondas independientes propias:** matriz de whitelist/protegidos y ZIP sintéticos (archivo nuevo `tools/dist/`, subcarpeta, 4 variantes case-insensitive de `Generar-Release.bat`, `data/`, `.env`, `.backups/`, `.sqlite3`, traversal, backslash en manifiesto, unidad absoluta, `docs/sdd/`) contra `inspect_update_archive` y `apply_staged_update` reales; validación directa de `build-release.validate_release_entries`; todo en `tests/.tmp` aislado y eliminado (`probe_workdir_removed=True`).
4. **Paquetes:** recálculo propio con `hashlib`/`zipfile`/`io` de tamaños, SHA-256, entradas, duplicados/colisiones, manifiesto, hashes/tamaños por archivo, prohibidos/excluidos, paridad con `HEAD 6b11c4e`, paridad instalador/payload embebido y estado Git/versiones.
5. **Pruebas focales (sin Gate completo):** 8 archivos unit/integración de actualización/empaquetado/contratos con `basetemp` aislado bajo `tests/.tmp` (eliminado); no se reejecutaron las pruebas reales Windows ni las suites completas para no duplicar el Gate/Tester concurrente.
6. **Estáticos e higiene:** `ruff`, `mypy --strict`, `tsc --noEmit`, `eslint src`, `pnpm build`, `uv lock --check`, `uv audit`, `pnpm audit`, `export-contracts.py --check`, `test_contract_guard.py`, parser Windows PowerShell 5.1, búsqueda de `Invoke-Expression`, `check-hygiene.py`, `Test-Path temporary`, `Test-Path tests/.tmp`, estado Git/remotos.
7. **Cambios E2E concurrentes del Tester (revisión de solo lectura, sin debilitar):** durante la auditoría el Tester actualizó `tests/e2e/test_imp20_production.py` (whitelist 5+4, 118 entradas/117 archivos, `tools/dist/README-INSTALACION.txt` presente, excluidos ausentes, hashes/tamaños de los 2 paquetes finales y del payload embebido `1.0.3`, y renombrado/ajuste del test real a `1.0.3 -> 1.0.4` con `dist-releases`), `tests/e2e/test_imp23_clean_copy.py` (payload embebido `1.0.3` con SHA-256 `de02e11a...7fc`, 118/117, README y excluidos, conservando la actualización real `1.0.2 -> 1.0.3`) y añadió `tests/e2e/test_imp23b_clean_install_update.py` (ciclo real aislado en `tests/.tmp`: layout/whitelist del instalador final `1.0.3`, boleta sintética/Evals, actualización real en 1 paso con `doclenz-update-v1.0.4.zip` y centinela del worker instalado, Playwright real sin mocks, `health`/Footer `1.0.4`, datos/`.env`/respaldos intactos, reinicio silencioso, `Detener` y limpieza). Los tres refuerzan o adaptan aserciones sin debilitarlas; no fueron tocados por el Auditor.
8. **Confinamiento:** `<CLEAN_INSTALL_ROOT>` no fue leído, escrito ni ejecutado; sin scratch en `%TEMP%`; el Auditor no escribió en producto/tests/docs; solo creó este reporte y 4 evidencias normalizadas. Temporales propios bajo `tests/.tmp` eliminados; al cierre `tests/.tmp` contiene solo el workdir del Tester concurrente (`imp23b-ca03-7b1f0c1a2b184843`), no tocado por el Auditor.

Evidencias normalizadas del Auditor:
- `reports/audits/IMP23b/evidence/IMP23b-auditor-code-verification.txt`
- `reports/audits/IMP23b/evidence/IMP23b-auditor-packages.txt`
- `reports/audits/IMP23b/evidence/IMP23b-auditor-static-hygiene.txt`
- `reports/audits/IMP23b/evidence/IMP23b-auditor-focal-tests.txt`

---

## 3. Hallazgos por severidad

### `CRITICAL`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `CRITICAL`. | — | — | — | — | — |

### `HIGH`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `HIGH`. | — | — | — | — | — |

### `MEDIUM`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `MEDIUM`. | — | — | — | — | — |

### `LOW`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `CORROBORATED` | `tools/dist/apply-update.ps1:472-482`; `backend/app/modules/settings/updater.py:736-744` | En el camino de exito, `Update-DocLenzShortcuts` y `Start-DocLenzServer` quedan envueltos en `try/catch` con `Write-Warning`; como el worker se lanza con `stdout/stderr=DEVNULL`, si `Start-DocLenzServer` falla (p. ej. `Start-Process` lanza) la advertencia se pierde, `.update-status.json` permanece `applied`, el worker sale 0 y la app puede quedar detenida sin log persistente. | `try/catch` defensivo anadido para garantizar que la limpieza de `$job` nunca bloquee accesos/relanzamiento; los warnings de PowerShell no se persisten en archivo. | Bajo (disponibilidad/observabilidad): no hay perdida de datos ni elevacion de privilegios; el usuario puede iniciar DocLenz manualmente desde el acceso directo y el sondeo de salud de `SystemTab` acaba mostrando fallo de reconexion. | Ninguna en el camino normal; la prueba real Windows T01 verifica relanzamiento silencioso (`MainWindowHandle=0`, `health=1.0.4`) y el rollback conserva `update-error.log` + `exit 1`. No hay prueba de fallo inyectado en `Start-DocLenzServer`. | Persistir el fallo de relanzamiento en un log bajo `data/logs/` o marcar diagnostico en `.update-status.json` sin borrar el respaldo; opcionalmente verificar que `Start-DocLenzServer` lanzo proceso o devolver codigo no silencioso. | `DEFER` |
| `L02` | `LOW` | `CORROBORATED` | `tools/dist/apply-update.ps1:442-469`; `backend/app/modules/settings/updater.py:522-549` | La limpieza de `$job` reintenta 5 veces con espera de 250 ms (~1.25 s); si Windows/antivirus retiene un handle por mas tiempo, `$job` permanece bajo `.update-staging` y `.update-staging` no se retira; en siguientes actualizaciones `prepare_update_job()` crea un `job_id` nuevo sin purgar jobs antiguos. | Reintento acotado segun especificacion y ausencia de garbage collection de staging obsoleto al inicio/preparacion del siguiente trabajo. | Muy bajo (residuo de disco con `previous/`, `env.copy` y payload verificados); no bloquea el relanzamiento ni corrompe la instalacion; el caso normal deja `$job` y `.update-staging` limpios. | Ninguna; verificado en Windows real T01 ejecutando el worker desde dentro de `$job/payload/tools/dist/apply-update.ps1` con staging limpio. | Ampliar reintentos/backoff o purgar en `prepare_update_job()` jobs viejos de `.update-staging` con validacion de directorio/reparse y sin tocar el job activo. | `DEFER` |

### `INFO`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|
| `I01` | `INFO` | `CORROBORATED` | `backend/app/modules/settings/updater.py:693-707,714-731,736-744` | La seleccion del worker staged valida confinamiento con `resolve(strict=True)`, pero devuelve `staged_script` sin resolver y `Popen` recibe esa ruta; existe ventana TOCTOU teorica entre la comprobacion y la apertura por PowerShell si un escritor local sustituyera la ruta (p. ej. junction/hardlink). `Assert-PayloadMatchesArchive` reverifica el payload al arrancar el worker, pero el script ya fue cargado por PowerShell. | Confianza local en `.update-staging` (en Windows `mkdir(mode=0o700)` no impone ACL POSIX fuertes); modelo de amenaza de instalacion local de un usuario. | Informativo: requiere acceso de escritura local al directorio de instalacion/`.update-staging`, equivalente ya a poder sustituir el `apply-update.ps1` instalado o codigo de `backend/.venv`; no hay vector remoto ni de API. La verificacion completa de manifiesto/SHA-256 antes de `Popen` bloquea payloads alterados por API (prueba `UPDATE_HASH_MISMATCH` sin `Popen`). | Ninguna frente al worker instalado previo (mismo limite de confianza local); no se intento explotacion. | Endurecimiento opcional futuro: pasar la ruta resuelta a `Popen`, verificar hash del worker staged inmediatamente antes del spawn y/o ACL de usuario sobre staging. | `DEFER` |
| `I02` | `INFO` | `REPRODUCED` | `backend/app/modules/settings/updater.py:193-202`; `tools/dist/apply-update.ps1:69`; `tools/scripts/build-release.py:138-150` | `updater.py` y ambos scripts PowerShell excluyen la ruta exacta `tools/dist/Generar-Release.bat` (case-insensitive), mientras `build-release.py` excluye los 3 basenames en cualquier subruta bajo `tools/dist/`. Un manifiesto sintetico con `tools/dist/sub/Generar-Release.bat` pasa la whitelist del updater y se copiaria a esa subruta (sonda: `_is_whitelisted_path=True`), aunque la ruta raiz prohibida sigue rechazada 422 en inspeccion/aplicacion y validacion directa. | Diferente granularidad: ruta exacta pedida por `CA-01` vs exclusion por basename en el empaquetador. | Informativo: no permite crear ni sobrescribir `tools/dist/Generar-Release.bat` raiz; la copia en subruta es inerte, no se ejecuta y requiere un ZIP/manifiesto autorizado por admin. No cruza frontera porque `backend/app/` ya permite codigo arbitrario del paquete. | Ninguna; las 4 variantes case-insensitive de la ruta raiz se rechazan en `inspect`/`apply`/`apply_staged_update`. | Opcional: alinear la exclusion por basename bajo `tools/dist/` en updater/scripts o documentar la regla de ruta exacta. | `DEFER` |
| `I03` | `INFO` | `CORROBORATED` | `tests/unit/test_imp23_scripts_and_release.py:324-347`; `tools/dist/apply-update.ps1:442-482,411-439`; `tests/integration/ingestion/test_imp23b_managed_windows.py:915-967` | La rama de reintentos de limpieza y el `catch` de fallo de relanzamiento no tienen fault-injection en vivo; las pruebas verifican orden/strings estaticos y el camino normal real Windows (mas el rollback previo). | La prueba real Windows se centra en el ciclo completo y no fuerza un bloqueo transitorio de `$job` ni un fallo de `Start-Process`. | Informativo: el comportamiento de reintentos/catch queda respaldado por inspeccion y por el caso normal verificado; no se observo defecto funcional. | Ninguna. | Futuro: inyectar bloqueo transitorio de `$job` y stub de lanzador que falle en root aislado para cubrir ambos caminos. | `DEFER` |

**Nota de dictamen:** no se declara `RIESGO ACEPTADO` en ningún hallazgo; no existe autorización `G-10`. Los cinco residuales son no bloqueantes y se recomiendan `DEFER` para deuda posterior, sin afectar `CA-01`..`CA-03`.

---

## 4. Veredicto por criterio de aceptación

| CA | Veredicto | Verificación independiente |
|---|---|---|
| `CA-01` | **CONFORME** | **`updater.py`:** exactos 5 (`VERSION`, `backend/alembic.ini`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example`) y prefijos 4 (`backend/app/`, `backend/alembic/`, `frontend/dist/`, `tools/dist/`) en `updater.py:61-79`; `_is_excluded_update_path` normaliza separador/minusculas y rechaza `tools/dist/Generar-Release.bat` en `_is_whitelisted_path`, invocada en inspeccion de ZIP (`_validate_zip_metadata`), manifiesto (`_manifest_files`) y aplicacion (`apply_staged_update`). Bloqueos previos intactos (`_is_protected_path` data/.env/.backups/.git/.venv/node_modules/tests/reports/temporary/.agents/.pi/imp/imp2/docs-sdd/*.db/*.sqlite*; `_validate_safe_path` traversal/barra invertida/absolutas/unidad/caracteres invalidos; symlinks/duplicados/limites de tamano/ratio/entradas en `_validate_zip_metadata`; O_EXCL/O_NOFOLLOW y confinamiento en extraccion). Sondas propias: acepta archivo nuevo `tools/dist/nota-prueba.txt` y subruta; rechaza 422 las 4 variantes case-insensitive de `Generar-Release.bat`, `data/`, `.env`, `.backups/`, `.sqlite3`, traversal, unidad absoluta, `docs/sdd/`; `apply_staged_update` rechaza exclusion aun staged sin copiarla. **Scripts:** `apply-update.ps1:51-80` e `install-doclenz.ps1:76-104` con exactos 5 + prefijos 4 y rechazo case-insensitive de `Generar-Release.bat`, resto de bloqueos conservados; parser Windows PowerShell 5.1 `PARSE_OK` (3650/2856 tokens), 0 `Invoke-Expression`; `install-doclenz.ps1` copia todos los archivos extraidos verificados, incluidos `tools/dist/README-INSTALACION.txt` y futuros archivos permitidos. **`build-release.py`:** `_UPDATE_EXACT` 5 / `_UPDATE_PREFIXES` 4 con `tools/dist/`; `_walk_whitelisted_directory` omite por basename (case-insensitive) `Generar-Release.bat`, `Instalar-DocLenz.bat` e `install-doclenz.ps1` sin fallar, omite `__pycache__`/`.pyc`/`.pyo`, valida prohibidos/whitelist/confinamiento y rechaza symlinks/reparse; `validate_release_entries`/`_is_prohibited` rechazan `tools/dist/Generar-Release.bat` directo (y mayusculas); `README-INSTALACION.txt` se incluye; `build_legacy_bridge()` sigue operativo (`test_imp23_legacy_bridge.py` 4/4 en focal). Evidencias: `IMP23b-auditor-code-verification.txt`, `IMP23b-auditor-focal-tests.txt`. |
| `CA-02` | **CONFORME** | **Seleccion segura del worker:** `updater.py:693-711` resuelve `job_dir/payload/tools/dist/apply-update.ps1`; solo lo usa si `is_file()`, no es reparse point, `job_dir.resolve(strict=True)` es directorio, `staged_script.resolve(strict=True)` es archivo y queda `is_relative_to(resolved_job)`; ante ausencia, directorio, reparse o escape hace fallback al `app_root/tools/dist/apply-update.ps1` instalado validado (`is_file()` y no reparse), y si ninguno es seguro lanza `UpdateError("UPDATE_APPLY_FAILED", status_code=500)` sin `Popen`. `launch_managed_update` conserva `shell=False`, `DEVNULL`, `close_fds=True`, `CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW` y argumentos `-File -AppRoot -JobDir -ServerPid -Port`. **Sin bypass de verificacion:** `apply_update_archive` valida y extrae el ZIP completo (`validate_update_archive`, manifiesto/SHA-256/tamanos/VERSION) en `job_dir/payload` antes de respaldar/copiar `.env` y de lanzar; un hash manipulado del worker responde 422 `UPDATE_HASH_MISMATCH` sin `Popen` y sin crear respaldos/staging (test integracion focal). **Limpieza/rollback del worker:** `apply-update.ps1:442-482` reintenta hasta 5 veces con 250 ms y `-ErrorAction Stop` dentro de `try/catch`, nunca bloquea `Update-DocLenzShortcuts` ni `Start-DocLenzServer` (`Iniciar-DocLenz.vbs`), y puede auto-borrarse porque PowerShell carga el `.ps1` en memoria; rollback (`411-439`) revierte archivos, marca `failed`, conserva `update-error.log` y relanza con `exit 1`. **Pruebas revisadas sin debilitar:** nuevas unitarias (20 casos de preferencia/fallback/reparse/escape real con junction/argv/error) y real Windows `test_imp23b_managed_windows.py` (2 casos, centinela del worker instalado no ejecutado, `apply-update.ps1` final == ZIP, README/`nota-prueba.txt` copiados, `$job`/`.update-staging` limpio, sin `update-error.log`, `health=1.0.4`, `MainWindowHandle=0`, `.env`, datos, usuarios, documentos y respaldo intactos, `Detener-DocLenz.bat` exit 0, 0 listeners); evidencia T01 revisada (`1.0.3 -> 1.0.4` real y derivado). Residuales no bloqueantes `L01`, `L02`, `I01`, `I03` (LOW/INFO, `DEFER`). |
| `CA-03` | **CONFORME** (alcance Auditor) | **Paquetes finales:** exactamente 2 en `dist-releases/` (ignorado por Git), recalculados independientemente: `doclenz-update-v1.0.4.zip` 1 049 636 B SHA-256 `cbb978e4...857d6` (118 entradas/117 archivos, manifiesto `version=1.0.4`/`format_version=1`/`app=doclenz`, `VERSION=1.0.4`, 117/117 hashes/tamanos reales, 0 prohibidos, 0 excluidos, ausentes `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1`, presente `tools/dist/README-INSTALACION.txt`, `updater.py` nuevo con prefijo+exclusion+worker staged y `apply-update.ps1` nuevo con limpieza reintentos, VBS/Detener/Iniciar-DocLenz.bat y `frontend/dist`, paridad byte a byte con `HEAD 6b11c4e`); `doclenz-installer-v1.0.3.zip` 1 047 897 B SHA-256 `33afb3af...7fc` (4 entradas exteriores exactas, script exterior == repo con whitelist `tools/dist/`, uv pin 0.13.15+SHA-256, OCR/FastEmbed, bootstrap, VBS/Detener, sin `Invoke-Expression`; payload embebido `1.0.3` 118/117, 117/117 hashes/tamanos, 0 prohibidos/excluidos, unica diferencia de archivos vs payload `1.0.4` = `VERSION`, manifiesto difiere solo en `version`/`built_at`). **Arbol Git:** `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` siguen `1.0.3`; 0 residuos `1.0.4` en archivos versionados/producto; `dist-releases/` no versionado. **Prueba real 1 paso:** evidencia T01 revisada `1.0.3 -> 1.0.4` con worker del payload y centinela ausente, `health=1.0.4`, `MainWindowHandle=0`, `$job` limpio, datos intactos; el Tester concurrente ejecuta el ciclo final desde el instalador/payload y el Gate E2E; sus cambios E2E concurrentes revisados (`test_imp20_production.py`, `test_imp23_clean_copy.py` y nuevo `test_imp23b_clean_install_update.py`) actualizan hashes/conteos/whitelist y añaden el ciclo real aislado `1.0.3 -> 1.0.4` sin debilitar aserciones, y no fueron tocados por el Auditor. |

---

## 5. Verificación de paquetes y hashes

| Paquete (en `dist-releases/`, no versionado) | Tamaño (B) | SHA-256 recalculado | Entradas / contenido | Resultado |
|---|---:|---|---|---|
| `doclenz-update-v1.0.4.zip` | **1 049 636** | `cbb978e4c7183bd7ce413e8645c9a0e68b12b4706a82b4d81bee2eb88b3857d6` | 118 entradas = `manifest.json` + 117 archivos; `version=1.0.4`, `format_version=1`, `app=doclenz`, `VERSION=1.0.4`; 117/117 SHA-256 y tamaños correctos; 0 prohibidos; 0 excluidos; 0 colisiones case-insensitive; `tools/dist/` con 5 archivos incluido `README-INSTALACION.txt`; `updater.py`, `apply-update.ps1`, scripts, README y VBS idénticos a `HEAD 6b11c4e` | **OK** |
| `doclenz-installer-v1.0.3.zip` | **1 047 897** | `33afb3afbc07c670c088f3ef1fd559a1dd9c562772290e37b3efa06b608097fc` | 4 entradas exteriores exactas: `Instalar-DocLenz.bat` (338 B), `README-INSTALACION.txt` (3 361 B), `doclenz-update-v1.0.3.zip` (1 049 634 B), `scripts/install-doclenz.ps1` (17 243 B); exterior idéntico a `tools/dist`; payload embebido `1.0.3` 118/117, 117/117 hashes/tamaños, 0 prohibidos/excluidos, unica diferencia de archivos vs payload `1.0.4` = `VERSION`, manifiesto difiere solo en `version`/`built_at` | **OK** |

Comprobaciones adicionales de paquete:
- `dist-releases/` contiene exactamente los 2 ZIP esperados; `git ls-files dist-releases` = 0; `.gitignore:33 dist-releases/` los cubre; sin artefactos viejos `v1.0.0`/`v1.0.1`/`v1.0.2`/bridge.
- Payload `doclenz-update-v1.0.3.zip` embebido: SHA-256 recalculado `de02e11a5ba9990f2b81b1af2bb07b0ef336330e51e355e68127290dd143fa97`.
- Sin `data/`, `.backups/`, `.git/`, `.venv/`, `node_modules/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/`, `docs/sdd/`, `.env*`, `*.db`/`*.sqlite*`, `__pycache__`, `*.pyc`, `Generar-Release.bat` ni rutas fuera de whitelist.
- `tools/dist/` del update incluye exactamente `Detener-DocLenz.bat`, `Iniciar-DocLenz.bat`, `Iniciar-DocLenz.vbs`, `README-INSTALACION.txt` y `apply-update.ps1`; `install-doclenz.ps1` e `Instalar-DocLenz.bat` solo existen en el exterior del instalador.
- Arbol Git en `1.0.3`: `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json`; 0 coincidencias de `1.0.4` en archivos versionados/producto; `frontend/dist` no rastreado.

---

## 6. Estáticos, pruebas focales, higiene y teardown

| Verificación | Resultado | Evidencia |
|---|---|---|
| `ruff check .` (backend) | All checks passed! (exit 0) | `IMP23b-auditor-static-hygiene.txt` |
| `mypy --strict` (backend) | Success: no issues found in 95 source files (exit 0) | `IMP23b-auditor-static-hygiene.txt` |
| `tsc --noEmit` / `eslint src` | exit 0 / exit 0 | `IMP23b-auditor-static-hygiene.txt` |
| `pnpm build` (`tsc --noEmit && vite build`) | exit 0; bundle `index-DJFIb4Kq.css` (60.65 kB) e `index-b2poRblz.js` (604.81 kB); solo aviso informativo de chunk >500 kB | `IMP23b-auditor-static-hygiene.txt` |
| `uv lock --check` | Resolved 76 packages (exit 0) | `IMP23b-auditor-static-hygiene.txt` |
| `uv audit` | Found no known vulnerabilities and no adverse project statuses in 75 packages (exit 0) | `IMP23b-auditor-static-hygiene.txt` |
| `pnpm audit` | No known vulnerabilities found (exit 0) | `IMP23b-auditor-static-hygiene.txt` |
| `export-contracts.py --check` | Contratos sincronizados, hashes válidos; 0 drift (exit 0) | `IMP23b-auditor-static-hygiene.txt` |
| `test_contract_guard.py` | 4 passed (guardia 4/4); OpenAPI 41 paths / 49 `operationId` únicos | `IMP23b-auditor-focal-tests.txt` |
| Parser Windows PowerShell 5.1 + `Invoke-Expression` | `PARSE_OK` `apply-update.ps1` (3650 tokens) e `install-doclenz.ps1` (2856 tokens); PS 5.1.26100.10248; 0 `Invoke-Expression` | `IMP23b-auditor-static-hygiene.txt` |
| Pruebas focales backend (8 archivos unit/integración) | **140 passed, 2 skipped** en 39.67 s (0 failed) | `IMP23b-auditor-focal-tests.txt` |
| Sondas independientes whitelist/ZIP/build-release | Matriz y ZIP sintéticos según `CA-01`; workdir de sonda eliminado | `IMP23b-auditor-code-verification.txt` |
| `check-hygiene.py` | **0 findings (P4=0, no secrets or prohibited indexed files)** | `IMP23b-auditor-static-hygiene.txt` |
| `Test-Path temporary` | `False` (ausente; no recreado) | `IMP23b-auditor-static-hygiene.txt` |
| `tests/.tmp` | Sin restos propios del Auditor (temporales eliminados); contiene solo el workdir activo del Tester concurrente (`imp23b-ca03-7b1f0c1a2b184843`), no tocado | `IMP23b-auditor-static-hygiene.txt` |
| cambios E2E concurrentes del Tester | Revisados sin debilitar: `tests/e2e/test_imp20_production.py` (whitelist 5+4, 118/117, README/excluidos, hashes finales, test real `1.0.3 -> 1.0.4`), `tests/e2e/test_imp23_clean_copy.py` (payload embebido `1.0.3`, 118/117, README/excluidos) y nuevo `tests/e2e/test_imp23b_clean_install_update.py` (ciclo real aislado sin mocks, centinela, health/Footer `1.0.4`, datos/`.env`/respaldos intactos, reinicio silencioso); no tocados por el Auditor | `IMP23b-auditor-static-hygiene.txt` |
| Git / remoto / push | `HEAD 6b11c4e`; `git remote -v` 0 lineas; sin commit ni push del Auditor; `dist-releases/` ignorado | `IMP23b-auditor-static-hygiene.txt` |

**Calidad de pruebas revisadas:** las pruebas nuevas de `IMP23B-T01` cubren whitelist 5+4, aceptación de archivos nuevos bajo `tools/dist/` en inspección/aplicación, rechazo case-insensitive de `Generar-Release.bat` (4 variantes) con 422 sin tocar `VERSION`, respaldos ni staging, protegidos/traversal/absolutas, preferencia del worker staged con argv seguro, fallback por ausencia/directorio/reparse/escape real con junction, `UPDATE_APPLY_FAILED` sin `Popen`, `UPDATE_HASH_MISMATCH` sin `Popen`, empaquetado con `nota-prueba.txt` y omisión de los 3 excluidos, CLI `--version 1.0.4` sin tocar `VERSION` del repo, y prueba real PowerShell de `Assert-Safe*`. Las pruebas existentes actualizadas no se debilitaron: solo se ajustaron conteos/constantes a 5+4 y 118/117, se añadieron aserciones de README/excluidos/prohibidos y se amplió la cobertura real Windows. La limitación de fault-injection en reintentos de limpieza/fallo de relanzamiento se registra como `I03` INFO.

---

## 7. Higiene, teardown, commit y push

- **P4 = 0:** `check-hygiene.py` = `0 findings (P4=0, no secrets or prohibited indexed files)` tras cada escritura y al cierre; este reporte y sus 4 evidencias no contienen rutas absolutas del host, secretos, credenciales ni rutas API con `/` inicial (se usan rutas relativas, `api/v1/...` y placeholders).
- **Privacidad:** no se imprimieron valores de `.env`, tokens, contraseñas ni hashes de credenciales; las pruebas y sondas usan datos 100 % sintéticos.
- **Confinamiento:** `<CLEAN_INSTALL_ROOT>` no leído/escrito/ejecutado; sin scratch en `%TEMP%`; `temporary/` ausente y no recreado; temporales propios del Auditor bajo `tests/.tmp` eliminados; `tests/.tmp` conserva solo el workdir del Tester concurrente (`imp23b-ca03-7b1f0c1a2b184843`), no tocado; sin listeners ni procesos abiertos por el Auditor.
- **Estado Git:** `HEAD` permanece en `6b11c4e`; sin commit ni `git push`; sin remoto configurado (`G-12` cerrado). Archivos ajenos/concurrentes no tocados por el Auditor: `.pi/`, `reports/implementation/IMP23b/evidence/IMP23B-T02-release-verification.txt` y los cambios E2E del Tester (`tests/e2e/test_imp20_production.py` y `tests/e2e/test_imp23_clean_copy.py` modificados; `tests/e2e/test_imp23b_clean_install_update.py` nuevo), revisados sin debilitamiento; los únicos artefactos añadidos por el Auditor son este reporte y las 4 evidencias `IMP23b-auditor-*`. `reports/implementation/IMP23b/` no fue tocado.
- **Límite declarado:** el Auditor no reejecutó el Gate E2E completo, las suites completas ni las pruebas reales Windows (los ejecuta el Tester concurrente); revisó su código, evidencias y consistencia de paquetes. El dictamen funcional final `PASSED` corresponde al Tester.

---

## 8. Firma

- Auditor independiente (`IMP23B-T02`): OpenCode Harness · `2026-12-17`
- Base: `HEAD 6b11c4e` · Dictamen: **`READY_WITH_CONCERNS`** (0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`; `L01`–`L02` LOW e `I01`–`I03` INFO, `DEFER`, sin `G-10`).
