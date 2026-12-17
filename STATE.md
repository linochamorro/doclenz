# Estado operativo — DocLenz

| Campo | Valor |
|---|---|
| **Última actualización** | `2026-12-17` (`P-05-IMP23b` **CERRADO — CONFORME / PASSED**: whitelist por prefijo `tools/dist/` con exclusión case-insensitive de `Generar-Release.bat`, ejecución del `apply-update.ps1` del payload verificado con fallback seguro, limpieza robusta de `$job` sin bloquear relanzamiento, prueba real 1 paso `v1.0.3 → v1.0.4`; Gate E2E **110/110** (111 nodos), backend 1208+1208, frontend 805/805; paquetes finales `doclenz-installer-v1.0.3.zip` y `doclenz-update-v1.0.4.zip`) |
| **Estructura del proyecto** | `Canónica completa` |
| **Fase actual** | `P-05-IMP23b CERRADO (CONFORME / PASSED) — LISTO PARA LA PRUEBA FINAL DE LINO: INSTALACIÓN LIMPIA v1.0.3 (doclenz-installer-v1.0.3.zip) Y ACTUALIZACIÓN EN 1 PASO v1.0.3 → v1.0.4 (doclenz-update-v1.0.4.zip)` |
| **Única tarea o bloque autorizado** | `Prueba final de Lino con reports/verification/P05-IMP23b-architect.md §4 sobre su instalación DocLenz del disco C:: (1) instalación limpia v1.0.3 con dist-releases/doclenz-installer-v1.0.3.zip (1 047 897 B; SHA-256 33afb3afbc07c670c088f3ef1fd559a1dd9c562772290e37b3efa06b608097fc; carpeta destino vacía o nueva; internet para uv/Python/deps/OCR; FastEmbed opcional) y verificación de boleta 201/Evals 201/Footer v1.0.3; (2) actualización real en 1 paso v1.0.3 → v1.0.4 con dist-releases/doclenz-update-v1.0.4.zip (1 049 636 B; SHA-256 cbb978e4c7183bd7ce413e8645c9a0e68b12b4706a82b4d81bee2eb88b3857d6) sin puentes, verificando Footer/Sistema v1.0.4, lanzador silencioso y datos intactos; después revisión CTO y decisión sobre publicación G-12 (cerrado: sin remoto ni push en este paquete)` |
| **Último dictamen verificado** | `P-05-IMP23b CONFORME / PASSED (Architect OpenCode): IMP23B-T01..T02; whitelist exacta 5 + prefijos 4 (tools/dist/) sincronizada en updater.py/apply-update.ps1/install-doclenz.ps1/build-release.py; tools/dist/Generar-Release.bat rechazado case-insensitive; build-release omite Generar-Release.bat/Instalar-DocLenz.bat/install-doclenz.ps1 del update e incluye README-INSTALACION.txt y archivos nuevos permitidos; launch_managed_update usa job_dir/payload/tools/dist/apply-update.ps1 solo si regular/no-reparse/confinado con fallback seguro y UPDATE_APPLY_FAILED; apply-update.ps1 limpia $job con 5 reintentos sin bloquear shortcuts/relanzamiento y rollback intacto; TDD RED->GREEN 20 unit + 2 reales Windows managed 1.0.3->1.0.4 con centinela del worker instalado ausente, worker payload ejecutado, $job/.update-staging limpios, MainWindowHandle=0, health 1.0.4, datos intactos; ciclo real limpio aislado desde payload instalador v1.0.3: boletas PNG 201 10.781s y JPG 201 2.484s, Evals 201 7.375s, update v1.0.4 real 1 paso 200 5.047s, PID viejo 2.953s, health 14.844s, Footer v1.0.4, 5 archivos tools/dist copiados, datos/usuarios/.env/respaldos intactos; Gate E2E 110/110 escenarios (111 nodos), 0 pageerror/5xx, 0 muletas; backend 1208+1208 (5 skipped), frontend 805/805 (97 archivos), ruff, mypy(95/100), tsc, eslint, build, lock, uv y pnpm audit 0, contratos 0 drift/guardia 4/4 (49 operationId); Auditor READY_WITH_CONCERNS 0 CRITICAL/HIGH/MEDIUM (L01/L02 LOW e I01-I03 INFO defer), Tester CONFORME; paquetes finales en dist-releases/ no versionado: installer v1.0.3 1 047 897 B SHA-256 33afb3af...097fc (payload embebido 1 049 634 B SHA-256 de02e11a...3fa97, 118/117) y update v1.0.4 1 049 636 B SHA-256 cbb978e4...3857d6 (118/117 entradas, 0 prohibidos); VERSION versionada sigue 1.0.3; higiene 0 (P4=0), temporary/tests.tmp ausentes, 0 listeners, 0 push` |
| **Último dictamen verificado** | `P-05-IMP23 CONFORME / PASSED (Architect OpenCode) + HOTFIX v1.0.2: IMP23-T01..T03; FastEmbed confinado (FASTEMBED_CACHE_PATH, local_files_only, CLI model_assets idempotente) y provisión OCR obligatoria/embeddings no fatal; 503 OCR_MODEL_UNAVAILABLE en upload/reextraccion/import-folder/stream/import-batch/Evals sin fugas y query/search degradados a lexico; Iniciar-DocLenz.vbs + .bat Hidden con data/logs/doclenz.log y rotacion 5 MB + Detener-DocLenz.bat confinado al .venv; accesos directos migrados; whitelists 9+3; version 1.0.3 sincronizada y validada; mensajes ES/EN y fallback Footer v1.0.3; Gate 110/110 (111 nodos), copia limpia CA-05 3/3 y managed 1.0.2->1.0.3 PASSED; backend 1169+1169, frontend 805/805, ruff, mypy(95), tsc, eslint, build, lock, uv y pnpm audit 0, contratos 0 drift/guardia 4/4 (49 operationId); Auditor READY_WITH_CONCERNS 0 C/H/M (L01/L02 LOW e I01-I03 INFO defer); HOTFIX: causa raiz real v1.0.2 (whitelist historica 7+3 sin .vbs/Detener y worker instalado antiguo) reproducida con updater real d8892c9 (422 INVALID_UPDATE_ARCHIVE), corregida con build-release.py --legacy-bridge -> doclenz-update-v1.0.2-bridge.zip (14 364 B SHA-256 c3ca5a87...443f, 4 archivos, compatible v1.0.2); verificado end-to-end real legacy aislado: v1.0.3 422 en v1.0.2 -> puente 200 same-version -> v1.0.3 200 116 archivos -> health 1.0.3 23.438s, OCR SHA exactos, .env+FASTEMBED_CACHE_PATH, accesos migrados, datos intactos, upload boleta 201; tests imp23_legacy_bridge 4/4 RED->GREEN, uv sync frozen OK; higiene 0 (P4=0), temporary/tests.tmp ausentes, 0 listeners, dist-releases no versionado, 0 push` |
| **Último dictamen verificado** | `P-05-IMP8 CONFORME / PASSED (Architect OpenCode): IMP8-T01..T02; accesos rápidos reales en Inicio (subir/importar/buscar), progreso individual por fases 0-35-92-100 sin texto duplicado, campos largos completos (textarea/pre-wrap) y modal de carpeta exclusivo; Auditor READY_WITH_CONCERNS sin CRITICAL/HIGH/MEDIUM (A01/A02/A03/I01 corregidos), Tester CA-01..CA-04 PASSED, Gate E2E 64/64, backend 693+693, frontend 404/404, contratos 0 drift/guardia 4/4, uv/pnpm audit 0, higiene 0, IMP/IMP2 intactos, 0 push` |
| **Harness en curso** | `OpenCode Harness (P-05-IMP11 CERRADO)` |
| **Gate Git (G-6) y archivos IA en GitHub (G-6b)** | `Git: commits locales en main (hasta 6b11c4e + cierre P-05-IMP23b); SIN remoto ni git push (G-12 cerrado) · Archivos agentes/IA en GitHub: ABIERTO (permitidos, P4 = 0)` |
| **Otros gates abiertos** | `G-5 (APIs LLM reales NO autorizadas), G-7 (Docker NO autorizado), G-10 · G-11 EJECUTADO (temporary/ eliminado físicamente 2026-12-15) · G-12 CERRADO (publicación GitHub pendiente de aprobación tras la prueba de actualización de Lino)` |

## 1. Trabajo en curso
**`P-05-IMP23b` cerrado como `CONFORME / PASSED` (`2026-12-17`, HEAD `6b11c4e` + cierre)** — 3/3 criterios `CA-01`..`CA-03` y 2/2 tareas. **Updater forward-compatible:** whitelist exacta 5 + prefijos 4 incluyendo `tools/dist/` en `updater.py`, `apply-update.ps1`, `install-doclenz.ps1` y `build-release.py`, con exclusión case-insensitive de `tools/dist/Generar-Release.bat` (y de `Instalar-DocLenz.bat`/`install-doclenz.ps1` solo en el empaquetador de updates). `launch_managed_update()` ejecuta el `apply-update.ps1` **del payload verificado** (`job_dir/payload/tools/dist/apply-update.ps1`) solo si es archivo regular, no reparse y está confinado en `job_dir`, con fallback seguro al instalado; `apply-update.ps1` limpia `$job` con reintentos en `try/catch` sin bloquear accesos directos ni relanzamiento silencioso. **Prueba real 1 paso** en copia limpia aislada (payload del instalador final `v1.0.3`): boletas sintéticas PNG/JPG `201`, Evals `201`, `doclenz-update-v1.0.4.zip` aplicado en un solo paso (`200 restarting` `5.047 s`, PID viejo `2.953 s`, health `1.0.4` `14.844 s`, `MainWindowHandle=0`, Footer UI `DocLenz v1.0.4`, centinela del worker instalado ausente, worker del payload ejecutado, `$job`/`.update-staging` limpios, archivos `tools/dist/` copiados, datos/usuarios/`.env`/respaldos intactos). **Paquetes finales en `dist-releases/` (no versionados, exactamente 2):** `doclenz-installer-v1.0.3.zip` (1 047 897 B; SHA-256 `33afb3afbc07c670c088f3ef1fd559a1dd9c562772290e37b3efa06b608097fc`; payload embebido v1.0.3 1 049 634 B SHA-256 `de02e11a5ba9990f2b81b1af2bb07b0ef336330e51e355e68127290dd143fa97` 118/117, 0 prohibidos) y `doclenz-update-v1.0.4.zip` (1 049 636 B; SHA-256 `cbb978e4c7183bd7ce413e8645c9a0e68b12b4706a82b4d81bee2eb88b3857d6`; 118/117 entradas, 0 prohibidos, excluidos ausentes). Árbol Git en `1.0.3` sin residuos `1.0.4`. Guía final para Lino en `reports/verification/P05-IMP23b-architect.md §4`.

**Resultados finales:** Gate E2E **110/110** escenarios (111 nodos), 0 `pageerror`/5xx, 0 muletas; backend **1208+1208** (+5 skipped); frontend **805/805** (97 archivos); contratos 0 drift/guardia 4/4 (**49 `operationId`**); `ruff`/`mypy --strict` (95/100)/`tsc`/`eslint`/`build`/`uv lock --check`/`uv audit`/`pnpm audit` 0; higiene 0 (P4 = 0); `temporary/` y `tests/.tmp/` ausentes; `docs/images/` 16 PNG `imp-*`; `dist-releases/` exactamente 2 ZIP finales ignorados por Git; 0 push. Auditor `READY_WITH_CONCERNS` 0 CRITICAL/HIGH/MEDIUM (`L01`/`L02` LOW e `I01`–`I03` INFO no bloqueantes, `DEFER`; sin `G-10`).

**`P-05-IMP23` cerrado como `CONFORME / PASSED` (`2026-12-17`, HEAD `853a426` T01+T02 + cierre)** — 5/5 criterios `CA-01`..`CA-05` y 3/3 tareas. Se remediaron los hallazgos `H-01`..`H-09` de `IMP23-AUDIT`: provisión automática y confinada de modelos OCR (`PP-OCRv6`) y FastEmbed (`FASTEMBED_CACHE_PATH`, caché local `local_files_only`, CLI idempotente `python -m app.adapters.embeddings.model_assets`) en instalador y actualizador; `503 OCR_MODEL_UNAVAILABLE` en carga individual, reextracción, lote/carpeta/stream y Evals con mensajes ES/EN sin «Archivo ilegible» ni `500`; `query`/búsqueda híbrida degradados a léxico; lanzador 100 % silencioso (`Iniciar-DocLenz.vbs` + `.bat` con `-WindowStyle Hidden`, log `data/logs/doclenz.log` y rotación ~5 MB) y `Detener-DocLenz.bat` confinado al `.venv`; accesos directos «DocLenz» (wscript+VBS) y «Detener DocLenz» creados/migrados; whitelists 9+3 sincronizadas; versión **1.0.3** sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` y fallback; validador de versiones en `build-release.py`, whitelist de instalador endurecida y README actualizado. Prueba real en copia limpia aislada: provisión OCR `7.297 s` (idempotente `0.454 s`), FastEmbed `42.093 s` (`252 141 277 B`, idempotente `4.531 s`), uploads reales boleta PNG/JPG y factura JPG `201`, búsqueda híbrida `200`, Evals `201` (`8.234 s`), y actualización `managed=True` `1.0.2 → 1.0.3` (`9.531 s`, PID viejo `1.266 s`, health `20.062 s`) con datos intactos y `MainWindowHandle=0`. Paquetes reales en `dist-releases/` (no versionados): `doclenz-update-v1.0.3.zip` (1 047 504 B; SHA-256 `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced`; 117 entradas/116 archivos, 0 prohibidos) y `doclenz-installer-v1.0.3.zip` (1 045 768 B; SHA-256 `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16`; 4 entradas, payload idéntico). Guía de actualización `v1.0.2 → v1.0.3` para Lino en `reports/verification/P05-IMP23-architect.md §5`.

**Resultados finales:** Gate E2E **110/110** escenarios (111 nodos) + copia limpia CA-05 **3/3** PASSED, `produccion/update` 6/6 + forzada sin `dist-releases` 1/1; backend **1169+1169** (+5 skipped); frontend **805/805** (97 archivos); contratos 0 drift/guardia 4/4 (**49 `operationId`**); `ruff`/`mypy --strict` (95)/`tsc`/`eslint`/`build` 0; `uv lock --check` OK; `uv audit` 0; `pnpm audit` 0; higiene 0 (P4 = 0); `temporary/` y `tests/.tmp/` ausentes; 16 PNG `imp-*`; `dist-releases/` con los 2 ZIP `v1.0.3` no versionados; 0 push. Auditor `READY_WITH_CONCERNS` 0 CRITICAL/HIGH/MEDIUM (`L01`/`L02` LOW e `I01`-`I03` INFO no bloqueantes, `DEFER`; sin `G-10`).

**`P-05-IMP23` — HOTFIX `v1.0.2 → v1.0.3` (`2026-12-17`)**: Lino reportó en Configuración → Sistema → Actualización del sistema el error «El archivo no es un paquete .zip válido o está dañado.» al seleccionar `doclenz-update-v1.0.3.zip` sobre su instalación `v1.0.2`. Causa reproducida con el `updater.py` real de `v1.0.2` (`d8892c9`): su whitelist histórica (7 exactos + 3 prefijos) no incluye los dos archivos nuevos de `v1.0.3` (`tools/dist/Iniciar-DocLenz.vbs`, `Detener-DocLenz.bat`) → `422 INVALID_UPDATE_ARCHIVE`; además el worker instalado antiguo no conoce provisión/migración. Solución: `build-release.py --legacy-bridge` genera `doclenz-update-v1.0.2-bridge.zip` (14 364 B; SHA-256 `c3ca5a87941b6ad6ed02ce27a7673f5d5b0cdc18f5f5c04469cce9ec9472443f`; manifiesto `1.0.2`, 4 archivos compatibles con la whitelist antigua: `updater.py` nuevo, `apply-update.ps1` nuevo e `Iniciar-DocLenz.bat` nuevo). Lino debe aplicar **primero el puente** (aviso de misma versión es normal) y **después `doclenz-update-v1.0.3.zip`**. Verificación real contra un `v1.0.2` auténtico aislado (sin tocar su instalación): `v1.0.3` rechazado con `422 INVALID_UPDATE_ARCHIVE`; puente `200` → health `1.0.2`; `v1.0.3` `200` (`116` archivos) → health `1.0.3` en `23.438 s`, OCR con SHA exactos, `.env` + `FASTEMBED_CACHE_PATH`, accesos migrados, datos intactos y boleta PNG `201`; `uv sync --frozen` OK; nuevo test `tests/unit/test_imp23_legacy_bridge.py` 4/4. Guía corregida en `reports/verification/P05-IMP23-hotfix-architect.md §4` (deja sin efecto la aplicación directa descrita en `P05-IMP23-architect.md §5` para instalaciones `v1.0.2`).

**`P-05-IMP22` cerrado como `CONFORME / PASSED` (`2026-12-16`, HEAD `a55bfc8` T01 + `78443ae` T02 + cierre)** — 3/3 tareas y 3/3 criterios. Se corrigió el reinicio gestionado real en Windows (`managed=True`): `running_under_uvicorn()` detecta `uvicorn`/`python -m uvicorn` sin activarse en `pytest`, `schedule_process_shutdown` intenta `SIGINT` y un watchdog daemon de 1.5 s cierra limpiamente con `os._exit(0)` en Windows; `tools/dist/apply-update.ps1` espera 12 s, valida que el PID sea `python.exe` dentro de `backend/.venv` antes de `Stop-Process -Force` (espera 5 s), usa `uv sync --no-dev --frozen` si cambia `uv.lock`, relanza `Iniciar-DocLenz.bat --no-browser` en éxito y tras rollback, y acepta `-Port`/`-NoBrowser`; `tools/dist/Iniciar-DocLenz.bat` soporta `--no-browser` y `DOCLENZ_PORT` (default 8000). `GET api/v1/health` añade `version: str` (`HealthPayload`), y el **Footer global** muestra `DocLenz v<version>` en todas las páginas (incluido `/login`), junto al selector ES/EN, con fallback de build y refresco al reconectar; `SystemTab` sondea `1500 ms × 60` (~90 s) tolerando fallos transitorios de red y confirma la versión antes de `applied`. Nueva prueba real Windows `managed=True` PASSED (`1.0.1 → 1.0.2`, cierre del PID viejo 1.312 s, reconexión 13.047 s, `.env`, BD, usuarios y documentos intactos). Paquetes reales en `dist-releases/` (no versionados): `doclenz-installer-v1.0.1.zip` (1 038 727 B; SHA-256 `1c8675363cb4ce98e604c16c87712ede9ca1ece015ddbf96e89cf1181711496c`), `doclenz-update-v1.0.2.zip` (1 041 097 B; SHA-256 `201d24d18b0a5123965a50ee7192f70a01fa93aa5a0fc21c1a536ace774abea2`), `doclenz-update-v1.0.1.zip` (1 041 098 B; SHA-256 `c767ba106c60270e416b3e53e287d4ff3eee74ea62cc3929ed4f6eb6f16c2838`) y `doclenz-installer-v1.0.2.zip` extra (1 038 736 B; SHA-256 `5fc85eb0e70f04b25bd97c9873b52460606736feaa31ad147133e8bb6507ed55`). Guía de actualización `v1.0.1 → v1.0.2` para Lino en `reports/verification/P05-IMP22-architect.md §5`.

**Resultados finales:** Gate E2E **109/109** escenarios (110 nodos) + producción/actualización **6/6** (y rama forzada sin `dist-releases/` 6/6); backend **1135+1135** (+5 skipped); frontend **785/785** (93 archivos); contratos 0 drift/guardia 4/4 (**49 `operationId`**); `ruff`/`mypy --strict` (94)/`tsc`/`eslint`/`build` 0; `uv lock --check` OK; `uv audit` 0; `pnpm audit` 0; higiene 0 (P4 = 0); `temporary/` y `tests/.tmp/` ausentes; 16 PNG `imp-*`; `dist-releases/` ignorado por Git; 0 push. Auditor `READY_WITH_CONCERNS` con 0 CRITICAL/HIGH/MEDIUM (`L01`/`L02`/`L03` LOW no bloqueantes; `I01`/`I02` INFO; sin `G-10`).

**`P-05-IMP21` cerrado como `CONFORME / PASSED` (`2026-12-16`, HEAD `4014b69`)** — 3/3 tareas y 3/3 criterios. Se añadió la edición de datos de cuenta en **Configuración → Personal** («Datos de la cuenta» encima de «Cambiar contraseña»): `PATCH api/v1/auth/me` permite cambiar nombre visible, usuario y correo con validación estricta, bloqueo de `role`/`is_active`/`password_hash`/`session_version` (422), `EMPTY_UPDATE` 422, `409 USERNAME_TAKEN`/`EMAIL_TAKEN` sin distinguir mayúsculas y sin invalidar la sesión; el Topbar muestra el nuevo nombre visible al instante sin recargar. Versión **1.0.1** sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` y `frontend/package.json`; paquetes reales en `dist-releases/` (no versionados): `doclenz-update-v1.0.1.zip` (1 039 829 B; SHA-256 `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e`) y `doclenz-installer-v1.0.1.zip` (1 037 470 B; SHA-256 `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead`). Guía de actualización `v1.0.0 → v1.0.1` para Lino en `reports/verification/P05-IMP21-architect.md §5`.

**Resultados finales:** Gate E2E **108/108** escenarios (109 nodos) + producción/actualización **4/4** (y rama forzada sin `dist-releases/` 4/4); backend **1121+1121** (+5 skipped); frontend **771/771** (92 archivos); contratos 0 drift/guardia 4/4 (**49 `operationId`**); `ruff`/`mypy --strict` (99)/`tsc`/`eslint`/`build` 0; `uv lock --check` OK; `uv audit` 0; `pnpm audit` 0; higiene 0 (P4 = 0); `temporary/` y `tests/.tmp/` ausentes; 16 PNG `imp-*`; `dist-releases/` ignorado por Git; 0 push. Auditor `READY_WITH_CONCERNS` con 0 CRITICAL/HIGH/MEDIUM (`L01` cerrado; solo `I01`/`I02` INFO).

**`P-05b-prep` cerrado como `CONFORME / PASSED` (`2026-12-15`, HEAD `ac2c8b0`)** — 3/3 tareas y 6/6 criterios. Repositorio saneado para la candidata **`v1.0.0`**: `temporary/` y `tests/.tmp/` eliminados físicamente (G-11), 14 PNG obsoletos retirados, instalador Windows con `uv 0.13.15` fijado y verificado por SHA-256 antes de extraer más bootstrap interactivo del primer administrador, `Generar-Release.bat`, deuda IMP19 y `playwright`/`pnpm audit` cerrados, `LICENSE` MIT y `README.md` v1.0.0. **Paquetes listos en `dist-releases/` (no versionados) para la prueba de instalación limpia de Lino**: `doclenz-installer-v1.0.0.zip` (1 034 937 B; SHA-256 `e53ebc666da7a8508dbd909605a773ff958d0938d85384a89516a99f12cb1260`) y `doclenz-update-v1.0.0.zip` (1 037 324 B; SHA-256 `778addcb7bd5bd5d14a14013112db43e479cf48ab6c88cb9efea89383fa5bb77`). Guía paso a paso en `reports/verification/P05b-prep-architect.md §5`.

**Resultados finales:** Gate E2E **107/107** (108 nodos) ejecutado sin `temporary/` + dedicada producción/update **3/3** (recheck final 3/3 sobre `ac2c8b0`); backend **1080+1080** (+5 skipped); frontend **755/755**; contratos 0 drift/guardia 4/4 (48 `operationId`); `ruff`/`mypy --strict` (99)/`tsc`/`eslint`/`build` 0; `uv audit` 0; `pnpm audit` 0; higiene 0 (P4 = 0); `temporary/` y `tests/.tmp/` ausentes; 16 PNG `imp-*`; `dist-releases/` ignorado por Git; 0 push. Auditor `READY_WITH_CONCERNS` con 0 CRITICAL/HIGH/MEDIUM (`L01` timeout y `L03` reparse en tools/uv LOW no bloqueantes, sin `G-10`).

**`P-05-IMP20` cerrado como `CONFORME / PASSED` (`2026-12-14`, HEAD `54994d9`, producto `3381cea`)** — 3/3 tareas y 4/4 criterios. Se entregó el borrado de respaldos con confirmación, el modo producción local en `:8000` con versión canónica `1.0.0`, el generador de paquetes con instalador Windows independiente y la actualización ZIP desde Configuración → Sistema. **DocLenz está listo para la validación de Lino** con `reports/verification/P05-IMP20-architect.md §4`.

**Resultados finales:** Gate E2E **107/107** (108 nodos) + prueba dedicada producción/update **3/3**; backend **1076+1076** (+5 skipped); frontend **745/745**; contratos 0 drift/guardia 4/4 (48 `operationId`); `ruff`/`mypy --strict` (99)/`tsc`/`eslint`/`build` 0; `uv audit` 0; higiene 0 (P4 = 0); `temporary/` **intacto** (50); `IMP`/`IMP2` y `docs/images/` intactos; sin `dist-releases/` versionado; 0 push. Auditor `READY_WITH_CONCERNS` con 0 CRITICAL/HIGH/MEDIUM; `L02` LOW a `P-05b` sin `G-10`. `pnpm audit` 1 LOW (`minimatch`, dev) pendiente.

**`P-05-IMP19` cerrado como `CONFORME / PASSED` (`2026-12-12`, HEAD `5bddbeb`, producto `a612f86`)** — 3/3 tareas. Login sin SUNAT, progreso real al importar carpeta, fechas `DD-MM-AAAA`, orden por emisión y respaldo con fecha/hora. Gate **106/106** (107 nodos); backend 988+988; frontend 709/709.

**`P-05-IMP18` cerrado como `CONFORME / PASSED` (`2026-12-11`, HEAD `c25fbf8`)** — 3/3 tareas. Pestañas intactas en zoom, modal 760, respaldos diarios, preventivo oculto y contador con clamp. Gate **102/102**, backend 973+973, frontend 684/684.

**`P-05-IMP17` cerrado como `CONFORME / PASSED` (`2026-12-11`, HEAD `3d3b2f6`)** — 3/3 tareas. Login 1 pantalla, modal ancho, visor sticky, «Ver todos» 1000 y fechas.

**`P-05-IMP16` cerrado como `CONFORME / PASSED` (`2026-12-09`, HEAD `c85a414`)** — 2/2 tareas. Login 2 columnas, duplicados individuales, ruta con «Cambiar» y fix de bulk-edit.

**`P-05-IMP15` cerrado como `CONFORME / PASSED` (`2026-12-07`, HEAD `d9429ba`)** — 3/3 tareas. Duplicados sin redundancia, fechas sin icono y OCR/parser SUNAT multi-formato.

**`P-05-IMP14` cerrado como `CONFORME / PASSED` (`2026-12-07`, HEAD `37c674b`)** — 3/3 tareas. Búsqueda sin Consulta, Evals explicativo con IDs diarios y respaldo/restore que preserva configuraciones.

**`P-05-IMP13` cerrado como `CONFORME / PASSED` (`2026-12-06`, HEAD `6630dd2`)** — 3/3 tareas y 7/7 criterios. Cards del visor, «Atrás» con Búsqueda preservada, export único, LLM fuera, respaldo v2/restore y picker/carpetas. Incidencia `temporary/` declarada para CTO/Lino.

**`P-05-IMP12` cerrado como `CONFORME / PASSED` (`2026-12-05`, HEAD `0501fb5`)** — 3/3 tareas y 6/6 criterios. Impeccable Claro/Oscuro, picker nativo con fallback, «Revisar» + aceptar todo, export/edición en lote y sin puntuación.

**`P-05-IMP11` cerrado como `CONFORME / PASSED` (`2026-12-05`, HEAD `9f06ab3`)** — 3/3 tareas y 4/4 criterios. Drag-to-pan, botón único `Guardar`, fecha de carga local y diálogo «Importar carpeta» solo con «Seleccionar carpeta».

**`P-05-IMP10` cerrado como `CONFORME / PASSED` (`2026-12-03`, HEAD `0a51aad`)** — 3/3 tareas y 5/5 criterios. Se entregaron zoom en el visor, badge «Editado» con guardar/confirmar en lote, progreso vivo de Re-extraer, parser de emisor corregido y selección múltiple con borrado/ver en conjunto en Biblioteca y Búsqueda.

**Resultados finales:** Gate E2E **71/71**; backend **718+718**; frontend **469/469**; contratos 0 drift/guardia 4/4 (36 `operationId`); `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` 0; `uv audit` y `pnpm audit` 0; higiene 0 (P4 = 0); `IMP`/`IMP2` intactos; `temporary/` intacto; 0 push. Auditor `READY_WITH_CONCERNS` sin `CRITICAL/HIGH`; `A01`/`A02`/`A03` corregidos y `A04`–`A09` diferidos a `P-05b` sin `G-10`.

**`P-05-IMP9` cerrado como `CONFORME / PASSED` (`2026-12-02`, HEAD `605ab24`)** — correctivo por el reporte de Lino: sesión de **8 horas** (antes 15 minutos fijos), retorno automático a la ruta interrumpida tras el login (`/import-review` incluido) y **«Seleccionar archivos» restaurado** junto a «Seleccionar carpeta» para evitar el aviso nativo de Chrome. **DocLenz está listo para la validación de Lino** con `reports/verification/P05-IMP9-architect.md §4`.

**Resultados finales:** Gate E2E **65/65**; backend **694+694**; frontend **421/421**; contratos 0 drift/guardia 4/4; `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` 0; `uv audit` y `pnpm audit` 0; higiene 0 (P4 = 0); `IMP`/`IMP2` intactos; `temporary/` intacto; 0 push. Auditor `READY_WITH_CONCERNS` sin `CRITICAL/HIGH/MEDIUM`; `A01`/`A02`/`A03` corregidos y residuales de copy/*idle timeout* diferidos a `P-05b` sin `G-10`.

**`P-05-IMP8` cerrado como `CONFORME / PASSED` (`2026-12-02`, HEAD `7cd333a`)** — 2/2 tareas y 4/4 criterios. Inicio ya ejecuta acciones reales (subir comprobante, importar carpeta y buscar con foco), la carga individual muestra progreso por fases sin texto duplicado, el visor/editor presenta los campos largos completos y el modal de importación es exclusivo de carpetas. **DocLenz está listo para la validación de Lino** con `reports/verification/P05-IMP8-architect.md §4`.

**Resultados finales:** Gate E2E **64/64**; backend **693+693**; frontend **404/404**; contratos 0 drift/guardia 4/4 (35 `operationId`); `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` en 0; `uv audit` y `pnpm audit` 0; higiene 0 (P4 = 0); `IMP`/`IMP2` intactos; `temporary/` intacto; 0 push. Auditor `READY_WITH_CONCERNS` sin `CRITICAL/HIGH/MEDIUM`; `A01`/`A02`/`A03`/`I01` corregidos y `A04`–`A06`/`I02`–`I07` diferidos a `P-05b` sin `G-10`.

**Paso 0 — `P-05-IMP8` en OpenCode Harness (`2026-12-02`):** acceso operativo real confirmado y declarado en `reports/implementation/IMP8/IMP8-T01-task.md §1` — cinco contratos de rol legibles en `.agents/roles/`, invocación efectiva de subagentes independientes `Developer`, `Designer`, `Auditor` y `Tester` (sesiones hijas separadas, sin suplantación, ruta del proyecto solo en memoria) y seis skills presentes/expuestas (`.agents/skills/`): `browser-qa`, `impeccable`, `root-cause-diagnosis`, `security-audit`, `performance-review`, `ui-ux-pro-max`. Sin `NEEDS_CONTEXT`.

**`P-05-IMP7` cerrado como `CONFORME / PASSED` (`2026-12-02`, HEAD `9fbccaa`)** — 3/3 tareas y 4/4 criterios. Se entregó la selección múltiple de archivos y carpetas con resumen previo, el progreso real archivo por archivo, la detección de duplicados por `tipo+serie+correlativo` con decisión explícita y reemplazo seguro, y el regreso a Revisión de lote conservando el borrador. **DocLenz está listo para la validación de Lino** con `reports/verification/P05-IMP7-architect.md §4`.

**Resultados finales:** Gate E2E **61/61**; Tester independiente **52/52** en vivo (3/3 corridas); backend **693+693**; frontend **373/373**; contratos 0 drift/guardia 4/4 (35 `operationId`); `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` en 0; `uv audit` y `pnpm audit` 0; higiene 0 (P4 = 0); `IMP`/`IMP2` intactos; `temporary/` intacto; 0 push. Auditor `READY_WITH_CONCERNS` sin `CRITICAL/HIGH`; `A01`/`A02`/`A05`/`A06`/`A11` corregidos y `A03`/`A04`/`A07`–`A10` diferidos a `P-05b` sin `G-10`.

**Causa raíz corregida durante el bloque:** el `PATCH /documents/{id}/receipt` confirmaba siempre el documento (se añadió `keep_draft` retrocompatible) y el 100 % del progreso no se pintaba antes de navegar (React 18; corregido con `flushSync` + frame y regresión real).

**Paso 0 — `P-05-IMP7` en OpenCode Harness (`2026-12-02`):** acceso operativo real confirmado y declarado en `reports/implementation/IMP7/IMP7-T01-task.md §1` — cinco contratos de rol legibles en `.agents/roles/`, invocación efectiva de subagentes independientes `Developer`, `Designer`, `Auditor` y `Tester` (sesiones hijas separadas, sin suplantación, ruta del proyecto solo en memoria) y seis skills presentes/expuestas (`.agents/skills/`): `browser-qa`, `impeccable`, `root-cause-diagnosis`, `security-audit`, `performance-review`, `ui-ux-pro-max`. Sin `NEEDS_CONTEXT`.

**`P-05-IMP6` cerrado como `CONFORME / PASSED` (`2026-12-02`, HEAD `9bf4c6a`)** — 3/3 tareas y 5/5 criterios. Se entregó el visor con regreso a Biblioteca, selector nativo de carpeta con `import-batch` draft, búsqueda sobre datos estructurados, filtros ordenados con rango de montos y exportación Excel segura. **DocLenz está listo para la validación de Lino** con `reports/verification/P05-IMP6-architect.md §4`.

**Resultados finales:** Gate E2E **57/57**; backend **667+667**; frontend **337/337**; contratos 0 drift/guardia 4/4; `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` en 0; `uv audit` y `pnpm audit` 0; higiene 0 (P4 = 0); `IMP`/`IMP2` intactos; `temporary/` intacto; 0 push. Auditor `READY_WITH_CONCERNS` sin `CRITICAL/HIGH`; `A01`/`A02`/`A03` corregidos y `A04`–`A07` LOW diferidos a `P-05b`.

**Paso 0 — `P-05-IMP6` en OpenCode Harness (`2026-12-01`):** acceso operativo real confirmado y declarado en `reports/implementation/IMP6/IMP6-T01-task.md §1` — cinco contratos de rol legibles en `.agents/roles/`, invocación efectiva de subagentes independientes `Developer`, `Designer`, `Auditor` y `Tester` (sesiones hijas separadas, sin suplantación, ruta del proyecto solo en memoria) y seis skills presentes/expuestas (`.agents/skills/`): `browser-qa`, `impeccable`, `root-cause-diagnosis`, `security-audit`, `performance-review`, `ui-ux-pro-max`. Sin `NEEDS_CONTEXT`.

**Dependencia autorizada:** `openpyxl` (paquete IMP6), única dependencia nueva; `uv audit = 0` (74 paquetes).

**`IMP4-T07` cerrado (`2026-11-28`, HEAD `8f12288`) — auditoría integral de solo lectura: `NO CONFORME` para `P-05b` sin correcciones.** `Tester` en vivo (58 escenarios, escritorio/móvil, Claro/Oscuro, ES/EN, 0 muletas) y `Auditor` estático entregaron un inventario deduplicado de **0 `CRÍTICA` / 7 `ALTA` / 13 `MEDIA` / 8 `BAJA`** más 7 diferidos. Se confirmaron `H-BASE-01` (imagen no auto-carga), `H-BASE-02` (OCR visible en pestaña Imagen) y `H-BASE-03` (multipágina siempre página 1). Los `ALTA` incluyen lote confirmado antes de «Guardar lote», «Volver a cargar» que borra, citas no verificables, búsqueda híbrida sin embeddings y cuota/403. **0 HTTP 5xx, 0 `pageerror`**; higiene 0 (P4 = 0), teardown 0, 0 push.

**Paso 0 — `IMP4-T07` en OpenCode Harness (`2026-11-28`):** acceso operativo real confirmado y declarado en `reports/implementation/IMP4/IMP4-T07-audit-task.md §1` — cinco contratos de rol legibles en `.agents/roles/`, invocación efectiva de subagentes independientes `Auditor` y `Tester` (sesiones hijas separadas, sin suplantación, ruta del proyecto solo en memoria) y seis skills presentes/expuestas (`.agents/skills/`): `browser-qa`, `impeccable`, `root-cause-diagnosis`, `security-audit`, `performance-review`, `ui-ux-pro-max`. Sin `NEEDS_CONTEXT`.

**`IMP4-T06` cerrado como `CONFORME / PASSED` (`2026-11-28`, HEAD `a0d756e`)** — inconsistencia real detectada por Lino: Inicio mostraba 0 comprobantes y `/library` 2 filas huérfanas (`receipt = null`). Correcciones: `list_documents` exige `JOIN receipts` (`CA-01`, 0/0 con Inicio), `DELETE` devuelve `204` y borra en cascada cuando el archivo físico falta (`CA-02`), saneamiento respaldado de `data/doclenz.db` (`CA-03`: 2→0 documentos, 1 usuario intacto) y 2 pruebas TDD nuevas + test legacy adaptado (`CA-04`). Verificación independiente: backend **558+558**, frontend **238/238**, Gate E2E **44/44**, higiene 0 (P4 = 0), teardown 0, 0 push.

**Paso 0 — `IMP4-T06` en OpenCode Harness (`2026-11-28`):** acceso operativo real confirmado y declarado en `reports/implementation/IMP4/IMP4-T06-task.md §1` — cinco contratos de rol legibles en `.agents/roles/`, invocación efectiva de subagentes independientes `Developer` y `Tester` (sesiones hijas separadas, sin suplantación, ruta del proyecto solo en memoria) y seis skills presentes/expuestas (`.agents/skills/`): `root-cause-diagnosis`, `browser-qa`, `security-audit`, `performance-review`, `impeccable`, `ui-ux-pro-max`. Sin `NEEDS_CONTEXT`.

**`P-05-IMP4` cerrado como `CONFORME / PASSED`** (4/4 tareas, 9/9 criterios), **`IMP4-T05-fix` CONFORME / PASSED** e **`IMP4-T06` CONFORME / PASSED**. La auditoría integral `IMP4-T07` concluyó **`NO CONFORME` para abrir `P-05b` sin correcciones**: inventario en `reports/verification/P05-IMP4-full-audit-architect.md`. Las guías previas siguen vigentes para validación manual (`P05-IMP4-architect.md §5`, `P05-IMP4-chaos-architect.md §9`, `IMP4-T06-architect.md`).

**Auditoría adversaria y correcciones (`2026-11-27` → `2026-11-28`):** el Tester independiente ejecutó 20 escenarios de «humano que falla constantemente» con Playwright CLI real: 10 OK, 7 DEFECTO y 3 MEJORA UX; 0 HTTP 5xx y 1 `pageerror`. Lino/CTO aprobaron la **Opción A**; Developer + Designer corrigieron los 7 hallazgos priorizados bajo TDD (15 pruebas nuevas): D01 recarga real en `/import-review`, D02 reconciliación tras F5, D05 RBAC de «Eliminar» + 403 controlado, D10 imagen visible en la primera vista de ilegible, D04 `/team` en solo lectura, U01 validación por campo de montos y U04 mínimo de contraseña 12. Re-verificación: **7/7 FIX PASSED, 14/20 escenarios OK, 0 regresiones, 0 pageerror, 0 HTTP 5xx**, Gate E2E **44/44**, frontend **238/238**, backend **556+556**. Commits locales `7780741` (auditoría) y `41a542e` (fixes), sin push.

**Cierre técnico `IMP4-T04` (`2026-11-27`):** Gate E2E Human-Like real **44/44 PASSED / 0 FAILED** sobre HEAD `6e9b034` (42 escenarios + S30 + `test_e2e_screenshots`), con Uvicorn + Vite reales, `continue-on-failure` y 0 muletas. DoD 18/18 en verde. Los 3 fallos finales eran del arnés (`tests/e2e/battery.py`), no del producto: `page.fill` para el value tracker de React (S19/S36), lectura de `inner_text()` en modo lectura + reactivación de «Editar» tras F5 (S19/S36) y selector `.receipt-editor .form-actions` para «Eliminar» (S24). Cero cambios de producto entre `c4f406e` y `6e9b034`.

**Paso 0 — `IMP4-T04`/`IMP4-T05` en OpenCode Harness (`2026-11-27`):** acceso operativo real confirmado y declarado en `reports/implementation/IMP4/IMP4-T04-task.md §1.1` y `IMP4-T05-chaos-task.md §1` — cinco contratos de rol legibles en `.agents/roles/`, invocación efectiva de subagentes independientes `Developer`, `Designer` y `Tester` (sesiones hijas separadas, sin suplantación, ruta del proyecto solo en memoria) y seis skills presentes/expuestas (`.agents/skills/`): `browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review`, `security-audit`, `ui-ux-pro-max`. Sin `NEEDS_CONTEXT`.

## 2. Pendientes inmediatos (en orden de prioridad)
1. **Prueba final de Lino (instalación limpia `v1.0.3` + actualización en 1 paso `v1.0.3 → v1.0.4`)** con `reports/verification/P05-IMP23b-architect.md §4`: instalar limpio `v1.0.3` con `dist-releases/doclenz-installer-v1.0.3.zip` en carpeta vacía/nueva (sin sobrescribir; internet para uv/Python/deps/OCR; FastEmbed opcional) y verificar Footer v1.0.3, boleta imagen `201`, Evals `201`, lanzador silencioso y «Detener DocLenz»; después aplicar `dist-releases/doclenz-update-v1.0.4.zip` en Configuración → Sistema → Actualización del sistema (1 solo paso, sin puentes; tarjeta `v1.0.3 → v1.0.4`, 117 archivos) y verificar Footer/Sistema v1.0.4, lanzador silencioso y datos intactos — Responsable: `Lino`.
2. **Revisión CTO** del cierre `P-05-IMP23b`, `reports/audits/IMP23b/IMP23b-auditor.md`, `IMP23B-T02-tester.md`, los 2 paquetes finales y Gate E2E 110/110 — Responsable: `CTO`.
3. **Tras el visto bueno de Lino:** decidir publicación GitHub (`G-12`, hoy CERRADO; sin remoto ni push) y cerrar `F05-T06`; atender los LOW/INFO no bloqueantes de `IMP23b` (`L01`/`L02`, `I01`–`I03`), los diferidos `H-10`–`H-12` y la deuda heredada de `P-05b-prep` (`L01` timeout de lote y `L03` reparse en `tools/uv` preexistente) — Responsable: `CTO` → `Lino` → `Architect`.

## 3. Bloqueos activos
| ID / Tarea | Causa del bloqueo (`BLOCKED` / `GATE` / `NEEDS_CONTEXT`) | Quién desbloquea | Desde |
|---|---|---|---|
| `P-05b (publicación G-12)` | `PAUSA PRUEBA FINAL DE LINO (instalación limpia v1.0.3 + actualización 1 paso v1.0.3 → v1.0.4); G-12 CERRADO (sin remoto ni push)` | `Lino` | `2026-12-17` |
| `Incidencia temporary/ (G-11)` | `RESUELTA: G-11 autorizado por Lino y temporary/ eliminado físicamente el 2026-12-15 en P-05b-prep` | `—` | `2026-12-06` |

## 4. Últimos hitos cerrados
| Fecha | Fase / Tarea | Veredicto | Reporte verificable |
|---|---|---|---|
| `2026-12-17` | `P-05-IMP23b` — updater forward-compatible (whitelist `tools/dist/`, worker del payload verificado, limpieza `$job`) + paquetes finales `v1.0.3` instalador / `v1.0.4` update | `CONFORME / PASSED` (CA-01..03, Gate 110/110, prueba real 1 paso `1.0.3→1.0.4`, Auditor 0 C/H/M) | `reports/verification/P05-IMP23b-architect.md` |
| `2026-12-17` | `P-05-IMP23 hotfix` — puente de compatibilidad `v1.0.2 → v1.0.3` (`build-release.py --legacy-bridge`, `doclenz-update-v1.0.2-bridge.zip`) + guía corregida para Lino (verificado con `v1.0.2` real aislado) | `CONFORME / PASSED` (causa raíz reproducida; puente + v1.0.3 real; test 4/4; higiene 0) | `reports/verification/P05-IMP23-hotfix-architect.md` |
| `2026-12-17` | `P-05-IMP23` — provisión OCR/FastEmbed confinada, `503 OCR_MODEL_UNAVAILABLE` con mensajes ES/EN, lanzador silencioso + «Detener DocLenz», versión `1.0.3` y paquetes reales (IMP23-T01..T03) | `CONFORME / PASSED` (CA-01..05, Gate 110/110, copia limpia CA-05 3/3, update real 1.0.2→1.0.3, Auditor 0 C/H/M) | `reports/verification/P05-IMP23-architect.md` |
| `2026-12-16` | `P-05-IMP22` — reinicio gestionado real Windows `managed=True` + `health.version` + Footer global `DocLenz v<version>` + paquetes `v1.0.1`/`v1.0.2` (IMP22-T01..T03) | `CONFORME / PASSED` (CA-01..03, Gate 109/109, prueba real Windows `managed=True`, update real 1.0.1→1.0.2) | `reports/verification/P05-IMP22-architect.md` |
| `2026-12-16` | `P-05-IMP21` — edición de datos de cuenta en Personal con Topbar instantáneo y release `v1.0.1` con ZIP de actualización real (IMP21-T01..T03) | `CONFORME / PASSED` (CA-01..03, Gate 108/108, update real 1.0.0→1.0.1) | `reports/verification/P05-IMP21-architect.md` |
| `2026-12-15` | `P-05b-prep` — limpieza G-11, instalador endurecido con `uv` pinneado y bootstrap admin, deuda LOW, `LICENSE`/README y paquetes `v1.0.0` (P05BP-T01..T03) | `CONFORME / PASSED` (CA-01..06; E2E 107/107 sin `temporary/`) | `reports/verification/P05b-prep-architect.md` |
| `2026-12-14` | `P-05-IMP20` — eliminar respaldo, producción local `:8000` + VERSION, build-release/instalador y actualización ZIP (IMP20-T01..T03) | `CONFORME / PASSED` (CA-01..04, E2E 107/107) | `reports/verification/P05-IMP20-architect.md` |
| `2026-12-12` | `P-05-IMP19` — Login sin SUNAT, progreso de carpeta, fechas DMY, orden por emisión y respaldo con fecha (IMP19-T01..T03) | `CONFORME / PASSED` (CA-01..05, E2E 106/106) | `reports/verification/P05-IMP19-architect.md` |
| `2026-12-11` | `P-05-IMP18` — pestañas en zoom, modal 760, respaldos diarios, preventivo oculto y contador (IMP18-T01..T03) | `CONFORME / PASSED` (CA-01..05, E2E 102/102) | `reports/verification/P05-IMP18-architect.md` |
| `2026-12-11` | `P-05-IMP17` — Login 1 pantalla, modal, sticky, «Ver todos» 1000 y fechas (IMP17-T01..T03) | `CONFORME / PASSED` (CA-01..07, E2E 99/99) | `reports/verification/P05-IMP17-architect.md` |
| `2026-12-09` | `P-05-IMP16` — Login 2 columnas, duplicados individuales, ruta «Cambiar» y bulk-edit (IMP16-T01..T02) | `CONFORME / PASSED` (CA-01..04, E2E 93/93) | `reports/verification/P05-IMP16-architect.md` |
| `2026-12-07` | `P-05-IMP15` — duplicados, fechas sin icono y OCR/parser SUNAT (IMP15-T01..T03) | `CONFORME / PASSED` (CA-01..03, E2E 89/89) | `reports/verification/P05-IMP15-architect.md` |
| `2026-12-07` | `P-05-IMP14` — sin Consulta, Evals con IDs diarios y respaldo/restore sin configuraciones (IMP14-T01..T03) | `CONFORME / PASSED` (CA-01..03, E2E 86/86) | `reports/verification/P05-IMP14-architect.md` |
| `2026-12-06` | `P-05-IMP13` — cards, «Atrás» con filtros, respaldo/restore, export único y picker (IMP13-T01..T03) | `CONFORME / PASSED` (CA-01..07, E2E 83/83) | `reports/verification/P05-IMP13-architect.md` |
| `2026-12-05` | `P-05-IMP12` — impeccable, picker nativo, revisión/aceptar lote, export y edición masiva (IMP12-T01..T03) | `CONFORME / PASSED` (CA-01..06, E2E 77/77) | `reports/verification/P05-IMP12-architect.md` |
| `2026-12-05` | `P-05-IMP11` + `IMP11-T03` — «Importar carpeta» solo con «Seleccionar carpeta» | `CONFORME / PASSED` (CA-01..04 del ajuste, E2E 72/72) | `reports/verification/P05-IMP11-T03-architect.md` |
| `2026-12-04` | `P-05-IMP11` — arrastre con zoom, botón único `Guardar` y fecha de carga (IMP11-T01..T02) | `CONFORME / PASSED` (CA-01..03, E2E 72/72) | `reports/verification/P05-IMP11-architect.md` |
| `2026-12-03` | `P-05-IMP10` — zoom, Editado/confirmar, Re-extraer, parser y selección múltiple (IMP10-T01..T03) | `CONFORME / PASSED` (CA-01..05, E2E 71/71) | `reports/verification/P05-IMP10-architect.md` |
| `2026-12-02` | `P-05-IMP9` — sesión de 8 h, recuperación del lote y «Seleccionar archivos» (IMP9-T01..T02) | `CONFORME / PASSED` (E2E 65/65) | `reports/verification/P05-IMP9-architect.md` |
| `2026-12-02` | `P-05-IMP8` — accesos rápidos, progreso vivo, campos completos y modal de carpeta (IMP8-T01..T02) | `CONFORME / PASSED` (CA-01..04, E2E 64/64) | `reports/verification/P05-IMP8-architect.md` |
| `2026-12-02` | `P-05-IMP7` — selección múltiple, progreso real, duplicados y regreso al lote (IMP7-T01..T03) | `CONFORME / PASSED` (CA-01..04, E2E 61/61) | `reports/verification/P05-IMP7-architect.md` |
| `2026-12-02` | `P-05-IMP6` — UX búsqueda, carpeta nativa y exportación Excel (IMP6-T01..T03) | `CONFORME / PASSED` (CA-01..05, E2E 57/57) | `reports/verification/P05-IMP6-architect.md` |
| `2026-11-28` | `P-05-IMP5` — remediación integral `IMP4-T07` (IMP5-T01..T04) | `CONFORME / PASSED` (CA-01..10, E2E 57/57) | `reports/verification/P05-IMP5-architect.md` |
| `2026-11-28` | `IMP4-T07` — auditoría integral (Tester en vivo + Auditor estático) | `COMPLETADA — NO CONFORME` (0 C/7 A/13 M/8 B + 7 diferidos) | `reports/verification/P05-IMP4-full-audit-architect.md` |
| `2026-11-28` | `IMP4-T06` — consistencia Inicio ↔ Biblioteca + borrado tolerante sin archivo físico + BD local saneada | `CONFORME / PASSED` (CA-01..04, E2E 44/44) | `reports/implementation/IMP4/IMP4-T06-architect.md` |
| `2026-11-28` | `IMP4-T05 / IMP4-T05-fix` — auditoría adversaria 20 escenarios + correcciones D01/D02/D05/D10/D04/U01/U04 | `CONFORME / PASSED` (7/7 FIX, 0 regresiones, E2E 44/44) | `reports/verification/P05-IMP4-chaos-architect.md` |
| `2026-11-27` | `Bloque de mejora P-05-IMP4 (IMP4-T01..IMP4-T04)` — flujo draft/confirmado, visor con imagen, lote, Gate E2E 44/44 | `APROBADO POR CTO` (validación Lino pendiente) | `reports/verification/P05-IMP4-architect.md` |
| `2026-11-24` | `Bloque de mejora P-05-IMP2 (IMP2-T01..IMP2-T03) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/P05-IMP2-architect.md` |
| `2026-11-25` | `IMP3-T01` (P-05-IMP3): fix IGV(18.00) + OBS-01 + imported_items | `PASSED (CA-01/CA-02)` | `reports/implementation/IMP3/IMP3-T01-architect.md` |
| `2026-11-25` | `IMP3-T02` (P-05-IMP3): contratos OpenAPI/TS + topes UI + página /import-review | `PASSED (CA-03/CA-04/CA-05)` | `reports/implementation/IMP3/IMP3-T02-architect.md` |
| `2026-11-25` | `IMP3-T03` (P-05-IMP3): Gate E2E Human-Like real 39/39 escenarios PASSED | `PASSED (CA-06)` | `reports/implementation/IMP3/IMP3-T03-architect.md` |
| `2026-11-23` | `Bloque de mejora P-05-IMP (IMP-T01..IMP-T04) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/P05-IMP-architect.md`, `reports/audits/IMP/IMP-T01-auditor.md` |
| `2026-11-22` | `Fase Final Bloque 1 (P-05a: F05-T00..F05-T03) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/F05a-architect.md`, `reports/audits/F05/F05-T00-auditor.md` |
| `2026-11-22` | `Despacho P-05a (F05 Bloque 1 en OpenCode)` | `APROBADO POR LINO` | `docs/sdd/packages/P-05a-integration-batch-e2e.md` |
| `2026-11-22` | `Fase 3 (F03-T01..F03-T04) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/F03-architect.md`, `reports/audits/F03/F03-T04-auditor.md` |
| `2026-11-22` | `Despacho P-03 (F03 en OpenCode) + RF-02b registrado + 3 mejoras proceso` | `APROBADO POR LINO` | `docs/sdd/packages/P-03-search-evals-llm.md`, `docs/sdd/spec.md` |
| `2026-11-22` | `Ola paralela F02 (Codex) \|\| F04 (OpenCode) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/F02-architect.md`, `reports/verification/F04-architect.md` |
| `2026-11-21` | `Despacho paralelo P-02 (F02) || P-04 (F04)` | `APROBADO POR LINO` | `docs/sdd/packages/P-02-ingestion-ocr-profiles.md`, `docs/sdd/packages/P-04-frontend-ui.md` |
| `2026-11-21` | `Fase 1 (F01-T01..F01-T04) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/F01-architect.md`, `reports/audits/F01/F01-T04-auditor.md` |
| `2026-11-21` | `F01-T03 Auth y RBAC` | `PASSED (CA-05/06); Auditor READY_WITH_CONCERNS` | `reports/implementation/F01/F01-T03-architect.md`, `reports/audits/F01/F01-T03-auditor.md` |
| `2026-11-21` | `F01-T02 Persistencia dual` | `PASSED (CA-03/04); Auditor READY_WITH_CONCERNS` | `reports/implementation/F01/F01-T02-architect.md`, `reports/audits/F01/F01-T02-auditor.md` |
| `2026-11-21` | `Despacho P-01 (Fase 1)` | `APROBADO POR LINO` | `docs/sdd/packages/P-01-core-contracts.md` |
| `2026-11-21` | `Fase 0 (F00-T01..F00-T04) + Revisión CTO` | `CONFORME / PASSED` | `reports/verification/F00-architect.md`, `reports/audits/F00/F00-T03-auditor.md` |
| `2026-11-21` | `Gate G-1 y despacho P-00 (F00)` | `APROBADO POR LINO` | `docs/sdd/packages/P-00-foundation-env.md` |
| `2026-11-21` | `Consolidación CTO (SDD, Arquitectura, ADRs, Runbooks y Equipo)` | `APROBADO` | `docs/sdd/`, `docs/architecture/`, `docs/decisions/`, `.agents/` |
| `2026-11-21` | `Levantamiento inicial (Intake)` | `CONFIRMADO POR LINO` | `reports/intake/20261120-intake-report.md` |
| `2026-11-20` | `Preparación inicial CTO` | `LISTO PARA INTAKE` | `AGENTS.md`, `STATE.md`, `.agents/roles/architect.md` |

## 5. Relevos de sesión (append-only, el más reciente arriba)

### `2026-12-16` — `Architect (OpenCode / cierre P-05-IMP21)`
- **`P-05-IMP21` CONFORME / PASSED** (IMP21-T01..T03, CA-01..CA-03): `PATCH api/v1/auth/me` seguro (nombre/usuario/correo, `extra=forbid`, `EMPTY_UPDATE`, `USERNAME_TAKEN`/`EMAIL_TAKEN` 409 sin fugas, CSRF, sin escalada, sesión vigente tras cambiar username); formulario «Datos de la cuenta» encima de «Cambiar contraseña» con validación ES/EN y `AuthProvider.updateUser` que refresca el Topbar al instante; versión **1.0.1** sincronizada y paquetes reales en `dist-releases/` (no versionados).
- **Paquetes `v1.0.1`:** `doclenz-update-v1.0.1.zip` 1 039 829 B SHA-256 `a53acfec614b01832110036daa199cae66ea279268d4ca9f402379e2c325341e` (114 entradas = manifiesto + 113 archivos, `VERSION=1.0.1`, 0 prohibidos); `doclenz-installer-v1.0.1.zip` 1 037 470 B SHA-256 `8ccd4358ab1044828f1e114c3899e9f7d895a33640e3f6014923a054434e4ead` (4 entradas exactas, payload idéntico).
- **Verificación:** Gate **108/108** escenarios (109 nodos) + producción/update **4/4** y rama sin `dist-releases/` **4/4** (real `1.0.0 → 1.0.1`); backend **1121+1121** (+5 skipped); frontend **771/771** (92 archivos); contratos 0 drift/guardia 4/4 (49 `operationId`); ruff, mypy (99), tsc, eslint y build en 0; uv lock check OK; uv audit 0; pnpm audit 0; higiene 0. Auditor final **READY_WITH_CONCERNS, 0 C/H/M** (`L01` cerrado, `I01`/`I02` INFO); Tester **CONFORME**.
- **Commits:** `ff1105d` (T01), `4014b69` (T02) + cierre E2E/documental. **Higiene 0**, `temporary/` y `tests/.tmp/` ausentes, 16 PNG `imp-*`, `dist-releases/` no versionado, 0 listeners, **0 push**.
- **Reportes:** `reports/verification/P05-IMP21-architect.md` (guía §5), `IMP21-T01/02/03-architect.md`, developer/designer/tester/auditor y evidencias.
- **Detención:** pausa para la **prueba de actualización `v1.0.0 → v1.0.1` de Lino** en su instalación del disco `C:` y revisión CTO; `G-12` sigue cerrado.

### `2026-12-15` — `Architect (OpenCode / cierre P-05b-prep)`
- **`P-05b-prep` CONFORME / PASSED** (P05BP-T01..T03, CA-01..CA-06): eliminados físicamente `temporary/` (G-11) y `tests/.tmp/`, retirados 14 PNG obsoletos (16 `imp-*` vigentes); instalador con `uv 0.13.15` + SHA-256 oficial verificado antes de extraer y **bootstrap interactivo del administrador inicial**; `Generar-Release.bat` excluido de los ZIP; frontend `1.0.0`; fallback no-NDJSON sin reimportación, pruebas stream 401/403/503, comentarios Evals, parada temprana parcial; `playwright` en dev; `pnpm audit` 0 (minimatch 11.0.13) y `uv audit` 0; `LICENSE` MIT y README v1.0.0 sin enlaces rotos ni términos retirados.
- **Loop 1 (`ac2c8b0`):** detectado que el instalador no creaba administrador; añadido bootstrap tras migraciones antes de accesos directos y eliminada la reutilización ciega de `uv.exe` local (siempre descarga/verifica/extrae).
- **Verificación:** runtime con Gate **107/107** (108 nodos) sin `temporary/` + producción/update **3/3**, backend **1080+1080** (+5 skipped), frontend **755/755**, contratos 0 drift/guardia 4/4 (48 `operationId`), ruff, mypy (99), tsc, eslint y build en 0, recheck final `ac2c8b0` 3/3 + focal 21; Auditor final **READY_WITH_CONCERNS, 0 C/H/M** (`L02` cerrado; `L01` timeout y `L03` reparse LOW diferidos).
- **Paquetes `v1.0.0` en `dist-releases/` (no versionados):** installer 1 034 937 B SHA-256 `e53ebc666da7a8508dbd909605a773ff958d0938d85384a89516a99f12cb1260`; update 1 037 324 B SHA-256 `778addcb7bd5bd5d14a14013112db43e479cf48ab6c88cb9efea89383fa5bb77`; update 114 entradas/113 archivos, 0 prohibidos; installer 4 entradas exactas.
- **Commits:** `5829c97` (T01), `ac2c8b0` (Loop 1) + cierre documental. **Higiene 0**, `temporary/` y `tests/.tmp/` ausentes, 0 listeners, **0 push**.
- **Reportes:** `reports/verification/P05b-prep-architect.md` (guía §5 paso a paso), `P05BP-T01/02/03-architect.md`, developer/tester/auditor y evidencias.
- **Detención:** pausa para la **prueba de instalación limpia y actualización ZIP de Lino** (paquetes en `dist-releases/`) y revisión CTO; `G-12` sigue cerrado.

### `2026-12-14` — `Architect (OpenCode / cierre P-05-IMP20)`
- **`P-05-IMP20` CONFORME / PASSED** (IMP20-T01..T03, CA-01..CA-04): `DELETE settings/backups/{filename}` con diálogo de confirmación y refresco; modo producción local en `:8000` sirviendo `frontend/dist` + `VERSION 1.0.0`; `build-release.py` + instalador Windows independiente; actualización ZIP desde Configuración → Sistema con inspección SHA-256, respaldo preventivo, rollback y confirmación de versión tras reinicio.
- **Loops:** Loop 1 (`152fe5f`) selló `VERSION` con `--version`; Loop 2 (`3381cea`) cerró `M01` (junctions/reparse en `build-release`), `L01` (coherencia `VERSION`↔manifiesto y `files` no vacío), `L03` (sin `DOCLENZ_JWT_SECRET`), `L04` (ancestros de repo), `L05` (UI espera versión confirmada) e `I02` (reverificación en `apply-update.ps1`).
- **Gate E2E:** **107/107** (108 nodos) + dedicadas producción/actualización **3/3**, 0 `pageerror`/5xx. Auditor final **READY_WITH_CONCERNS, 0 C/H/M**; `L02` LOW (uv `latest` sin pin/checksum) a `P-05b`.
- **DoD:** backend **1076+1076** (+5 skipped), frontend **745/745**, contratos 0 drift/guardia 4/4 (48 `operationId`), ruff, mypy (99), tsc, eslint y build en 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto (50), sin `dist-releases/` versionado, 0 push.
- **Commits:** `270ee3d` (T01), `163fd3b` (T02), `152fe5f` (fix VERSION), `3381cea` (Loop 2), `54994d9` (E2E/auditoría/tests) + cierre documental.
- **Reportes:** `reports/verification/P05-IMP20-architect.md` (guía §4), `IMP20-T01/02/03-architect.md`, developer/designer/tester/auditor y evidencias.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-12` — `Architect (OpenCode / cierre P-05-IMP19)`
- **`P-05-IMP19` CONFORME / PASSED** (IMP19-T01..T03, CA-01..CA-05): Login sin «SUNAT», `import-folder/stream` NDJSON con progreso real archivo por archivo y 100 % antes de navegar, fechas `DD-MM-AAAA`/`DD-MM-AAAA HH:MM` con ISO en API, Biblioteca por `COALESCE(issue_date, document_date) DESC` con nulos al final y selector de respaldo `filename · fecha/hora · tamaño`.
- **Gate E2E:** **106/106** (107 nodos), 0 `pageerror`, 0 HTTP 5xx; `S101`–`S105` cubren los cinco criterios; `S86` migrado a DMY con PATCH ISO. Auditor `READY_WITH_CONCERNS` **0 C/H/M**; `L01`–`L04` LOW a `P-05b`.
- **DoD:** backend **988+988**, frontend **709/709**, contratos 0 drift/guardia 4/4 (44 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto, 0 push.
- **Commits:** `9f2a60e` (T01), `a612f86` (T02), `5bddbeb` (T03 E2E) + cierre documental.
- **Reportes:** `reports/verification/P05-IMP19-architect.md` (guía §4), `IMP19-T01/02/03-architect.md`, developer/designer/tester/auditor y evidencias.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-11` — `Architect (OpenCode / cierre P-05-IMP18)`
- **`P-05-IMP18` CONFORME / PASSED** (IMP18-T01..T03, CA-01..CA-05): pestañas del visor intactas a 50–300 %, modal 760 sin scroll (también importando), respaldos `doclenz-backup-AAAAMMDD-XX.zip`, preventivo `.pre-restore` oculto/eliminado y contador con clamp de página.
- **Loop M01/L03:** página fuera de rango tras borrar la última fila corregida con `currentPage`; copy de preventivo interno conservado; `L01` doc y `L04` evidencia cerrados.
- **Gate E2E:** **102/102**; Tester verificó M01 en vivo y L03 con `OSError` retenido; Auditor **0 C/H/M** (`L02` LOW a `P-05b`).
- **DoD:** backend **973+973**, frontend **684/684**, contratos 0 drift/guardia 4/4 (43 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto, 0 push.
- **Reportes:** `reports/verification/P05-IMP18-architect.md` (guía §4), `IMP18-T01/02/03-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-11` — `Architect (OpenCode / cierre P-05-IMP17)`
- **`P-05-IMP17` CONFORME / PASSED** (IMP17-T01..T03, CA-01..CA-07): Login sin scroll con copy breve, modal 680, visor sticky, «Aplicar» oculto tras éxito, «Ver todos» 1000 y filtro de fechas `COALESCE`.
- **Loops:** `M01` alineó topes de export/bulk a 1000; `M01-R` añadió **POST export** (1..1000) para evitar el límite de cabeceras; `L02` corrigió la doc de UI; `L04` se cerró con Gate/Tester.
- **Gate E2E:** **99/99**; Tester verificó 1000 ids reales (export POST, bulk-update/delete) y CA-01..07. Auditor final **0 C/H/M**; `L01` (`/query`) y `L03` (N+1 a 1000) a `P-05b`.
- **DoD:** backend **945+945**, frontend **670/670**, contratos 0 drift/guardia 4/4 (43 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto, 0 push.
- **Reportes:** `reports/verification/P05-IMP17-architect.md` (guía §4), `IMP17-T01/02/03-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-09` — `Architect (OpenCode / cierre P-05-IMP16)`
- **`P-05-IMP16` CONFORME / PASSED** (IMP16-T01..T02, CA-01..CA-04): Login 2 columnas con hero/fallback, duplicados individuales con decisión y reemplazo seguro (incluida tupla editada), ruta de almacenamiento con «Cambiar» y fix de bulk-edit.
- **Loop:** `M01` (tupla editada no detectada) corregido con `candidates` normalizados en `check-duplicates` + envío local; `L01` con error/reintento y bloqueo; `R01` (i18n/estilos faltantes) y `R03` (S89 ampliado) cerrados.
- **Gate E2E:** **93/93** (S88 Login, S89 duplicados, S90 ruta, S91 bulk-edit). Auditor final **READY**, 0 C/H/M; `R02` LOW a `P-05b`.
- **DoD:** backend **914+914**, frontend **634/634**, contratos 0 drift/guardia 4/4 (42 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto, 0 push.
- **Reportes:** `reports/verification/P05-IMP16-architect.md` (guía §4), `IMP16-T01/02-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-07` — `Architect (OpenCode / cierre P-05-IMP15)`
- **`P-05-IMP15` CONFORME / PASSED** (IMP15-T01..T03, CA-01..CA-03): duplicados solo con `Conservar ambos`/`Reemplazar anterior`, fechas de texto `AAAA-MM-DD` sin icono y OCR EXIF/filas + parser SUNAT multi-formato.
- **Backend:** 6 arquetipos sintéticos (ticket, A4 2 columnas, Nubefact, Efact, SUNAT SOL, crédito) + EXIF; **905+905**.
- **Frontend:** alerta de duplicado simplificada, bloqueo/desbloqueo del lote, fechas validadas y persistentes; **600/600**.
- **Gate E2E:** **89/89** (S85 duplicados, S86 fechas, S87 PDF A4 + EXIF). Auditor **READY_WITH_CONCERNS, 0 C/H/M**; `L01`/`L02`/`L04` a `P-05b`.
- **DoD:** contratos 0 drift/guardia 4/4 (42 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` intacto, 0 push.
- **Reportes:** `reports/verification/P05-IMP15-architect.md` (guía §4), `IMP15-T01/02/03-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-07` — `Architect (OpenCode / cierre P-05-IMP14)`
- **`P-05-IMP14` CONFORME / PASSED** (IMP14-T01..T03, CA-01..CA-03): Búsqueda sin «Consulta», Evals explicativo con IDs `AAAAMMDD-XX` y fecha legible, y respaldo/restore que excluye `system_settings`, preserva la configuración local y advierte la sobrescritura.
- **Backend:** IDs diarios con reintento; metadata de respaldo con 11 tablas operativas sin configuraciones; restore reaplica `system_settings` vigente. **815+815**.
- **Frontend:** sin QueryPanel; Evals claro ES/EN; advertencia destacada con botones exactos. **590/590**.
- **Gate E2E:** **86/86** (S82 sin Consulta/query API, S83 IDs y explicación, S84 restore preservando configuración). Auditor **READY_WITH_CONCERNS, 0 C/H**; `M01` MEDIUM y `L01`/`L02` LOW a `P-05b`.
- **DoD:** contratos 0 drift/guardia 4/4 (42 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `temporary/` **intacto**, 0 push.
- **Reportes:** `reports/verification/P05-IMP14-architect.md` (guía §4), `IMP14-T01/02/03-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-06` — `Architect (OpenCode / cierre P-05-IMP13)`
- **`P-05-IMP13` CONFORME / PASSED** (IMP13-T01..T03, CA-01..CA-07): cards del visor, «Atrás» con Búsqueda preservada, export único, LLM fuera, respaldo v2/recuperación admin y picker al frente con carpetas de usuario.
- **Loops:** `H01` HIGH del Auditor (restore borraba la BD si `storage_path` era su carpeta) corregido con barrido por objetos y regresiones; `H-01`/`H-02` del Gate (cita SPA y fallback `/`) corregidos con TDD.
- **Gate E2E:** **83/83**; Tester independiente reprodujo `H01` y verificó el fix. Auditor final **READY_WITH_CONCERNS, 0 C/H**; `R-M01`/`R-M03` MEDIUM y `N01`/`L01`/`L03`/`L05` LOW a `P-05b`.
- **DoD:** backend **805+805**, frontend **577/577**, contratos 0 drift/guardia 4/4 (42 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, pnpm audit 1 LOW dev, higiene 0, teardown 0, `IMP`/`IMP2` y `docs/images` intactos, 0 push.
- **Incidencia `G-11`:** el Tester borró por error el contenido previo no versionado de `temporary/`; no recuperable, sin impacto en producto/Git/reportes. Registrada en `STATE.md` y en el cierre para CTO/Lino.
- **Reportes:** `reports/verification/P05-IMP13-architect.md` (guía §4), `IMP13-T01/02/03-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-05` — `Architect (OpenCode / cierre P-05-IMP12)`
- **`P-05-IMP12` CONFORME / PASSED** (IMP12-T01..T03, CA-01..CA-06): pulido impeccable con contraste 4.76:1 Claro / 3.59:1 Oscuro, picker nativo con preview y fallback, «Revisar» + aceptar todo el lote, export/edición masiva y score fuera de la UI.
- **Backend:** pick-folder local con CSRF y sin 500 en headless, preview sin rutas, export filtrado y bulk-update con RBAC/reindexado; Loop 1 anti-N+1 (6 SELECT con 1 y 4 documentos). **766+766**.
- **Frontend:** Pase A (tokens/contraste/«Revisar»/score) y Pase B (picker/fallback, export, modal bulk-edit); **539/539**; 0 overflow 1440/360 Claro/Oscuro.
- **Gate E2E:** **77/77** (S71 visual, S72 picker/fallback, S73 export, S74 bulk edit, S75 score). Auditor 0 C/H/M; 3 LOW + 9 INFO a `P-05b`. `pnpm audit` 1 LOW dev (`minimatch`) pendiente.
- **DoD:** contratos 0 drift/guardia 4/4 (39 `operationId`), ruff/mypy/tsc/eslint/build 0, uv audit 0, higiene 0, teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push.
- **Reportes:** `reports/verification/P05-IMP12-architect.md` (guía §4), `IMP12-T01/02/03-architect.md`, tester/auditor/E2E; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-05` — `Architect (OpenCode / ajuste IMP11-T03)`
- **Ajuste de Lino:** «Importar carpeta» ahora ofrece **solo «Seleccionar carpeta»**; se retiraron «Seleccionar archivos», su input/hint/nota y 7 claves i18n. La carga individual (DropZone) quedó intacta.
- **TDD/regresión:** RED 10 failed → GREEN 62/62; frontend **497/497**; tests IMP6–IMP9 y `S56` reescritos con ausencia real + flujo de carpeta y envío 3/2/1/0.
- **Loop `D-01`:** `S67` fallaba intermitentemente al alcanzar el tope 92 por una aserción del arnés (`(92−10)%7=5`). Corregido en `9f06ab3` aceptando 92 como último intermedio sin debilitar garantías; **tres Gates verdes 72/72** (dos del arnés + Tester).
- **DoD:** backend **726+726**, contratos 0 drift/guardia 4/4, ruff/mypy/tsc/eslint/build 0, `uv audit` 0, higiene 0, teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push. Auditor **0 C/H/M**; Tester **CONFORME / PASSED**.
- **Deuda:** `pnpm audit` LOW `minimatch` (dev) queda **pendiente de `P-05b`**, no aceptada.
- **Reportes:** `reports/verification/P05-IMP11-T03-architect.md` (guía §3), `IMP11-T03-{task,designer,architect,e2e,tester}.md` y auditor; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revalidación de Lino y revisión CTO antes de `P-05b`.

### `2026-12-04` — `Architect (OpenCode / cierre P-05-IMP11)`
- **`P-05-IMP11` CONFORME / PASSED** (IMP11-T01..T02, CA-01..CA-03). **CA-01:** drag-to-pan con zoom > 100 (cursor `grab`/`grabbing`, scroll interno, `draggable=false`). **CA-02:** botón único `Guardar` (`keep_draft=true`) + `Guardar lote` que confirma todo y vacía el lote. **CA-03:** fecha de carga en hora local en visor, Biblioteca y Excel (columna 22).
- **Loops:** Loop 1 vació el lote persistido tras `Guardar lote` (`removeBatchDocuments`); Loop 2 corrigió `A01` (UTC mostrado como local) en UI (`Intl`) y Excel (`astimezone`).
- **Gate E2E:** **72/72** (2 corridas completas finales); Tester CA-01..03 PASSED. DoD: backend **726+726**, frontend **495/495**, contratos 0 drift/guardia 4/4 (36 `operationId`), ruff/mypy/tsc/eslint/build 0, uv/pnpm audit 0, higiene 0, teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push.
- **Incidente:** primer intento del Loop 2 con `S43` HTTP 500 por contención SQLite (no reproducido en 71/71 y 72/72 posteriores); evidencia conservada para CTO/`P-05b`.
- **Reportes:** `reports/verification/P05-IMP11-architect.md` (guía §4), `IMP11-T01/02-architect.md`, tester/auditor/E2E; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-03` — `Architect (OpenCode / cierre P-05-IMP10)`
- **`P-05-IMP10` CONFORME / PASSED** (IMP10-T01..T03, CA-01..CA-05). **CA-01:** zoom 50–300 con scroll interno. **CA-02:** badge Editado + guardar en lote/confirmar. **CA-03:** progreso de Re-extraer con confirmación persistente. **CA-04:** razón social completa sobre el RUC. **CA-05:** selección múltiple con `bulk-delete`, cola de revisión y `can_delete`.
- **Loops:** `A01`/`A02` (parser/dirección y barrido de archivos) y `A03` (cobertura 360/tema) corregidos; CA-03 necesitó dos loops (confirmación tras refetch y modo edición).
- **Gate E2E:** **71/71**; Tester CA-01..CA-05 PASSED. DoD: backend **718+718**, frontend **469/469**, contratos 0 drift/guardia 4/4 (36 `operationId`), ruff/mypy/tsc/eslint/build 0, uv/pnpm audit 0, higiene 0, teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push.
- **Reportes:** `reports/verification/P05-IMP10-architect.md` (guía §4), `IMP10-T01/02/03-architect.md`, tester/auditor; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-02` — `Architect (OpenCode / cierre P-05-IMP9)`
- **`P-05-IMP9` CONFORME / PASSED** (IMP9-T01..T02). Corregido el reporte de Lino: **sesión de 8 h** (antes 15 min fijos), **retorno a la ruta interrumpida** tras login y **«Seleccionar archivos» restaurado** para evitar el aviso nativo de Chrome al subir una carpeta.
- **Causa raíz:** TTL/cookie de 15 min sin refresco y login siempre a Inicio; el aviso de carpeta es del navegador (`webkitdirectory`), no del producto.
- **Verificación:** Tester `CONFORME / PASSED` (expiración simulada → `/login` → `/import-review` con lote restaurado; archivos sueltos → 2 POST → `/import-review`); Gate **65/65**; backend **694+694**; frontend **421/421**; auditor sin CRITICAL/HIGH/MEDIUM.
- **Reportes:** `reports/verification/P05-IMP9-architect.md` (guía §4), `IMP9-T01/02-architect.md`, tester/auditor; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino.

### `2026-12-02` — `Architect (OpenCode / cierre P-05-IMP8)`
- **`P-05-IMP8` CONFORME / PASSED** (IMP8-T01..T02, CA-01..CA-04). **CA-01:** Inicio sube con selector nativo, abre el modal de carpeta y enfoca Búsqueda. **CA-02:** progreso individual por fases sin texto duplicado. **CA-03:** campos largos completos en edición/lectura. **CA-04:** modal exclusivo de carpeta.
- **Reutilización:** `useReceiptUpload` y `useFolderImportWorkflow` compartidos entre Inicio y Biblioteca; `UploadProgressMeter` único.
- **Auditor:** `READY_WITH_CONCERNS` sin CRITICAL/HIGH/MEDIUM; loop `7cd333a` corrigió `A01` (nombre en OCR), `A02` (ticker tras desmontaje), `A03` (acciones serializadas) e `I01` (aria-label); `A04`–`A06`/`I02`–`I07` diferidos a `P-05b` sin `G-10`.
- **Gate E2E:** **64/64**; Tester CA-01..CA-04 PASSED en vivo. DoD: backend **693+693**, frontend **404/404**, contratos 0 drift/guardia 4/4, ruff/mypy/tsc/eslint/build 0, uv/pnpm audit 0, higiene 0, teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push.
- **Reportes:** `reports/verification/P05-IMP8-architect.md` (guía de Lino §4), `IMP8-T01/02-architect.md`, tester/auditor; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-02` — `Architect (OpenCode / cierre P-05-IMP7)`
- **`P-05-IMP7` CONFORME / PASSED** (IMP7-T01..T03, CA-01..CA-04). **CA-01:** dos orígenes con nota de permiso y resumen previo. **CA-02:** progreso real secuencial 0→100 % (3 POST, fallo intermedio tolerado). **CA-03:** duplicados `tipo+serie+correlativo`, `replace_pairs` atómico con RBAC y tres decisiones. **CA-04:** `keep_draft` + regreso a Revisión de lote.
- **Causas raíz corregidas:** PATCH confirmaba siempre el borrador (`keep_draft` retrocompatible); el 100 % no se pintaba antes de navegar (`flushSync` + frame, regresión real).
- **Auditor:** `READY_WITH_CONCERNS` sin CRITICAL/HIGH; `A01`/`A02`/`A05`/`A06`/`A11` corregidos con §Addendum Loop 2; `A03`/`A04`/`A07`–`A10` diferidos a `P-05b` sin `G-10`.
- **Gate E2E:** **61/61**; Tester independiente **52/52** (3/3). DoD: backend **693+693**, frontend **373/373**, contratos 0 drift/guardia 4/4, ruff/mypy/tsc/eslint/build 0, uv/pnpm audit 0, higiene 0, teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push.
- **Nota operativa:** se detuvieron los dev servers locales (Uvicorn/Vite) para liberar 8000/5173 durante el Gate; reiniciar con los comandos de `P05-IMP7-architect.md §4`.
- **Reportes:** `reports/verification/P05-IMP7-architect.md` (guía de Lino §4), `IMP7-T01/02/03-architect.md`, tester/auditor; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-12-02` — `Architect (OpenCode / cierre P-05-IMP6)`
- **`P-05-IMP6` CONFORME / PASSED** (IMP6-T01..T03, CA-01..CA-05). `openpyxl` autorizado por el paquete; única dependencia nueva, `uv audit` 0.
- **CA-01:** Volver a Biblioteca en cabecera/pie con diálogo de cambios sin guardar. **CA-02:** selector nativo `webkitdirectory`, conteos/límites/recursivo e `import-batch` draft. **CA-03:** búsqueda sobre `receipts`/`receipt_items` con tarjetas limpias. **CA-04:** filtros en 3 filas + monto mínimo/máximo y bloqueo de submit vacío. **CA-05:** export.xlsx con 2 hojas, orden, formatos y Formula Injection neutralizada.
- **Auditor:** `READY_WITH_CONCERNS` sin CRITICAL/HIGH; `A01` corregido en `7a1e45f`, `A02/A03` en `bc2d5e6`; `A04`–`A07` LOW a `P-05b`.
- **Gate E2E:** **57/57**; el único fallo inicial era selector ambiguo del arnés (S16/S38/S39/S42), corregido en `9bf4c6a` sin tocar producto.
- **DoD:** backend **667+667**, frontend **337/337**, contratos 0 drift/guardia 4/4, ruff/mypy/tsc/eslint/build 0, uv/pnpm audit 0, higiene 0 (P4 = 0), teardown 0, `IMP`/`IMP2` y `temporary/` intactos, 0 push.
- **Reportes:** `reports/verification/P05-IMP6-architect.md` (guía de Lino §4), `IMP6-T01/02/03-architect.md`, tester/auditor; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-11-28` — `Architect (OpenCode / cierre P-05-IMP5)`
- **`P-05-IMP5` CONFORME / PASSED** (IMP5-T01..T04, CA-01..CA-10). Decisiones de Lino aplicadas: `A06` embeddings reales en ingesta (FastEmbed, fallback seguro) y `D07/D09` cookie `HttpOnly` única con CSRF y logout revocando.
- **Backend:** `A06`, `A07` cuota, `A05` `chunk_index` + recall de cabecera, `M04`/`M09`/`M10`/`M11`/`B08`, `A05b`; Auditor PRE/POST + Loop 2 sin bloqueantes. **626+626** backend.
- **Frontend:** cookie única sin token, visor auto-cargado/multipágina/pestañas/citas/Cancelar/reset, cuota real; lote `as_draft`/recarga real/errores, Biblioteca servidor, Equipo, Settings, Evals/i18n, móvil 320/360/390, Perfiles/diferidos. **296/296**.
- **Gate E2E final:** **57/57** (56 escenarios + capturas) sin clics artificiales en «Imagen»; `OBS-IMP4-02` con evidencias en `IMP5/evidence`; `IMP`/`IMP2` intactos (73 hashes). S04 (login fallido) y `cross-spawn@7.1.2` remediados; `pnpm audit` 0.
- **DoD:** contratos 0 drift/guardia 4/4; ruff/mypy/tsc/eslint/build 0; uv/pnpm audit 0; higiene 0 (P4 = 0); teardown 0; `temporary/` intacto; 0 push.
- **Reportes:** `reports/verification/P05-IMP5-architect.md` (guía de Lino §5), `IMP5-T04-architect.md`, `IMP5-T04-tester.md` y reportes T01..T04; `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para revisión CTO y validación final de Lino antes de `P-05b`. No borrar `temporary/` (G-11); no `git push` (G-12).

### `2026-11-28` — `Architect (OpenCode / auditoría integral IMP4-T07)`
- **Vía A — Tester en vivo:** 58 escenarios con Playwright CLI real (escritorio/móvil, Claro/Oscuro, ES/EN, 0 muletas): 42 OK, 10 FALLO, 6 observaciones; 0 `pageerror`, 0 HTTP 5xx, 11 `console.error` (red 4xx esperada/favicon). Confirmó `H-BASE-01/02/03`.
- **Vía B — Auditor estático:** 0 `CRÍTICA`, 7 `ALTA`, 12 `MEDIA`, 4 `BAJA`; `READY_WITH_CONCERNS`, sin `G-10`. Confirmó los 3 hallazgos base con archivo:línea y añadió lote `confirmed`, recarga que borra, citas, embeddings, cuota, estado del visor, filtros, `confirm-batch`, `operation_id` duplicado, search/query, Evals e i18n.
- **Consolidado:** `reports/verification/P05-IMP4-full-audit-architect.md` con 28 hallazgos deduplicados (0 C/7 A/13 M/8 B), causa raíz y fix; 7 diferidos verificados. Recomendación: bloque correctivo en 4 fases antes de `P-05b`.
- **Decisiones pendientes de Lino:** `A06` (indexar embeddings vs búsqueda léxica declarada) y `D07`/`D09` (Bearer vs cookie como fuente única de sesión).
- **Higiene/teardown:** `check-hygiene = 0` (P4 = 0), 0 listeners 8000/5173, 0 procesos, `temporary/` intacto, `IMP`/`IMP2`/`docs/images` sin tocar, 0 push. Sin cambios de código ni tests.
- **Detención:** se entrega el inventario al CTO y a Lino para autorizar el bloque correctivo.

### `2026-11-28` — `Architect (OpenCode / cierre IMP4-T06)`
- **Defecto real de Lino:** Inicio 0 comprobantes vs `/library` 2 filas huérfanas (`receipt = null`). Causa confirmada: `list_documents` no exigía `Receipt`; `DELETE` devolvía `409` si faltaba el archivo físico.
- **Corrección `a0d756e` (solo backend + tests):** `JOIN receipts` en `list_documents` (total y filas), `FileNotFoundError` → `204` con cascada y sin intentar restaurar un binario inexistente, test legacy adaptado al dominio y 2 pruebas TDD nuevas. RED real 2/2 → GREEN 3/3.
- **BD local:** backup SHA-256 verificado en `temporary/IMP4-T06-backup/doclenz.db.bak`; saneada de 2→0 documentos y 0 receipts, **1 usuario intacto** y 0 huérfanos.
- **Verificación independiente:** CA-01..CA-04 **PASSED**; backend **558+558**, frontend **238/238**, Gate E2E **44/44**, ruff/mypy/tsc/eslint/build/contratos/guardia 4/4/audits en 0, higiene 0 (P4 = 0), teardown 0, `IMP`/`IMP2`/`docs/images` restaurados, `temporary/` intacto, 0 push.
- **Observación no bloqueante para `P-05b`:** warning preexistente de *operation ID* duplicado `delete_document` (ingestion vs contracts), sin efecto en pruebas.
- **Detención:** pausa para revisión CTO y validación de Lino antes de `P-05b`.

### `2026-11-28` — `Architect (OpenCode / auditoría IMP4-T05 y cierre IMP4-T05-fix)`
- **Auditoría adversaria:** Tester independiente con Playwright CLI real sobre Uvicorn + Vite y SQLite aislada; **20/20 escenarios** (10 OK, 7 DEFECTO, 3 MEJORA UX), **0 HTTP 5xx**, 1 `pageerror`. Informe: `IMP4-T05-chaos-tester.md`; consolidado: `reports/verification/P05-IMP4-chaos-architect.md`.
- **Opción A aprobada por Lino/CTO:** Developer (D01/D02/D10) y Designer (D05/U01/D04/U04) en paralelo, archivos disjuntos y TDD RED→GREEN (15 pruebas nuevas). Commits locales `7780741` (auditoría) y `41a542e` (fixes), sin push.
- **Verificación independiente:** **7/7 FIX PASSED**, 14/20 escenarios OK, **0 regresiones**, 0 defectos nuevos, **0 `pageerror`**, **0 HTTP 5xx**; Gate E2E **44/44**, frontend **238/238**, backend **556+556**, contratos 0 drift, guardia 4/4, ruff/mypy/tsc/eslint/build/audits/higiene en 0 (P4 = 0), teardown 0, `IMP`/`IMP2`/`docs/images` restaurados, `temporary/` intacto, 0 push.
- **Diferidos autorizados a `P-05b`:** D03, D06, D07/D09, D08, U03, U05; `OBS-IMP4-01` queda resuelto por FIX-02.
- **Reportes:** `IMP4-T05-fix-developer.md`, `IMP4-T05-fix-designer.md`, `IMP4-T05-fix-tester.md`; addendum §9 en `P05-IMP4-chaos-architect.md`; `tasks.md` y `STATE.md` actualizados.
- **Detención:** pausa para validación de Lino antes de `P-05b`. No borrar `temporary/` (G-11); no `git push` (G-12).

### `2026-11-27` — `Architect (OpenCode / cierre IMP4-T04 y P-05-IMP4)`
- **Paso 0 verificado:** cinco contratos en `.agents/roles/` y seis skills en `.agents/skills/` accesibles; subagentes `Developer` y `Tester` invocados en sesiones independientes con la ruta del proyecto solo en memoria (`P4 = 0`). Declarado en `IMP4-T04-task.md §1.1` y en este estado. Sin `NEEDS_CONTEXT`.
- **Inspección directa (Loop 2):** se leyó `DocumentView.tsx`/`ReceiptEditor.tsx`/`battery.py` y se demostró que el producto persistía; los fallos eran del arnés (value tracker de React y `input_value` sobre `<span>` en modo lectura).
- **Correcciones solo en `tests/e2e/battery.py`:** `c4f406e` (`page.fill` en S19/S36 + selector `.receipt-editor .form-actions` en S24) y `6e9b034` (`inner_text()` en modo lectura + pulsar «Editar» + espera de `input#receipt-issuer_name`; S36 activa edición antes de re-extraer). **0 cambios de producto** entre ambos commits.
- **Dictamen independiente:** **CA-08 = PASSED · CA-09 = PASSED**. Gate E2E real **44/44 nodos PASSED / 0 FAILED** sobre `6e9b034` (42 escenarios + S30 + `test_e2e_screenshots`), capturas CA-07 2/2 renovadas. DoD 18/18: backend 556+556 (ambos órdenes), frontend 223/223, ruff/mypy/tsc/eslint/build/contratos/guardia 4/4/audits en 0, `check-hygiene = 0` (P4 = 0), teardown 0, `IMP`/`IMP2` evidence restaurados, `temporary/` intacto, 0 push.
- **Reportes:** `reports/implementation/IMP4/IMP4-T04-architect.md`, `reports/implementation/IMP4/IMP4-T04-tester.md §20`, `reports/verification/P05-IMP4-architect.md` (guía de Lino en §5); `docs/sdd/tasks.md` y `STATE.md` actualizados. Commit local de cierre sin push.
- **Observaciones no bloqueantes para `P-05b`:** `OBS-IMP4-01` (ocultar «Eliminar» del visor cuando `canDelete=false`; el backend ya responde `403`) y `OBS-IMP4-02` (parametrizar la ruta de evidencias E2E a `IMP4/evidence/`).
- **Detención:** se detiene aquí para revisión CTO y validación de Lino antes de `P-05b`. No borrar `temporary/` (G-11); no `git push` (G-12).

### `2026-11-27` — `Architect (Pi Harness)`
- **Realizado:** ejecutó la Parte 2 de IMP4-T04 sobre HEAD `0b87845`: Gate E2E Human-Like real (`uv run --project backend pytest tests/e2e/test_e2e_battery.py`, continue-on-failure, 0 muletas). Resultado 39 PASSED / 5 FAILED de 44 nodos (S19, S36, S40, S30, test_e2e_screenshots). Causa raíz (inspección directa): `review_status="confirmed"` del backend no se refleja en el visor frontend (no muestra "Editar"/"Eliminar" ni modo read de `ReceiptEditor`); límite anti-bucle agotado (12+ loops sin progreso real). Escritura normalizada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-final.txt` (P4=0). check-hygiene.py = 0; teardown 0 listeners en 8000/5173; `temporary/` intacto.
- **Reportes:** `reports/implementation/IMP4/IMP4-T04-architect.md`, `reports/verification/P05-IMP4-architect.md` (con guía de validación para Lino en §5). `docs/sdd/tasks.md` y `STATE.md` actualizados.
- **Pendiente al retomar:** revisión de CTO y validación de Lino antes de abrir `P-05b` (`F05-T05`, `G-11`, `G-12`). Si Lino acepta los 5 fallos como residuales/flaky, cerrar `P-05-IMP4` con reservas; si requiere 100 % PASSED, `IMP4-T04` queda BLOCKED hasta decisión de diseño/recursos.
- **No repetir:** no ejecutar más loops de corrección del visor (límite anti-bucle agotado); no borrar `temporary/` (G-11); no `git push` (G-12).

### `2026-11-26 16:08` — `CTO (Atenea)`
- **Realizado:** tras la revisión UX de Lino, el CTO redactó el paquete **`docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md`** (`IMP4-T01..IMP4-T04`) y actualizó `AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md` y `docs/PROJECTS.md` para ejecución en **Pi Harness** (`agentScope: "project"`).
- **Decidido por Lino:** (1) Opción A — estado real `draft`/`confirmed` en BD (los borradores no aparecen en Inicio, Biblioteca ni Búsqueda hasta pulsar **Guardar**); (2) *Descargar original* solo visible cuando el documento ya está confirmado; (3) archivos ilegibles por mala calidad no se guardan en BD pero muestran la imagen original local + alerta clara + botón *Volver a cargar*; (4) visor con imagen/PDF real a la izquierda (más pestaña `Imagen | Texto OCR`), modo solo lectura al reabrir tras guardar con botones *Editar* y *Eliminar* (que redirige a `/library`), *Añadir ítem* remarcado; (5) barra de progreso en subida individual y lote, `DropZone` estilizado, retirada del selector legacy de Perfil en `ImportFolderDialog`, y `/import-review` ordenado con miniaturas, *Ver completo*, *Volver a cargar*, *Eliminar* y *Guardar lote*.
- **Pendiente al retomar:** Architect (`Pi Harness`) ejecuta `IMP4-T01..IMP4-T04` (Auditor PRE/POST obligatorio en `IMP4-T01`), entrega `reports/verification/P05-IMP4-architect.md` y se detiene para validación de Lino antes de `P-05b`.
- **No repetir (caminos descartados):** no sobreescribir `reports/implementation/IMP2/evidence/`, no editar `tests/` desde el rol `tester`, no borrar `temporary/` (`G-11`) ni hacer `git push` (`G-12`).

### `2026-11-26 09:42` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa de **`P-05-IMP3`** (`reports/verification/P05-IMP3-architect.md`, `reports/implementation/IMP3/IMP3-T03-tester.md`, `git status`, `git log` hasta `d1cc9f5` sin remoto/push, `temporary/` intacto y `check-hygiene.py = 0`).
- **Decidido / Verificado:** **`P-05-IMP3` APROBADO COMO CONFORME** (`IMP3-T01..IMP3-T03` `PASSED` por Tester independiente, `39/39` escenarios E2E Human-Like reales sin muletas, `537` backend en ambos órdenes + `171` frontend, guardia `4/4`, `ruff`/`mypy --strict`/`tsc`/`eslint`/`pnpm build`/`uv audit`/`pnpm audit`/`check-hygiene` en `0`, fix `IGV(18.00)` + `OBS-01` + `UNSUPPORTED_EXTENSION`, avisos de tope en subida/lote y `/import-review` verificados). Dos notas menores de limpieza del árbol local anotadas para `P-05b` (no bloqueantes para validación manual): (1) restaurar los 5 archivos de `reports/implementation/IMP2/evidence/IMP2-T03-*` que sobreescribió `run_battery.py` y (2) mover/limpiar `playwright>=1.65.2` de `dependencies` en `backend/pyproject.toml`/`uv.lock` a grupo `dev` si corresponde antes de `G-12`.
- **Pendiente al retomar:** validación manual de Lino (IGV `42.07`, advertencia multi-archivo, límites de lote y `/import-review`), seguida de autorización para abrir `P-05b` (`F05-T05` Auditoría final global + pulidos menores + `G-11` borrado `temporary/` + `G-12` publicación GitHub `doclenz`).
- **No repetir (caminos descartados):** no borrar `temporary/` ni ejecutar `git push` hasta concluir la validación de Lino y las autorizaciones `G-11`/`G-12`.

### `2026-11-25 20:38` — `CTO (Atenea)`
- **Realizado:** tras la validación de Lino en `/library` y el visor, el CTO diagnosticó la causa raíz del IGV erróneo (`18.00` en lugar de `42.07` en `IGV(18.00): S/ 42.07` por la regex de `_amount_from_line()` en `backend/app/domain/receipts.py` que exigía `%` y no limpiaba `(18.00)` sin `%`), redactó el paquete `docs/sdd/packages/P-05-IMP3-batch-review-igv-limits.md` (`IMP3-T01..IMP3-T03`) y actualizó `tasks.md`, `AGENTS.md`, `STATE.md` y `docs/PROJECTS.md` para ejecución en **Pi Harness**.
- **Pendiente al retomar:** Architect (`Pi Harness`) ejecuta `IMP3-T01..IMP3-T03` (fix `IGV(18.00)` + `OBS-01`, `imported_items` en `FolderImportResponse`, notificaciones de topes en `DropZone` e `ImportFolderDialog`, nueva página `/import-review` con acciones `Aceptar`/`Editar` según estado y E2E real) y entrega `reports/verification/P05-IMP3-architect.md` deteniéndose para validación de Lino antes de `P-05b`.
- **No repetir (caminos descartados):** no incluir datos privados reales de comprobantes en repo/pruebas/reportes; no borrar `temporary/` (`G-11`) ni hacer `git push` (`G-12`).

### `2026-11-24 23:52` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa de **`P-05-IMP2`** (`reports/verification/P05-IMP2-architect.md`, inspección visual de `docs/images/imp-05-viewer-receipt-items-light.png`, `git status` limpio, `git log` de 23 commits hasta `300a7c7` sin remoto/push, `temporary/` intacto y `check-hygiene.py = 0`).
- **Decidido / Verificado:** **`P-05-IMP2` APROBADO COMO CONFORME** (`IMP2-T01..IMP2-T03` `PASSED` por Tester independiente, `37/37` escenarios E2E Human-Like reales sin muletas, `522` backend en ambos órdenes + `158` frontend, guardia `4/4`, `ruff`/`mypy --strict` (82 archivos)/`tsc`/`eslint`/`pnpm build`/`uv audit`/`pnpm audit` en 0, Visor limpio lado a lado verificado visualmente con `Re-extraer datos` y sin falsa alerta de RUC, 100 % datos sintéticos). Se agrega `OBS-01` (alias `Total Descuentos`) a la lista de pulidos menores de `P-05b`.
- **Pendiente al retomar:** validación rápida de Lino con sus comprobantes reales, seguida de autorización de `P-05b` (`F05-T05` Auditoría final global + pulidos menores + `G-11` borrado físico `temporary/` + `G-12` publicación GitHub `doclenz`).
- **No repetir (caminos descartados):** no borrar `temporary/` ni ejecutar `git push` hasta concluir la validación de Lino y las autorizaciones `G-11`/`G-12`.

### `2026-11-24` — `Architect (OpenCode / cierre de P-05-IMP2)`
- **IMP2-T03 `PASSED`** (CA-06..09): **37/37 escenarios E2E reales** (31 previos + 6 nuevos `S31`–`S36`), `continue-on-failure`, 0 muletas, reejecutados por el Tester con exit 0. Los 4 layouts SUNAT sintéticos auto-rellenan campos e ítems sin falsa alerta de RUC; constancia de pasarela rechazada `422 NOT_A_RECEIPT` sin guardar; «Re-extraer datos» restaura valores y persiste tras F5. **2/2 capturas** del Visor renovadas.
- DoD: backend **522/3 skipped/0** en ambos órdenes, frontend **158/158**, guardia 4/4, ruff/mypy/tsc/eslint/build/audits en 0, higiene 0, **0 listeners en 8000 y 5173**, `temporary/` intacto, 0 push, `F05-T05` no ejecutado, 0 datos reales y 0 dependencias nuevas.
- Observaciones no bloqueantes: INC-01 (cartel efímero en el arnés), INC-04 (contención SQLite no reproducida), OBS-01 (alias `Total Descuentos` para P-05b). Sin `RIESGO ACEPTADO` ni `G-10`.
- **Entrega:** `reports/verification/P05-IMP2-architect.md` con la guía de validación para Lino (§5). `tasks.md` y este estado actualizados con el cierre. Commit local sin push.
- **Detención:** OpenCode se detiene aquí. Siguiente paso: validación de Lino con comprobantes reales; después P-05b previa aprobación.

### `2026-11-24` — `Architect (OpenCode / cierre IMP2-T02)`
- **IMP2-T02 `PASSED`** (CA-04 guardia 4/4 y `--check` 0; CA-05 16 ≥ 8). Visor limpio: sin tarjeta heredada «Campos extraídos», «Datos del comprobante» en columna derecha y botón «Re-extraer datos» con estados ES/EN y `aria-busy`. Tester con re-collect 16 entradas únicas, 3 corridas sin carreras y suite frontend **158/158 en 26 archivos**; veredicto por efecto positivo, no por aserciones de ausencia.
- WCAG AA verificado (9 pares × 2 temas, mínimo 4.83:1), 0 gradientes, 0 datos reales, higiene 0 y teardown 0 listeners.
- **Commit:** `979f6d1 feat: clean receipt viewer and add re-extraction action` (23 archivos), sin push. En curso: `IMP2-T03` Gate E2E con 4 layouts sintéticos; después **detención para la validación de Lino** antes de P-05b.

### `2026-11-24` — `Architect (OpenCode / cierre IMP2-T01)`
- **IMP2-T01 `PASSED`** (CA-01 16 ≥ 8, CA-02 85 ≥ 20, CA-03 11 ≥ 6). Tester con re-collect `archivo::test` sin duplicar: reconstrucción visual `(y, x)` y pesos RUC SUNAT verificados aritméticamente; 4 layouts sintéticos con 2 RUCs en facturas, pasarela rechazada como `422 NOT_A_RECEIPT`, RUCs de fixture válidos módulo 11 y 0 datos reales; `reextract` con efectos reales y sin huérfanos. Suite backend **522/3 skipped/0** en orden canónico e invertido.
- Checks: ruff 0, mypy --strict 0 (82 archivos), uv audit 0, higiene 0, contratos y frontend intactos, `temporary/` intacto, 0 push, 0 dependencias nuevas, teardown 0 listeners.
- Observaciones no bloqueantes: OBS-01 (alias `Total Descuentos` pendiente para P-05b), OBS-02 (colisión de conftest al mezclar directorios, tooling), OBS-03 (operation ID duplicado preexistente). Sin `RIESGO ACEPTADO` ni `G-10`.
- **Commit:** `6069af7 feat: reconstruct visual OCR lines and fix SUNAT receipt extraction` (34 archivos), sin push. En curso: `IMP2-T02` contratos + Visor limpio.

### `2026-11-24` — `Architect (OpenCode / P-05-IMP2, Paso 0)`
- **Paso 0 verificado** y registrado en `reports/implementation/IMP2/IMP2-T01-task.md`: cinco contratos de rol y skills `browser-qa`, `impeccable`, `root-cause-diagnosis`, `performance-review` (más `security-audit`) accesibles; cuatro subagentes independientes (Developer, Designer, Tester, Auditor) invocados con la ruta exacta del proyecto **solo en memoria** (`P4 = 0` en disco), sin fallos. Sin `NEEDS_CONTEXT`.
- El Developer confirmó los dos puntos concretos a modificar: `_recognize()` (solo toma `item[1]`) y `_extract_pdf()` (usa `get_text("text")`) en `backend/app/adapters/ocr/local_ocr.py`.
- **Línea base:** 20 commits en `main` hasta `b07ffee`, sin push; `check-hygiene = 0`; gobernanza de apertura P-05-IMP2 pendiente de commit. Estrictamente Boletas/Facturas SUNAT; constancias de pasarela rechazadas como `NOT_A_RECEIPT`; 100 % datos sintéticos.
- **En curso:** Developer ejecuta IMP2-T01 (reconstrucción visual, fix RUC, extractor 4 layouts y `reextract`). Detención obligatoria al cerrar IMP2-T03 para la validación de Lino antes de P-05b.

### `2026-11-24 20:14` — `CTO (Atenea)`
- **Realizado:** tras la Ronda 2 exploratoria de Lino sobre comprobantes reales peruanos (foto de ticket térmico + 3 PDFs reales + investigación SUNAT de Facturas Electrónicas), el CTO diagnosticó 7 brechas del extractor actual (series alfanuméricas `1..8` dígitos, reconstrucción visual por `(y, x)` en `RapidOCR` y `PyMuPDF`, separación Emisor/Cliente con 2 RUCs, montos multilínea con `S/` y ruido OCR `Si`, 4 layouts de ítems, bug de pesos en dígito verificador RUC SUNAT y tarjeta vacía legacy «Campos extraídos» en `DocumentView.tsx`). Lino confirmó Opción 2 (estrictamente **Boletas y Facturas SUNAT Perú**, rechazando constancias de pasarela sin serie SUNAT como `NOT_A_RECEIPT`). Creado `docs/sdd/packages/P-05-IMP2-sunat-parser-viewer.md` (`IMP2-T01..IMP2-T03`) y actualizados `04-api-and-component-contract.md`, `tasks.md`, `AGENTS.md`, `STATE.md` y `PROJECTS.md`.
- **Pendiente al retomar:** Architect (`OpenCode`) ejecuta `IMP2-T01..IMP2-T03` con fixtures 100 % sintéticos (0 datos privados) y entrega `reports/verification/P05-IMP2-architect.md` antes de `P-05b`.
- **No repetir (caminos descartados):** no guardar ni citar datos reales de comprobantes en repo/pruebas/reportes; no aceptar constancias de pasarela de pago; no borrar `temporary/` (`G-11`) ni hacer `git push` (`G-12`).

### `2026-11-23 23:14` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa de **`P-05-IMP`** (`reports/verification/P05-IMP-architect.md`, `reports/audits/IMP/IMP-T01-auditor.md`, `README.md` íntegro de 213 líneas, `docs/images/`, `git status` limpio, `git log` de 20 commits hasta `b07ffee` sin remoto/push, `temporary/` intacto y `check-hygiene.py = 0`).
- **Decidido / Verificado:** **`P-05-IMP` APROBADO COMO CONFORME** (`IMP-T01..IMP-T04` `PASSED` por Tester independiente, Auditor PRE/POST 9/9 + `POST-01` resuelto, `31/31` escenarios E2E Human-Like reales sin muletas, `bootstrap` desde `backend/` verificado `12/12`, `412` backend en ambos órdenes + `142` frontend, `16/16` capturas Claro/Oscuro nuevas, `README.md` en voz natural de Lino). Detalles menores anotados para `P-05b` (no bloqueantes): retirar las 14 capturas antiguas `01-..07-*.png` sin uso en `docs/images/`, corregir 2 erratas mínimas de conjunción en `README.md` («y imágenes» / «y importe»), crear `LICENSE` MIT y añadir el badge CI al publicar.
- **Pendiente al retomar:** Ronda 2 de pruebas exploratorias manuales de Lino, seguida de aprobación de `P-05b` (`F05-T05` Auditoría final global, `G-11` borrado físico de `temporary/` y `G-12` publicación en GitHub `doclenz`).
- **No repetir (caminos descartados):** no borrar `temporary/` ni ejecutar `git push` hasta concluir Ronda 2 y las autorizaciones `G-11`/`G-12`.

### `2026-11-23` — `Architect (OpenCode / cierre de P-05-IMP)`
- **IMP-T04 `PASSED`** (CA-09..14): **31/31 resultados E2E reales** (30 escenarios + verificación de capturas), `continue-on-failure`, 0 muletas, reejecutado tres veces por el Tester; bootstrap desde `backend/` con `sqlite:///data/doclenz.db` verificado 12/12; **16/16 capturas** nuevas Claro/Oscuro y README en voz de Lino con 0 frases vedadas. Backend 412/3 skipped en ambos órdenes, frontend 142/142, guardia 4/4, higiene 0 y puertos 8000/5173 libres.
- **Seguimiento no bloqueante** `P-02`: contención transitoria de SQLite en renovación de sesión, mitigada en el arnés con reintentos reales; sin `RIESGO ACEPTADO` ni `G-10`. No afecta CA-09 ni CA-12.
- **Entrega:** `reports/verification/P05-IMP-architect.md` con la guía de arranque para la **Ronda 2** de Lino (§5). `tasks.md` y este estado actualizados con el cierre. Commit local sin push.
- **Detención:** OpenCode se detiene aquí. Siguiente paso: Ronda 2 exploratoria de Lino; después `P-05b` (F05-T05, G-11, G-12) previa aprobación.

### `2026-11-23` — `Architect (OpenCode / cierre IMP-T03)`
- **IMP-T03 `PASSED`** (CA-07 22 ≥ 14 = 15 UI + 7 API; CA-08 5). Tester con re-collect `archivo::test` sin duplicar CA-06; reejecución 20/20 UI y 7/7 API; anti-flakiness 3/3 (cold + 2 shuffle); suite **142/142 en 24 archivos**. Biblioteca/Importar/Visor con ficha e ítems, búsqueda y Evals adaptados, 0 gradientes, ES/EN, RBAC y persistencia F5 verificados por efecto.
- Higiene 0 tras cada escritura; contratos sin diff y guardia 4/4; `HomeView` intacto; teardown 0 listeners.
- **Commit:** `eabaf9f feat: build receipt library, editor and adapted search UI` (37 archivos), sin push. En curso: `IMP-T04` Gate E2E ≥25 escenarios, capturas y README; después **detención para la Ronda 2 de Lino**.

### `2026-11-23` — `Architect (OpenCode / cierre IMP-T02)`
- **IMP-T02 `PASSED`** (CA-05 20/20, CA-06 20 ≥ 14). Contratos regenerados con `--check` 0 drift y guardia 4/4 (9 DTOs de comprobantes). Auth/UX: `/login` sin sidebar, sin vista fantasma, Topbar `[👤 Login]`/nombre + menú, Footer ES/EN, `/profiles` retirado e Inicio con resumen real. Suite frontend 115/115.
- **Loop 1/3 resuelto:** `TES-01` era una prueba flaky (aserción síncrona en el test 16 de redirección, 1 fallo de 16 corridas por carrera con `useDocuments()`); el Designer cambió solo la prueba a `await findByRole`. Re-check del Tester: **9/9 corridas sin fallos**, `TES-01 RESUELTO`, dictamen final `PASSED`. Sin cambios en `frontend/src/**` durante la corrección.
- **Commit:** `a13cff9 feat: rebuild auth experience and regenerate receipt contracts` (37 archivos), sin push. En curso: `IMP-T03` UI de comprobantes.

### `2026-11-23` — `Architect (OpenCode / cierre IMP-T01)`
- **IMP-T01 `PASSED`** (CA-01..04). Auditor PRE/POST con addendum: 9/9 PRE atendidas, `POST-01` (deriva de `profile_id` al cambiar tipo) corregida con TDD y `RESUELTO`, conclusión `READY_WITH_CONCERNS` sin bloqueantes. Tester con re-collect por `archivo::test`: CA-02 13 ≥ 6, CA-03 45 ≥ 20, CA-04 20, sin duplicar tests; suite **412/3 skipped/0** en orden canónico e invertido.
- Fix `F05-T04-B01`: helper SQLite compartido en `engine.py`/`bootstrap.py`/`alembic/env.py`; comprobantes SUNAT con rechazo sin huérfanos, migración dual `receipts`/`receipt_items` y catálogo exacto de 2 perfiles; solo PDF/imágenes con 415 para texto.
- **Loop 1/3 resuelto:** `TES-01` era un `E501` en la migración nueva (el Developer acreditó `ruff check app`, alcance parcial). Ajuste táctico de solo formato; `uv run ruff check .` desde `backend/` → 0; re-check del Tester → `PASSED`. Sin cambios de comportamiento.
- **Commit:** `fdfbe40 feat: specialize ingestion in SUNAT receipts and fix local bootstrap` (74 archivos), sin push. En curso: `IMP-T02` contratos + Auth/UX.

### `2026-11-23` — `Architect (OpenCode / P-05-IMP, Paso 0)`
- **Paso 0 verificado** y registrado en `reports/implementation/IMP/IMP-T01-task.md`: cinco contratos de rol y las seis skills (`security-audit`, `browser-qa`, `ui-ux-pro-max`, `impeccable`, `root-cause-diagnosis`, `performance-review`) accesibles; cuatro subagentes independientes (Developer, Designer, Tester, Auditor) invocados con la ruta exacta del proyecto **solo en memoria** (`P4 = 0` en disco), sin fallos. Sin `NEEDS_CONTEXT`.
- El Developer detectó que la normalización SQLite relativa ya existe en `make_engine()` pero no está extraída como helper compartido: se atenderá en IMP-T01 para `bootstrap.py` y `alembic/env.py`.
- **Línea base:** 16 commits en `main` hasta `e08c036`, sin push; `check-hygiene = 0`; gobernanza de apertura P-05-IMP pendiente de commit. Sin Docker, LLM reales ni borrado de `temporary/`.
- **En curso:** Auditor PRE (riesgo 3) antes de escribir código de IMP-T01; después Developer, Auditor POST y Tester. Detención obligatoria al cerrar IMP-T04 para la Ronda 2 de Lino.

### `2026-11-23 18:13` — `CTO (Atenea)`
- **Realizado:** tras la Ronda 1 de pruebas exploratorias de Lino (`F05-T04`, que detectó `F05-T04-B01` y reveló el avatar estático `U`, el estado fantasma de sesión y la decisión de especializar el producto), Lino aprobó el bloque de mejora integral **`P-05-IMP`** (`IMP-T01..IMP-T04`). Actualizados `docs/sdd/spec.md`, `docs/architecture/{03-data-model-and-storage-contract,04-api-and-component-contract,05-ui-design-direction}.md`, `docs/sdd/tasks.md`, `AGENTS.md`, `STATE.md` y `docs/PROJECTS.md`; creado el paquete ejecutable `docs/sdd/packages/P-05-IMP-receipts-auth-ux.md` para **OpenCode**.
- **Decidido / Verificado:** especialización exclusiva en comprobantes Perú/SUNAT (Boletas y Facturas) guardando cabecera completa + tabla `receipt_items`, solo PDF e imágenes (`.txt`/`.md` → `415`), rechazo diferenciado `NOT_A_RECEIPT` / `UNREADABLE_RECEIPT` sin guardar, retirada de `Perfiles`, `/login` dedicado sin sidebar al entrar sin sesión, header con `[👤 Login]` / `[👤 Nombre]` + menú/logout, `Footer` global con `Español / English`, Inicio con resumen real, fix `F05-T04-B01`, E2E Human-Like intenso y renovación de capturas y `README.md`.
- **Pendiente al retomar:** Architect (`OpenCode`) ejecuta `IMP-T01..IMP-T04` (Auditor PRE/POST en `IMP-T01`, Tester independiente por tarea) y entrega `reports/verification/P05-IMP-architect.md` abriendo la Ronda 2 exploratoria de Lino antes de `P-05b`.
- **No repetir (caminos descartados):** no dejar avatar estático `U`, no permitir acceso a rutas protegidas con `user = null`, no aceptar `.txt`/`.md` ni documentos no-comprobante, no borrar `temporary/` (`G-11`) ni hacer `git push` (`G-12`).

### `2026-11-22 14:28` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa de **`P-05a`** (`reports/verification/F05a-architect.md`, `README.md` íntegro de 203 líneas, `reports/audits/F05/F05-T00-auditor.md`, 14 PNG Claro/Oscuro en `docs/images/`, `git log` hasta `e08c036`, `git status` limpio y `check-hygiene.py = 0`).
- **Decidido / Verificado:** **`P-05a` APROBADA COMO CONFORME** (`43/43` escenarios E2E Human-Like intensos reales sin muletas corrigiendo 4 defectos reales bajo TDD, `368/368` backend en ambos órdenes + `95/95` frontend, `guardia 4/4`, `ruff`/`mypy`/`tsc`/`eslint`/`build`/`uv audit`/`pnpm audit`/`check-hygiene` en 0, `0` listeners en `8000`/`5173`, `README.md` natural en voz de Lino sin frases robóticas). Nota menor para `P-05b`: añadir badge clickable de CI y verificar `LICENSE` MIT antes de `G-12`.
- **Pendiente al retomar:** pruebas exploratorias manuales de Lino (`F05-T04`), seguidas de apertura de `P-05b` (correcciones si hubiera + Auditoría final `F05-T05` + `G-11` borrado `temporary/` + `G-12` publicación GitHub `doclenz`).
- **No repetir (caminos descartados):** no borrar `temporary/` ni hacer `git push` hasta concluir `F05-T04`, `F05-T05` y las autorizaciones expresas `G-11`/`G-12`.

### `2026-11-22` — `Architect (OpenCode / cierre de P-05a)`
- **F05-T03 `PASSED`** (CA-11/12). Benchmark medido y verificado por el Tester: **11 mediciones / 59 repeticiones**, medianas y rangos recalculados desde `all_ms` (11/11), 8/8 grupos de cifras coincidentes entre evidencia, `00-overview.md` y README, 0 extrapolaciones. Caso de 100 páginas presentado como referencia real de E2E, no re-ejecutado.
- **DoD final:** higiene 0, ruff 0, mypy --strict 0 (74), backend 368/3 skipped en orden canónico e invertido, frontend 95/95, guardia contratos 4/4, export-contracts 0, uv/pnpm audit 0, **0 listeners en 8000 y 5173**, 0 procesos propios, 0 archivos en `%TEMP%`. Sin `F05-T05`, sin borrado de `temporary/`, sin push.
- **Entrega:** `reports/verification/F05a-architect.md` con resultados, observaciones y la **guía de pruebas exploratorias para Lino** (§5). `tasks.md` y este estado actualizados con el cierre. Commit local sin push.
- **Detención:** OpenCode se detiene aquí. El siguiente paso es `F05-T04` (Lino). `P-05b` queda pendiente.

### `2026-11-22` — `Architect (OpenCode / cierre F05-T02)`
- **F05-T02 `PASSED`** (CA-08/09/10). README en voz de Lino con 10 bloques, 0 frases robóticas y 14/14 enlaces de imagen. Gate E2E Human-Like: **43/43 escenarios reales** en Edge/Playwright contra backend+frontend reales arrancados con los comandos del README, `continue-on-failure`, **0 muletas** (sin `page.route`, sin overrides, sin mocks ni credenciales demo), caso intensivo POST-01 ejecutado (PDF 100 páginas, 128–159 s, residual documentado sin `G-10`). **14/14 capturas** reales 1440×900 Claro/Oscuro.
- 4 defectos reales corregidos bajo TDD (puente Vite→API, listado de documentos, envelope de perfiles, DTO del visor); backend 368/3 skipped/0 en ambos órdenes, frontend 95/95, guardia contratos 4/4, higiene 0, teardown 0 listeners en 8000/5173.
- **Commit:** `cd1a780 feat: add human-like E2E battery, author README and capture screenshots` (60 archivos), sin push. En curso: `F05-T03` benchmark real; después **detención obligatoria** para `F05-T04` (pruebas exploratorias de Lino).

### `2026-11-22` — `Architect (OpenCode / cierre F05-T01)`
- **F05-T01 `PASSED`** (CA-05/06/07). `main.py` monta la API v1 completa en una sola app (construcción diferida por `__getattr__` para romper el ciclo con los factories); regenerados `openapi-v1.json`, `schema.ts` y `contracts-manifest.json` con `export-contracts.py --check` sin drift y guardia SHA-256 **4/4**. CI con 4 jobs y YAML válido (PyYAML ya instalado).
- **INFO-01 resuelto:** descarga autenticada con Bearer vía `requestBlob()` verificada **en vivo 9/9** (401 sin credencial, bytes idénticos, `Content-Disposition`). A11y: focus trap en 5 diálogos y sidebar móvil `inert`, **5 ≥ 4** pruebas.
- Suite backend **367/3 skipped/0** en orden canónico e invertido; frontend **92/92**; ruff, mypy --strict (74), tsc, eslint, build, uv/pnpm audit a 0; higiene 0 y teardown 0.
- **Commit:** `9e4d3bf feat: integrate full API, regenerate contracts and harden accessibility` (35 archivos), sin push. En curso: `F05-T02` (README en voz de Lino, ≥20 escenarios E2E reales y capturas).

### `2026-11-22` — `Architect (OpenCode / cierre F05-T00)`
- **F05-T00 `PASSED`** (CA-01..04). Auditor PRE `READY_WITH_CONCERNS` con 10 condiciones `REMEDIATE` (3 HIGH); Auditor POST **10/10 atendidos**, 0 rutas equivalentes, 0 bloqueantes. Tester verificó aritmética por re-collect: CA-02 32 ≥ 14, CA-03 10 ≥ 6 frontend, y el aislamiento OCR con suite backend en **orden canónico e invertido** (365/3 skipped/0 en ambos; alcance literal 334/3 en ambos). Desaparecieron los 2 fallos históricos de orden de F02.
- **Seguimientos no bloqueantes** incorporados a T02: `POST-01` (timeout OCR cooperativo, `LOW/DEFER` → caso intensivo en E2E) y `POST-02` (i18n de códigos, `INFO/DEFER`). Sin `RIESGO ACEPTADO` ni `G-10`.
- Checks: ruff 0, mypy --strict 0 (74 archivos), pnpm checks 0, contratos y `main.py` sin diff, higiene 0 tras cada escritura, teardown 0.
- **Commit:** `36ef6b5 feat: add safe folder batch import with audited path policy` (48 archivos), sin push. En curso: `F05-T01` integración global.

### `2026-11-22` — `Architect (OpenCode / P-05a, Paso 0)`
- **Paso 0 verificado** y registrado en `reports/implementation/F05/F05-T00-task.md`: cinco contratos de rol y skills `security-audit`, `browser-qa`, `impeccable`, `performance-review`, `root-cause-diagnosis` accesibles; cuatro subagentes independientes (Developer, Designer, Tester, Auditor) invocados con la ruta exacta del proyecto **solo en memoria** (`P4 = 0` en disco), sin fallos. Sin `NEEDS_CONTEXT`.
- **Entorno E2E confirmado sin instalar nada:** `playwright.exe` 1.63.0, `msedge.exe`, `chrome.exe` y caché `ms-playwright` presentes (G-8 acotado).
- **Línea base:** 12 commits limpios hasta `ecd7feb` y `check-hygiene = 0`; sin Docker, LLM reales, push ni borrado de `temporary/`.
- **En curso:** Auditor PRE (riesgo 3) antes de implementar `RF-02b`; después Developer + Designer, Tester y Auditor POST. Detención obligatoria al cerrar `F05-T03` para la pausa exploratoria `F05-T04`.

### `2026-11-22 09:19` — `CTO (Atenea)`
- **Realizado:** redactado `docs/sdd/packages/P-05a-integration-batch-e2e.md` para `OpenCode`; incorporadas de forma global en Bluemind Lab (`METHODOLOGY.md`, `PROJECT_STRUCTURE.md`, `readme-github.md`, `MEMORY.md`) las dos nuevas instrucciones de Lino: (1) Gate E2E Human-Like intensivo simulando los errores humanos más frecuentes, y (2) `README.md` redactado con tono humano natural en la voz de Lino sin lenguaje robótico de gobierno/gates internos. Actualizados `AGENTS.md`, `tasks.md`, `STATE.md` y `PROJECTS.md`.
- **Decidido / Verificado:** `P-05a` cubre `F05-T00` (`RF-02b` `admin`/`user`, Auditor PRE/POST, aislamiento estado OCR `F02`), `F05-T01` (montaje unificado `main.py`, OpenAPI/TS final + guardia SHA-256, descarga autenticada, a11y `F04`, CI dual), `F05-T02` (`README.md` natural + ≥ 20 escenarios E2E Human-Like intensos `continue-on-failure` + capturas reales Claro/Oscuro) y `F05-T03` (benchmark real).
- **Pendiente al retomar:** Architect entrega `reports/verification/F05a-architect.md` y pausa para pruebas exploratorias manuales de Lino (`F05-T04`).
- **No repetir (caminos descartados):** no redactar `README.md` con frases robóticas internas («pendiente de autorización de humano», «Gate G-xx»), no reducir E2E a flujos felices ni iniciar `F05-T05`/`G-11`/`G-12` antes de pruebas de Lino.

### `2026-11-22 09:06` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa de `F03` (`reports/verification/F03-architect.md`, `reports/audits/F03/F03-T04-auditor.md`, `docs/sdd/tasks.md`, `git log` de 12 commits hasta `ecd7feb`, `git status` limpio y `check-hygiene.py = 0`).
- **Decidido / Verificado:** **`F03` APROBADA COMO CONFORME** (`332 passed / 3 skipped / 0 failed` backend + `69/69` frontend, `ruff`/`mypy --strict` 72 archivos/`uv audit` 72 paquetes/`pnpm audit`/`check-hygiene` en 0, `test_contract_guard` 4/4, modelos v3 sobrantes retirados, `paraphrase-multilingual-MiniLM-L12-v2` en `data/models/embeddings/` ignorado por Git, 0 llamadas LLM reales). Aclarado que el permiso de `RF-02b` ya fue aprobado por Lino (`admin` y `user`, registrado en `spec.md`).
- **Pendiente al retomar:** aprobación de Lino para despachar **Fase Final Bloque 1 (`P-05a`: `F05-T00..F05-T03`)**, incluyendo `RF-02b`, aislamiento del estado global OCR de `F02`, integración unificada en `main.py` + OpenAPI v1 final, Gate E2E Human-Like sin muletas con capturas reales Claro/Oscuro y benchmark, antes de la pausa de pruebas exploratorias de Lino (`F05-T04`).
- **No repetir (caminos descartados):** no saltarse la pausa de pruebas exploratorias de Lino (`F05-T04`) ni ejecutar `G-11`/`G-12` antes de aceptación humana y auditoría final `F05-T05`.

### `2026-11-22` — `Architect (OpenCode / cierre de F03)`
- **F03-T04 `PASSED` por Tester independiente:** CA-08 (26 = 18 + 8 ≥ 12), CA-09 (Auditor `READY_WITH_CONCERNS` sin bloqueantes) y CA-10 (DoD completo). 0 llamadas LLM reales: `httpx.MockTransport` con inspección del payload, consentimiento obligatorio y citas revalidadas; modo local intacto.
- **DoD verificado:** ruff 0 · mypy --strict 0 (72 archivos) · suite 332 passed / 3 skipped / 0 failed · contract guard 4/4 · uv audit 0 · check-hygiene 0 findings · teardown 0 · 11 commits locales sin push · contratos congelados sin diff · `tasks.md` y `STATE.md` actualizados.
- **Cierre de fase:** F03 queda `COMPLETADA CONFORME / PASSED`; retorno al CTO en `reports/verification/F03-architect.md`. Observaciones para el CTO: (1) aislamiento de estado global de OCR en F02 (recomendación de tarea, no bloqueante), (2) prompt injection residual `LOW/DEFER` sin `G-10`, (3) higiene continua demostrada al corregir una ruta mal calificada en este propio STATE. Sin `RIESGO ACEPTADO`.
- **Pendiente externo:** decisión de Lino sobre permisos de rol para `RF-02b` antes de abrir `F05-T00`. No se inició F05.

### `2026-11-22` — `Architect (OpenCode / F03-T04, en cierre)`
- Los adaptadores `LlmProviderPort` (`disabled`, `gemini`, `openai`, `deepseek`) están implementados con `httpx.MockTransport` inyectable y timeout de 5 s; payload construido solo con fragmentos recuperados, consentimiento obligatorio y citas revalidadas contra BD. Modo `local_extractive` intacto. **CA-08: 26 = 18 unitarias + 8 integración ≥ 12**, 0 fallos; suite canónica 332 passed / 3 skipped; contract guard 4/4; ruff/mypy --strict/uv audit/higiene en 0. **0 llamadas reales** (`G-5` intacto).
- **Auditor `READY_WITH_CONCERNS`** en `reports/audits/F03/F03-T04-auditor.md`: sin hallazgos bloqueantes; único `LOW` (prompt injection residual, recomendación `DEFER`), seis `INFO` de controles verificados. Sin `RIESGO ACEPTADO` ni `G-10`. `uv audit` 0 vulnerabilidades; higiene 0 en 6 ejecuciones.
- `docs/sdd/tasks.md` actualizado: T01..T03 `PASSED` con sus commits, T04 `EN CIERRE`. Pendiente: dictamen final de Tester para CA-08/CA-10, cierre de `F03-T04`, commit y retorno en `reports/verification/F03-architect.md`.

### `2026-11-22` — `Architect (OpenCode / F03-T03)`
- **F03-T03 `PASSED` por Tester independiente:** CA-06 (21 = 11 + 10 ≥ 8) y CA-07 (10 ≥ 6). Corpus sintético en `tests/evals/` (ES con tildes/`ñ` y EN, sin datos privados), CER/WER con OCR real `PP-OCRv6_rec_small` (0 mocks), precisión/recall, Recall@K/MRR y Citation Grounding Accuracy; persistencia real en `eval_runs`/`eval_case_results`; `POST /api/v1/evals/runs` solo admin (403 a user), lectura admin/user.
- **Corrida real reproducible:** 18 casos, CER 0, WER 0, extracción 0.880952, Recall@K 0.95, MRR 1.0, citas 0.633333. El Tester verificó caso por caso que 5/5 citas válidas se aceptan y 3/3 manipuladas se rechazan: el valor refleja el ground truth, no un bug.
- Suite unit+integration 275/3 skipped/0; evals 31/0; contract guard 4/4; ruff/mypy --strict/uv audit/higiene 0; teardown 0.
- **Commit:** `4bb0052 feat: add local eval corpus, real metrics and evals API` (33 archivos), sin push. En curso: `F03-T04` (adaptadores LLM con `httpx.MockTransport` y Auditor).

### `2026-11-22` — `Architect (OpenCode / F03-T02)`
- **F03-T02 `PASSED` por Tester independiente:** CA-04 (17 = 7 unitarias + 10 integración ≥ 8) y CA-05 (7 negativas ≥ 4). Consulta `POST /api/v1/query` en modo `local_extractive` determinista, sin red/LLM, `provider=null`; citas validadas contra `DocumentChunk` reales (8 campos de grounding); `llm_assisted` devuelve `422` hasta F03-T04. DTO 1:1 con `v1-planned-types.ts`.
- **Suite canónica:** 275 passed, 3 skipped, 0 failed; contract guard 4/4; ruff/mypy --strict/uv audit/higiene en 0; teardown 0. Aritmética verificada por re-collect del Tester.
- **Observación no bloqueante (F02):** el orden no canónico de pytest expone 2 fallos de estado global de OCR que reproducen idénticamente sin los archivos de F03-T02; el orden canónico está en verde. Se recomienda tarea de aislamiento en F02; no bloquea CA-10 ni se modifica F02.
- **Commit:** `e201ad7 feat: add verified citations and deterministic local query` (22 archivos), sin push. En curso: `F03-T03` (corpus evals y API).

### `2026-11-22` — `Architect (OpenCode / F03-T01)`
- **Consolidación Git completada:** retirados los 2 modelos v3 sobrantes (`data/models/ocr/`); commits locales `e56f10a feat: complete F02 ingestion, OCR and profiles` y `4799b79 feat: complete F04 React frontend UI`, en `main`, con `check-hygiene = 0` previo y sin `git push`/remoto.
- **F03-T01 `PASSED` por Tester independiente:** CA-01 (2 commits, modelos v6, 4 contratos congelados intactos), CA-02 (RRF k=60 + FastEmbed lazy-load 384 dims + NullEmbeddingAdapter; 19 pruebas ≥ 10), CA-03 (POST `/api/v1/search` 1:1 con `v1-planned-types.ts`; 17 pruebas ≥ 10). Suite `251 passed, 3 skipped, 0 failed`; ruff/mypy --strict/uv audit/hygiene en 0; contract guard 4/4.
- **Decisión registrada:** schemas F03 1:1 con el DTO de F04; grounding rico serializado en `citation` (sin tocar `frontend/`).
- **Modelo embeddings (G-8):** `paraphrase-multilingual-MiniLM-L12-v2` vía fastembed 0.9.1, 384 dims, apache-2.0, ~224 MiB en `data/models/embeddings/` (ignorado por Git), documentado en ADR-002 y runbook. Sin Docker ni PyTorch/CUDA.
- **OBS-01 de tooling:** ruff/mypy/pytest deben ejecutarse con workdir `backend/` o `-c backend/pyproject.toml`; los comandos sueltos desde la raíz fallan por condiciones preexistentes ajenas a F03. Aplicado en T02 en adelante.
- **Commit de cierre T01:** `fa1d6e1 feat: add local hybrid RRF search with embeddings fallback` (35 archivos), sin push. En curso: `F03-T02` (citas y consulta extractiva).

### `2026-11-22` — `Architect (OpenCode / F03)`
- **Realizado:** Paso 0 de `F03` verificado y registrado en `reports/implementation/F03/F03-T01-task.md`: contratos de `architect`/`developer`/`tester`/`auditor` (actualizados `2026-11-22`) y skills `security-audit`/`root-cause-diagnosis`/`performance-review` accesibles; tres subagentes independientes (Developer, Tester, Auditor) invocados con la ruta exacta del proyecto **solo en memoria** (`P4 = 0` aplica a archivos en disco), sin fallos. Sin `NEEDS_CONTEXT`.
- **Aplicado desde el inicio:** proactividad obligatoria (agotar equivalentes instalados antes de escalar), desglose aritmético de pruebas por criterio `≥ N`, normalización P4 en stack traces e higiene continua (`uv run --project backend python tools/scripts/check-hygiene.py` = 0 findings) tras cada escritura de evidencia.
- **Línea base:** 6 commits locales en `main` (último `99de5fd`), sin remoto; `check-hygiene = 0`; pendiente la retirada de los 2 modelos v3 sobrantes y los 2 commits de consolidación `F02`/`F04` al abrir `F03-T01`.
- **Decisión táctica registrada:** los schemas Pydantic de `F03` se alinean 1:1 con `frontend/src/shared/api/v1-planned-types.ts` (DTO congelado de F04); el grounding rico de citas se conserva en dominio y se serializa en el campo `citation`. Sin tocar `frontend/` ni contratos F01.
- **Pendiente:** ejecutar `F03-T01..F03-T04`, commits locales limpios por tarea cerrada y retorno en `reports/verification/F03-architect.md`.

### `2026-11-22 06:10` — `CTO (Atenea)`
- **Realizado:** incorporadas las 3 mejoras operativas de `F04` en Bluemind Lab y en los roles locales de DocLenz (`architect`, `developer`, `tester`); registrado el nuevo requisito `RF-02b` (ingesta por lote desde carpeta local del sistema) en `spec.md`, `04-api-and-component-contract.md` y `tasks.md` (`F05-T00`); redactado `docs/sdd/packages/P-03-search-evals-llm.md` para `OpenCode` y actualizados `AGENTS.md`, `STATE.md` y `PROJECTS.md`.
- **Decidido / Verificado:** `F03` corre en `OpenCode` con `G-2`, `G-6` local (consolidación ordenada de commits `F02`+`F04` al iniciar `F03-T01`, sin push) y `G-8` (`fastembed` ONNX CPU en `data/models/embeddings/`). `RF-02b` queda ubicado en `F05-T00` para heredar OCR `F02` + indexación híbrida `F03` y auditoría de rutas/symlinks/cuota antes de la unificación `main.py` y Gate E2E Human-Like.
- **Pendiente al retomar:** Architect en `OpenCode` completa `F03-T01..F03-T04` y retorna con `reports/verification/F03-architect.md`; Lino confirma permiso de rol para `RF-02b` (`admin` + `user` vs solo `admin`) antes de abrir `F05`.
- **No repetir (caminos descartados):** no hacer llamadas pagas a APIs LLM en `F03` (`G-5`), no tocar `frontend/**` ni `main.py`/`schema.ts` durante `F03`, no omitir normalización P4 en stack traces ni omitir `check-hygiene.py` tras cada evidencia.

### `2026-11-22 05:42` — `CTO (Atenea)`
- **Realizado:** revisión CTO y consolidación completa de la ola paralela **`F02` (Codex)** || **`F04` (OpenCode)** (`reports/verification/F02-architect.md`, `reports/verification/F04-architect.md`, `F02-T03-architect.md`, `F04-T04-auditor.md`). Verificados: 0 diffs en archivos congelados (`main.py`, `openapi-v1.json`, `contracts-manifest.json`, `schema.ts`), eliminación de `backend/backend/` confirmada, y `check-hygiene.py = 0 (P4 = 0)`. Actualizados `ADR-002` (`PP-OCRv6_rec_small.onnx` con hash oficial), `docs/sdd/tasks.md`, `AGENTS.md`, `STATE.md` y `PROJECTS.md`.
- **Decidido / Verificado:** **`F02` y `F04` APROBADAS COMO CONFORMES** (`F02`: 215/215 + 3 skips, OCR ES/EN real offline con `PP-OCRv6_rec_small.onnx`, `ruff`/`mypy --strict`/`uv audit` en 0; `F04`: 69/69 frontend, *Mesa de trabajo Navy*, 21/21 pares WCAG AA, 0 gradientes, 0 XSS, `pnpm audit` limpio, `CA-10 PASSED`).
- **Pendiente al retomar:** aprobación de Lino para abrir `F03` (`P-03`, `G-2`, `G-8` para `fastembed`), consolidar commits locales ordenados (`F02`, `F04`, `F03`) y evaluar los 3 aprendizajes propuestos por `F04`.
- **No repetir (caminos descartados):** no usar `latin_PP-OCRv3_rec_mobile` (pierde `ñ`/tildes en español); mantener `PP-OCRv6_rec_small.onnx` verificado por hash en `data/models/ocr/`.

### `2026-11-21 17:26` — `CTO (Atenea)`
- **Realizado:** redactados en paralelo `docs/sdd/packages/P-02-ingestion-ocr-profiles.md` y `docs/sdd/packages/P-04-frontend-ui.md` con contratos DTO alineados 1:1, actualizados `AGENTS.md`, `tasks.md`, `STATE.md` y `PROJECTS.md`, y entregados ambos prompts listos para despachar **2 harnesses en paralelo**.
- **Decidido / Verificado:** aislamiento físico total (`backend/` vs `frontend/`), `create_f02_app()` para probar toda la superficie HTTP de `F02` sin mutar `main.py` ni romper `test_contract_guard.py` de `F01`, `frontend/src/shared/api/v1-planned-types.ts` sin mutar `schema.ts`, y congelación temporal de `STATE.md`, `tasks.md` y `git commit` hasta la consolidación CTO.
- **Pendiente al retomar:** recibir retornos `reports/verification/F02-architect.md` y `reports/verification/F04-architect.md` (con elección visual de Lino en `F04-T01`), consolidar commits locales y abrir `F03`.
- **No repetir (caminos descartados):** no permitir commits concurrentes ni escritura compartida en `STATE.md`/`tasks.md`/`schema.ts` durante el paralelismo.

### `2026-11-21 16:33` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa de `F01` (`reports/verification/F01-architect.md`, `F01-T01..T04`, `reports/audits/F01/F01-T02..T04-auditor.md`, `contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `04-api-and-component-contract.md` y log Git `11564c7..99de5fd`).
- **Decidido / Verificado:** **`F01` APROBADA COMO CONFORME** (`105 passed, 1 skipped PG CI, 0 failed`, `ruff`/`mypy --strict`/`vitest`/`tsc`/`eslint`/`build`/`export --check`/`uv audit`/`pnpm audit`/`check-hygiene` en 0, `P4 = 0`, 6 commits locales limpios en `main`, cero bloqueos falsos en toda la fase). Quedan registradas como recomendaciones `LOW / DEFER` (sin `G-10`): rate limit en login antes de salir de loopback y persistir test negativo de ruta host dentro de `openapi-v1.json`.
- **Pendiente al retomar:** aprobación de Lino para abrir la ola paralela de 2 harnesses (`F02 Backend` || `F04 Frontend`), definición de los 2 harnesses y modalidad anti-colisión, y redacción de `P-02` + `P-04`.
- **No repetir (caminos descartados):** no permitir commits Git concurrentes ni escrituras simultáneas en `STATE.md`/`tasks.md`/`schema.ts` cuando corran 2 harnesses en paralelo.
### `2026-11-21 15:12` — `Architect (Codex / T3 Code)`
- **Auditoría PRE T04:** `READY_WITH_CONCERNS`; Developer autorizado. Condiciones: OpenAPI sólo rutas FastAPI reales, aclarar en arquitectura la diferencia entre superficie F01 y rutas futuras, incluir DELETE users implementado, hashes de bytes exactos con pruebas de drift OpenAPI/TS, ports Protocol strict/neutrales y typegen liviano reproducible.
- **T04 en curso:** creada tarea CA-07/08/09 y se inició Developer tras el pre-review. No se añaden dependencias salvo necesidad aprobada por G-8; rate-limit T03 sigue concern LOW/DEFER con loopback.

### `2026-11-21 15:48` — `Architect (Codex / T3 Code)`
- **F01-T04 PASSED:** Tester independiente PASSED CA-07/08/09. Auditor PRE y reevaluación POST completadas; dictamen POST `READY_WITH_CONCERNS` sin bloqueantes. Se documentó metadata OpenAPI para Bearer/cookie, login público, logout opcional, respuestas de error y Set-Cookie; concern rate-limit sigue LOW/DEFER bajo loopback, sin aceptación formal.
- **Verificación final:** suite backend `105 passed, 1 skipped, 0 failed, 1 warning`; pruebas OpenAPI/guardia `7/7`; Ruff global, mypy backend/ports strict, Vitest, tsc, ESLint, build, export `--check`, auditorías `uv`/`pnpm` y `check-hygiene` en 0; P4=0.
- **Observaciones visibles:** PostgreSQL real se ejecuta en CI, omitido localmente por diseño; la prueba negativa de ruta host dentro del propio OpenAPI se comprobó en memoria, pero no quedó como test persistente (Auditor la deja LOW/DEFER); no se usó Docker, servicio externo, API LLM, remoto/push ni `%TEMP%`.
- **En curso:** reportes completos; Architect ejecutará commit local de cierre T04 tras higiene final y devolverá `reports/verification/F01-architect.md` al CTO. F02/F04 no iniciadas.

### `2026-11-21 15:49` — `Architect (Codex / T3 Code)`
- **T04 committed:** `01fe9a9 feat: freeze F01 API contracts` en `main`, local, tras reportes completos, `git diff --check` y `check-hygiene=0`/P4=0. Sin remoto/push.
- **F01 completa:** T01..T04 PASSED; reporte final `reports/verification/F01-architect.md`. Retorno a CTO; no se inició F02/F04.

### `2026-11-21 15:10` — `Architect (Codex / T3 Code)`
- **F01-T03 cerrado:** Tester independiente PASSED CA-05/06. Suite completa `96 passed, 1 skipped, 0 failed`; delta final bootstrap `16 passed, 10 deselected`; Ruff/mypy/auditorías/higiene 0.
- **Auditoría riesgo 3:** PRE y POST completadas; POST `READY_WITH_CONCERNS`. Se cerraron condiciones de secreto, JWT/revocación, cookie/Origin/CORS, autorización y dependencias. Dos desviaciones de ámbito corregidas: bootstrap movido a `backend/app/modules/auth/bootstrap.py`; DELETE de documentos movido de `modules/documents` a `modules/contracts`. Ambos paths fuera de scope están ausentes.
- **Concern sin aceptar:** rate limiting recomendado antes de exponer el servicio fuera de loopback. Se mantiene binding por defecto `127.0.0.1`; no se declara `RIESGO ACEPTADO` ni G-10.
- **Límites:** sin Docker/PostgreSQL local/APIs, lectura de `.env`, remoto/push o `%TEMP%`; higiene final 0/P4=0.
- **Delta final de Tester:** revalidó endpoint documental y bootstrap (`4 passed, 22 deselected, 0 failed`), higiene 0/P4=0. Auditor confirmó el traslado en addendum POST; no quedan desviaciones del ámbito de escritura.
- **Siguiente:** cerrar con reportes completos y commit local, abrir T04 con Auditoría PRE antes de implementación.

### `2026-11-21 15:10` — `Architect (Codex / T3 Code)`
- **T03 committed:** `e04e2ec feat: add local authentication and RBAC`, tras reportes completos, checks y `check-hygiene=0`/P4=0. Rama `main`, árbol limpio, sin remoto.
- **F01-T03 PASSED:** Tester CA-05/06; suite global `96 passed, 1 skipped, 0 failed`, delta de scope `4 passed, 22 deselected`; Auditor final `READY_WITH_CONCERNS` y dos desviaciones de scope corregidas antes del commit.
- **Concern no aceptado:** rate limiting recomendado antes de cualquier exposición fuera de loopback; no se declara `RIESGO ACEPTADO` ni G-10.
- **T04 abierto:** creada tarea CA-07/08/09; Developer espera Auditoría PRE sobre puertos, generación OpenAPI→TS y guardia SHA-256.

### `2026-11-21 14:25` — `Architect (Codex / T3 Code)`
- **Auditoría PRE T03:** `READY_WITH_CONCERNS`, sin decisión material bloqueante. Condiciones de diseño registradas para secreto fail-closed, JWT expirable/revocable, cookie/Origin-CSRF/CORS exacto, RBAC backend/anti-mass-assignment y auditoría de lockfile posterior. Developer autorizado a iniciar.
- **T02 committed:** `6ffae36 feat: add dual persistence adapters`; commit local tras reportes completos e higiene 0/P4=0. Árbol limpio, rama `main`, sin remoto/push.
- **En curso:** Developer implementa T03 bajo TDD; Tester y Auditor POST siguen pendientes.

### `2026-11-21 14:22` — `Architect (Codex / T3 Code)`
- **T02 committed:** `6ffae36 feat: add dual persistence adapters`; commit local tras reportes completos e higiene 0/P4=0. Árbol limpio, rama `main`, sin remoto/push.
- **T03 abierto:** creada tarea CA-05/06. Por riesgo 3, Developer espera Auditoría PRE sobre Argon2id/JWT/cookies/CSRF/RBAC y dependencias antes de implementar.
- **Próximo:** recibir dictamen previo del Auditor y luego ejecutar T03 con Tester independiente y Auditor POST.

### `2026-11-21 14:20` — `Architect (Codex / T3 Code)`
- **F01-T02 cerrado:** Tester independiente revalidó CA-03/04 (`71` pruebas SQLite/unitarias; DDL PostgreSQL offline en orden correcto; lint/type/higiene 0). Se corrigió el defecto real de orden de `pgvector`; el NO-PASSED inicial queda preservado y supersedido por addenda.
- **Auditoría de riesgo 3:** PRE y POST; dictamen POST `READY_WITH_CONCERNS`. PRE-01..PRE-04 y hallazgo T02-TEST-01 cerrados. Las auditorías `uv`/`pnpm` no reportan vulnerabilidades conocidas. Concern residual: la rama PostgreSQL aún no ejecutó contra servicio real; job CI configurado y pendiente de su resultado.
- **Límites:** no Docker/servicio PostgreSQL/API LLM, Git remoto/push ni `%TEMP%`; commit local solo después de reportes completos e higiene 0/P4=0.
- **Siguiente:** crear commit local de T02 y abrir F01-T03; solicitar Auditoría previa antes de Developer.

### `2026-11-21 13:45` — `Architect (Codex / T3 Code)`
- **T02 Auditoría previa:** `READY_WITH_CONCERNS`; Developer autorizado a iniciar. Cuatro recomendaciones registradas: CI PostgreSQL debe ejecutar Alembic/integración, FTS5 transaccional/rebuild, vector local NumPy por G-8, e invariantes de cuentas/admin atómicas.
- **Siguiente:** Developer implementa CA-03/04 bajo TDD, atendiendo los cuatro controles. Auditor repetirá revisión tras la verificación funcional independiente.
### `2026-11-21 13:42` — `Architect (Codex / T3 Code)`
- **T01 commit confirmado:** `0db00ad feat: add document domain policies`; F00 inicial `11564c7`. Tree limpio tras commit; `.env` ignorado, sin remoto, hygiene 0/P4=0.
- **T02 abierto:** creada tarea CA-03/04; ejecución bloqueada temporalmente por secuencia obligatoria de Auditoría previa (riesgo 3), no por gate externo. Developer no inicia implementación hasta dictamen.
### `2026-11-21 13:40` — `Architect (Codex / T3 Code)`
- **F01-T01 cerrado:** Tester `PASSED` CA-01/02. Commit inicial F00 `11564c7`; dominio bajo TDD, 46 casos focalizados y 62 unitarios en verde, Ruff/mypy 0.
- **Higiene y alcance:** se revirtieron cambios automáticos de formato fuera del ámbito F01; higiene posterior a Tester = 0/P4=0. Commit T01 se prepara tras reportes completos.
- **Siguiente:** T02 riesgo 3, requiere Auditoría previa antes de Developer.
### `2026-11-21` — `Architect (Codex / T3 Code)`
- **F01 paso 0 completado:** probes independientes Developer/Tester/Auditor leyeron contratos y skills `security-audit`/`root-cause-diagnosis` desde la raíz correcta; estado y evidencia en `reports/implementation/F01/F01-T01-task.md`.
- **CA-01 commit F00:** creado commit local inicial en `main`; `.env` ignorado, higiene precommit 0/P4=0, sin remoto/push. Evidencia en `reports/implementation/F01/evidence/F01-T01-f00-initial-commit.txt`.
- **En curso:** F01-T01 continúa con dominio puro TDD y mínimo 18 pruebas nuevas.
### `2026-11-21` — `Architect (Codex / T3 Code)`
- **Paso 0 F01:** acceso real confirmado. Probes Developer, Tester y Auditor leyeron contratos y skills desde la ruta exacta del proyecto suministrada en memoria; los tres son invocables independientemente. Evidencia documental: `reports/implementation/F01/F01-T01-task.md`.
- **Preflight Git:** rama `main`, sin commits ni remoto; `.env` está ignorado por Git. F00 reportes completos; check-hygiene final previo = 0/P4=0.
- **Siguiente:** registrar el paso 0 (hecho), crear commit inicial F00 local y después continuar dominio TDD F01-T01.

### `2026-11-21 13:20` — `CTO (Atenea)`
- **Realizado:** redactado `docs/sdd/packages/P-01-core-contracts.md` tras aprobación expresa de Lino (`G-2`, `G-4`, `G-8 F01`), unificado `DOCLENZ_STORAGE_PATH=data/documents` en `spec.md` y `03-data-model-and-storage-contract.md`, y actualizados `AGENTS.md`, `tasks.md`, `STATE.md` y `PROJECTS.md`.
- **Decidido / Verificado:** `F01` corre en `Codex` (última fase secuencial); al cerrarse con `openapi-v1.json`, `frontend/src/shared/api/schema.ts` y guardia de hash SHA-256 en verde, se abrirán **2 harnesses en paralelo** (`F02 Backend` || `F04 Frontend`). Protocolo de Proactividad Obligatoria y paso 0 activos.
- **Pendiente al retomar:** Architect en `Codex` ejecuta `F01-T01..F01-T04` completas (incluido commit local inicial de `F00` y doble revisión Auditor riesgo 3) y retorna con `reports/verification/F01-architect.md`.
- **No repetir (caminos descartados):** no abrir `F02`/`F04` antes de congelar contratos en `F01`, no instalar OCR/embeddings pesados en `F01`, no usar Docker ni `git push`, y no escalar `NEEDS_CONTEXT` sin agotar alternativas locales.

### `2026-11-21 12:30` — `CTO (Atenea)`
- **Realizado:** revisión CTO completa del retorno de `F00` (`reports/verification/F00-architect.md`, `F00-T01..T04`, `F00-T03-auditor.md`, `.github/workflows/ci.yml`, `.env.example`, `.gitignore`, `pyproject.toml`, `package.json`, `development-workflow.md`). Auditada la causa raíz del falso bloqueo en `F00-T03` (Architect no revisó equivalentes ya instalados `uv audit` y `js-yaml` antes de declarar `NEEDS_CONTEXT`) y reforzado el contrato de Architect (local y global) con el Protocolo de Proactividad Obligatoria.
- **Decidido / Verificado:** **`F00` APROBADA COMO CONFORME** (`CA-01..CA-09 PASSED`, `Auditor CA-07 READY`, 16/16 backend + 1/1 frontend, `ruff`/`mypy`/`tsc`/`eslint`/`build`/`check-hygiene` en 0, `uv audit`/`pnpm audit` limpios, teardown 0, `P4 = 0`). Observaciones menores diferidas a `F01`: ejecutar el commit local inicial de `F00` en `main` y unificar el default `DOCLENZ_STORAGE_PATH` (`data/documents` vs `./data/storage`).
- **Pendiente al retomar:** aprobación de Lino para abrir `F01` (`G-2`, `G-4`, `G-8 F01`), redacción de `P-01` y despacho al harness elegido.
- **No repetir (caminos descartados):** no detenerse en `NEEDS_CONTEXT` por `CommandNotFound` sin agotar primero subcomandos nativos (`uv audit`, `pnpm audit`) y paquetes ya presentes en `.venv`/`node_modules`.
### `2026-11-21` — `Architect (Codex / T3 Code)`
- **F00 completa:** T01..T04 `PASSED`; CA-01..CA-09 verificados. T03 cuenta con Tester `PASSED` CA-05/06 y Auditor `READY` CA-07; T04 cuenta con Tester `PASSED` CA-08/09.
- **Verificación:** smoke backend y frontend HTTP 200; suites/checks documentados; puertos 8000/5173 sin listeners propios; no uso de `%TEMP%`; check-hygiene final 0/P4=0. Git `main`, sin commits ni remoto.
- **Entregable:** `reports/verification/F00-architect.md`; informes Architect de T03/T04 y actualización de `docs/sdd/tasks.md`.
- **Siguiente:** retorno a CTO Atenea para consolidación/decisión de siguiente despacho. No iniciar Fase 1 automáticamente.
### `2026-11-21` — `Architect (Codex / T3 Code)`
- **T03 cerrado:** Tester independiente `PASSED` CA-05/06; Auditor `READY` CA-07. Se actualizó pytest a 9.2.0 por advisory, se generalizó la detección de roots POSIX, se retiraron excepciones sobre reportes/evidencias propias y `check-hygiene` final dio 0 (P4=0). `uv audit`/`pnpm audit` limpios. El YAML fue parseado mediante el `js-yaml` ya presente en el pnpm store, sin instalar herramientas.
- **Limitación registrada:** validación sintáctica y estructura del workflow, no ejecución remota ni verificación semántica completa de GitHub Actions. La salida RED de la primera implementación original no se conservó; los ciclos de remediación sí están preservados y aceptados por Tester.
- **T04 iniciado:** creado `reports/implementation/F00/F00-T04-task.md`; actualización del roadmap y estado operativo. Siguiente: Developer ejecuta CA-08/09.

### `2026-11-21` — `Architect (Codex)`
- **Reanudación de T03:** se encontró `js-yaml@4.3.2` ya instalado en `frontend/node_modules/.pnpm`, se parseó CI sin instalar herramientas; `uv audit` incorporado en uv permitió auditar Python sin instalar `pip-audit`.
- **Hallazgo:** `uv audit --locked` encontró dos aliases del mismo advisory pytest 8.4.2, corregido upstream en 9.0.3. El OSV/GitHub advisory lo clasifica MEDIUM (CVSS 6.8), local Unix tmpdir handling; requiere dictamen y no se acepta como informativo. Evidencia local `evidence/F00-T03-python-audit.txt`.
- **Siguiente:** Tester y Auditor independientes revisan CA-05/06/07; T03 no está cerrado hasta tratar el hallazgo y completar evidencia.
- **Realizado:** T01 y T02 cerradas PASSED con Tester independiente. T03 parcial: scanner con ocho pruebas; suite unitaria acumulada 11/11; Ruff/mypy 0; higiene real 0; `pnpm audit` reporta 0 vulnerabilidades. Workflow SQLite + servicio pgvector escrito.
- **Cambio táctico:** import de una prueba existente ordenado para Ruff global; revalidación independiente posterior queda pendiente.
- **Bloqueo:** CA-06 requiere validador YAML/Actions no disponible; CA-07 requiere `pip-audit` no disponible y dictamen Auditor. No se instalaron herramientas fuera de G-8.
- **Dictamen:** `NEEDS_CONTEXT` en T03; no declarar T03/T04 PASSED. Evidencia parcial en `reports/implementation/F00/F00-T03-developer.md`; retorno en `reports/verification/F00-architect.md`.
- **Siguiente:** CTO/Lino define herramienta o alternativa autorizada; luego Architect reanuda revisiones independientes y T03/T04.

### `2026-11-21` — `Architect (Codex)`
- **Realizado:** cerrado F00-T02 con Developer y Tester independientes; backend Python 3.12/health TDD y frontend Vite/React/TS/Tailwind con pruebas base.
- **Dictamen:** `F00-T02 PASSED` (CA-03/CA-04). Ruff/mypy/tsc/ESLint/build en cero; backend 3/3 y frontend 1/1. Aviso Starlette deprecado registrado como no bloqueante.
- **Verificación:** P4=0 en reportes/evidencias T02; no hubo Docker, APIs ni uso de `%TEMP%`.
- **Siguiente:** continuar F00-T03.

### `2026-11-21` — `Architect (Codex)`
- **Realizado:** CA-01 satisfecho; completado F00-T01 con Developer y Tester independientes. Git local `main` sin remoto, `.gitignore`, `.env.example` y `.env` local no secreto.
- **Dictamen:** `F00-T01 PASSED` (CA-01/CA-02), reporte de Architect en `reports/implementation/F00/F00-T01-architect.md`; actualizado `docs/sdd/tasks.md`.
- **No realizado:** commits (pendientes reportes de fase e higiene T03), push, dependencias o Docker.
- **Siguiente:** continuar F00-T02.

### `2026-11-21` — `Architect (Codex)`
- **Realizado:** repetido paso 0 pasando la ruta correcta en memoria a tres subagentes independientes; Developer, Tester y Auditor leyeron sus contratos y skills de F00. Tester confirmó presencia/lectura de las seis skills.
- **Dictamen:** `CA-01 SATISFECHO`; addendum append-only en `reports/implementation/F00/F00-T01-task.md`. El intento previo con ruta incorrecta se conserva como antecedente corregido.
- **Siguiente:** F00-T01 en ejecución; continuar autónomamente por T02-T04 según P-00.

### `2026-11-21 09:51` — `CTO (Atenea)`
- **Realizado:** auditado el bloqueo `NEEDS_CONTEXT` de paso 0 leyendo las salidas reales de los 3 subagentes de probe en Codex. Confirmado que **no existe bloqueo de permisos ni de workspace**: los 3 subagentes corren con `full-access` desde el `workspaceRoot` del harness, pero Architect pasó `projects/business/doclenz` al probe de Developer y omitió la subruta `projects/portfolio/doclenz` en los probes de Tester y Auditor.
- **Decidido / Verificado:** por instrucción expresa de Lino, se actualizó `.agents/roles/architect.md`, `P-00-foundation-env.md` y los contratos/reglas globales de Bluemind Lab especificando que Architect debe pasar siempre la ruta exacta del proyecto en el prompt en memoria del subagente (`P4 = 0` aplica solo a archivos/reportes en disco) y corregir autónomamente errores propios de ruta/typo/CWD sin escalar `NEEDS_CONTEXT`.
- **Pendiente al retomar:** Architect en `Codex` reejecuta el paso 0 con la ruta exacta `projects/portfolio/doclenz` (añadiendo addendum en `F00-T01-task.md`, sin borrar el intento previo) y continúa autónomamente con `F00-T01` a `F00-T04` hasta `reports/verification/F00-architect.md`.
- **No repetir (caminos descartados):** no escalar `NEEDS_CONTEXT` por errores propios de ruta/CWD en prompts de subagentes ni omitir `projects/portfolio/doclenz` al invocar subagentes desde el `workspaceRoot` del harness.

### `2026-11-21` — `Architect (Codex)`
- **Realizado:** releídas fuentes obligatorias; leídos los cuatro contratos de rol y las seis skills; lanzados probes independientes Developer, Tester y Auditor.
- **Resultado:** harness principal accede a las fuentes, roles y skills. Los tres subagentes fueron invocables, pero ninguno localizó el workspace del proyecto ni pudo leer el contrato asignado. No se sustituyeron sus funciones.
- **Dictamen:** `NEEDS_CONTEXT`; CA-01 no satisfecho. Se detuvo antes de F00-T01. Reporte: `reports/implementation/F00/F00-T01-task.md`.
- **No ejecutado:** Git, instalaciones, código, pruebas, Docker, APIs externas y escrituras en `%TEMP%`.
- **Siguiente paso:** corregir contexto/acceso del workspace para subagentes y repetir paso 0 antes de continuar F00.

### `2026-11-21 09:36` — `CTO (Atenea)`
- **Realizado:** formalizado `Gate G-1` en todos los documentos SDD/arquitectura/ADRs; ajustado el roadmap multi-harness en `plan.md` y `tasks.md` para permitir **hasta 2 harnesses en paralelo** sin colisión de lockfiles ni duplicación (`F02 Backend || F04 Frontend`, y `F03 Backend` tras `F02`); redactado `docs/sdd/packages/P-00-foundation-env.md` y preparado prompt de despacho para `Codex`.
- **Decidido / Verificado:** Lino aprobó `G-1`, `G-2` (`F00`), `G-3` (`.env` local), `G-6` (Git local `doclenz`, sin push) y `G-8` (dependencias base `F00`). Se añadió paso 0 obligatorio de confirmación de acceso a agentes/subagentes y skills al entrar en cada harness.
- **Pendiente al retomar:** Architect en `Codex` confirma acceso a roles/skills y ejecuta `F00-T01..F00-T04`, retornando con `reports/verification/F00-architect.md`.
- **No repetir (caminos descartados):** no usar Docker (`G-7`), no hacer `git push` en `F00`, no instalar OCR/embeddings pesados en `F00` y no empezar sin verificar acceso real a subagentes/skills.

### `2026-11-21` — `CTO (Atenea)`
- **Realizado:** revisado el informe de intake de Codex (`P4 = 0` verificado); validadas las decisiones finales de Lino (Opción 1 BD dual sin Docker, `user` borra solo documentos propios, máximo 50 MB por archivo); consolidados `docs/sdd/{constitution,spec,plan,tasks}.md`, `docs/architecture/{00..04}.md`, `docs/decisions/{index,ADR-001..003}.md`, `docs/runbooks/{documentation,development,portfolio-publication}.md`, `AGENTS.md`, los 5 roles en `.agents/roles/` y 6 skills en `.agents/skills/`.
- **Decidido / Verificado:** `ADR-001` (SQLite + FTS5 + vector local sin Docker por defecto + PostgreSQL/`pgvector` en servidor/CI), `ADR-002` (RapidOCR ONNX + PyMuPDF + fastembed CPU + Python 3.12 vía `uv`), `ADR-003` (adaptadores LLM Gemini/OpenAI/DeepSeek apagados por defecto con envío exclusivo de fragmentos), matriz RBAC cerrada (máx. 4 cuentas, `user` elimina solo propios) y límite de archivo 50 MB. Cero código instalado o ejecutado; `P4 = 0` verificado.
- **Pendiente al retomar:** aprobación formal de Lino para `Gate G-1` y gates de arranque de Fase 0 (`G-2`, `G-3`, `G-4`, `G-6`, `G-8`), seguida de creación de `docs/sdd/packages/P-00-foundation-env.md` y prompt para Architect.
- **No repetir (caminos descartados):** no obligar Docker (`G-7` permanece no autorizado), no depender de `.dll` comunitarios de `pgvector` en Windows, no restringir DocLenz a facturas ni dar borrado global al rol `user`.

### `2026-11-21` — `Architect (Codex / T3 Code)`
- **Realizado:** entrevistado Lino en cinco bloques; creado informe `reports/intake/20261120-intake-report.md` y borradores `docs/sdd/{constitution,spec,plan,tasks}.md`; actualizado estado operativo.
- **Decidido / verificado:** alcance multipropósito sin recorte a MVP; perfiles documentales configurables y campos corregibles; hasta 1 admin + 3 users en instalación local con documentos compartidos, permisos detallados de user pendientes de consulta; búsqueda por tipo/fecha/palabras con citas; evals de OCR/extracción/recuperación/citas; adaptadores deseados Gemini/OpenAI/DeepSeek desactivables; UX sobria ES/EN, claro/oscuro; stack base aceptado para consolidación; Docker no autorizado; Git desde inicio de ejecución, repo `doclenz`; hardware objetivo amplio y almacenamiento configurable.
- **Gates:** G-1 pendiente de consolidación/aprobación; solo intake realizado; G-6 intención autorizada para ejecución con nombre repo; G-6b abierto; G-7 no autorizado; G-3/4/5/8/9/10/11/12 pendientes según informe.
- **Verificación:** no se hizo código, pruebas, instalaciones, Docker, Git ni llamadas externas. Revisión de P4 realizada para los archivos creados: cero rutas absolutas del host.
- **Relevo:** pendiente de confirmación final de Lino de que los entregables reflejan su visión; luego retorna al CTO para consolidación y G-1. No iniciar Fase 0 desde este intake.

### `2026-11-20` — `CTO (Atenea)`
- **Realizado:** creada estructura mínima de levantamiento de `DocLenz` (`AGENTS.md`, `STATE.md`, `.agents/roles/architect.md`), registrado en `PROJECTS.md` y preparado prompt de arranque de `intake` para Architect.
- **Decidido / Verificado:** nombre oficial `DocLenz` (`doclenz`), propósito multipropósito por rubros (facturas, legal, historias/citas, documentos personales y profesionales), independencia de LLM con adaptador opcional por API, modalidad `G-6b` abierta (trabajo asistido por IA visible en GitHub) y P4 = 0 desde inicio.
- **Pendiente al retomar:** Architect registra el harness usado, conduce la entrevista de levantamiento con Lino, deposita informe en `reports/intake/` y borradores de `docs/sdd/`, y retorna al CTO para consolidación y `G-1`.
- **No repetir (caminos descartados):** no usar nombre con sufijo `-ai` ni restringir el producto únicamente a facturas; no implementar código, instalar paquetes ni usar Git/Docker durante el `intake`.

## 6. Enlaces rápidos
- Reglas locales: [AGENTS.md](AGENTS.md)
- SDD consolidado: [constitution.md](docs/sdd/constitution.md), [spec.md](docs/sdd/spec.md), [plan.md](docs/sdd/plan.md), [tasks.md](docs/sdd/tasks.md)
- Arquitectura y ADRs: [00-overview.md](docs/architecture/00-overview.md), [index.md](docs/decisions/index.md)
- Informe de levantamiento: [20261120-intake-report.md](reports/intake/20261120-intake-report.md)
- Equipo local: `.agents/roles/` y `.agents/skills/`
