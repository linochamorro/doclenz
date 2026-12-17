# P-05-IMP23b — Cierre del bloque (Architect) y guía para la prueba final de Lino: instalación limpia `v1.0.3` + actualización en 1 paso `v1.0.3 → v1.0.4`

**Bloque:** `P-05-IMP23b` — Updater *forward-compatible* (whitelist por prefijo `tools/dist/`, ejecución del `apply-update.ps1` del payload verificado, limpieza robusta de `$job`) y paquetes finales limpios.
**Paquete:** `docs/sdd/packages/P-05-IMP23b-forward-compatible-updater.md` · **Tareas:** `IMP23B-T01` (Developer) + `IMP23B-T02` (Auditor/Tester/Architect).
**Harness:** OpenCode · **Fecha:** `2026-12-17` · **Base:** `0913c59` · **Producto:** `6b11c4e` + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`), **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor independiente y **CONFORME / PASSED** del Tester independiente.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto | Evidencia clave |
|---|---|---|---|
| `CA-01` | Whitelist por prefijo `tools/dist/` (sin listas exactas por script), exclusión explícita de `tools/dist/Generar-Release.bat` (case-insensitive) y bloqueos de seguridad intactos | **PASSED** | `updater.py` exactos 5 + prefijos 4 (`backend/app/`, `backend/alembic/`, `frontend/dist/`, `tools/dist/`); `apply-update.ps1` e `install-doclenz.ps1` sincronizados; `build-release.py` empaqueta `tools/dist/` excluyendo `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1` e incluye `README-INSTALACION.txt`; ZIP con `tools/dist/nota-prueba.txt` aceptado sin 422; `Generar-Release.bat` (4 variantes de mayúsculas) + `data/`, `.env`, `.backups/`, `*.db`, `*.sqlite*`, traversal, absolutas y symlinks rechazados. |
| `CA-02` | Ejecutar el `apply-update.ps1` **nuevo** del payload verificado (con fallback seguro) y limpiar `$job` sin bloquear el relanzamiento | **PASSED** | `launch_managed_update()` usa `job_dir/payload/tools/dist/apply-update.ps1` solo si es archivo regular, no reparse y confinado en `job_dir` (fallback al instalado; `UPDATE_APPLY_FAILED` si ninguno seguro); verificación de manifiesto/SHA-256 completa antes de lanzar; `apply-update.ps1` limpia `$job` con 5 reintentos/250 ms en `try/catch` sin impedir shortcuts/relanzamiento; rollback conserva `update-error.log` y relanza. Prueba real Windows con centinela del worker instalado: centinela ausente, worker del payload ejecutado, `$job`/`.update-staging` limpios sin `update-error.log`. |
| `CA-03` | Prueba real 1 paso `v1.0.3 → v1.0.4` en copia limpia aislada + 2 paquetes finales limpios | **PASSED** | Copia aislada desde el payload del instalador final `doclenz-installer-v1.0.3.zip`: login/Footer `DocLenz v1.0.3`, boletas sintéticas `.png` (`201`, `10.781 s`) y `.jpg` (`201`, `2.484 s`) con `RapidOCR ONNX CPU`, Evals `201 completed` (`7.375 s`); `doclenz-update-v1.0.4.zip` real en **1 solo paso** (`200 restarting` `5.047 s`, PID viejo muere `2.953 s`, health `1.0.4` en `14.844 s`, `MainWindowHandle=0`, Footer UI `DocLenz v1.0.4`, `VERSION=1.0.4`, `$job` limpio, archivos `tools/dist/` del payload copiados, datos/usuarios/`.env`/respaldos intactos); paquetes recalculados y `dist-releases/` con solo 2 ZIP. |

---

## 2. Qué se entregó

1. **Whitelist forward-compatible (`CA-01`):**
   - `backend/app/modules/settings/updater.py`: `UPDATE_WHITELIST_EXACT` con los 5 exactos (`VERSION`, `backend/alembic.ini`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example`) y `UPDATE_WHITELIST_PREFIXES` con los 4 prefijos (`backend/app/`, `backend/alembic/`, `frontend/dist/`, `tools/dist/`). `tools/dist/Generar-Release.bat` se rechaza explícitamente sin distinguir mayúsculas. Se conservan todos los bloqueos de seguridad y límites de archivos/compresión.
   - `tools/dist/apply-update.ps1` y `tools/dist/install-doclenz.ps1`: misma whitelist 5+4, rechazo case-insensitive de `Generar-Release.bat`, parser PowerShell 5.1 válido y sin `Invoke-Expression`.
   - `tools/scripts/build-release.py`: `_UPDATE_EXACT` 5, `_UPDATE_PREFIXES` 4; recorre `tools/dist/` y omite `Generar-Release.bat`, `Instalar-DocLenz.bat` e `install-doclenz.ps1` del payload de actualización; incluye `README-INSTALACION.txt` y cualquier archivo futuro permitido bajo `tools/dist/`; `Generar-Release.bat` prohibido en validación directa; `build_legacy_bridge()` sigue operativo.
2. **Worker del payload verificado y limpieza robusta (`CA-02`):**
   - `updater.py` `launch_managed_update()`: resuelve `staged_script = job_dir / "payload" / "tools" / "dist" / "apply-update.ps1"`; lo usa solo si es archivo regular, no es reparse point y su `resolve(strict=True)` queda dentro de `job_dir.resolve(strict=True)`; en caso contrario cae al `apply-update.ps1` instalado validado; si ninguno es seguro devuelve `UPDATE_APPLY_FAILED`. Mantiene `shell=False`, flags Windows seguros y args `-AppRoot -JobDir -ServerPid -Port`.
   - `apply-update.ps1`: tras `applied`, borra `$job` con hasta 5 reintentos de 250 ms en `try/catch`; después actualiza accesos directos y relanza `Iniciar-DocLenz.vbs` (`--no-browser`) aunque el borrado no se completara; nunca bloquea el relanzamiento. El rollback mantiene el log de error y el relanzamiento.
3. **Pruebas (`CA-03`):**
   - TDD real RED→GREEN (base `0913c59` + 35 pruebas nuevas/ampliadas). Suite backend **1208 passed, 5 skipped** en canónica e invertida; frontend **97 archivos / 805 pruebas**.
   - Nuevas `tests/unit/test_imp23b_forward_updater.py` (20 casos: whitelist, rechazos, prioridad/fallback/reparse/escape del worker) y `tests/integration/ingestion/test_imp23b_managed_windows.py` (2 pruebas reales Windows: ZIP real `1.0.3→1.0.4` y derivado con `tools/dist/nota-prueba.txt`, centinela del worker instalado ausente, `$job` limpio, health `1.0.4`, `MainWindowHandle=0`, `Detener` 0 listeners). Regresión `test_imp22_managed_windows.py` y `test_imp23_launcher_windows.py` en verde.
   - Pruebas E2E adaptadas y nueva `tests/e2e/test_imp23b_clean_install_update.py` (1 passed) + `test_imp20_production.py` 6/6 + rama sin `dist-releases/` 1/1 + `test_imp23_clean_copy.py` 3/3.
4. **Paquetes finales limpios:** ver §3. `dist-releases/` contiene **exactamente** los 2 paquetes para la prueba final de Lino, sin paquetes viejos (`v1.0.0`..`v1.0.3`/bridge) y **fuera de Git**.

---

## 3. Paquetes finales en `dist-releases/` (no versionado)

| # | Archivo | Tamaño | SHA-256 |
|---|---|---:|---|
| 1 | `doclenz-installer-v1.0.3.zip` | **1 047 897 B** | `33afb3afbc07c670c088f3ef1fd559a1dd9c562772290e37b3efa06b608097fc` |
| 2 | `doclenz-update-v1.0.4.zip` | **1 049 636 B** | `cbb978e4c7183bd7ce413e8645c9a0e68b12b4706a82b4d81bee2eb88b3857d6` |

- **`doclenz-installer-v1.0.3.zip`:** 4 entradas exteriores exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.3.zip`); payload embebido `doclenz-update-v1.0.3.zip` **1 049 634 B** SHA-256 `de02e11a5ba9990f2b81b1af2bb07b0ef336330e51e355e68127290dd143fa97`, manifiesto `1.0.3`, `VERSION=1.0.3`, **118 entradas = manifiesto + 117 archivos**, 117/117 hashes/tamaños OK, 0 prohibidos, 0 excluidos, `tools/dist/README-INSTALACION.txt` incluido; script exterior con bootstrap de administrador, `uv 0.13.15` + SHA-256, aprovisionamiento OCR/FastEmbed, whitelist `tools/dist/`, accesos directos VBS y «Detener DocLenz».
- **`doclenz-update-v1.0.4.zip`:** manifiesto `format_version=1`, `app="doclenz"`, `version="1.0.4"`; `VERSION` empaquetado `1.0.4`; **118 entradas = manifiesto + 117 archivos**, 117/117 hashes/tamaños reales, **0 prohibidos**, ausentes `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1`, presente `tools/dist/README-INSTALACION.txt`; incluye `updater.py` (prefijo `tools/dist/` + worker staged), `apply-update.ps1` (limpieza con reintentos), `Iniciar-DocLenz.vbs`, `Detener-DocLenz.bat`, `frontend/dist` real; sus archivos son idénticos al payload `1.0.3` salvo `VERSION` (manifiesto solo difiere en `version`/`built_at`/hash de `VERSION`).
- **Árbol Git en `1.0.3`:** `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` y `frontend/package.json` permanecen en `1.0.3`, sin residuos `1.0.4` versionados. El paquete `v1.0.4` es el release de prueba final generado con `build-release.py --version 1.0.4 --skip-build` en workdir aislado y copiado a `dist-releases/`; `dist-releases/` está ignorado por Git.

---

## 4. Guía para Lino — prueba final (disco `C:`, carpeta `DocLenz`)

> **Esta es la ruta limpia definitiva:** instala `v1.0.3` con el **nuevo instalador** y comprueba que `v1.0.3 → v1.0.4` se aplica en **un solo paso**, sin puentes. La guía del hotfix anterior (`v1.0.2-bridge`) queda sustituida por esta prueba final.

### Paso A — Instalación limpia de `v1.0.3` con el instalador final

1. **Prepara el paquete:** copia `dist-releases/doclenz-installer-v1.0.3.zip` a una ubicación accesible. Debe pesar **1 047 897 bytes** y su SHA-256 es `33afb3afbc07c670c088f3ef1fd559a1dd9c562772290e37b3efa06b608097fc` (PowerShell: `Get-FileHash -Algorithm SHA256`).
2. **Carpeta destino vacía o nueva:** el instalador **no sobrescribe** una instalación existente (si detecta `.env`, `VERSION`, `backend`, `data` o `.backups`, se detiene). Si tu carpeta `DocLenz` del disco `C:` tiene todavía la instalación anterior:
   - Si no necesitas sus datos: renómbrala (por ejemplo a `DocLenz-anterior`) o bórrala tras confirmar.
   - Si quieres conservar sus comprobantes: guarda antes una copia de su carpeta `data/`; la instalación limpia crea una BD nueva y no importa automáticamente la anterior.
3. **Ejecuta el instalador:** descomprime `doclenz-installer-v1.0.3.zip` en una carpeta y ejecuta `Instalar-DocLenz.bat`. Elige una carpeta destino libre (puedes usar de nuevo la carpeta `DocLenz` del disco `C:` si la anterior ya no ocupa ese nombre).
   - La primera vez necesita **internet** para descargar `uv 0.13.15` (fijado y verificado por SHA-256), Python 3.12 aislado, dependencias del backend y los **modelos OCR obligatorios** (`data/models/ocr`); también precarga FastEmbed en `data/models/embeddings` (si falla por red, avisa sin abortar y luego se usa modo léxico). Puede tardar varios minutos; no cierres la consola durante la instalación.
   - Al final pide crear el **administrador inicial** (usuario, nombre visible, email opcional y contraseña de mínimo 12 caracteres, dos veces). Crea también los accesos directos **DocLenz** (inicio silencioso, sin consola) y **Detener DocLenz** en el Menú Inicio.
4. **Verifica `v1.0.3`:**
   - Abre **DocLenz** desde el acceso directo: no debe aparecer ventana negra de consola; el log se escribe en `data/logs/doclenz.log`.
   - En **Configuración → Sistema** debe verse **«Versión actual: v1.0.3»** y en el Footer **`DocLenz v1.0.3`** (también en el login).
   - Sube una boleta real nítida en imagen (`.jpg` o `.png`) desde Biblioteca: debe clasificarla como boleta y mostrar los datos extraídos, **sin «Archivo ilegible»**. Sube también un PDF si quieres.
   - En **Evals** pulsa «Ejecutar»: la corrida debe completar y registrarse (sin «No se pudo ejecutar la corrida»).
   - Comprueba que «Detener DocLenz» detiene el servidor y que puedes volver a abrirlo sin consola.

### Paso B — Actualización real en 1 solo paso `v1.0.3 → v1.0.4`

5. **Copia el update:** pon `dist-releases/doclenz-update-v1.0.4.zip` en una ubicación accesible. Debe pesar **1 049 636 bytes** y su SHA-256 es `cbb978e4c7183bd7ce413e8645c9a0e68b12b4706a82b4d81bee2eb88b3857d6`.
6. **Aplícalo desde la app:** con sesión de administrador, ve a **Configuración → Sistema → Actualización del sistema**, pulsa «Seleccionar archivo .zip» y elige `doclenz-update-v1.0.4.zip`.
   - Debe inspeccionarlo y mostrar la tarjeta **`v1.0.3 → v1.0.4`**, **117 archivos**, tamaño y «Integridad SHA-256 verificada». Si el archivo está dañado o manipulado, debe rechazarlo sin cambiar nada.
   - Pulsa «Aplicar actualización», confirma el respaldo preventivo y espera. La actualización se aplica en **un solo paso**: usa el `apply-update.ps1` nuevo del propio paquete verificado, copia también los archivos de `tools/dist/` (incluido `README-INSTALACION.txt`), limpia el staging, actualiza accesos directos y reinicia en segundo plano sin ventana negra. No se necesita ningún puente.
7. **Verifica `v1.0.4`:**
   - **Configuración → Sistema** muestra **«Versión actual: v1.0.4»** y el Footer **`DocLenz v1.0.4`** (la UI reconecta y se refresca sola; si tardara, recarga la página).
   - Tus comprobantes, usuarios, configuración, `.env`, `data/` y respaldos siguen intactos; aparece un respaldo preventivo nuevo en la carpeta de respaldos (visible en Configuración → Sistema → Respaldos); `.update-staging/` quedó limpio y no existe `update-error.log`.
   - No aparece ventana negra de consola; los logs siguen en `data/logs/doclenz.log`; «Detener DocLenz» sigue funcionando.
8. **Si algo falla:** captura el mensaje visible y, si existiera, el contenido de `.update-staging/<job>/update-error.log` (sin compartir contraseñas ni datos reales de comprobantes). No borres `data/` ni `.env`; el actualizador hace rollback automático y relanza el servidor. El respaldo preventivo permite recuperar el estado anterior desde **Configuración → Sistema → Recuperación**.

---

## 5. Verificación independiente e higiene

- **Auditor:** `reports/audits/IMP23b/IMP23b-auditor.md` — **`READY_WITH_CONCERNS`, 0 CRITICAL / 0 HIGH / 0 MEDIUM**; `CA-01`..`CA-03` conformes en su alcance; solo 2 LOW (`L01` el fallo de relanzamiento/shortcuts solo emite `Write-Warning` que se pierde por `stdout/stderr=DEVNULL`; `L02` si `$job` sigue bloqueado tras los 5 reintentos queda residuo bajo `.update-staging` sin GC) y 3 INFO (`I01` TOCTOU teórico local no explotable remotamente; `I02` exclusión de ruta exacta vs basename en subrutas inertes; `I03` ramas de reintento/fallo de relanzamiento cubiertas por inspección/estáticas y camino normal real). Todos `DEFER`, sin `G-10`.
- **Tester:** `reports/implementation/IMP23b/IMP23B-T02-tester.md` — **`CONFORME / PASSED`** sobre `6b11c4e`.
  - **Gate E2E Human-Like:** **110/110 escenarios PASSED — 111/111 nodos**, 0 `pageerror`, 0 HTTP 5xx, 0 muletas de API, 16 capturas canónicas (2 renovadas del Visor), teardown 0 listeners en `8000`/`5173`/efímeros, workdir eliminado.
  - **Prueba real CA-03 en copia limpia aislada:** `v1.0.3` desde payload del instalador final (VBS silencioso `MainWindowHandle=0`, health `1.0.3` en `9.453 s`, Footer `DocLenz v1.0.3`); boletas UI reales `.png` `201` (`10.781 s`, `B020-00000101`) y `.jpg` `201` (`2.484 s`, `B020-00000102`) con `RapidOCR ONNX CPU`; Evals `201 completed` (`7.375 s`, `20261217-01`); `doclenz-update-v1.0.4.zip` real en 1 paso (`200 restarting` `5.047 s`, PID viejo muere `2.953 s`, health `1.0.4` en `14.844 s`, `MainWindowHandle=0`, Footer UI `DocLenz v1.0.4`, `VERSION=1.0.4`, `update/status` `current_version=1.0.4`/`applied`, centinela del instalado ausente, `apply-update.ps1` final = ZIP, 5 archivos `tools/dist/` copiados exactos incluido `README-INSTALACION.txt`, `$job`/`.update-staging` limpios sin `update-error.log`, `.env`, documento, 2 boletas, usuarios y respaldo intactos, respaldo preventivo nuevo, shortcuts VBS/Detener, `Detener-DocLenz.bat` 0 listeners).
  - **Pruebas reales Windows:** `test_imp23b_managed_windows.py` 2/2; `test_imp22_managed_windows.py` 1/1; API real prefiere worker y rechaza hash manipulado `422 UPDATE_HASH_MISMATCH` sin `Popen`; `test_imp20_production.py` 6/6 + rama sin `dist-releases/` 1/1; `test_imp23_clean_copy.py` 3/3; `test_imp23b_clean_install_update.py` 1/1.
  - **Suites/estáticos:** backend **1208+1208** (+5 skipped); frontend **97 archivos / 805 pruebas**; `ruff` 0; `mypy --strict` 95/95 y 100/100; `tsc` 0; `eslint` 0; `build` 0; `uv lock --check` OK; `uv audit` 0; `pnpm audit` 0; contratos **0 drift / guardia 4/4 / 49 `operationId`**.
- **Higiene/teardown:** `check-hygiene.py = 0 (P4 = 0)`; `temporary/` y `tests/.tmp/` ausentes; `docs/images/` 16 PNG `imp-*`; 0 listeners en `8000`/`5173`/efímeros; 0 procesos de prueba; `dist-releases/` exactamente 2 ZIP y fuera de `git status`; `<CLEAN_INSTALL_ROOT>` no tocado; **0 push** (`G-12` cerrado).

---

## 6. Pendientes no bloqueantes

- **LOW/INFO del Auditor (`DEFER`, sin `G-10`):** `L01`/`L02` e `I01`–`I03` descritos en §5; pueden atenderse en una fase posterior si el CTO lo considera.
- **Diferidos `P-05-IMP23`:** `H-10` (pin de patch de Python), `H-11` (aviso local de visor) y `H-12` (campos extra en revisión de lote); deuda heredada de `P-05b-prep` (`L01` timeout de lote y `L03` reparse en `tools/uv` preexistente).
- **`G-12` continúa CERRADO** (sin remoto ni `git push`); `.pi/` preexistente queda fuera de Git.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-17`
- Datos de prueba 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` y `tests/.tmp/` ausentes · Sin `git push` (`G-12` cerrado) · `<CLEAN_INSTALL_ROOT>` no tocado.
