# `IMP23-T03` — Tester independiente: verificación de `P-05-IMP23` (`CA-01`..`CA-05`)

- **Fecha:** `2026-12-17` · **Rol:** Tester independiente (OpenCode Harness).
- **Base verificada:** `HEAD 853a426` (`IMP23-T01` + `IMP23-T02`; base previa `d8892c9`).
- **Paquete:** `docs/sdd/packages/P-05-IMP23-silent-launcher-and-ocr-model-provisioning.md`.
- **Alcance:** verificación real en Windows, copias limpias aisladas en `tests/.tmp`, Playwright real sin mocks, Gate E2E Human-Like, paquetes reales `v1.0.3`, suites y estáticos.
- **Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-05` PASSED; 0 defectos de producto bloqueantes del Tester).
- **Gates:** `G-12` cerrado (sin remoto ni `git push`; sin commit); sin Docker (`G-7`); sin LLM/API LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; `<CLEAN_INSTALL_ROOT>` no leído/escrito/ejecutado por el Tester; BD de desarrollo real no tocada; `temporary/` ausente y no recreado; `tests/.tmp/` ausente al cierre.

---

## 1. Matriz de criterios de aceptación

| CA | Resultado | Evidencia principal |
|---|---|---|
| `CA-01` Provisión automática/confinada de modelos OCR + FastEmbed, `FASTEMBED_CACHE_PATH`, runtime sin descarga sorpresa y degradación semántica segura | **PASSED** | Copia limpia real: OCR 7.297 s y idempotencia 0.454 s (SHA-256 exactos); FastEmbed 42.093 s, caché 252 141 277 B / 9 archivos, idempotencia 4.531 s sin cambios; caché de runtime sin crecimiento (`fingerprint` idéntico); búsqueda híbrida 200 con citas; `test_imp23_model_errors.py` 3/3; `test_imp23_launcher_windows.py` y `test_imp22_managed_windows.py` reales |
| `CA-02` `ModelProvisionError` → `503 OCR_MODEL_UNAVAILABLE` en API/stream/Evals y mensajes ES/EN sin 422/500 ni fugas | **PASSED** | Copia aislada sin modelos: API real 503 exacto en upload/reextracción/lote/stream/Evals; UI real Playwright ES/EN en carga individual, carpeta/lote, visor (re-extracción) y Evals, sin «Archivo ilegible» ni `/unreadable-review`; `test_imp23_ocr_errors.py` 8/8; `test_imp23_model_errors.py` 3/3 |
| `CA-03` Lanzador 100 % silencioso (`Iniciar-DocLenz.vbs` + `.bat` oculto), logs en `data/logs/doclenz.log`, `Detener-DocLenz.bat` confinado a `backend/.venv`, accesos directos y migración | **PASSED** | Launcher real (`test_imp23_launcher_windows.py`: `MainWindowHandle=0`, health 1.0.3, log, Python ajeno sobrevive, segunda parada 0); copia limpia CA-05 idéntico; actualización real `managed=True` y actualización real con ZIP de `dist-releases` migran accesos a `wscript.exe`+VBS y «Detener DocLenz», relanzan silenciosos (`MainWindowHandle=0`) y `Detener-DocLenz.bat` detiene solo el `.venv` |
| `CA-04` Versión `1.0.3` sincronizada, whitelist del instalador alineada, `README-INSTALACION.txt` actualizado y paquetes reales con payload correcto | **PASSED** | `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` y `frontend/package.json` en `1.0.3`; fallback `DocLenz v1.0.3` verificado en UI; release builder 117 entradas (116 archivos) y 0 prohibidos; whitelist 9 exactos + 3 prefijos sincronizada; README con OCR/FastEmbed/logs/lanzador silencioso/Detener DocLenz/ruta v1.0.2→v1.0.3; parser PowerShell 5.1 OK y sin `Invoke-Expression` |
| `CA-05` Prueba automatizada en copia limpia aislada + paquetes `v1.0.3` + actualización real `managed=True` `1.0.2 → 1.0.3` | **PASSED** | `tests/e2e/test_imp23_clean_copy.py`: 3/3 PASSED (provisión/carga/búsqueda/Evals; sin modelos 503+UI; actualización real con ZIP real de `dist-releases`); `tests/e2e/test_imp20_production.py`: 6/6 PASSED + rama autosuficiente sin `dist-releases` 1/1; paquetes verificados de forma independiente (tamaños/SHA-256/entradas/payload idéntico) |

---

## 2. Pruebas reales Windows existentes (reejecutadas por el Tester)

Evidencia: `reports/implementation/IMP23/evidence/IMP23-T03-tester-real-windows.txt`.

| Prueba | Resultado | Verificación clave |
|---|---|---|
| `tests/integration/ingestion/test_imp23_launcher_windows.py` | **1 passed** (18.16 s) | `wscript.exe` + `Iniciar-DocLenz.vbs --no-browser` desde ruta con espacios; health `200 {"status":"ok","db_backend":"sqlite","llm_enabled":false,"version":"1.0.3"}`; `MainWindowHandle=0`; log `data/logs/doclenz.log` con arranque uvicorn; `Detener-DocLenz.bat` sale 0 y detiene solo el `python.exe` del `.venv` aislado; Python ajeno sobrevive; segunda parada 0 («no estaba en ejecucion»); workdir eliminado y puerto efímero cerrado |
| `tests/integration/ingestion/test_imp22_managed_windows.py` | **1 passed** (64.24 s) | `managed=True` `1.0.2 → 1.0.3`: apply 200 `restarting` en 6.484 s; PID viejo código 0 en 1.281 s; health 1.0.3 en 19.406 s; `MainWindowHandle=0`; log creado; `.env` preservado + `FASTEMBED_CACHE_PATH` añadido una sola vez; accesos migrados (`wscript.exe`+VBS y «Detener DocLenz»); centinela/documento/usuarios/recibos intactos; staging limpio; sin `update-error.log`; 0 procesos colgados. Estrategia de modelos aislada: OCR pre-sembrado desde `data/models/ocr` del repo y `HF_HUB_OFFLINE=1` para embeddings best-effort sin red; la prueba no descarga de red |
| `tests/integration/ingestion/test_imp23_ocr_errors.py` | **8 passed** (12.90 s) | Upload/reextract/import-folder/import-batch sin modelos → 503 JSON exacto `{"error":{"code":"OCR_MODEL_UNAVAILABLE"}}`, sin persistir archivo/filas, sin `str(exc)`, rutas ni traceback; `import-folder/stream` 200 con evento `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}`, sin `UNREADABLE_RECEIPT` ni `IMPORT_STREAM_FAILED`; fallo OCR inesperado sigue 422 `UNREADABLE_RECEIPT`; con modelos reales del repo, PNG de boleta → 201 `profile_id=boleta`, `receipt_type=boleta`, `ocr_engine=RapidOCR ONNX CPU` |
| `tests/integration/search/test_imp23_model_errors.py` | **3 passed** (4.07 s) | `api/v1/query` degrada a léxico 200 con citas si el adaptador de embeddings lanza; `api/v1/search` híbrido degrada a léxico 200; `api/v1/evals/runs` sin modelos → 503 JSON exacto `OCR_MODEL_UNAVAILABLE` (sin 500 ni rutas) y listado con total 0 |

---

## 3. Prueba real `CA-05` en copia limpia aislada

Implementada como prueba automatizada reproducible en `tests/e2e/test_imp23_clean_copy.py` (3 escenarios reales). Evidencias: `IMP23-T03-tester-ca05-clean-copy.json`, `IMP23-T03-tester-ca02-nomodels-503-ui.json`, `IMP23-T03-tester-ca05-real-update-102-103.json`, capturas `IMP23-T03-tester-ca05-*.png` y `IMP23-T03-tester-nomodels-*.png`.

Entorno de la copia limpia: `tests/.tmp/imp23-ca05-<uuid>/app` con copia de `backend/` (sin `.venv` real; venv aislado `--without-pip` + `.pth` al `site-packages` del repo), `frontend/dist` real, `tools/dist` real, `Iniciar-DocLenz.bat` raíz, `VERSION=1.0.3`, `.env` sintético con `DOCLENZ_APP_ROOT=<ISO_ROOT>`, `FASTEMBED_CACHE_PATH=<ISO_ROOT>/data/models/embeddings`, `DOCLENZ_MANAGED_RESTART=1`, puerto efímero, SQLite y almacenamiento en `<ISO_ROOT>/data`, `LLM_ENABLED=false`, `DOCLENZ_AUTH_SECRET` sintético no registrado, `DOCLENZ_DISABLE_NATIVE_PICKER=1`, `DOCLENZ_IMPORT_ALLOWED_ROOTS=<ISO_ROOT>/imports`; admin/user sintéticos con contraseñas sintéticas no registradas; sin modelos/caché preinstalados; `data/models` ausente al inicio.

### 3.1 Provisión real de modelos e idempotencia

| Provisión | Resultado | Tiempo | Evidencia |
|---|---|---:|---|
| `python -m app.adapters.ocr.model_assets` (1.ª vez, red real ModelScope) | exit 0; `PP-OCRv6_rec_small.onnx` SHA-256 `6f327246b50388f3c176ae304bd95767ea6dc0c9ae92153ef8cbe210b3c14884`; `ppocrv6_dict.txt` SHA-256 `b5f2bfe2bdd9448429e3e82b51c789775d9b42f2403d082b00662eb77e401c5d` | **7.297 s** | `IMP23-T03-tester-ca05-clean-copy.json` |
| `python -m app.adapters.ocr.model_assets` (2.ª vez) | exit 0; archivos y `mtime_ns` sin cambios (no re-descarga) | **0.454 s** | idem |
| `python -m app.adapters.embeddings.model_assets` (1.ª vez, red real Hugging Face) | exit 0; caché local en `data/models/embeddings` con **9 archivos / 252 141 277 B**; `fingerprint` `90c6afc15566b413ce0c5124a2da4f491df4dfc744c032c2ecea0dc102b16964` | **42.093 s** | idem |
| `python -m app.adapters.embeddings.model_assets` (2.ª vez) | exit 0; `cache_unchanged=true` (mismo fingerprint, archivos y bytes; no re-descarga) | **4.531 s** | idem |

### 3.2 Arranque silencioso, login, Footer, cargas, búsqueda y Evals (con modelos)

- **Arranque real por VBS/wscript (`--no-browser`, `DOCLENZ_PORT` efímero):** envío 0.438 s; health `200 {"status":"ok","db_backend":"sqlite","llm_enabled":false,"version":"1.0.3"}` en **12.703 s**; `MainWindowHandle=0` (sin ventana de consola); `data/logs/doclenz.log` creado y con arranque uvicorn; puerto efímero `59907`.
- **Runtime sin descarga FastEmbed:** snapshot de `data/models/embeddings` antes/después de login, cargas, búsquedas y Evals idéntico (`9` archivos, `252 141 277 B`, mismo `fingerprint`); `cache_unchanged=true`. El servidor se lanzó con `HF_HUB_OFFLINE=1` y `fastembed` usa caché local.
- **Login/Footer reales (Playwright, 0 mocks, 0 `pageerror`, 0 HTTP 5xx):** `/login` muestra `DocLenz v1.0.3`; login admin sintético; `/` muestra `DocLenz v1.0.3`.
- **Carga de imágenes sintéticas nítidas vía UI real (`POST api/v1/documents` real → 201 Created):**

| Archivo | HTTP | Plazo UI | Clasificación | Número | Emisor / RUC | Total | `ocr_engine` |
|---|---:|---:|---|---|---|---:|---|
| `boleta-imp23.png` | **201** | 9.125 s (primera carga/arranque OCR) | `boleta` | `B010-00000091` | Comercial La Esquina S.A.C. / `20123456786` | `141.60` | `RapidOCR ONNX CPU` |
| `boleta-imp23.jpg` | **201** | 2.438 s | `boleta` | `B010-00000092` | Comercial La Esquina S.A.C. / `20123456786` | `141.60` | `RapidOCR ONNX CPU` |
| `factura-imp23.jpg` | **201** | 3.625 s | `factura` | `F010-00042424` | Inversiones Nandu S.A.C. / `20123456786` | `590.00` | `RapidOCR ONNX CPU` |

Ninguna carga mostró «Archivo ilegible» ni navegó a `/unreadable-review`; el visor cargó la imagen (`#viewer-panel-image img`, captura `IMP23-T03-tester-ca05-viewer-boleta.png`). Los tres borradores se confirmaron con `api/v1/documents/confirm-batch` (`confirmed=3`).
- **Búsqueda real:** `POST api/v1/search` léxica → **200** en 0.078 s, `total=2` con citas; híbrida → **200** en 4.906 s (primera carga local del modelo FastEmbed), `total=3` con citas verificables `[comprobante, página, chunk, chars, fragmento]`.
- **Evals real:** `POST api/v1/evals/runs` → **201** en 8.234 s, `status=completed`, `run_id=20261217-01` (sin 500); listado `api/v1/evals/runs` 200 con `total=1`.
- **Parada:** `Detener-DocLenz.bat` → exit 0 en **1.281 s** (`DocLenz detenido (1 proceso(s)).`); 0 listeners en el puerto efímero; `data/logs/doclenz.log` existe tras parar.
- **Prueba:** `test_imp23_ca05_clean_copy_provision_upload_search_evals` **1 passed in 127.60 s**.

### 3.3 Copia aislada sin modelos OCR: API 503 y UI ES/EN real

- `data/models` ausente al inicio; servidor real por VBS (`MainWindowHandle=0`, health `version=1.0.3`).
- **API real (token sintético):**
  - `POST api/v1/documents` (PNG boleta) → **503** `application/json` exacto `{"error":{"code":"OCR_MODEL_UNAVAILABLE"}}`; sin persistir archivo ni documento; listado mantiene solo el documento semilla sintético (`total=1`).
  - `POST api/v1/documents/doc-imp23-seed/reextract` → **503** JSON exacto; recibo semilla intacto (`B001-00000077`).
  - `POST api/v1/documents/import-folder` → **503** JSON exacto.
  - `POST api/v1/documents/import-folder/stream` → **200** NDJSON con evento `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}`; sin `UNREADABLE_RECEIPT` ni `IMPORT_STREAM_FAILED`.
  - `POST api/v1/documents/import-batch` → **503** JSON exacto.
  - `POST api/v1/evals/runs` → **503** JSON exacto; listado `total=0`.
  - En todos: `content-type` JSON, sin `str(exc)`, sin «approved», sin traceback, sin rutas internas (`<ISO_ROOT>`/`<PROJECT_ROOT>` ausentes del cuerpo).
- **UI real Playwright (ES y EN, sin mocks):**
  - **Carga individual** (`/library`): alerta exacta ES «El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.» / EN «The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.»; permanece en `/library`; sin «Archivo ilegible»/«Unreadable file»; sin `/unreadable-review`.
  - **Carpeta/lote** (diálogo «Importar carpeta», ruta manual real): mismo mensaje accionable ES/EN en `role="alert"`; permanece en `/library`; sin «Archivo ilegible» ni `/unreadable-review`.
  - **Visor / re-extracción** (`documents/doc-imp23-seed`): `POST .../reextract` 503 → mismo mensaje accionable ES/EN en la alerta del editor; sin «Archivo ilegible».
  - **Evals** (`/evals`): `POST api/v1/evals/runs` 503 → mismo mensaje accionable ES/EN en `role="alert"`; sin «Archivo ilegible».
  - `page_errors=0`; únicos 5xx observados son los `503` esperados en los endpoints de prueba (0 HTTP 500/502/504); capturas `IMP23-T03-tester-nomodels-{upload,folder,reextract,evals}-{es,en}.png`.
- **Parada:** `Detener-DocLenz.bat` 0, puerto cerrado, log presente.
- **Prueba:** `test_imp23_ca02_without_models_real_503_and_ui_es_en` **1 passed in 56.80 s**.

### 3.4 Actualización real `managed=True` `1.0.2 → 1.0.3` con el ZIP real de `dist-releases`

- ZIP real `doclenz-update-v1.0.3.zip` copiado a workdir aislado sin modificar el original (origen re-verificado con mismo tamaño/SHA-256 al final). Copia limpia inicial `VERSION=1.0.2`, OCR PP-OCRv6 pre-sembrado en la copia, `HF_HUB_OFFLINE=1` para provisión de embeddings best-effort, accesos directos heredados apuntando al `.bat` y directorios de Escritorio/Menú Inicio redirigidos al workdir.
- Health inicial `1.0.2` en 5.875 s.
- `POST api/v1/settings/update/apply` → **200** en **9.531 s** con `{"status":"restarting","previous_version":"1.0.2","target_version":"1.0.3","backup_created":true,"restart_required":true}`.
- PID antiguo salió con código **0** en **1.266 s**; health `1.0.3` en **20.062 s**; `MainWindowHandle=0`; `data/logs/doclenz.log` creado.
- `.env` previo preservado + `FASTEMBED_CACHE_PATH=<ISO_ROOT>/data/models/embeddings` añadido una sola vez; sin descarga de embeddings (offline, aviso no fatal); `VERSION` en `1.0.3`.
- Accesos directos migrados/creados: Escritorio y Menú Inicio «DocLenz» → `wscript.exe` + `Iniciar-DocLenz.vbs`; «Detener DocLenz» → `Detener-DocLenz.bat`.
- Centinela, PDF sintético, usuarios (`admin`/`user`), documento y recibo intactos; staging limpio; sin `update-error.log`; `.update-status.json = {"status":"applied"}`; `api/v1/settings/update/status` 200 con `current_version=1.0.3`, `last_update_status=applied`.
- `Detener-DocLenz.bat` → exit 0 en 0.984 s; 0 listeners en el puerto; log presente.
- **Prueba:** `test_imp23_ca05_real_update_102_to_103_with_dist_releases_zip` **1 passed in 63.32 s**.

---

## 4. Paquetes reales `v1.0.3` (verificación independiente)

Evidencia: `IMP23-T03-tester-packages.txt`; copias en workdir aislado, originales de `dist-releases/` sin modificar (fuera de `git status`).

| Paquete | Tamaño | SHA-256 | Verificación |
|---|---:|---|---|
| `dist-releases/doclenz-update-v1.0.3.zip` | **1 047 504 B** | `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced` | **117 entradas = `manifest.json` + 116 archivos**; `manifest.version=1.0.3`; `VERSION` empaquetado `1.0.3`; SHA-256/tamaños reales 116/116 sin discrepancias; **0 prohibidos** (`data/`, `.env`, `.backups/`, tests/reports/temporary, `*.db`/`*.sqlite*`, `__pycache__`, `Generar-Release.bat`); incluye `backend/app/adapters/embeddings/model_assets.py`, `backend/app/adapters/ocr/model_assets.py`, `tools/dist/Iniciar-DocLenz.vbs`, `tools/dist/Detener-DocLenz.bat`, `Iniciar-DocLenz.bat` actualizado, `apply-update.ps1` actualizado y `frontend/dist` nuevo; parser PowerShell 5.1 `PARSE_OK`; sin `Invoke-Expression` |
| `dist-releases/doclenz-installer-v1.0.3.zip` | **1 045 768 B** | `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16` | **4 entradas exactas** (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.3.zip`); payload interno idéntico byte a byte al update (`1 047 504 B`, mismo SHA-256); `README-INSTALACION.txt` actualizado con PP-OCRv6, `data/models/ocr`, `data/models/embeddings`, `data/logs/doclenz.log`, «Detener DocLenz» y ruta `v1.0.2 a v1.0.3`; `install-doclenz.ps1` con `model_assets` OCR/embeddings, `FASTEMBED_CACHE_PATH`, `Iniciar-DocLenz.vbs` y `Detener-DocLenz.bat`; parser PowerShell 5.1 `PARSE_OK`; sin `Invoke-Expression` |

Actualización real `1.0.2 → 1.0.3` con el ZIP real sobre copia aislada: ver §3.4. También se validó la actualización real con el paquete en `tests/e2e/test_imp20_production.py` (`6 passed` en 194.34 s) y la rama autosuficiente sin `dist-releases/` (`DOCLENZ_IMP23_FORCE_NO_DIST_RELEASES=1`: 1 passed en 45.22 s, paquete generado en workdir aislado; evidencia `IMP23-T03-tester-imp23-ca03-real-update-forced-absence.json`), conservando la rama forzada existente sin debilitar aserciones.

---

## 5. Adaptación del Gate E2E y pruebas permanentes (solo `tests/e2e/`)

- `tests/e2e/battery.py`:
  - `S108` actualizado a `version: "1.0.3"` en el health real (mantiene todas las aserciones de Footer/contraste/overflow/login).
  - **`S109` nuevo**: versión `v1.0.3` viva en `/login`, Footer tras login y Configuración → Sistema ES/EN (`Versión actual: v1.0.3` / `Current version: v1.0.3`), con health real y 0 HTTP 5xx.
- `tests/e2e/test_imp20_production.py`:
  - Whitelist exacta actualizada con `Iniciar-DocLenz.vbs` y `Detener-DocLenz.bat`; validación de instalador reforzada con marcadores de provisión/README; flujos reales adaptados a `1.0.2 → 1.0.3` y paquetes reales `v1.0.3` (release builder 1.0.3/1.0.4, producción `:8000`, actualización aislada con `1.0.2 → 1.0.3`, verificación de paquetes reales `v1.0.3`, actualización real con ZIP real y rama forzada sin `dist-releases/`), sin debilitar RBAC/CSRF/Footer/citas/rollback.
- `tests/e2e/test_imp23_clean_copy.py` (nuevo): 3 pruebas reales automatizadas descritas en §3.

---

## 6. Gate E2E Human-Like completo

- **Resultado:** **110/110 escenarios PASSED · 0 FAILED** (`run_battery.py`; incluye `S30` y el nuevo `S109`). **`pytest tests/e2e/test_e2e_battery.py -v`: 111/111 nodos PASSED en 880.92 s** (109 escenarios parametrizados + `S30` + `test_e2e_screenshots`). Aritmética: 108 escenarios previos + `S109` = 109; + `S30` = 110 escenarios; nodos = 109 + 1 (`S30`) + 1 (`screenshots`) = 111.
- **`pageerror`:** **0**. **Respuestas HTTP 5xx:** **0**.
- **Screenshots:** 16 capturas canónicas (`docs/images/`), capturas del Visor 1440×900 legibles; las 16 PNG `imp-*` restauradas a `HEAD` tras el Gate (sin cambios laterales). También se restauraron a `HEAD` las evidencias previas de IMP12/IMP13 que la batería reescribe por convención, para no dejar cambios ajenos.
- **Muletas:** 0 (`page.route`/`context.route` ausentes; backend Uvicorn y Vite reales; cuentas sintéticas del seed).
- **Teardown:** `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`; 0 listeners efímeros y 0 procesos de prueba al cierre.
- **Evidencias:** `IMP23-T03-tester-e2e-results.json`, `IMP23-T03-tester-e2e-console.json`, `IMP23-T03-tester-e2e-green.txt`, `IMP23-T03-tester-gate-pytest.txt` y capturas `IMP23-T03-tester-footer-*.png`.

---

## 7. Suites completas, estáticos y contratos

Evidencia: `IMP23-T03-tester-suites-staticos.txt`.

| Verificación | Resultado |
|---|---|
| Backend canónica (`tests/unit`, `tests/integration`, `tests/evals`) | **1169 passed, 5 skipped** (646.46 s), exit 0; aritmética 1135 + 34 nuevas = 1169 |
| Backend invertida (`tests/evals`, `tests/integration`, `tests/unit`) | **1169 passed, 5 skipped** (761.24 s), exit 0 |
| Frontend completo (`pnpm --dir frontend test`) | **97 archivos · 805/805 pruebas** (128.05 s), exit 0; aritmética 785 + 20 nuevas = 805; 93 + 4 archivos = 97 |
| `ruff check .` (backend) | `All checks passed!` (exit 0) |
| `mypy --strict` (backend) | `Success: no issues found in 95 source files` (exit 0) |
| `pnpm --dir frontend typecheck` | exit 0 |
| `pnpm --dir frontend lint` | exit 0 |
| `pnpm --dir frontend build` | exit 0 (assets `index-DJFIb4Kq.css` / `index-b2poRblz.js`; aviso informativo >500 kB preexistente) |
| `uv lock --check` | `Resolved 76 packages` (exit 0) |
| `uv audit` | 0 vulnerabilidades conocidas / 0 estados adversos en 75 paquetes (exit 0) |
| `pnpm --dir frontend audit` | `No known vulnerabilities found` (exit 0) |
| `tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (exit 0; 0 drift) |
| `tests/unit/test_contract_guard.py` | **4 passed** (guardia 4/4) |
| `docs/architecture/openapi-v1.json` | **49 `operationId`** (49 únicos) |
| E2E producción/actualización (`tests/e2e/test_imp20_production.py`) | **6 passed** (194.34 s) + rama forzada sin `dist-releases` **1 passed** (45.22 s) + recheck dist-releases **1 passed** (58.15 s) |

---

## 8. Higiene, separación de activos y teardown

- **`check-hygiene.py`:** **`0 findings (P4=0, no secrets or prohibited indexed files)`** al cierre (re-ejecutado tras cada evidencia y tras el reporte).
- **`temporary/`:** ausente (`False`); no recreado. **`tests/.tmp/`:** eliminado físicamente (`False`). Sin scratch/evidencias en `%TEMP%`.
- **`<CLEAN_INSTALL_ROOT>`:** no leído, escrito ni ejecutado; BD de desarrollo real no tocada.
- **`docs/images/`:** 16 PNG `imp-*` intactos en `HEAD`; sin diferencias versionadas.
- **`dist-releases/`:** 2 ZIP `v1.0.3` con tamaños/SHA-256 intactos, fuera de `git status` (ignorado por Git).
- **Procesos/puertos:** 0 listeners en `8000`, `5173` y efímeros; 0 procesos Python/uvicorn/Node de prueba; teardown verificado tras cada prueba real y Gate.
- **Cambios:** solo `tests/e2e/` (`battery.py`, `test_imp20_production.py`, `test_imp23_clean_copy.py`) y `reports/implementation/IMP23/` (reporte/evidencias T03). Sin cambios en `backend/`, `frontend/` (fuera de build ignorado), `tools/`, `tests/unit`, `tests/integration`, `tests/frontend`, `tests/evals`, `docs/`, `STATE.md`, `docs/sdd/`; sin commit ni `git push` (`G-12` cerrado).
- **Nota de ejecución:** durante el desarrollo del arnés de prueba CA-05 se ajustaron únicamente el fixture sintético de factura (serie con separador reconocible por el OCR), el cierre del diálogo de carpeta y la confirmación de borradores antes de buscar; no fueron defectos de producto ni requirieron cambios de producto/permisos.

---

## 9. Dictamen

**`CONFORME / PASSED`** — `CA-01`..`CA-05` verificados de forma independiente con pruebas reales Windows, copia limpia aislada, Playwright real sin mocks, Gate E2E 110/110 escenarios (111/111 nodos), paquetes `v1.0.3` íntegros y suites/estáticos/contratos en verde. No se arquean `CRITICAL`/`HIGH`/`MEDIUM` del Tester. Pendiente fuera de este rol: revisión del Auditor/Architect y decisión del CTO; sin commit ni `git push` realizados por el Tester.
