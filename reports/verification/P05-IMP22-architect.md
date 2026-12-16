# P-05-IMP22 — Cierre del bloque (Architect): fix real del reinicio gestionado en Windows + versión en el Footer global y paquetes `v1.0.1` / `v1.0.2`

**Bloque:** `P-05-IMP22` — Reinicio y actualización real `managed=True` en Windows, `health.version`, `DocLenz v<version>` global en el Footer y paquetes para la prueba `v1.0.1 → v1.0.2` de Lino.
**Paquete:** `docs/sdd/packages/P-05-IMP22-windows-managed-update-and-footer-version.md` · **Tareas:** `IMP22-T01`..`IMP22-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-16` · **HEAD producto:** `a55bfc8` (T01) + `78443ae` (T02) + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-03`), con **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Reinicio y aplicación real de actualizaciones ZIP en Windows (`managed=True`) + polling tolerante | **PASSED** |
| `CA-02` | Versión del sistema `DocLenz v<version>` en el Footer de todas las páginas (incluido `/login`) | **PASSED** |
| `CA-03` | Prueba real `managed=True` en Windows + paquetes `v1.0.1`/`v1.0.2` en `dist-releases/` | **PASSED** |

---

## 2. Qué se entregó

1. **Cierre gestionado fiable en Windows (`backend/app/modules/settings/updater.py`):**
   - `running_under_uvicorn()` detecta el servidor `uvicorn` real (`uvicorn.server` cargado) tanto con `uvicorn` como con `python -m uvicorn`, y no se activa bajo `pytest` (`_pytest_active()`).
   - `schedule_process_shutdown(delay=0.75)`: espera la salida del `200 restarting`, intenta `SIGINT` y, si el proceso sigue vivo a los ~1.5 s en Windows, un watchdog daemon termina limpiamente con `os._exit(0)`. En la prueba real el `uvicorn` viejo cerró con código `0` en **~1.2 s**.
   - `launch_managed_update`/`apply_update_archive` propagan `-Port <app_settings.port>` al worker; en Windows el proceso se lanza con `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` (se eliminó el fallo adicional de `DETACHED_PROCESS` con PowerShell 5.1).
2. **`tools/dist/apply-update.ps1`:** parámetros `-Port` y `-NoBrowser`; espera hasta 12 s al `$ServerPid`; si sigue vivo, valida que el ejecutable sea `python.exe` dentro de `<AppRoot>\backend\.venv\` (ruta normalizada, case-insensitive) antes de `Stop-Process -Force` y espera hasta 5 s; `uv sync --project <root>\backend --no-dev --frozen` cuando cambia `uv.lock` (con fallback a `uv` en PATH); `Start-DocLenzServer` fija `DOCLENZ_PORT` y pasa `--no-browser`; relanza el servidor tanto en éxito como tras rollback en `catch` (log `update-error.log` con paso y tipo de excepción, sin secretos ni rutas sensibles). Mantiene `Assert-PayloadMatchesArchive`.
3. **`tools/dist/Iniciar-DocLenz.bat`:** acepta `--no-browser` en cualquier posición (no abre el navegador) y `DOCLENZ_PORT` (por defecto `8000`) para health, `uvicorn --port`, URL del navegador y entorno del hijo; conserva `DOCLENZ_MANAGED_RESTART=1` y `DOCLENZ_APP_ROOT`.
4. **`health.version` (`backend/app/main.py`):** `HealthPayload` añade `version: str` leído de `read_app_version(app_root)`/`APP_VERSION` en `GET api/v1/health` (público, sin rutas ni secretos). Contratos OpenAPI/TS regenerados: `HealthPayload.version` requerido, **0 drift**, guardia **4/4**, **49 `operationId`**.
5. **Footer global (`frontend/src/features/shell/Footer.tsx`, `hooks.ts`, `endpoints.ts`, `styles.css`, `dictionaries.ts`):** muestra `DocLenz v<version>` (`data-testid="footer-version"`) desde `api/v1/health` con fallback limpio a la versión de build, en todas las rutas incluido `/login` sin sesión, junto al selector ES/EN; se refresca al reconectar/actualizar invalidando `keys.health`. Sin gradientes; contraste **7.58:1 Claro / 8.29:1 Oscuro**; `/login` mantiene 1 pantalla sin scroll (`768/768` y `900/900`) y 0 overflow horizontal a 360 px; §24 documentada.
6. **Polling de reconexión (`frontend/src/features/settings/components/SystemTab.tsx`):** `1500 ms × 60` (~90 s), tolera `fetch` rechazado/errores transitorios de red sin error prematuro y conserva `L05` (solo declara `applied` cuando la versión reconsultada coincide con la objetivo).
7. **Prueba real Windows `managed=True`:** nueva `tests/integration/ingestion/test_imp22_managed_windows.py` (uvicorn real aislado, puerto efímero, `DOCLENZ_MANAGED_RESTART=1`, `POST api/v1/settings/update/apply` real con ZIP `1.0.2`, `apply-update.ps1` + `Iniciar-DocLenz.bat --no-browser` reales). **PASSED**: `old_pid 6128` → `new_pid 3284`, cierre `1.312 s`, `version 1.0.1 → 1.0.2` en `13.047 s`; `.env` idéntico byte a byte; usuarios, documento, comprobante y centinela intactos; respaldo preventivo; staging limpio; sin `update-error.log`; 0 procesos colgados; `tests/.tmp/` eliminado.

---

## 3. Calidad y verificación independiente

- **Gate E2E Human-Like: 109/109 escenarios PASSED — 110 nodos pytest** (`S00`..`S108`, incluido `S30` + `test_e2e_screenshots`), **0 `pageerror`**, **0 HTTP 5xx**, 0 muletas, teardown 0 listeners. Nuevo `S108` cubre `api/v1/health` público, Footer `DocLenz v1.0.1` en `/login` y en Inicio/Biblioteca/Configuración, ES/EN, Claro/Oscuro, 1366×768, 1440×900 y 360×800 (18 mediciones, 12 capturas).
- **Producción `:8000` + actualización real: 6/6 PASSED** con los ZIP reales (y **6/6** en la rama forzada sin `dist-releases/`). Incluye actualización real `1.0.1 → 1.0.2` con `doclenz-update-v1.0.2.zip`: inspección UI, respaldo preventivo, `200 applied`, `VERSION=1.0.2`, `health.version="1.0.2"`, Footer **`DocLenz v1.0.2` sin recargar**, datos intactos, RBAC `user` 403, 360 oscuro EN sin overflow; y regresión `1.0.0 → 1.0.1` actualizada a los hashes nuevos.
- **Suites:** backend **1135+1135** (+5 skipped, canónica e invertida); frontend **785/785** (93 archivos). `ruff` 0; `mypy --strict` 0 (94 archivos); `tsc` 0; `eslint` 0; `build` OK; `uv lock --check` OK; `uv audit` 0; `pnpm audit` 0.
- **Auditor:** `reports/audits/IMP22/IMP22-auditor.md` — **READY_WITH_CONCERNS, 0 CRITICAL / 0 HIGH / 0 MEDIUM**, `CA-01`/`CA-02`/`CA-03` conformes. **3 LOW no bloqueantes** (sin `G-10`): `L01` fallback de build del Footer en `v1.0.2` (`frontend/package.json` sigue `1.0.1`; solo transitorio mientras `api/v1/health` no responde), `L02` ruta anómala previa al `try` en `apply-update.ps1` que no relanzaría, `L03` test de health que puede dejar `tests/.tmp` vacío; 2 INFO (`I01` árbol concurrente Tester ya confirmado/normalizado, `I02` `_pytest_active`/`DOCLENZ_PORT` sin riesgo real).
- **Tester:** `CONFORME` sobre `78443ae` (reporte `IMP22-T03-tester.md`).
- **Higiene/teardown:** `check-hygiene.py = 0 (P4 = 0)`; 0 listeners en `8000`/`5173`/puertos efímeros; `Test-Path temporary == False`; `Test-Path tests/.tmp == False`; `docs/images/` 16 PNG `imp-*`; `.pi/` preexistente no versionado; **0 push** (`G-12` cerrado).

---

## 4. Paquetes listos en `dist-releases/` (no versionado)

| Archivo | Tamaño | SHA-256 |
|---|---|---|
| `doclenz-update-v1.0.2.zip` | **1 041 097 bytes** | `201d24d18b0a5123965a50ee7192f70a01fa93aa5a0fc21c1a536ace774abea2` |
| `doclenz-installer-v1.0.1.zip` | **1 038 727 bytes** | `1c8675363cb4ce98e604c16c87712ede9ca1ece015ddbf96e89cf1181711496c` |
| `doclenz-update-v1.0.1.zip` | **1 041 098 bytes** | `c767ba106c60270e416b3e53e287d4ff3eee74ea62cc3929ed4f6eb6f16c2838` |
| `doclenz-installer-v1.0.2.zip` (extra) | **1 038 736 bytes** | `5fc85eb0e70f04b25bd97c9873b52460606736feaa31ad147133e8bb6507ed55` |

- **`doclenz-installer-v1.0.1.zip`:** 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.1.zip`), payload idéntico byte a byte a `doclenz-update-v1.0.1.zip`, con bootstrap de administrador y `uv 0.13.15` fijado por SHA-256. Contiene la versión `1.0.1` **con el fix de Windows y el Footer con versión**.
- **`doclenz-update-v1.0.2.zip`:** 114 entradas = `manifest.json` + 113 archivos (`2 089 038 B`), `manifest.version = 1.0.2`, `VERSION = 1.0.2`, SHA-256/tamaños reales verificados, **0 archivos prohibidos** (`data/`, `.env`, `.backups/`, usuarios/comprobantes, `tests/`, `reports/`, `temporary/`, `*.db`, `*.sqlite*`, `__pycache__`), sin `Generar-Release.bat`; contiene `updater.py`, `main.py`, `apply-update.ps1`, `Iniciar-DocLenz.bat` y `frontend/dist` nuevos.
- Copia el ZIP que vayas a seleccionar a una ubicación accesible para el navegador (por ejemplo, una carpeta de Descargas o el Escritorio). No añadas `dist-releases/` a Git.

---

## 5. Guía paso a paso para Lino — probar la actualización `v1.0.1 → v1.0.2` (disco `C:`, carpeta `DocLenz`)

> **Importante sobre tu estado actual:** si tu instalación de la carpeta `DocLenz` del disco `C:` sigue en **`v1.0.0`** (porque el intento anterior `v1.0.0 → v1.0.1` falló por el bug de reinicio en Windows), primero deja una instalación **`v1.0.1`** con el **nuevo** `doclenz-installer-v1.0.1.zip`; no reutilices el antiguo `v1.0.1` sobre un `v1.0.0` porque el servidor `v1.0.0` aún tiene el cierre defectuoso. Si ya tienes una instalación `v1.0.1`, salta directamente al paso 2.

1. **Deja una instalación `v1.0.1` (solo si estás en `v1.0.0`):**
   - Guarda una copia de tu carpeta `data/` actual si quieres conservar los comprobantes de prueba.
   - El instalador **no sobrescribe** una instalación existente (si detecta `.env`, `VERSION`, `backend`, `data` o `.backups`, se detiene). Renombra o mueve la carpeta `DocLenz` vieja (por ejemplo a `DocLenz-v1.0.0`) y ejecuta `doclenz-installer-v1.0.1.zip` → `Instalar-DocLenz.bat`, eligiendo una carpeta (puedes usar de nuevo la carpeta `DocLenz` del disco `C:` una vez movida la anterior). Crea el administrador inicial cuando lo pida el instalador.
   - Verifica el paquete `doclenz-installer-v1.0.1.zip`: `1 038 727` bytes y SHA-256 `1c8675363cb4ce98e604c16c87712ede9ca1ece015ddbf96e89cf1181711496c` (en PowerShell: `Get-FileHash -Algorithm SHA256`).
2. **Verifica el paquete de actualización `doclenz-update-v1.0.2.zip`:** debe pesar `1 041 097` bytes y su SHA-256 debe ser `201d24d18b0a5123965a50ee7192f70a01fa93aa5a0fc21c1a536ace774abea2`.
3. **Arranca DocLenz `v1.0.1`:** abre el acceso directo **DocLenz** del Escritorio/Menú Inicio (o `Iniciar-DocLenz.bat` en la carpeta `DocLenz` del disco `C:`) y entra a `http://127.0.0.1:8000`.
4. **Comprueba `v1.0.1` y el Footer:** en **cualquier** página (incluido el login) el Footer debe mostrar **`DocLenz v1.0.1`** junto a `Español | English`; en **Configuración → Sistema → Actualización del sistema** debe verse «Versión actual: v1.0.1».
5. **Entra como administrador** y ve a **Configuración → Sistema → Actualización del sistema**.
6. **Selecciona la actualización:** pulsa «Seleccionar archivo .zip» y elige `doclenz-update-v1.0.2.zip`. Debe inspeccionarlo y mostrar la tarjeta `v1.0.1 → v1.0.2` con **113 archivos**, tamaño y «Integridad SHA-256 verificada». Si el archivo está dañado o manipulado, debe rechazarlo sin cambiar nada.
7. **Aplica la actualización:** pulsa «Aplicar actualización», lee el diálogo (se creará un respaldo preventivo automático; se conservan tus comprobantes, usuarios y configuración local) y confirma.
8. **Espera el reinicio gestionado (sin intervención manual):** la aplicación debe mostrar el progreso y sondear `api/v1/health` hasta confirmar la versión nueva. El servidor viejo se cierra solo en ~1–2 s, `apply-update.ps1` aplica el ZIP, relanza `Iniciar-DocLenz.bat --no-browser` (no debe abrir una segunda pestaña del navegador) y la UI reconecta sola en unos segundos (tolerancia hasta ~90 s). No cierres la consola/servicio manualmente.
9. **Verifica el resultado:**
   - **Configuración → Sistema → Actualización del sistema** muestra **«Versión actual: v1.0.2»** (y/o el banner «Actualización aplicada. Nueva versión: v1.0.2»).
   - El **Footer** muestra **`DocLenz v1.0.2`** tras reconectar, sin necesidad de recargar manualmente, y también al entrar de nuevo al login; prueba `Español | English` y Claro/Oscuro.
   - Tus comprobantes, usuarios y configuración siguen intactos; `.env` y `data/` no se han tocado.
   - En `data/documents/.backups/` aparece un respaldo preventivo nuevo (`doclenz-backup-AAAAMMDD-XX.zip`); la carpeta `.update-staging/` debe haber quedado limpia; no debe existir `update-error.log`.
10. **Si algo falla:** captura el mensaje visible y, si apareciera, el contenido de `.update-staging/<job>/update-error.log` (sin compartir contraseñas ni datos de comprobantes reales). No borres `data/` ni `.env`. El script corregido hace rollback y relanza el servidor automáticamente; si no volviera, ejecuta de nuevo `Iniciar-DocLenz.bat`. El respaldo preventivo permite recuperar el estado anterior desde **Configuración → Sistema → Recuperación**.

---

## 6. Pendientes no bloqueantes

- **LOW del Auditor (no bloqueantes, sin `G-10`, diferidos para futuras versiones):** `L01` sincronizar el fallback de build del Footer (`frontend/package.json`) con la versión del release; `L02` mover dentro del `try` las comprobaciones previas de `apply-update.ps1` posteriores al cierre del servidor para relanzar también en esa ruta anómala; `L03` limpiar el directorio padre `tests/.tmp` si queda vacío en el test de `health.version`.
- **Deuda heredada de `P-05b-prep`** (`L01` timeout de lote y `L03` reparse en `tools/uv` preexistente) sigue diferida tras la validación de Lino.
- **`G-12` continúa CERRADO** (sin remoto ni `git push`); `.pi/` preexistente queda fuera de Git.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-16`
- Datos 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` ausente · Sin `git push` (`G-12` cerrado)
