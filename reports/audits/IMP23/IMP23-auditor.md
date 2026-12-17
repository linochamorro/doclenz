# `IMP23-T03` — Auditoría independiente del cierre `P-05-IMP23` (`H-01`..`H-09`)

- **Fecha:** `2026-12-17` · **Auditor:** independiente (OpenCode Harness) · **Paquete:** `docs/sdd/packages/P-05-IMP23-silent-launcher-and-ocr-model-provisioning.md`
- **Base auditada:** `HEAD 853a426` (`feat(IMP23): provision OCR/FastEmbed, 503 OCR_MODEL_UNAVAILABLE, silent launcher and v1.0.3`), producto `IMP23-T01` + `IMP23-T02` sobre `d8892c9`.
- **Alcance de Auditor:** verificación independiente de código real, estáticos, pruebas focales, paquetes en `dist-releases/` (no versionados), higiene y cierre. No implementa correcciones, no edita producto/tests/docs, no hace commit ni push, no toca `<CLEAN_INSTALL_ROOT>`.
- **Gates:** `G-12` cerrado (sin remoto ni `git push`); sin Docker (`G-7`); sin LLM reales (`G-5`); datos sintéticos; `temporary/` ausente; sin `G-10`; ningún hallazgo marcado como `RIESGO ACEPTADO`.
- **Cobertura:** `SUFFICIENT` sobre el alcance estático/técnico de `P-05-IMP23`; las pruebas reales Windows y el Gate E2E completo corresponden al Tester/Architect (se revisaron sus evidencias y el diseño de sus pruebas, sin reejecutar el Gate).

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
- Los 9 hallazgos `H-01`..`H-09` de `IMP23-AUDIT` están remediados en el código real y en los paquetes `v1.0.3`.
- **Veredicto por criterios:** `CA-01` CONFORME · `CA-02` CONFORME · `CA-03` CONFORME · `CA-04` CONFORME · `CA-05` CONFORME (en alcance de Auditor; Gate/Tester completos son responsabilidad del Tester independiente).
- **Paquetes independientemente recalculados:** `doclenz-update-v1.0.3.zip` (`1 047 504 B`, SHA-256 `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced`) y `doclenz-installer-v1.0.3.zip` (`1 045 768 B`, SHA-256 `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16`): coinciden exactamente con la evidencia de release.
- **Estáticos:** `ruff` 0, `mypy --strict` 0 (95 archivos), `tsc` 0, `eslint` 0, `vite build` 0 (mismos hashes de bundle), `uv lock --check` OK, `uv audit` 0, `pnpm audit` 0, contratos 0 drift / guardia 4/4 / 49 `operationId`, `check-hygiene.py` **0 findings (P4=0)**.
- **Dictamen de Auditor:** **`READY_WITH_CONCERNS`** (0 `CRITICAL`/`HIGH`/`MEDIUM`; solo `L01`/`L02` LOW e `I01`–`I03` INFO no bloqueantes, todos `DEFER` sin `G-10`).

---

## 2. Método y cobertura

1. **Lectura previa obligatoria:** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, paquete `P-05-IMP23`, auditoría base `reports/audits/IMP23/IMP23-clean-install-audit.md`, reportes `IMP23-T01-developer.md`, `IMP23-T02-designer.md`, tareas `IMP23-T01-task.md`/`IMP23-T02-task.md` y evidencia `IMP23-T03-release-verification.txt`.
2. **Código real en `HEAD 853a426` (solo lectura):** diff `d8892c9..853a426`, archivos completos de embeddings/búsqueda/ingesta/Evals/configuración/versión, scripts `tools/dist/*` y `tools/scripts/build-release.py`; verificación de la firma e implementación real de `fastembed 0.9.1` instalada en el `.venv` del backend (`TextEmbedding` acepta `local_files_only` por `**kwargs` y `model_management` lo respeta evitando red).
3. **Paquetes:** recálculo propio con `hashlib`/`zipfile` de tamaños, SHA-256, manifiesto, hashes/tamaños por archivo, whitelist/prohibidos, paridad con `HEAD 853a426` y paridad del instalador/payload.
4. **Pruebas focales (sin Gate completo):** 23 unit backend + 8 integración ingesta + 3 integración búsqueda/Evals + 20 frontend IMP23 (`basetemp` aislado bajo `tests/.tmp`, eliminado; sin scratch en `%TEMP%`). No se reejecutaron las pruebas reales Windows para no duplicar el Gate/Tester; se revisó su código y sus evidencias normalizadas.
5. **Estáticos e higiene:** `ruff`, `mypy --strict`, `tsc --noEmit`, `eslint`, `vite build` en directorio de salida temporal aislado, `uv lock --check`, `uv audit`, `pnpm audit`, `export-contracts.py --check`, `test_contract_guard.py`, parser PowerShell, búsqueda de `Invoke-Expression`, `check-hygiene.py`, `Test-Path temporary`, estado Git/remotos.
6. **Confinamiento:** `<CLEAN_INSTALL_ROOT>` no fue leído, escrito ni ejecutado; el Auditor no escribió en producto/tests/docs ni en `%TEMP%`; solo creó este reporte y 4 evidencias normalizadas. `tests/.tmp` en curso pertenece al Tester concurrente (`backend-canonical.log`) y no fue tocado; los temporales propios del Auditor se eliminaron.

Evidencias normalizadas del Auditor:
- `reports/audits/IMP23/evidence/IMP23-auditor-code-verification.txt`
- `reports/audits/IMP23/evidence/IMP23-auditor-packages.txt`
- `reports/audits/IMP23/evidence/IMP23-auditor-static-hygiene.txt`
- `reports/audits/IMP23/evidence/IMP23-auditor-focal-tests.txt`

---

## 3. Hallazgos por severidad

### `CRITICAL`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `CRITICAL`. | — | — | — | — | — |

### `HIGH`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `HIGH`. | — | — | — | — | — |

### `MEDIUM`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| — | — | — | — | Sin hallazgos `MEDIUM`. | — | — | — | — | — |

### `LOW`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `L01` | `LOW` | `CORROBORATED` | `tools/dist/apply-update.ps1:370-373`; `backend/app/adapters/ocr/model_assets.py:143-164` | Si `PP-OCRv6_rec_small.onnx` y `ppocrv6_dict.txt` existen pero están corruptos o truncados, `apply-update.ps1` omite `app.adapters.ocr.model_assets` porque solo comprueba `Test-Path`; el runtime falla cerrado con `503 OCR_MODEL_UNAVAILABLE`. | Comprobación de presencia sin verificación SHA-256 en el actualizador (el CLI y el runtime sí verifican SHA-256). | Bajo: instalaciones actuales sin modelos se curan; solo un archivo dañado preexistente no se repara automáticamente al actualizar y exige borrar modelos/reinstalar. No hay corrupción de datos ni fuga. | Ninguna en flujos válidos; `H-01` sigue cerrado (instalación v1.0.2 sin modelos se aprovisiona). | Reutilizar la verificación de hash en `apply-update.ps1` (o invocar siempre `python -m app.adapters.ocr.model_assets`, que es idempotente y valida SHA-256) antes de decidir omitir la provisión; conservar el rollback ante fallo. | `DEFER` |
| `L02` | `LOW` | `CORROBORATED` | `backend/app/modules/ingestion/folder_import.py:286-301,378-392,551-577`; `backend/app/modules/ingestion/routes.py:512-513,617-620,751-752` | En una carpeta/lote mixto (p. ej. un PDF digital antes de una imagen) con `ModelProvisionError` en un archivo posterior, los archivos previos ya confirmados quedan persistidos aunque la respuesta sea `503` o el stream termine en evento `error`; el archivo que dispara el fallo no se persiste ni publica. | Persistencia por archivo (`commit` por ítem) con continue-on-error; la excepción de modelos corta el lote sin resumen parcial ni rollback de los ya confirmados. | Bajo: solo aplica a una instalación degradada sin modelos OCR y con una mezcla que incluya un documento procesable sin OCR; puede dejar borradores/confirmados visibles tras recargar sin resumen en el diálogo de error. | Ninguna sobre el caso base cubierto (`solo imágenes` => 0 documentos); comportamiento heredado de continue-on-error. | Preflight de disponibilidad de modelos OCR al inicio del lote (si hay ítems que requieran OCR) o devolver/rollback transaccional con resumen parcial coherente; añadir prueba mixta PDF digital + imagen. | `DEFER` |

### `INFO`

| ID | Severidad | Evidencia | Archivo:línea | Síntoma | Causa | Impacto | Regresión | Corrección recomendada | Recomendación |
|---|---|---|---|---|---|---|---|---|---|
| `I01` | `INFO` | `CORROBORATED` | `.env.example:1-13`; `backend/app/core/config.py:44-47`; `backend/app/adapters/embeddings/fastembed_adapter.py:20,47` | `.env.example` no documenta `FASTEMBED_CACHE_PATH`. | Bump de configuración limitado a `Settings`, instalador y actualizador. | Informativo: sin la variable el adaptador usa por defecto `data/models/embeddings` bajo la raíz; solo afecta descubribilidad para desarrollo/manual. | Ninguna. | Añadir `# FASTEMBED_CACHE_PATH=data/models/embeddings` a `.env.example` en una tarea documental. | `DEFER` |
| `I02` | `INFO` | `CORROBORATED` | `tools/dist/apply-update.ps1:147-165` | Si un `.env` existente tuviera `FASTEMBED_CACHE_PATH=` vacío, `Ensure-FastembedCachePath` añade una segunda línea con la misma clave. | La búsqueda de clave existente solo retorna si el valor no está vacío; luego agrega la línea al final. | Muy bajo: el `.env` generado por v1.0.2 no contiene la clave y el parser toma el último valor; instalaciones manuales atípicas podrían tener duplicado. | Ninguna. | Si la clave existe vacía, reemplazar esa línea por `FASTEMBED_CACHE_PATH=<default>` en lugar de añadir otra. | `DEFER` |
| `I03` | `INFO` | `CORROBORATED` | `tools/dist/apply-update.ps1:204-207,231-252` | Si faltara `tools/dist/Iniciar-DocLenz.vbs` en una instalación dañada, `Update-DocLenzShortcuts` avisa y no migra/crea accesos; el relanzamiento sí usa el fallback `.bat` con `-WindowStyle Hidden`. | Guarda temprana ante VBS ausente; el VBS forma parte del payload verificado por SHA-256. | Informativo: no ocurre con paquetes válidos; los accesos existentes conservan el wrapper raíz que delega al `.bat` actualizado. | Ninguna. | En el caso sin VBS, crear/migrar accesos al `.bat` como fallback explícito o documentar la reparación por reinstalación. | `DEFER` |

**Nota de dictamen:** no se declara `RIESGO ACEPTADO` en ningún hallazgo; no existe autorización `G-10`. Los cinco residuales son no bloqueantes y se recomiendan `DEFER` para deuda posterior (`P-05b`/documental), sin afectar `CA-01`..`CA-05`.

---

## 4. Veredicto por criterio de aceptación

| CA | Hallazgos cerrados | Veredicto | Verificación independiente |
|---|---|---|---|
| `CA-01` | `H-01`, `H-05` | **CONFORME** | `Settings.fastembed_cache_path` con `validation_alias="FASTEMBED_CACHE_PATH"` lee `.env`/entorno y se propaga a adaptador, fábrica, `embedding_index`, `app_factory` y `adapter_for_request`; default `data/models/embeddings` confinado a la raíz. Runtime `local_files_only=True` (confirmado en firma/implementación real de `fastembed 0.9.1`), memoriza indisponibilidad, 0 descargas/bloqueos; CLI idempotente verifica carga local, respeta `HF_HUB_OFFLINE` y no imprime rutas absolutas. `query_service` y `service` degradan a léxico. Instalador: `.env` con `FASTEMBED_CACHE_PATH`, orden `alembic` → OCR obligatorio con comprobación de salida → embeddings no fatal → bootstrap. Actualizador: OCR si faltan archivos (fallo ⇒ rollback), `.env` preservado con clave añadida una vez, embeddings no fatal. Evidencia `IMP23-auditor-code-verification.txt`, `IMP23-auditor-focal-tests.txt`. |
| `CA-02` | `H-02`, `H-03` | **CONFORME** | `ModelProvisionError` capturado antes de `Exception` en carga individual, reextracción, `import-folder`, stream (evento `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}` y corte), `import-batch` y Evals (`503 {"error":{"code":"OCR_MODEL_UNAVAILABLE"}}`, sin `str(exc)`, rutas internas ni stack, sin persistir corrida). Fallos no relacionados siguen `422 UNREADABLE_RECEIPT`; el archivo que falla no se publica. Frontend con paridad ES/EN, mensajes accionables en carga individual, carpeta/stream, lote secuencial, ítem fallido, reextracción y Evals, sin navegar a `unreadable-review` por 503. Pruebas focales: 8 integración ingesta + 3 búsqueda/Evals + 20 frontend verdes, sin debilitar pruebas existentes. |
| `CA-03` | `H-04`, `H-07` | **CONFORME** | `Iniciar-DocLenz.vbs` con `WshShell.Run commandLine, 0, False` y reenvío de argumentos entrecomillado (algoritmo correcto de comillas/backslashes); `Iniciar-DocLenz.bat` con `-WindowStyle Hidden`, logs en `data/logs/doclenz.log`, directorio creado, limpieza/truncado > `5242880`, conserva `DOCLENZ_MANAGED_RESTART=1`, `DOCLENZ_APP_ROOT`, `--no-browser`, `DOCLENZ_PORT`; comprobaciones PowerShell ocultas. `Detener-DocLenz.bat` confina a `python.exe` con ruta normalizada y prefijo `backend/.venv/` case-insensitive, no mata procesos ajenos, sale 0 sin servidor. Instalador/actualizador crean/migran accesos «DocLenz» (`wscript.exe` + VBS entrecomillado) y «Detener DocLenz» (`.bat`), con overrides de prueba y fallos aislados que no rompen la actualización; relanzamiento silencioso en éxito y rollback con fallback `.bat`. Whitelists 9 exactos + 3 prefijos sincronizadas en las 4 fuentes; PowerShell parsea y sin `Invoke-Expression`. Evidencias reales Windows revisadas: `MainWindowHandle=0`, log creado, Python ajeno sobrevive, `managed 1.0.2→1.0.3` con accesos migrados. |
| `CA-04` | `H-06`, `H-08`, `H-09` | **CONFORME** | Versión `1.0.3` sincronizada en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`), `frontend/package.json`, `backend/app/core/version.py` (`_FALLBACK_VERSION`) y fallback del Footer vía `package.json` (bundle verificado con `1.0.3`). `build-release.py` valida consistencia de las 4 fuentes y mantiene override explícito con fuentes consistentes. `Assert-SafePayloadRelativePath` con whitelist 9+3, protegidos, `docs/sdd` y `manifest.json` (prueba real PowerShell de aceptación/rechazo). `README-INSTALACION.txt` y `README.md` actualizados y veraces; `uv lock --check=0`. |
| `CA-05` | Paquetes `v1.0.3` + verificación en limpio | **CONFORME** (alcance Auditor) | Paquetes en `dist-releases/` recalculados: tamaños/SHA-256 exactos; update con 117 entradas = manifiesto + 116 archivos (`version=1.0.3`, `format_version=1`, `app=doclenz`, `VERSION=1.0.3`), 116/116 SHA-256 y tamaños reales correctos, 0 prohibidos, 0 rutas fuera de whitelist, incluye `model_assets.py`, `.vbs`, `Detener-DocLenz.bat`, scripts actualizados y `frontend/dist` nuevo, 116/116 archivos idénticos al árbol de `HEAD 853a426`; instalador con 4 entradas exactas y payload idéntico byte a byte; `dist-releases/` ignorado por Git. Estáticos/focales verdes. La ejecución real completa del Gate E2E y la prueba en copia limpia corresponde al Tester concurrente; el Auditor revisó los cambios E2E concurrentes sin debilitamiento: `tests/e2e/test_imp23_clean_copy.py` (nuevo, no versionado) añade 2 pruebas reales de copia limpia (provisión OCR/embeddings + carga/search/Evals; sin modelos => 503/UI ES-EN); `tests/e2e/battery.py` actualiza `S108` a `1.0.3` y añade `S109` (versión viva 1.0.3 en login/Footer/Sistema ES-EN); `tests/e2e/test_imp20_production.py` actualiza versiones a `1.0.3`/`1.0.4` y amplía aserciones de README, whitelists, provisión y lanzador silencioso. Todos refuerzan garantías; no tocados por el Auditor. |

---

## 5. Verificación de paquetes y hashes

| Paquete (en `dist-releases/`, no versionado) | Tamaño (B) | SHA-256 recalculado | Entradas / contenido | Resultado |
|---|---:|---|---|---|
| `doclenz-update-v1.0.3.zip` | **1 047 504** | `96c0d69095e7e4a8465508ba9a014f23762ed064dcb0d3824c8865133f224ced` | 117 entradas = `manifest.json` + 116 archivos; `version=1.0.3`, `format_version=1`, `app=doclenz`; `VERSION`=`1.0.3`; 116/116 SHA-256 y tamaños correctos; 0 prohibidos; 0 fuera de whitelist; 116/116 idénticos a `HEAD 853a426` | **OK** |
| `doclenz-installer-v1.0.3.zip` | **1 045 768** | `d568dd692a1490ef49ace8b2096fb442730f0e77728f0268a4bfb539c1d63a16` | 4 entradas exactas (`Instalar-DocLenz.bat`, `scripts/install-doclenz.ps1`, `README-INSTALACION.txt`, `doclenz-update-v1.0.3.zip`); payload byte-idéntico; scripts/README idénticos a `tools/dist` | **OK** |

Comprobaciones adicionales de paquete:
- `manifest.json` con `files` de 116 entradas; conjunto listado == archivos reales del ZIP; sin `manifest.json` listado como archivo.
- Sin `Generar-Release.bat`, `install-doclenz.ps1` en el update, `data/`, `.env`, `docs/sdd/`, `tests/`, `reports/`, `temporary/`, `.agents/`, `.pi/` ni `.db`/`.sqlite`.
- Incluidos: `backend/app/adapters/embeddings/model_assets.py`, `tools/dist/Iniciar-DocLenz.vbs`, `tools/dist/Detener-DocLenz.bat`, `tools/dist/Iniciar-DocLenz.bat`, `tools/dist/apply-update.ps1`, `frontend/dist` nuevo (bundle con marcador `1.0.3` y mensaje OCR ES; sin `DocLenz v1.0.2`).
- `git ls-files dist-releases` vacío; `.gitignore:33 dist-releases/` cubre ambos ZIP.

---

## 6. Estáticos, pruebas focales, higiene y teardown

| Verificación | Resultado | Evidencia |
|---|---|---|
| `ruff check .` (backend) | All checks passed! (exit 0) | `IMP23-auditor-static-hygiene.txt` |
| `mypy --strict` (backend) | Success: 0 issues en 95 archivos (exit 0) | `IMP23-auditor-static-hygiene.txt` |
| `uv lock --check` | Resolved 76 packages (exit 0) | `IMP23-auditor-static-hygiene.txt` |
| `uv audit` | 0 vulnerabilidades conocidas (75 packages) | `IMP23-auditor-static-hygiene.txt` |
| `tsc --noEmit` / `eslint src` | exit 0 / exit 0 | `IMP23-auditor-static-hygiene.txt` |
| `vite build` (salida aislada) | exit 0; mismos hashes de bundle (`index-b2poRblz.js`, `index-DJFIb4Kq.css`) | `IMP23-auditor-static-hygiene.txt` |
| `pnpm audit` | No known vulnerabilities found (exit 0) | `IMP23-auditor-static-hygiene.txt` |
| `export-contracts.py --check` | Contratos sincronizados, hashes válidos; 0 drift | `IMP23-auditor-static-hygiene.txt` |
| `test_contract_guard.py` | 4 passed (guardia 4/4, 49 `operationId`) | `IMP23-auditor-static-hygiene.txt` |
| Parser PowerShell + `Invoke-Expression` | 2 `PARSE_OK`; 0 `Invoke-Expression` | `IMP23-auditor-static-hygiene.txt` |
| Pruebas focales backend | 23 unit + 8 integración ingesta + 3 búsqueda/Evals passed; 0 failed | `IMP23-auditor-focal-tests.txt` |
| Pruebas focales frontend IMP23 | 4 archivos, 20/20 passed | `IMP23-auditor-focal-tests.txt` |
| `check-hygiene.py` | **0 findings (P4=0, no secrets or prohibited indexed files)** | `IMP23-auditor-static-hygiene.txt` |
| `Test-Path temporary` | `False` (ausente; no recreado) | `IMP23-auditor-static-hygiene.txt` |
| `tests/.tmp` | Sin restos propios del Auditor; gestionado por Tester concurrente (`backend-canonical.log`) | `IMP23-auditor-static-hygiene.txt` |
| `tests/e2e/` | 0 cambios versionados en `d8892c9..HEAD`; Tester concurrente actualizó en árbol `tests/e2e/battery.py` (`S108` a `1.0.3` + nuevo `S109` de versión viva login/Footer/Sistema ES-EN), `tests/e2e/test_imp20_production.py` (versiones `1.0.3`/`1.0.4` + más aserciones de README/whitelist/provisión/lanzador) y añadió `tests/e2e/test_imp23_clean_copy.py` (copia limpia CA-05 y sin modelos CA-02); revisados: refuerzan garantías sin debilitar, no tocados; `check-hygiene` 0 tras normalización del Tester | `IMP23-auditor-static-hygiene.txt` |
| Git / remoto / push | `HEAD 853a426`; `git remote -v` vacío; sin commit ni push del Auditor; `dist-releases/` ignorado | `IMP23-auditor-static-hygiene.txt` |

**Calidad de pruebas revisadas:** las pruebas nuevas de T01/T02 cubren `503` en todos los puntos, stream NDJSON, degradación léxica, `503` de Evals sin persistencia, provisión/idempotencia/offline de embeddings, whitelists sincronizadas, rechazo real de rutas en PowerShell, parser PS, versión y UI ES/EN (20 pruebas). Las pruebas existentes actualizadas no se debilitaron: solo bumps de versión `1.0.3` y la prueba real Windows `managed 1.0.2→1.0.3` amplió aserciones (cierre silencioso `MainWindowHandle=0`, log, `.env` preservado + clave añadida, accesos migrados, datos intactos, staging limpio).

---

## 7. Higiene, teardown, commit y push

- **P4 = 0:** `check-hygiene.py` = `0 findings (P4=0, no secrets or prohibited indexed files)` al cierre; este reporte y sus 4 evidencias no contienen rutas absolutas del host, secretos, credenciales ni rutas API con `/` inicial.
- **Privacidad:** no se imprimieron valores de `.env`, tokens, contraseñas ni hashes de credenciales; las pruebas focales usan datos sintéticos.
- **Confinamiento:** `<CLEAN_INSTALL_ROOT>` no leído/escrito/ejecutado; sin scratch en `%TEMP%`; `temporary/` ausente y no recreado; temporales propios del Auditor bajo `tests/.tmp` eliminados; `tests/.tmp` conserva solo el log del Tester concurrente. Sin listeners ni procesos de prueba abiertos por el Auditor.
- **Estado Git:** `HEAD` permanece en `853a426`; sin commit ni `git push`; sin remoto configurado (`G-12` cerrado). Archivos no versionados o modificados en árbol ajenos al Auditor (Tester concurrente): `.pi/`, `reports/implementation/IMP23/evidence/IMP23-T03-release-verification.txt`, `tests/e2e/test_imp23_clean_copy.py` (nuevo) y cambios E2E en `tests/e2e/battery.py` y `tests/e2e/test_imp20_production.py`. Solo son propios del Auditor este reporte y las 4 evidencias `IMP23-auditor-*`.
- **Límite declarado:** el Auditor no reejecutó el Gate E2E completo ni las pruebas reales Windows (los ejecuta el Tester concurrente); revisó su código, sus evidencias y la consistencia de los paquetes. El dictamen funcional final `PASSED` corresponde al Tester.

---

## 8. Firma

- Auditor independiente (`IMP23-T03`): OpenCode Harness · `2026-12-17`
- Base: `HEAD 853a426` · Dictamen: **`READY_WITH_CONCERNS`** (0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM`; `L01`–`L02` LOW e `I01`–`I03` INFO, `DEFER`, sin `G-10`).
