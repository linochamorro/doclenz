# `IMP24B-T02` — Tester independiente: verificación de `P-05-IMP24b` (`CA-01`..`CA-03`)

- **Fecha:** `2026-12-18` · **Rol:** Tester independiente (OpenCode Harness).
- **Base verificada:** `HEAD 6cff68c` (`feat(IMP24b-T01): field search selector, exclude stale title and phrase highlight (v1.0.6)`).
- **Paquete:** `docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md`.
- **Alcance:** verificación real en Windows, Playwright CLI real sin mocks de API, copia aislada bajo `tests/.tmp`, actualización real `v1.0.5 → v1.0.6` en 1 paso, Gate E2E Human-Like, paquetes finales `dist-releases/`, suites, estáticos y contratos.
- **Dictamen:** **`CONFORME / PASSED`** (`CA-01`, `CA-02`, `CA-03` PASSED; 0 defectos bloqueantes de producto).
- **Gates:** `G-12` cerrado (sin remoto, sin commit, sin `git push`); sin Docker (`G-7`); sin LLM/API LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real del usuario **no leída/escrita/ejecutada** y su proceso preexistente en el puerto `8000` no fue detenido ni tocado; `temporary/` y `tests/.tmp/` ausentes al cierre; sin scratch en `%TEMP%`.

---

## 1. Matriz de criterios de aceptación

| CA | Resultado | Evidencia principal |
|---|---|---|
| `CA-01` Parámetro `field` y exclusión de `document_title` en backend, aislamiento por 6 campos, normalización por campo, híbrido intacto y título/cita coherentes | **PASSED** | Backend real con `field` (`all` + 6 campos) y `exact`; caso real `issuer_name="BOTICA PROCERES FARMA"` + `document.title` obsoleto `"Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` excluido con `exact=True` y `q="BOTICA PRÓCERES FARMA"` en `Todos los campos` y en `Razón social del emisor`; aislamiento positivo/negativo en los 6 campos (API y UI), normalización sin tildes por campo, híbrido `all` conservado; evidencia `IMP24B-T02-tester-ca01-ca02-search-field.json` |
| `CA-02` Selector «Buscar en:» y checkbox visibles bajo la barra (7 opciones ES/EN), frase completa en `<mark>`, persistencia con «← Atrás», edición en lote, título coherente y 360 px Claro/Oscuro ES/EN sin overflow | **PASSED** | `#search-field` y `#search-exact` visibles directamente bajo la barra (fuera del fieldset), 7 opciones exactas ES/EN, operable con teclado; `<mark>` solo `BOTICA PRÓCERES FARMA` (nunca `BOTICA`/`FARMA` sueltos); `field`+`exact` restaurados con «← Atrás»; edición en lote de 1 resultado filtrado y título actualizado; 4 combinaciones 360×800 con overflow `0`; 0 `pageerror`, 0 HTTP 5xx; evidencia `IMP24B-T02-tester-ca01-ca02-search-field.json` y capturas `-ca02-search-field-*` |
| `CA-03` Bump `1.0.6`, paquetes `v1.0.6` íntegros y actualización directa `v1.0.5 → v1.0.6` en 1 paso sin reinstalar | **PASSED** | `dist-releases/` exactamente 2 ZIP con tamaños/SHA-256 intactos; update `1 052 751 B` / `65695fc7…8e042` (118/117, 117/117 hashes, 0 prohibidos) e installer `1 051 215 B` / `27d7429d…ca7fe` (4 entradas, payload embebido idéntico); copia aislada equivalente `v1.0.5` actualizada en 1 paso a `DocLenz v1.0.6` (health/Footer/Sistema/VERSION, `MainWindowHandle=0`, centinela ausente, 5 archivos `tools/dist/`, `$job`/`.update-staging` limpios, datos/usuarios/`.env`/respaldos intactos, búsqueda por campo/exact y frase completa tras reiniciar, `Detener-DocLenz.bat` exit 0, 0 listeners); evidencias `IMP24B-T02-tester-paquetes.*`, `IMP24B-T02-tester-ca03-clean-install-update.json`, `IMP24B-T02-tester-ca01-ca03-real-update.json` |

---

## 2. `CA-01` / `CA-02` — búsqueda por campo y exacta en vivo (Playwright real)

Evidencias: `IMP24B-T02-tester-ca01-ca02-search-field.json`, `IMP24B-T02-tester-e2e-imp24b-search-field.txt`, capturas `IMP24B-T02-tester-ca02-search-field-1440-light-es.png`, `IMP24B-T02-tester-ca02-search-field-360x800-light-es.png`, `IMP24B-T02-tester-ca02-search-field-360x800-dark-en.png`.

- **Entorno real aislado:** backend Uvicorn real `v1.0.6` (`health_seconds=4.859 s`, puerto efímero `64861`, SQLite/almacén bajo `tests/.tmp`), frontend real `frontend/dist`, login real admin/user, 0 mocks de API.
- **Datos sintéticos reales (4 comprobantes creados por API):**
  - `real`: `issuer_name="BOTICA PRÓCERES FARMA"`, RUC `20555555551`, cliente `CLIENTE ALFA ÚNICO`, documento `70888999`, comprobante `F100-00000101`, ítem `JARABE PEDIÁTRICO ZETA`.
  - `stale-title`: `issuer_name="BOTICA PROCERES FARMA"` (sin tilde), RUC `20666666662`, comprobante `B001-00025891`, con `document.title` obsoleto `"Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` fijado en la SQLite aislada para emular `v1.0.5`.
  - `noise-ocr`: `issuer_name="EMISOR DISTINTO S.A.C."` con `BOTICA PRÓCERES FARMA` solo en el texto OCR.
  - `gamma`: `issuer_name="FARMACIA GAMMA ÚNICA"` para verificar no contaminación.
- **Controles bajo la barra:** `#search-field` y `#search-exact` visibles, únicos (`count=1`) y fuera de `.filter-fieldset`; `queryBottom=344`, `scopeTop=358`, `fieldsetTop=436`; etiqueta ES «Buscar en:» y «Búsqueda exacta (distingue tildes)»; 7 opciones exactas ES (`all`, `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`, `items`); checkbox operable con `Espacio`; 7 opciones exactas EN (`All fields`, `Issuer legal name`, `Issuer RUC`, `Customer name`, `Customer document`, `Receipt number`, `Products / items`).
- **Caso real del título obsoleto:** `exact=True` + `q="BOTICA PRÓCERES FARMA"`:
  - en `Todos los campos`: total `1`, solo `real`, ausente `stale-title` (su único `PRÓCERES` está en `document.title` obsoleto y en OCR no estructurado) y ausente `noise-ocr`; `<mark>` únicamente `"botica próceres farma"` (ninguna palabra suelta);
  - en `Razón social del emisor`: total `1`, solo `real`, ausente `stale-title`; `<mark>` únicamente la frase completa;
  - con la variante sin tilde `BOTICA PROCERES FARMA` y `exact=True`, devuelve solo `stale-title` (total `1`); su título/cita renderizado es `Boleta B001-00025891 — BOTICA PROCERES FARMA` (sin `PRÓCERES`, sin el título obsoleto).
- **Aislamiento por los 6 campos (API + UI):**

| Campo | Consulta exacta positiva (total) | Consulta cruzada de otro campo (total) |
|---|---|---|
| `issuer_name` | `BOTICA PRÓCERES FARMA` → 1 (`real`) | `JARABE PEDIÁTRICO ZETA` → 0 |
| `issuer_ruc` | `20555555551` → 1 (`real`) | `CLIENTE ALFA ÚNICO` → 0 |
| `customer_name` | `CLIENTE ALFA ÚNICO` → 1 (`real`) | `F100-00000101` → 0 |
| `customer_doc_number` | `70888999` → 1 (`real`) | `20555555551` → 0 |
| `receipt_number` | `F100-00000101` → 1 (`real`) | `70888999` → 0 |
| `items` | `JARABE PEDIÁTRICO ZETA` → 1 (`real`) | `BOTICA PRÓCERES FARMA` → 0 |

  - UI con `exact=true`: cada uno de los 6 campos devuelve `total=1` y exactamente el comprobante `real`, con `field=<campo>` en la URL.
- **`exact=False` + campo concreto (normaliza tildes sin contaminar):**
  - `Razón social del emisor` + `PROCERES` → total `2` (`real` con `PRÓCERES` + `stale-title` con `PROCERES`), sin `noise-ocr`/`gamma`; títulos coherentes en ambas tarjetas.
  - `Productos / ítems` + `JARABE PEDIATRICO ZETA` → total `1` (`real`).
- **`exact=False` + `Todos los campos` (híbrido conservado):** `q="BOTICA"` → total `4`, incluye `noise-ocr` (coincidencia solo OCR) además de `real`, `stale-title` y `gamma`, todos dentro del conjunto sintético.
- **Persistencia «← Atrás»:** búsqueda `field=issuer_ruc`, `exact=True`, `q="20555555551"` → 1 resultado; abrir visor y volver con `[data-testid="viewer-back"]` restaura `#search-field=issuer_ruc`, `#search-exact` marcado, consulta y contador `1–1 de 1`; la petición restaurada lleva `exact=true&field=issuer_ruc`; el cuerpo JSON nunca contiene `exact` ni `field` (16 peticiones de búsqueda inspeccionadas).
- **Edición en lote sobre resultados filtrados:** 1 tarjeta seleccionada de la búsqueda `issuer_name`+`exact`; `POST api/v1/receipts/bulk-update` con `document_ids=[real]` y `fields={"issuer_name": "BOTICA PRÓCERES FARMA SEDE SUR"}` → `updated_ids=[real]`, `forbidden_ids=[]`, `not_found_ids=[]`, mensaje «1 comprobantes actualizados.»; solo cambió `real` (`is_manually_edited=true`); la tarjeta y la cita reflejan el título nuevo `Factura F100-00000101 — BOTICA PRÓCERES FARMA SEDE SUR`; `stale-title` conserva su `issuer_name`/título en BD y sigue excluido de la búsqueda exacta con `BOTICA PRÓCERES FARMA` en `all` e `issuer_name`; `SEDE SUR` exacto devuelve solo `real` (total `1`).
- **360×800 Claro/Oscuro ES/EN:** `360×800 light/es`, `360×800 dark/es`, `360×800 light/en`, `360×800 dark/en`: controles visibles, 7 opciones y etiquetas correctas, `overflow=0` en los 4 casos.
- **Errores:** `page_errors=[]`, `server_errors=[]` (0 HTTP 5xx), `mocks=0`, `console_errors_expected_4xx=1` (4xx esperado de la app).
- **Prueba:** `tests/e2e/test_imp24b_search_field.py::test_imp24b_ca01_ca02_search_field_exact_live_playwright` → **1 passed** (`39.99 s`).

---

## 3. `CA-03` — actualización real aislada `v1.0.5 → v1.0.6` en 1 paso (sin reinstalar)

Evidencias: `IMP24B-T02-tester-ca03-clean-install-update.json`, `IMP24B-T02-tester-e2e-imp23b-clean-install-update.txt`, capturas `IMP24B-T02-tester-ca03-*`; prueba complementaria `IMP24B-T02-tester-ca01-ca03-real-update.json` y `IMP24B-T02-tester-ca02-exact-search.json`.

### 3.1 Ciclo real aislado (`tests/e2e/test_imp23b_clean_install_update.py`, **1 passed** en `111.10 s`)

- **Aislamiento:** raíz aislada bajo `tests/.tmp` desde el payload embebido `doclenz-update-v1.0.6.zip` del instalador final (payload idéntico byte a byte al update; 4 entradas; 118/117; 117 hashes/tamaños; 0 prohibidos/excluidos; `tools/dist/README-INSTALACION.txt` presente), con `VERSION=1.0.5`, venv aislado vía `.pth`, `.env` sintético, SQLite/almacén, usuarios, documentos/recibos sintéticos, respaldo preexistente, accesos directos VBS/Detener, modelos OCR/FastEmbed copiados y `HF_HUB_OFFLINE=1`.
- **Arranque silencioso `v1.0.5`:** VBS envío `0.437 s`; health `1.0.5` en `11.844 s`; PID `1312` con `MainWindowHandle=0`; log `data/logs/doclenz.log` creado; Footer/Login `DocLenz v1.0.5` y Sistema `Versión actual: v1.0.5`.
- **Datos antes de actualizar:** uploads reales por UI boleta PNG `201` (`11.031 s`, `RapidOCR ONNX CPU`) y JPG `201` (`3.109 s`); `confirm-batch` `2/2`; Evals `201` completado (`8.391 s`, `run_id=20261218-01`); 5 documentos/5 recibos/2 usuarios; par acento `BOTICA PRÓCERES FARMA` / `BOTICA PROCERES FARMA`.
- **Worker:** `apply-update.ps1` instalado sustituido por centinela antes de aplicar; `installed-worker-used.txt` ausente al cierre; `apply-update.ps1` final = el del ZIP.
- **Aplicación real en 1 paso desde la UI:** inspección `valid=true`, `current_version=1.0.5`, `target_version=1.0.6`, `file_count=117`, `total_bytes=2 131 417`, `sha256_verified=true`; `POST api/v1/settings/update/apply` → `200` `{"status":"restarting","previous_version":"1.0.5","target_version":"1.0.6","backup_created":true,"restart_required":true}` en `10.937 s`.
- **Reinicio:** PID viejo `1312` muere en `1.250 s`; health `1.0.6` en `13.797 s`; PID nuevo `7668` con `MainWindowHandle=0`; log con `Uvicorn running`/`Application startup complete`.
- **Barra de progreso observada:** `validating 15 % → applying 40 % → waiting 45,46,…,53 % (monótona, acotada 45–90) → completed 100 %` (12 entradas); cada estado con `role="status"`, `aria-live="polite"`, `<progress max=100>` con `aria-valuemin=0`, `aria-valuemax=100`, `aria-valuenow == value`; tras éxito banner `Actualización aplicada. Nueva versión: v1.0.6.` y botón `Aplicar actualización` `disabled`; bloque completado en 360×800 Oscuro/EN: `Update completed (100 %).`, `Update applied. New version: v1.0.6.`, `overflow=0`.
- **Footer/Sistema:** tras reiniciar sin recargar `DocLenz v1.0.6` y `Versión actual: v1.0.6`; tras recargar `DocLenz v1.0.6` y `Current version: v1.0.6` (EN/360 Oscuro).
- **Disco/worker/datos:** `VERSION=1.0.6`; centinela ausente; `apply-update.ps1` y los 5 archivos `tools/dist/` del payload copiados idénticos al ZIP (incluido `README-INSTALACION.txt`); excluidos `Generar-Release.bat`/`Instalar-DocLenz.bat`/`install-doclenz.ps1` ausentes; `.update-staging`/`$job` limpios, sin `update-error.log`; `.update-status.json={"status":"applied"}`; `.env` byte a byte intacto, centinela y documento semilla intactos, respaldo preexistente intacto + 1 respaldo preventivo nuevo (total `2`); usuarios `admin`/`user`, 5 documentos y 5 recibos intactos por API y SQLite; accesos directos migrados a `wscript.exe`+`Iniciar-DocLenz.vbs` y `Detener-DocLenz.bat`.
- **Búsqueda tras el reinicio (servicio nuevo `v1.0.6`):** `exact=true` con `BOTICA PRÓCERES FARMA` → `1/1` (solo acentuado) y con `BOTICA PROCERES FARMA` → `1/1` (solo sin tilde); no exacta contiene ambos; `field=issuer_name`+`exact=true` → `1` con título coherente; `field=issuer_name` sin exacto y sin tilde → `2` (normaliza tildes sin contaminar); `field=items` exacto con la frase → `0`; en UI real tras reiniciar: 7 opciones en `#search-field`, búsqueda por `issuer_name` exacta → `1` resultado y `<mark>` solo de la frase completa `"botica próceres farma"` (nunca `BOTICA`/`FARMA` sueltos).
- **Cierre:** `Detener-DocLenz.bat` exit `0` (`DocLenz detenido (1 proceso(s)).`, `0.954 s`); puerto cerrado; 0 listeners; 0 `pageerror`; 0 HTTP 5xx.

### 3.2 Prueba complementaria real `v1.0.5 → v1.0.6` (`test_imp24_progress_exact_search.py`, actualización)

- `IMP24B-T02-tester-ca01-ca03-real-update.json` (test de actualización **PASSED**): barra real `validating 15 → applying 40 → waiting 45..52 % → completed 100 %` (11 entradas), `200 restarting` `previous_version=1.0.5`/`target_version=1.0.6` en `5.438 s`, PID viejo muere `0.563 s`, health `1.0.6` `13.782 s`, nuevo PID `17824` con `MainWindowHandle=0`, Footer/Sistema `v1.0.6`, centinela ausente, 5 archivos `tools/dist/`, staging limpio, datos intactos, `Detener-DocLenz.bat` exit `0` (`0.985 s`), 0 listeners, 0 `pageerror`/5xx; incluye las comprobaciones nuevas de búsqueda por campo/exacta y `<mark>` de frase completa tras reiniciar.
- `IMP24B-T02-tester-ca02-exact-search.json` (búsqueda exacta IMP24 en vivo, **PASSED**): 24 documentos sintéticos; `exact=true` total `22` excluyendo el no acentuado y el solo-OCR; checkbox accesible ES/EN operable con teclado; persistencia «← Atrás»; filtros boleta `1`/fechas `6`/montos `4`; paginación `20→2`; exact desmarcado total `24`; edición en lote `1` seleccionado; 360 Oscuro EN sin overflow; 0 `pageerror`/5xx. La aserción de `<mark>` de esta prueba se actualizó al nuevo contrato `IMP24b` (frase completa en lugar de `PRÓCERES` suelto), sin debilitar cobertura.

---

## 4. Paquetes finales `dist-releases/` (verificación independiente sin modificar originales)

Evidencias: `IMP24B-T02-tester-paquetes.txt`, `IMP24B-T02-tester-paquetes.json`, `IMP24B-T02-tester-imp24-ca03-packages.json`.

- `dist-releases/` contiene exactamente **2** archivos ignorados por Git, con tamaños/SHA-256 intactos:

| Paquete | Tamaño | SHA-256 | Verificación independiente |
|---|---:|---|---|
| `dist-releases/doclenz-update-v1.0.6.zip` | **1 052 751 B** | `65695fc7ae86c89cbececde590c036147f23df4624b3eff3e36c057abaa8e042` | Manifiesto `format_version=1`, `app=doclenz`, `version=1.0.6`; `VERSION=1.0.6`; **118 entradas = manifiesto + 117 archivos**; **117/117** hashes/tamaños OK; **0 prohibidos**; excluidos ausentes; presente `tools/dist/README-INSTALACION.txt`; bundle con `search-field`, `search-exact`, `update-progress-bar`; backend con `receipt_field_values`, `run_structured_search`, `run_exact_search`, `receipt_display_title`; parser PS 5.1 `PARSE_OK`; sin `Invoke-Expression` |
| `dist-releases/doclenz-installer-v1.0.6.zip` | **1 051 215 B** | `27d7429dde1f44f74ba3b0adb6cd927a805dd09c2e8cab3ad764e478bf4ca7fe` | **4 entradas exactas** (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.6.zip`); payload embebido **1 052 751 B**, SHA-256 `65695fc7…8e042`, **idéntico byte a byte al update**; 118/117, 117/117 hashes; 0 prohibidos; `uv 0.13.15` + SHA-256, bootstrap admin, OCR/FastEmbed, lanzador VBS y Detener presentes |

- Comparación update vs payload embebido del instalador: `differing_files=[]`, manifiestos idénticos (`version=1.0.6`, mismo `built_at`, mismos registros 117/117), `sources_unmodified=true`.

---

## 5. Adaptación/ampliación E2E y Gate E2E Human-Like

Evidencias: `IMP24B-T02-tester-gate.txt`, `IMP24B-T02-tester-e2e-results.json`, `IMP24B-T02-tester-e2e-console.json`, `IMP24B-T02-tester-e2e-green.txt`, `IMP24B-T02-tester-e2e-pytest.txt`, capturas laterales `IMP24B-T02-tester-battery-*` y logs `IMP24B-T02-tester-e2e-*`.

### Adaptación sin debilitar (`tests/e2e/`)

- `tests/e2e/battery.py`: `S108` y `S109` a versión viva `1.0.6` (sin cambiar escenarios/cobertura).
- `tests/e2e/test_imp20_production.py`: versiones `1.0.6`/`1.0.7`, marcador README `v1.0.5 y v1.0.6`; paquetes reales `doclenz-installer-v1.0.6.zip`/`doclenz-update-v1.0.6.zip` con tamaños/SHA-256 finales y payload embebido idéntico; actualización `1.0.5 → 1.0.6`; rama forzada sin `dist-releases/` mediante `DOCLENZ_IMP23_FORCE_NO_DIST_RELEASES=1` generando `1.0.6` en workdir aislado; nuevas aserciones de marcadores `search-field`/`receipt_field_values`/`run_structured_search`/`receipt_display_title` sin quitar ninguna existente.
- `tests/e2e/test_imp23_clean_copy.py`: constantes `v1.0.6` + payload embebido; ciclo real `1.0.5 → 1.0.6` con `dist-releases/`.
- `tests/e2e/test_imp23b_clean_install_update.py`: constantes `v1.0.6`; ciclo real `v1.0.5 equivalente → v1.0.6` en 1 paso con barra/Footer/Sistema/datos intactos y verificación añadida de búsqueda por campo/exacta y `<mark>` de frase completa tras reiniciar.
- `tests/e2e/test_imp24_progress_exact_search.py`: versión `1.0.5 → 1.0.6`, paquetes `v1.0.6`; actualización real complementaria y comprobaciones nuevas de `field`/`exact`/frase completa; aserción de `<mark>` adaptada a frase completa (más estricta que la anterior palabra suelta).
- **Nuevo** `tests/e2e/test_imp24b_search_field.py`: CA-01/CA-02 reales, 0 mocks, Playwright CLI real.

### Gate E2E y dedicadas

- **Gate E2E (`tests/e2e/test_e2e_battery.py`):** `**111/111 nodos PASSED** en `810.24 s` (`110/110` escenarios de batería + `test_e2e_screenshots`, `0 FAILED`), 0 `pageerror`, 0 HTTP 5xx (193 eventos de red, 194 eventos de consola esperados 4xx), 0 mocks de API; 16 capturas `docs/images` (2 renovadas del Visor 1440×900 Claro/Oscuro, 14 preexistentes); teardown `port 18000: 0 listeners`, `port 15173: 0 listeners`, `workdir removed: yes`; corrida aislada con `DOCLENZ_E2E_API_PORT=18000` y `DOCLENZ_E2E_UI_PORT=15173` (Vite real con proxy temporal al API aislado); `docs/images/` restaurado a HEAD (16 PNG `imp-*`) y evidencias versionadas ajenas (`IMP12`/`IMP13`) restauradas a HEAD.`
- **`test_imp20_production.py`:** **6 passed** en `440.01 s` (incluye `ca03_release_builder_and_installer` `1.0.6/1.0.7`, producción `1.0.6`, actualización aislada `1.0.5→1.0.6`, paquetes `dist-releases` y rama forzada); evidencia `IMP24B-T02-tester-e2e-imp20-production.txt`, `IMP24B-T02-tester-ca03-release.json`, `IMP24B-T02-tester-ca02-production.json`, `IMP24B-T02-tester-ca04-update.json`, `IMP24B-T02-tester-imp24-ca03-packages.json`, `IMP24B-T02-tester-imp24-ca03-real-update.json`; 0 `pageerror`/5xx y teardown 0 listeners.
- **Rama forzada sin `dist-releases/`:** **1 passed** en `46.19 s` (`DOCLENZ_IMP23_FORCE_NO_DIST_RELEASES=1`); `package_source=generated-forced-absence`, `forced_absence=true`, `dist_releases_present=true` (no se movieron ni tocaron los ZIP reales), `generated_in_workdir=true`, update `1.0.6` generado en workdir, actualización real `1.0.5→1.0.6` `200 applied`, `VERSION=1.0.6`, `DocLenz v1.0.6`, staging limpio, `repo_dist_releases_untouched=true`; evidencia `IMP24B-T02-tester-e2e-imp20-forced.txt` y `IMP24B-T02-tester-forced-imp24-ca03-real-update.json`.
- **`test_imp23_clean_copy.py`:** **3 passed** en `178.40 s` (exit 0) en corrida final completa (`test_imp23_ca05_clean_copy_provision_upload_search_evals`: provisión OCR/FastEmbed + idempotencia + uploads/búsqueda/Evals reales; `test_imp23_ca02_without_models_real_503_and_ui_es_en`: 503 ES/EN; `test_imp24_ca05_real_update_105_to_106_with_dist_releases_zip`: actualización real `1.0.5→1.0.6` con `dist-releases`); evidencia `IMP24B-T02-tester-e2e-imp23-clean-copy.txt` (final), `IMP24B-T02-tester-e2e-imp23-clean-copy-run1.txt` y `-ca05-retry.txt` (incidencia transitoria de red documentada), `IMP24B-T02-tester-ca05-clean-copy.json`, `IMP24B-T02-tester-ca05-real-update-104-105.json`, `IMP24B-T02-tester-ca02-nomodels-503-ui.json`; 0 `pageerror`/5xx y teardown 0 listeners en cada prueba.
- **`test_imp23b_clean_install_update.py`:** **1 passed** en `111.10 s` (ciclo real aislado `1.0.5 → 1.0.6` desde la UI; ver §3.1).
- **`test_imp24_progress_exact_search.py`:** **2 passed** en `103.72 s` (exit 0) en corrida final completa: actualización real aislada `1.0.5→1.0.6` con barra y búsqueda por campo/exacta/frase completa tras reiniciar (`IMP24B-T02-tester-ca01-ca03-real-update.json`) + búsqueda exacta en vivo (`IMP24B-T02-tester-ca02-exact-search.json`); evidencia `IMP24B-T02-tester-e2e-imp24-progress-exact.txt` (final), `-run1.txt` y `-ca02-retry.txt` (run1 detectó la aserción de `<mark>` desactualizada, corregida en `tests/e2e/` sin tocar producto).
- **`test_imp24b_search_field.py`:** **1 passed** en `39.99 s` (CA-01/CA-02 en vivo, 0 mocks; ver §2).

---

## 6. Suites completas, focalizados, estáticos y contratos

Evidencias: `IMP24B-T02-tester-focalizados-search.txt`, `IMP24B-T02-tester-focalizados-frontend.txt`, `IMP24B-T02-tester-reales-windows.txt`, `IMP24B-T02-tester-suites-backend-canonical.txt`, `IMP24B-T02-tester-suites-backend-invertida.txt`, `IMP24B-T02-tester-suites-frontend.txt`, `IMP24B-T02-tester-staticos.txt`, `IMP24B-T02-tester-openapi-check.*`.

| Verificación | Resultado |
|---|---|
| Focalizados backend T01 (`test_imp24b_field_search_unit.py` 26 + `test_imp24b_field_search.py` 21 + `test_imp24_exact_search_unit.py` 14 + `test_imp24_exact_search.py` 13) | **74 passed** (`49.71 s`, exit 0) |
| Focalizados frontend (`imp24b-t01-*`, `imp24-t02-*`, `imp23-t02-footer`, `imp22-t02-footer`) | **7 archivos / 57 pruebas passed** (`15.58 s`, exit 0) |
| Reales Windows (`tests/integration/ingestion/test_imp23b_managed_windows.py` 2 + `test_imp22_managed_windows.py` 1) | **3 passed** (`165.88 s`, exit 0) |
| Backend canónica (`tests/unit tests/integration tests/evals`) | **1282 passed, 5 skipped** (`1253.55 s`, exit 0; 16 warnings preexistentes) |
| Backend invertida (`tests/evals tests/integration tests/unit`) | **1282 passed, 5 skipped** (`726.33 s`, exit 0; 16 warnings preexistentes) |
| Frontend completo (`pnpm --dir frontend test`) | **102 archivos · 843/843 pruebas passed** (`164.00 s`, exit 0) |
| `ruff check .` (backend) | `All checks passed!` (exit 0) |
| `mypy --strict app` (backend) | `Success: no issues found in 95 source files` (exit 0) |
| `uv lock --check` (backend) | `Resolved 76 packages` (exit 0) |
| `uv audit` (backend) | 0 vulnerabilidades conocidas / 0 estados adversos en 75 paquetes (exit 0) |
| `pnpm --dir frontend typecheck` / `lint` / `build` / `audit` | exit 0 / exit 0 / exit 0 (aviso informativo de chunk > 500 kB preexistente) / `No known vulnerabilities found` (exit 0) |
| `tools/scripts/export-contracts.py --check` | `Contratos sincronizados y hashes válidos` (exit 0; 0 drift) |
| `tests/unit/test_contract_guard.py` | **4 passed** (guardia 4/4) |
| `docs/architecture/openapi-v1.json` | **49 `operationId`** (49 únicos, 0 faltantes); `api/v1/search` expone query param `field` enum de 7 valores default `all` y `exact` booleano default `false`; `SearchRequest` sin `field` ni `exact` |

---

## 7. Higiene, separación de activos y teardown

Evidencia: `IMP24B-T02-tester-higiene-teardown.txt`.

- **`check-hygiene.py`:** **`0 findings (P4=0, no secrets or prohibited indexed files)`**, re-ejecutado tras normalizar evidencias y al cierre.
- **`temporary/` y `tests/.tmp/`:** ausentes (`False`); sin scratch en `%TEMP%`.
- **Instalación real del usuario:** no leída, escrita ni ejecutada; su proceso preexistente en `8000` no fue tocado. Todo lo real ocurrió en copias aisladas bajo `tests/.tmp/` eliminadas al cerrar, o servidores aislados en puertos efímeros/alternos (`18000`/`15173`, `18001`, efímeros).
- **Separación de activos:** cambios del Tester solo en `tests/e2e/` (`battery.py`, `test_imp20_production.py`, `test_imp23_clean_copy.py`, `test_imp23b_clean_install_update.py`, `test_imp24_progress_exact_search.py`, nuevo `test_imp24b_search_field.py`) y `reports/implementation/IMP24b/` (este reporte y evidencias `IMP24B-T02-tester-*`). Sin cambios en `backend/`, `frontend/`, `tools/`, `tests/unit/`, `tests/integration/`, `tests/frontend/`, `tests/evals/`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `reports/verification/`, `dist-releases/`, `temporary/`, `.pi/`. Evidencias laterales de la batería (si se generan) renombradas con prefijo `IMP24B-T02-tester-battery-*`; `docs/images/` restaurado a los 16 PNG `imp-*` de `HEAD` si la corrida los modificó.
- **`dist-releases/`:** exactamente 2 ZIP finales con tamaños/SHA-256 intactos, fuera de `git status` (ignorado).
- **Procesos/puertos:** 0 listeners en puertos propios; 0 procesos Python/uvicorn/Node/VBS de prueba colgados; `HEAD 6cff68c`; sin commit, sin remoto nuevo y sin `git push`.

---

## 8. Riesgos y observaciones

1. **Anotación de `<mark>` en `test_imp24_progress_exact_search.py`:** la prueba de `IMP24` esperaba `<mark>PRÓCERES</mark>`; con `CA-02` de `IMP24b` el modo exacto resalta la frase completa (`BOTICA PRÓCERES FARMA`). Se actualizó la aserción en `tests/e2e/` a la frase completa (más estricta), sin tocar producto.
2. **Transitorio de red en `test_imp23_clean_copy.py`:** en la corrida concurrente, la descarga FastEmbed del test de copia limpia falló (`FastEmbed model download failed` tras descargar 5/5); el reintento aislado pasó completo (`1 passed`, `125.32 s`) y las otras dos pruebas del archivo ya habían pasado (`503` sin modelos y actualización `1.0.5→1.0.6`). No es defecto de producto; el reintento aislado pasó (`1 passed`, `125.32 s`).
3. **Progreso observado no alcanza 90 % en actualizaciones rápidas:** rango real observado `45..53 %` (ciclo `imp23b`) y `45..52 %` (prueba complementaria); la fórmula y el tope `45..90` están cubiertos por unitarias/frontend y la UI mostró la etapa `waiting` monótona hasta `100 %`; no es defecto.
4. **Evidencia lateral de la batería:** los escenarios históricos pueden escribir capturas/JSON con nombres de fases previas; se renombran a `IMP24B-T02-tester-battery-*` y se restauran a `HEAD` los archivos versionados ajenos (`reports/implementation/IMP12/evidence`, `IMP13/evidence`) y `docs/images/`.
5. **Sin defectos de producto bloqueantes** (`CRITICAL`/`HIGH`/`MEDIUM`) detectados por el Tester. El dictamen definitivo de auditoría corresponde al Auditor en paralelo; este reporte no modifica `reports/audits/`, `STATE.md` ni `docs/sdd/tasks.md`.

---

## 9. Dictamen

**`CONFORME / PASSED`** — `CA-01`, `CA-02` y `CA-03` verificados de forma independiente con Playwright real (0 mocks de API, 0 `pageerror`, 0 HTTP 5xx), actualización real en 1 solo paso `v1.0.5 → v1.0.6` en copias aisladas desde el payload/instalador final, búsqueda por campo/exacta sensible a tildes con exclusión del título obsoleto, resaltado de frase completa y edición en lote, Gate E2E Human-Like `110/110 escenarios (111/111 nodos)`, paquetes finales v1.0.6 íntegros, suites backend canónica/invertida, frontend completo, reales Windows, estáticos y contratos en verde, e higiene/teardown conformes. Sin commit ni `git push` realizados por el Tester.
