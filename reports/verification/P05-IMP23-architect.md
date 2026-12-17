# P-05-IMP23 — Cierre del bloque (Architect) y guía para la actualización `v1.0.2 → v1.0.3` de Lino

**Bloque:** `P-05-IMP23` — Remediación integral de `IMP23-AUDIT` (`H-01`..`H-09`): provisión automática de modelos OCR + FastEmbed, errores `503 OCR_MODEL_UNAVAILABLE`, lanzador silencioso con «Detener DocLenz» y release `v1.0.3`.
**Paquete:** `docs/sdd/packages/P-05-IMP23-silent-launcher-and-ocr-model-provisioning.md` · **Tareas:** `IMP23-T01`..`IMP23-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-17` · **Base:** `d8892c9` (`IMP23-AUDIT`) · **Producto:** `853a426` + commit de cierre · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05`), **0 CRITICAL / 0 HIGH / 0 MEDIUM** del Auditor independiente.

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Provisión automática y confinada de modelos OCR (`PP-OCRv6`) + FastEmbed (`FASTEMBED_CACHE_PATH`), runtime sin descargas sorpresa y degradación semántica segura | **PASSED** |
| `CA-02` | `ModelProvisionError` → `503 OCR_MODEL_UNAVAILABLE` en ingesta, reextracción, lote/carpeta/stream y Evals; mensajes ES/EN claros sin enmascarar como «Archivo ilegible» | **PASSED** |
| `CA-03` | Lanzador 100 % silencioso (`Iniciar-DocLenz.vbs` + `.bat` oculto con log y rotación), `Detener-DocLenz.bat` confinado al `.venv`, accesos directos y migración en actualización | **PASSED** |
| `CA-04` | Versión `1.0.3` sincronizada, whitelist del instalador y `README-INSTALACION.txt`/`README.md` actualizados | **PASSED** |
| `CA-05` | Prueba real en copia limpia aislada + actualización `managed=True` `1.0.2 → 1.0.3` + paquetes `v1.0.3` | **PASSED** |

Los hallazgos `H-01`..`H-09` de `IMP23-AUDIT` quedan remediados. Los diferidos del paquete (`H-10` pin de patch de Python, `H-11` aviso local en visor, `H-12` campos extra de `FolderImportSuccessItem`) siguen `DEFER` sin `G-10`.

---

## 2. Qué se entregó

1. **Provisión OCR + FastEmbed (`CA-01`):**
   - `Settings.fastembed_cache_path` (`validation_alias="FASTEMBED_CACHE_PATH"`), `FastEmbedAdapter` con caché confinada (env/`.env`, por defecto `data/models/embeddings` bajo la raíz de la app), runtime `local_files_only=True` con memorización de indisponibilidad y sin descargas sorpresa; fábricas/búsqueda/ingesta propagan la ruta configurada.
   - Nuevo CLI idempotente `python -m app.adapters.embeddings.model_assets` (descarga explícita y verificación local; respeta `HF_HUB_OFFLINE`; salida relativa sin rutas del host).
   - `install-doclenz.ps1`: añade `FASTEMBED_CACHE_PATH` al `.env`, ejecuta OCR (`python -m app.adapters.ocr.model_assets`) de forma obligatoria tras `alembic upgrade head` y antes del bootstrap, y precarga FastEmbed con aviso no fatal si falla por red.
   - `apply-update.ps1`: aprovisiona OCR si faltan `PP-OCRv6_rec_small.onnx`/`ppocrv6_dict.txt` (fallo ⇒ rollback), añade `FASTEMBED_CACHE_PATH` al `.env` existente si falta preservando líneas/valores, y ejecuta el precalentamiento de embeddings sin abortar si no hay red.
   - `query_service.py` y `service.py`: captura de fallos del adaptador semántico con degradación limpia a léxico (`200`, 0 `500`, 0 bloqueo).
2. **Errores OCR explícitos (`CA-02`):**
   - `ModelProvisionError` capturado antes del `except Exception` en `upload_document`, `reextract_document`, `import-folder`, `import-folder/stream` e `import-batch`; respuesta JSON `503 {"error":{"code":"OCR_MODEL_UNAVAILABLE"}}` sin `str(exc)`, rutas ni stack; el stream emite `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}` y corta sin marcar archivos como ilegibles ni persistir el archivo fallido.
   - `evals/routes.py`: `ModelProvisionError` → `503 OCR_MODEL_UNAVAILABLE` (nunca `500 Internal Server Error`).
   - Frontend: claves ES/EN en paridad y mapeo en carga individual, carpeta/lote (HTTP y stream), visor (reextracción) y Evals; mensaje accionable «El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.» / «The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.»; nunca «Archivo ilegible» ni `/unreadable-review` ante 503.
3. **Lanzador silencioso y parada (`CA-03`):**
   - `tools/dist/Iniciar-DocLenz.vbs`: ejecuta `Iniciar-DocLenz.bat` con `WshShell.Run ..., 0, False`, reenvía argumentos (`--no-browser`) con comillas seguras para rutas con espacios.
   - `tools/dist/Iniciar-DocLenz.bat`: `uvicorn` con `-WindowStyle Hidden`, stdout/stderr a `data/logs/doclenz.log` (crea `data/logs`, trunca/rota si supera `5242880` bytes), conserva `--no-browser`, `DOCLENZ_PORT`, `DOCLENZ_MANAGED_RESTART=1` y `DOCLENZ_APP_ROOT`.
   - `tools/dist/Detener-DocLenz.bat`: detiene únicamente `python.exe` cuya ruta normalizada (case-insensitive) está bajo `backend/.venv/` de `<AppRoot>`; nunca mata procesos ajenos; sale 0 si no hay servidor.
   - `install-doclenz.ps1` y `apply-update.ps1`: accesos «DocLenz» (Escritorio y Menú Inicio) → `wscript.exe` + `Iniciar-DocLenz.vbs`; «Detener DocLenz.lnk» en Menú Inicio → `Detener-DocLenz.bat`; migración de accesos existentes al actualizar; relanzamiento silencioso en éxito/rollback con fallback controlado al `.bat`.
   - Whitelists sincronizadas (9 exactos + 3 prefijos) en `build-release.py`, `updater.py`, `install-doclenz.ps1` y `apply-update.ps1`, incluyendo `Iniciar-DocLenz.vbs` y `Detener-DocLenz.bat`.
4. **Versión, whitelist y documentación (`CA-04`):**
   - `1.0.3` sincronizado en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json`, `_FALLBACK_VERSION` y fallback del Footer vía `package.json` (`DocLenz v1.0.3`); `build-release.py` valida consistencia de las cuatro fuentes.
   - `install-doclenz.ps1` aplica whitelist exacta+prefijos/protegidos/manifest; `README-INSTALACION.txt` y `README.md` actualizados (modelos OCR/embeddings, internet en instalación/actualización, inicio silencioso, logs, «Detener DocLenz», `v1.0.2 → v1.0.3`).
5. **Pruebas y paquetes (`CA-05`):**
   - Nuevas pruebas backend/frontend y reales Windows: provisión FastEmbed/OCR, `503` en ingesta/stream/Evals, degradación `/query`/híbrida, lanzador silencioso/Detener confinado, actualización `managed=True` `1.0.2 → 1.0.3`, copia limpia CA-05 con Playwright real.
   - `reports/implementation/IMP23/evidence/IMP23-T03-release-verification.txt` y paquetes en `dist-releases/` (no versionado).

---

## 3. Calidad y verificación independiente

- **Gate E2E Human-Like: 110/110 escenarios PASSED — 111 nodos pytest** (`S00`..`S109`, incluido `S30` + `test_e2e_screenshots`), **0 `pageerror`**, **0 HTTP 5xx**, 0 muletas, teardown 0 listeners; `S108` actualizado a `v1.0.3`, nuevo `S109` (login/Footer/Sistema ES/EN en `v1.0.3`).
- **Prueba real CA-05 en copia limpia aislada (`tests/e2e/test_imp23_clean_copy.py`: 3/3 PASSED):**
  - Provisión real: OCR 1.ª vez `7.297 s` (SHA-256 exactos), idempotente 2.ª vez `0.454 s`; FastEmbed 1.ª vez `42.093 s` (`252 141 277 B` / 9 archivos), idempotente 2.ª vez `4.531 s` sin cambios; caché de runtime sin crecimiento.
  - Lanzador VBS: health `1.0.3` en `12.703 s`, `MainWindowHandle=0`, log creado; `Detener-DocLenz.bat` exit 0 y `0` listeners; Python ajeno sobrevive.
  - Cargas reales con Playwright: boleta PNG `201` (`9.125 s`, `B010-00000091`), boleta JPG `201` (`2.438 s`, `B010-00000092`), factura JPG `201` (`3.625 s`, `F010-00042424`), todas `RapidOCR ONNX CPU`, sin «Archivo ilegible».
  - Búsqueda léxica `200` (`0.078 s`, total 2 con citas), híbrida `200` (`4.906 s`, total 3 con citas); `POST api/v1/evals/runs` `201` completed en `8.234 s` (sin `500`).
  - Copia sin modelos OCR: upload/reextracción/lote/stream/Evals → `503` exacto `{"error":{"code":"OCR_MODEL_UNAVAILABLE"}}` (stream `200` con evento de error); UI real ES/EN muestra mensaje accionable en los 4 flujos sin «Archivo ilegible» ni `/unreadable-review`.
  - Actualización real con ZIP real `v1.0.3` (`1.0.2 → 1.0.3`): apply `200` en `9.531 s`, PID viejo sale en `1.266 s`, health `1.0.3` en `20.062 s`, `MainWindowHandle=0`, `.env` con `FASTEMBED_CACHE_PATH`, accesos migrados a VBS y «Detener DocLenz», datos/usuarios/recibos intactos, staging limpio, `status=applied`.
- **Pruebas reales Windows adicionales:** `test_imp23_launcher_windows.py` 1/1; `test_imp22_managed_windows.py` 1/1; `test_imp23_ocr_errors.py` 8/8; `test_imp23_model_errors.py` 3/3.
- **Suites:** backend **1169+1169** (+5 skipped, canónica e invertida); frontend **97 archivos / 805 pruebas**. `test_imp20_production.py` 6/6 + forzada sin `dist-releases` 1/1.
- **Estáticos/contratos:** `ruff` 0; `mypy --strict` 0 (95 archivos); `tsc` 0; `eslint` 0; `build` OK; `uv lock --check` OK; `uv audit` 0; `pnpm audit` 0; `export-contracts.py --check` 0 drift, guardia **4/4**, **49 `operationId`**.
- **Auditor:** `reports/audits/IMP23/IMP23-auditor.md` — **`READY_WITH_CONCERNS`, 0 CRITICAL / 0 HIGH / 0 MEDIUM**, `CA-01`..`CA-05` conformes en su alcance. No bloqueantes (sin `G-10`): `L01` el actualizador comprueba existencia de modelos OCR preexistentes pero no su SHA-256 (el runtime falla cerrado con `503`); `L02` en un lote mixto, si un archivo posterior lanza `ModelProvisionError`, los archivos previos ya confirmados persisten aunque la respuesta sea `503`; INFO `I01` `.env.example` sin `FASTEMBED_CACHE_PATH`, `I02` posible duplicado de clave si `.env` la tuviera vacía, `I03` migración de accesos directos si faltara el VBS (el paquete válido lo incluye y el relanzamiento cae al `.bat` oculto). Todos `DEFER`.
- **Tester:** `CONFORME / PASSED` sobre `853a426` (reporte `reports/implementation/IMP23/IMP23-T03-tester.md`).
- **Higiene/teardown:** `check-hygiene.py = 0 (P4 = 0)`; 0 listeners en `8000`/`5173`/efímeros; `Test-Path temporary == False`; `Test-Path tests/.tmp == False`; 16 PNG `imp-*` en `docs/images/`; `dist-releases/` con los 2 ZIP `v1.0.3` intactos y fuera de Git; **0 push** (`G-12` cerrado); `<CLEAN_INSTALL_ROOT>` no leído/escrito/ejecutado por los agentes en esta tarea (todas las pruebas en copias aisladas con datos sintéticos).

---

## 4. Paquetes listos en `dist-releases/` (no versionado)

| Archivo | Tamaño | SHA-256 |
|---|---|---|
| `doclenz-update-v1.0.3.zip` | **1 047 504 bytes** | `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced` |
| `doclenz-installer-v1.0.3.zip` | **1 045 768 bytes** | `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16` |

- **Update:** `manifest.json` (`format_version=1`, `app="doclenz"`, `version="1.0.3"`) + 116 archivos = **117 entradas**; `VERSION` empaquetado `1.0.3`; 116/116 SHA-256 y tamaños reales; **0 archivos prohibidos** (`data/`, `.env`, `.backups/`, usuarios/comprobantes, `tests/`, `reports/`, `temporary/`, `*.db`, `*.sqlite*`, `__pycache__`), sin `Generar-Release.bat` ni `install-doclenz.ps1`; incluye `backend/app/adapters/embeddings/model_assets.py`, `tools/dist/Iniciar-DocLenz.vbs`, `tools/dist/Detener-DocLenz.bat`, scripts actualizados y `frontend/dist` nuevo.
- **Installer:** 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.3.zip`), payload idéntico byte a byte al update, bootstrap de administrador, `uv 0.13.15` fijado con SHA-256 y provisión OCR/FastEmbed.
- Copia el ZIP que vayas a seleccionar a una ubicación accesible para el navegador (por ejemplo, una carpeta de Descargas o el Escritorio). No añadas `dist-releases/` a Git.

---

## 5. Guía paso a paso para Lino — actualizar tu instalación `v1.0.2` a `v1.0.3` (disco `C:`, carpeta `DocLenz`)

> **No hace falta borrar ni reinstalar tu instalación actual.** Tu carpeta `DocLenz` del disco `C:` está en `v1.0.2`; aplica la actualización ZIP desde la propia aplicación. La primera actualización necesita conexión a internet si faltan los modelos OCR (obligatorios) y para precargar FastEmbed (opcional, ~252 MB; si falla por red se avisa y DocLenz continúa en modo léxico). Puede tardar entre unos segundos y ~2 minutos según la red.

1. **Verifica el paquete:** `doclenz-update-v1.0.3.zip` debe pesar **1 047 504 bytes** y su SHA-256 debe ser `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced` (en PowerShell: `Get-FileHash -Algorithm SHA256`).
2. **Arranca tu DocLenz `v1.0.2`:** abre el acceso directo **DocLenz** del Escritorio/Menú Inicio (o `Iniciar-DocLenz.bat` en la carpeta `DocLenz` del disco `C:`) y entra a `http://127.0.0.1:8000`. *Nota:* en `v1.0.2` es posible que aún veas una ventana de consola minimizada; es la anterior. Tras aplicar `v1.0.3` desaparecerá y los accesos directos se migrarán solos.
3. **Entra como administrador** y comprueba en **Configuración → Sistema → Actualización del sistema** que se ve **«Versión actual: v1.0.2»** (y en el Footer `DocLenz v1.0.2`).
4. **Selecciona la actualización:** pulsa «Seleccionar archivo .zip» y elige `doclenz-update-v1.0.3.zip`. Debe inspeccionarlo y mostrar la tarjeta **`v1.0.2 → v1.0.3`**, **116 archivos**, tamaño y «Integridad SHA-256 verificada». Si el archivo está dañado o manipulado, debe rechazarlo sin cambiar nada.
5. **Aplica la actualización:** pulsa «Aplicar actualización», lee el diálogo (se creará un respaldo preventivo automático; se conservan tus comprobantes, usuarios y configuración local) y confirma. No cierres la ventana/consola del servidor durante el proceso.
6. **Espera la provisión y el reinicio gestionado:** la aplicación mostrará el progreso y sondeará `api/v1/health` hasta confirmar `v1.0.3`. Durante la actualización:
   - se aprovisionan los modelos OCR en `data/models/ocr` (si faltan; fallo de red ⇒ rollback automático);
   - se añade `FASTEMBED_CACHE_PATH` a tu `.env` sin tocar tus valores existentes y se precarga FastEmbed en `data/models/embeddings` (si no hay red, aviso no fatal y modo léxico);
   - se migran los accesos directos «DocLenz» a `wscript.exe` + `Iniciar-DocLenz.vbs` y se crea «Detener DocLenz» en Menú Inicio;
   - el servidor se relanza en segundo plano **sin ventana negra** (no debe abrir otra pestaña del navegador).
7. **Verifica el resultado:**
   - **Configuración → Sistema → Actualización del sistema** muestra **«Versión actual: v1.0.3»**.
   - El **Footer** muestra **`DocLenz v1.0.3`** (también en el login) y el selector ES/EN sigue funcionando.
   - **No aparece ninguna ventana negra de consola** al abrir «DocLenz»; los registros se escriben en `data/logs/doclenz.log`.
   - En `data/models/ocr/` están `PP-OCRv6_rec_small.onnx` y `ppocrv6_dict.txt`; en `data/models/embeddings/` está la caché de FastEmbed; `.env` incluye `FASTEMBED_CACHE_PATH` y conserva tus valores previos.
   - Tus comprobantes, usuarios, configuración, `data/` y respaldos siguen intactos; hay un respaldo preventivo nuevo en la carpeta de respaldos (visible en Configuración → Sistema → Respaldos); `.update-staging/` quedó limpio y no hay `update-error.log`.
   - **Prueba la boleta que antes fallaba:** en Biblioteca pulsa «Subir documento» y selecciona una boleta nítida en imagen (`.jpg` o `.png`). Debe clasificarla como boleta (201 Created en la API; en la UI abre el visor con los datos extraídos) y **no** mostrar «Archivo ilegible». Prueba también una factura y un PDF.
   - **Prueba Evals y búsqueda híbrida:** en Evals pulsa «Ejecutar»; la corrida debe completar y registrarse (no «No se pudo ejecutar la corrida»). En Búsqueda prueba una consulta; debe responder con citas. Si el modelo de embeddings no se pudo descargar por falta de red, la búsqueda degradará a léxico sin bloquear.
   - **Prueba «Detener DocLenz»** (Menú Inicio, grupo `DocLenz`): debe detener solo el servidor de tu instalación (sin cerrar otros Python) y luego puedes volver a abrir «DocLenz» sin ventana de consola.
8. **Si algo falla:** captura el mensaje visible y, si existiera, el contenido de `.update-staging/<job>/update-error.log` (sin compartir contraseñas ni datos de comprobantes reales). No borres `data/` ni `.env`; el script corregido hace rollback y relanza el servidor automáticamente. Si el fallo es de red durante la provisión OCR, reconecta a internet e inténtalo de nuevo; el respaldo preventivo permite recuperar el estado anterior desde **Configuración → Sistema → Recuperación**.
9. **Solo si necesitas una instalación limpia nueva (carpeta vacía):** usa `doclenz-installer-v1.0.3.zip` (**1 045 768 bytes**; SHA-256 `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16`) → `Instalar-DocLenz.bat`. El instalador no sobrescribe una instalación existente; para tu carpeta `DocLenz` actual usa la actualización del paso 4.

---

## 6. Pendientes no bloqueantes

- **LOW/INFO del Auditor (no bloqueantes, sin `G-10`, `DEFER`):** `L01` comprobar SHA-256 de modelos OCR preexistentes en `apply-update.ps1`; `L02` documento/estado parcial en lote mixto si un archivo posterior falla por modelos OCR; `I01` añadir `FASTEMBED_CACHE_PATH` a `.env.example`; `I02` evitar duplicado de clave vacía en `.env`; `I03` migrar accesos aunque faltara el VBS.
- **Diferidos del paquete `P-05-IMP23`:** `H-10` (pin de patch de Python 3.12), `H-11` (aviso local de guardado/reextracción en visor) y `H-12` (campos extra en «Revisión de lote»).
- **Deuda heredada de `P-05b-prep`:** `L01` timeout de lote y `L03` reparse en `tools/uv` preexistente.
- **`G-12` continúa CERRADO** (sin remoto ni `git push`); `.pi/` preexistente queda fuera de Git.

---

## 7. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-17`
- Datos de pruebas 100 % sintéticos · Sin Docker · Sin LLM reales · `temporary/` y `tests/.tmp/` ausentes · Sin `git push` (`G-12` cerrado) · `<CLEAN_INSTALL_ROOT>` no tocado.

---

## 8. Addendum (2026-12-17) — Puente de compatibilidad para instalaciones v1.0.2

Tras el reporte real de Lino («El archivo no es un paquete .zip válido o está dañado.» al seleccionar `doclenz-update-v1.0.3.zip` en su instalación `v1.0.2`), la sección §5 queda **superada para instalaciones que vienen de v1.0.2**: la whitelist histórica y el worker instalado de v1.0.2 no aceptan los dos scripts nuevos de v1.0.3. Debe aplicarse primero `dist-releases/doclenz-update-v1.0.2-bridge.zip` (14 364 B; SHA-256 `c3ca5a87941b6ad6ed02ce27a7673f5d5b0cdc18f5f5c04469cce9ec9472443f`) y después `dist-releases/doclenz-update-v1.0.3.zip` (sin cambios). Causa raíz, corrección, verificación real legacy y guía corregida en `reports/verification/P05-IMP23-hotfix-architect.md`.
