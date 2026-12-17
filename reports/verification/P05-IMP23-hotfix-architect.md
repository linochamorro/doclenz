# P-05-IMP23 — Hotfix de compatibilidad `v1.0.2 → v1.0.3` (puente para instalaciones legadas) y guía corregida para Lino

**Fecha:** `2026-12-17` · **Architect:** OpenCode Harness · **Base:** `HEAD e066afd` (`P-05-IMP23` cerrado) · **Producto del hotfix:** commit `fix(IMP23): add v1.0.2 compatibility bridge for v1.0.3 update` + cierre.
**Origen:** reporte real de Lino: al seleccionar `doclenz-update-v1.0.3.zip` en Configuración → Sistema → Actualización del sistema de su instalación `v1.0.2` aparece **«El archivo no es un paquete .zip válido o está dañado.»**.
**Dictamen:** causa raíz reproducida y corregida mediante puente compatible; verificación real contra un `v1.0.2` auténtico aislado PASSED. `check-hygiene.py = 0 (P4 = 0)`.

---

## 1. Causa raíz exacta

1. **Whitelist histórica de `v1.0.2`:** el `updater.py` empaquetado en `v1.0.2` (commit `d8892c9`) valida el ZIP antes de aplicar con `UPDATE_WHITELIST_EXACT` de **7 archivos exactos** (`VERSION`, `backend/alembic.ini`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example`, `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/apply-update.ps1`) y 3 prefijos (`backend/app/`, `backend/alembic/`, `frontend/dist/`). El paquete `v1.0.3` incorpora dos archivos nuevos en `tools/dist/` (`Iniciar-DocLenz.vbs` y `Detener-DocLenz.bat`), que no estaban en esa whitelist → `_validate_zip_metadata` lanza `UpdateError("INVALID_UPDATE_ARCHIVE")` (`422`), que la UI traduce a «El archivo no es un paquete .zip válido o está dañado.». **No era un ZIP corrupto**: el paquete `v1.0.3` está íntegro (SHA-256 recalculado y usado con éxito tras el puente).
2. **Segundo obstáculo (worker instalado):** `launch_managed_update()` ejecuta siempre el `apply-update.ps1` **ya instalado** en la app (`app_root/tools/dist/apply-update.ps1`), no el del payload. En `v1.0.2`, ese worker antiguo tampoco conoce la provisión de modelos OCR/FastEmbed, la migración de accesos directos ni el relanzamiento silencioso; por eso actualizar directamente desde `v1.0.2` tampoco habría dejado la instalación `v1.0.3` completa.
3. **Brecha de prueba:** las pruebas de `IMP23-T03` simularon `v1.0.2` copiando el código `v1.0.3` y cambiando solo `VERSION=1.0.2`, por lo que usaban la whitelist y el worker nuevos y no detectaron la incompatibilidad real de una instalación `v1.0.2` genuina.

**Reproducción exacta confirmada:** con el `updater.py` auténtico de `d8892c9`, inspeccionar `dist-releases/doclenz-update-v1.0.3.zip` devuelve `422 {"error":{"code":"INVALID_UPDATE_ARCHIVE"}}`.

---

## 2. Corrección aplicada

- **`tools/scripts/build-release.py`:** nueva función `build_legacy_bridge()` y CLI `--legacy-bridge` que genera el **puente de compatibilidad** `doclenz-update-v1.0.2-bridge.zip`:
  - `manifest.json` con `format_version=1`, `app="doclenz"`, `version="1.0.2"`, hashes/tamaños reales;
  - `VERSION` = `1.0.2\n`;
  - `backend/app/modules/settings/updater.py` (whitelist nueva de 9 exactos + 3 prefijos, idéntica a `v1.0.3`);
  - `tools/dist/apply-update.ps1` (worker nuevo: provisión OCR/FastEmbed, `FASTEMBED_CACHE_PATH`, migración de accesos directos, relanzamiento silencioso);
  - `tools/dist/Iniciar-DocLenz.bat` (lanzador oculto con log y rotación).
  - Todos sus archivos pertenecen a la whitelist histórica de `v1.0.2`, por lo que su inspector/worker antiguos lo aceptan y aplican.
- **Flujo de actualización:** aplicar primero el puente (`1.0.2 → 1.0.2`, aviso de misma versión esperado) → reinicio con whitelist/worker nuevos → aplicar después `doclenz-update-v1.0.3.zip` completo (`1.0.2 → 1.0.3`, 116 archivos) → el worker nuevo copia también `Iniciar-DocLenz.vbs`/`Detener-DocLenz.bat`, aprovisiona OCR/FastEmbed, migra accesos directos y relanza sin consola.
- **Paquete `v1.0.3` y `installer-v1.0.3`:** sin cambios; se conservan intactos en `dist-releases/`.
- **Prueba de regresión TDD añadida:** `tests/unit/test_imp23_legacy_bridge.py` (RED `3 failed / 1 passed` → GREEN `4 passed`): verifica que la whitelist real de `v1.0.2` rechaza los dos archivos nuevos de `v1.0.3`, que el puente solo usa rutas permitidas por esa whitelist y contiene whitelist/worker/bat nuevos, que el CLI genera solo el puente y que falta un archivo fuente ⇒ error.

---

## 3. Paquetes y verificaciones

### Paquetes en `dist-releases/` (no versionado)

| Archivo | Tamaño | SHA-256 | Uso |
|---|---:|---|---|
| `doclenz-update-v1.0.2-bridge.zip` | **14 364 B** | `c3ca5a87941b6ad6ed02ce27a7673f5d5b0cdc18f5f5c04469cce9ec9472443f` | **Paso 1** en tu `v1.0.2` |
| `doclenz-update-v1.0.3.zip` | **1 047 504 B** | `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced` | **Paso 2** (`v1.0.3`, 117 entradas/116 archivos) |
| `doclenz-installer-v1.0.3.zip` | **1 045 768 B** | `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16` | Solo instalación limpia en carpeta vacía |

- `doclenz-update-v1.0.2-bridge.zip`: 5 entradas = `manifest.json` + `VERSION` + 3 archivos; **0 prohibidos**; `VERSION=1.0.2`; hashes/tamaños OK; todas las rutas en la whitelist histórica `v1.0.2`.

### Verificación real contra un `v1.0.2` auténtico aislado (sin tocar `<CLEAN_INSTALL_ROOT>`)

Evidencia normalizada: `reports/implementation/IMP23/evidence/IMP23-T03-hotfix-legacy-bridge.txt`.

- Se reconstruyó una instalación `v1.0.2` real en `tests/.tmp` con los archivos de producto de `d8892c9` (updater/worker/bat antiguos, sin `.vbs`/`Detener`), DB y datos sintéticos, servidor `uvicorn` real y PIDs reales.
- Inspección de `v1.0.3` sobre `v1.0.2` real: **`422 INVALID_UPDATE_ARCHIVE`** (reproduce exactamente el error de Lino).
- Inspección del puente: **`200`**, `valid=true`, `target_version=1.0.2`, `file_count=4`, `sha256_verified=true`, `is_same_version=true`.
- Aplicación del puente (`managed=True`): **`200 restarting`** (`0.312 s`), PID antiguo muere en `2.0 s`, health `1.0.2` en `10.75 s`; quedan en disco whitelist/worker/bat nuevos; `.env` intacto; `.vbs`/`Detener` aún no (correcto).
- Inspección de `v1.0.3` tras el puente: **`200`**, `current_version=1.0.2`, `target_version=1.0.3`, **`file_count=116`**, `sha256_verified=true`.
- Aplicación de `v1.0.3` con el worker nuevo: **`200 restarting`** (`5.125 s`), PID del puente muere en `1.953 s`, health **`1.0.3`** en `23.438 s`, `MainWindowHandle=0` (sin consola visible), log `data/logs/doclenz.log` creado.
- Modelos OCR aprovisionados automáticamente con SHA-256 exactos (`PP-OCRv6_rec_small.onnx` `6f327246…`; `ppocrv6_dict.txt` `b5f2bfe2…`).
- `.env` preservó líneas/valores y añadió `FASTEMBED_CACHE_PATH` una sola vez; `VERSION=1.0.3`.
- Accesos directos de Escritorio y Menú Inicio migrados a `wscript.exe` + `Iniciar-DocLenz.vbs`; creado `Detener DocLenz.lnk`; `Detener-DocLenz.bat` salió 0 y dejó 0 listeners.
- Datos intactos (`users=2`, `documents=1`, `receipts=1`, centinela y archivo idénticos), 2 respaldos preventivos, staging limpio, `status=applied`, sin `update-error.log`.
- Carga real de imagen sintética de boleta tras la actualización: **`201`**, `profile_id=boleta`, `ocr_engine="RapidOCR ONNX CPU"`.
- Comprobación adicional del paso real de `uv sync --no-dev --frozen` con el `uv.lock/pyproject` de `1.0.3` (Lino viene de `uv.lock` `1.0.1`): exit `0` en `20.297 s`, venv e imports (`fastapi`, `uvicorn`, `alembic`, `sqlalchemy`) OK.

---

## 4. Qué debes hacer ahora en tu instalación `v1.0.2` (disco `C:`, carpeta `DocLenz`)

> **No borres ni reinstales nada.** Necesitas aplicar **dos ZIP en orden**: primero el puente pequeño y después el `v1.0.3` que ya tienes. Ambos deben estar en una ubicación accesible para el navegador (por ejemplo, Descargas o el Escritorio).

1. **Copia los dos archivos** a una carpeta accesible:
   - `doclenz-update-v1.0.2-bridge.zip` (14 364 bytes; SHA-256 `c3ca5a87941b6ad6ed02ce27a7673f5d5b0cdc18f5f5c04469cce9ec9472443f`).
   - `doclenz-update-v1.0.3.zip` (1 047 504 bytes; SHA-256 `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced`).
2. **Abre DocLenz `v1.0.2`** y entra como administrador → **Configuración → Sistema → Actualización del sistema**.
3. **Paso 1 — aplica el puente:** pulsa «Seleccionar archivo .zip» y elige `doclenz-update-v1.0.2-bridge.zip`.
   - La tarjeta mostrará **`v1.0.2 → v1.0.2`**, 4 archivos y un aviso de que es la misma versión. **Es normal:** es el puente de compatibilidad.
   - Pulsa «Aplicar actualización», confirma el respaldo preventivo y espera unos segundos a que reinicie. La UI puede indicar «Actualización aplicada. Nueva versión: v1.0.2.». No cierres la app durante el reinicio.
4. **Paso 2 — aplica `v1.0.3`:** pulsa «Seleccionar archivo .zip» y elige `doclenz-update-v1.0.3.zip`.
   - Ahora la tarjeta debe mostrar **`v1.0.2 → v1.0.3`**, **116 archivos**, «Integridad SHA-256 verificada».
   - Pulsa «Aplicar actualización», lee el diálogo (respaldo preventivo automático) y confirma. Espera: la primera vez necesita internet para descargar los modelos OCR (obligatorios) y precargar FastEmbed (opcional, ~252 MB); puede tardar entre unos segundos y ~2 minutos. La app se reinicia sola y sin ventana negra.
5. **Verifica:**
   - **Configuración → Sistema** muestra «Versión actual: v1.0.3» y el **Footer** `DocLenz v1.0.3` (también en el login).
   - **No aparece ventana negra de consola** al abrir «DocLenz»; los logs están en `data/logs/doclenz.log`; en Menú Inicio aparece «Detener DocLenz» y las novedades se reflejan en los accesos directos.
   - En `data/models/ocr/` están `PP-OCRv6_rec_small.onnx` y `ppocrv6_dict.txt`; `.env` incluye `FASTEMBED_CACHE_PATH`; tus comprobantes, usuarios, `data/` y respaldos siguen intactos.
   - Sube una boleta nítida en imagen (`.jpg`/`.png`): debe clasificarla sin «Archivo ilegible». Prueba también Evals y una búsqueda; «Detener DocLenz» debe detener solo el servidor.

Si el paso 1 fallara, captura el mensaje visible y el contenido de `update-error.log` si apareciera (sin compartir contraseñas ni comprobantes reales) y no borres `data/` ni `.env`; el actualizador restaura el estado anterior.

---

## 5. Nota sobre el reporte anterior y pendientes

- El reporte `reports/verification/P05-IMP23-architect.md §5` describía aplicar `v1.0.3` directamente; queda **superado para instalaciones que vienen de `v1.0.2`** por este hotfix (el paquete `v1.0.3` no cambió; solo requiere el puente previo).
- Siguen vigentes los `DEFER` no bloqueantes del Auditor (`L01`/`L02`, `I01`–`I03`), la deuda heredada de `P-05b-prep` y los diferidos `H-10`..`H-12`. `G-12` continúa cerrado (sin remoto ni `git push`).
- `<CLEAN_INSTALL_ROOT>` no fue tocado por la verificación; todo corrió en copias aisladas con datos sintéticos y se limpió `tests/.tmp`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-17`
