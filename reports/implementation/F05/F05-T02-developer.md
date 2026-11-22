# F05-T02 — Developer: README + Gate E2E Human-Like INTENSO

- **Fase:** `P-05a` / `F05-T02` · **Riesgo:** 3 · **Estado:** `DONE`
- **Criterios:** `CA-08` (README, a cargo del Designer), `CA-09` (Gate E2E), `CA-10` (capturas)
- **Fecha:** `2026-11-22` · **Harness real:** Edge (`msedge`, `headless=True`), Playwright 1.63.0
- **Arranque:** literal de los comandos documentados — `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` y `pnpm dev --host 127.0.0.1 --port 5173`, contra SQLite aislado en `tests/.tmp/`.

---

## 1. Resultado ejecutivo

| Criterio | Desglose aritmético | Resultado |
|---|---|---|
| `CA-09` | **43 = 43 ejecutados ≥ 20**; 43 con resultado favorable, 0 desfavorables; modo `continue-on-failure` (se ejecutaron todos) | Cubierto |
| `CA-10` | **14 = 7 pantallas × 2 temas (Claro/Oscuro) = 14 capturas reales verificadas** | Cubierto |
| TDD | RED → GREEN → REFACTOR para 3 defectos reales; evidencia `F05-T02-{red,green,refactor}.txt` | Cubierto |
| Regresión | backend **368 passed / 3 skipped / 0 failed**; frontend **95/95**; contract guard **4/4**; typecheck, lint, build y hygiene **0** | Cubierto |
| Teardown | puerto `8000`: 0 listeners · puerto `5173`: 0 listeners · workdir efímero eliminado | Cubierto |

Evidencia: `reports/implementation/F05/evidence/F05-T02-e2e-results.{json,txt}`, `F05-T02-e2e-console.txt`, `F05-T02-{red,green,refactor}.txt` y `F05-T02-benchmark-input.json`.

---

## 2. Escenarios (CA-09)

Todos los escenarios usan el backend y el frontend reales. Las cuentas `admin`/`user` y las de equipo son **sintéticas del harness**, nunca credenciales de producto.

| ID | Escenario | Resultado | s |
|---|---|---|---:|
| S00 | Puente real UI (5173) → API (8000) sin proxy falso | PASSED | 2.2 |
| S01 | Contraseña errónea: error visible en la UI y 401 real | PASSED | 1.6 |
| S02 | Usuario inactivo no puede iniciar sesión | PASSED | 0.2 |
| S03 | F5 con sesión activa mantiene la autenticación | PASSED | 1.8 |
| S04 | Tope de equipo: el quinto usuario recibe 409 | PASSED | 2.1 |
| S05 | Auto-eliminación del único admin bloqueada (409) | PASSED | 1.6 |
| S06 | URL de administración accedida por user: bloqueada y solo lectura | PASSED | 2.9 |
| S07 | Formulario vacío / sin perfil: error claro y sin subida | PASSED | 2.1 |
| S08 | Archivo > 50 MB rechazado por tamaño real (50 000 100 bytes → 413) | PASSED | 2.2 |
| S09 | Falsificación de magic bytes: .txt renombrado a .pdf (415) | PASSED | 0.0 |
| S10 | Nombre con tildes, ñ y espacios se conserva de forma segura | PASSED | 0.6 |
| S11 | PDF digital: texto extraído y paginado | PASSED | 0.1 |
| S12 | PNG español «Suiza Labs: atención, niño y factura» con OCR real | PASSED | 3.7 |
| S13 | PDF escaneado: OCR por página sin capa de texto | PASSED | 0.2 |
| S14 | Ingesta de .txt y .md reales | PASSED | 0.1 |
| S15 | Descarga autenticada: bytes idénticos, `Content-Disposition` y 401 anónimo | PASSED | 0.0 |
| S16 | Lote: carpeta inexistente → 422 `FOLDER_NOT_FOUND` | PASSED | 0.0 |
| S17 | Lote: archivo en vez de carpeta → 422 `NOT_A_DIRECTORY` | PASSED | 0.0 |
| S18 | Lote: ruta crítica del SO → 403 `PROTECTED_PATH` | PASSED | 0.0 |
| S19 | Lote: carpeta vacía → resumen sin elementos | PASSED | 0.0 |
| S20 | Lote mixto: 2 imported / 1 skipped / 2 failed, sin rutas filtradas | PASSED | 0.2 |
| S21 | Lote recursivo: `recursive=true` (2) vs `false` (1) | PASSED | 0.3 |
| S22 | **POST-01:** PDF escaneado intensivo de 100 páginas dentro de topes | PASSED | 158.6 |
| S23 | user no borra documento ajeno: botón oculto + API 403 | PASSED | 2.4 |
| S24 | user borra su propio documento: 204 y libera cuota | PASSED | 0.1 |
| S25 | admin borra documento de user: 204 | PASSED | 0.1 |
| S26 | admin crea perfil y persiste tras F5 | PASSED | 1.8 |
| S27 | Borrar perfil en uso → 409 `PROFILE_IN_USE` | PASSED | 0.1 |
| S28 | Campos inválidos → 422 → corrección → persistencia tras F5 | PASSED | 1.9 |
| S29 | Búsqueda de la frase exacta «Suiza Labs» con cita | PASSED | 3.9 |
| S30 | Término inexistente: estado vacío sin errores | PASSED | 2.2 |
| S31 | Rango de fechas invertido: respuesta segura (0 resultados) | PASSED | 0.0 |
| S32 | Clic en cita abre el visor en página/fragmento | PASSED | 4.8 |
| S33 | Consulta local determinista con citas verificadas | PASSED | 0.0 |
| S34 | LLM sin consentimiento bloqueado (`LLM_DISABLED`) y vuelta a local | PASSED | 0.0 |
| S35 | Cuota por debajo de 512 MB rechazada | PASSED | 0.0 |
| S36 | Alerta al 85 % de la cuota (ratio 0.88) | PASSED | 3.4 |
| S37 | Bloqueo al 100 % de la cuota → 413 `STORAGE_QUOTA_EXCEEDED` | PASSED | 5.1 |
| S38 | Recuperación tras borrar: vuelve a aceptar documentos | PASSED | 0.3 |
| S39 | Evals: user solo lectura (403) vs admin ejecuta corrida real | PASSED | 8.3 |
| S40 | ES/EN y Claro/Oscuro persistentes tras F5 | PASSED | 1.7 |
| S41 | Escritorio 1440×900 y móvil 390×844: 0 errores de consola/red | PASSED | 9.7 |
| S42 | CA-10: 14 capturas reales legibles Claro/Oscuro | PASSED | 26.0 |

### Seguimiento POST-01 del Auditor

El caso intensivo (S22) subcló un PDF escaneado de **100 páginas** con magic bytes válidos, dentro de los topes verificados (≤100 páginas, ≤40 Mpx por imagen, ≤50 MB por archivo, ≤200 archivos, ≤512 MiB por lote). La corrida tardó **158,6 s** y devolvió `page_count=100` con OCR real. **Residual documentado, sin exigir corte duro:** el timeout de 600 s del lote es cooperativo por archivo y no interrumpe una inferencia OCR ya en curso; atacarlo implicaría tocar `OcrPort`/F02 o un trabajador con `kill`, fuera del alcance de esta tarea. No se declara `RIESGO ACEPTADO` ni se invoca `G-10`.

### POST-02 del Auditor

El resumen de lote (S20) se comprobó sin rutas ni textos de excepción: solo `name` saneado y razones estables i18n. Sin filtrado de host paths.

---

## 3. Capturas reales (CA-10)

Generadas durante la corrida real en `docs/images/`, 1440×900, verificadas por firma PNG + cabecera IHDR + tamaño mínimo + inspección visual.

| Archivo | Bytes | Dimensiones | Flujo visible |
|---|---:|---|---|
| `01-home-light.png` | 29 316 | 1440×900 | portada |
| `01-home-dark.png` | 29 733 | 1440×900 | portada |
| `02-library-light.png` | 60 445 | 1440×900 | biblioteca + cuota |
| `02-library-dark.png` | 61 103 | 1440×900 | biblioteca + cuota |
| `03-import-folder-light.png` | 26 519 | 1440×900 | modal «Importar carpeta» |
| `03-import-folder-dark.png` | 26 885 | 1440×900 | modal «Importar carpeta» |
| `04-viewer-citations-light.png` | 44 446 | 1440×900 | visor con fragmentos «Suiza Labs» |
| `04-viewer-citations-dark.png` | 44 797 | 1440×900 | visor con fragmentos «Suiza Labs» |
| `05-search-light.png` | 50 573 | 1440×900 | resultados con cita |
| `05-search-dark.png` | 51 453 | 1440×900 | resultados con cita |
| `06-evals-light.png` | 52 513 | 1440×900 | panel de Evals |
| `06-evals-dark.png` | 52 864 | 1440×900 | panel de Evals |
| `07-settings-light.png` | 55 949 | 1440×900 | configuración |
| `07-settings-dark.png` | 56 305 | 1440×900 | configuración |

**Nota para el Designer / Architect:** `README.md` es de su propiedad; las 14 rutas relativas `docs/images/*.png` están listas para enlazarse en la galería agrupada Claro/Oscuro (CA-08/CA-10).

---

## 4. Incidencias encontradas (7 campos cada una)

### INC-01 — Vite.no sirve el bridge `/api` en el arranque documentado

1. **ID / título:** `INC-01` · puente UI→API roto en desarrollo.
2. **Severidad:** `HIGH` (bloqueante para cualquier flujo UI).
3. **Síntoma / evidencia:** `fetch('/api/v1/health')` desde el origen `5173` devolvió `200 text/html` (index.html de Vite); RED en `F05-T02-red.txt`.
4. **Causa raíz:** `frontend/vite.config.ts` no declaraba `server.proxy`; el cliente usa `API_BASE="/api/v1"` relativo.
5. **Corrección:** añadido `server.proxy['/api'] → http://127.0.0.1:8000` (solo dev). Único archivo visual tocado inicialmente, con autorización expresa del Architect.
6. **Verificación:** GREEN en `F05-T02-green.txt`; `application/json` con `status=ok`; escenario S00 y toda la batería.
7. **Estado / alcance:** `RESUELTO`. Sin servidores alternos ni entrypoints sustitutos.

### INC-02 — Falta `GET /api/v1/documents` (405 en Biblioteca)

1. **ID / título:** `INC-02` · listado paginado ausente.
2. **Severidad:** `HIGH` (Library no cargaba; errores 405 en consola, S41).
3. **Síntoma / evidencia:** `GET /api/v1/documents?page=1&page_size=10` → `405 Method Not Allowed`; prueba permanente en RED.
4. **Causa raíz:** el router de ingesta registraba POST/GET por id/DELETE pero no el listado que consume `useDocuments`.
5. **Corrección:** `GET ""` en `ingestion/routes.py` con `DocumentListResponse` (items/total/page/page_size), filtro `profile_id` y paginación; esquemas `DocumentSummaryResponse`/`DocumentListResponse`; contratos regenerados.
6. **Verificación:** prueba `tests/integration/ingestion/test_document_list_route.py` en GREEN; S20/S23/S41; `export-contracts.py --check` sin drift; guardia 4/4.
7. **Estado / alcance:** `RESUELTO` con autorización TDD del Architect.

### INC-03 — Perfiles devueltos como lista, la UI esperaba `{items}`

1. **ID / título:** `INC-03` · envelope de `/profiles` desalineado.
2. **Severidad:** `MEDIUM` (Perfiles y selector de la Biblioteca vacíos).
3. **Síntoma / evidencia:** `/profiles` devuelve array con `name_es`/`fields`; `useProfiles` leía `.items` y `ProfilesView` leía `name`/`rules`.
4. **Causa raíz:** DTO congelado de F04 nunca se adaptó a la respuesta real de F02/F05.
5. **Corrección:** `adaptProfileList()` en `frontend/src/shared/api/adapters.ts`, conectado en `hooks.ts`; perfiles en la UI tras F5 (S26).
6. **Verificación:** `tests/frontend/api-adapters.test.ts` (3 pruebas) en GREEN; capturas `02-*` y `03-*` con el perfil visible.
7. **Estado / alcance:** `RESUELTO` con autorización TDD del Architect.

### INC-04 — `DocumentView` revienta y deja el visor en blanco

1. **ID / título:** `INC-04` · DTO del visor desalineado.
2. **Severidad:** `HIGH` (pantalla en blanco al abrir cualquier documento).
3. **Síntoma / evidencia:** `PAGEERROR Cannot read properties of undefined (reading 'split')`; captura `04-viewer-citations-*.png` totalmente en blanco antes del arreglo.
4. **Causa raíz:** la UI leía `page.text`, `field.name` y `field.value`; la API devuelve `extracted_text`, `key` y `extracted_value`/`corrected_value`. Además el PATCH enviaba `{name,value}` donde el backend exige `{key,corrected_value}`.
5. **Corrección:** `adaptDocumentDetail()` y `adaptFieldPatches()` en `adapters.ts`, conectados en `useDocument`/`useUpdateDocumentFields`.
6. **Verificación:** prueba frontend en GREEN; S23/S32; capturas del visor con fragmentos «Suiza Labs» y campos editables.
7. **Estado / alcance:** `RESUELTO` con autorización TDD del Architect.

### INC-05 — Rango de fechas invertido sin validación explícita

1. **ID / título:** `INC-05` · `date_from > date_to` no produce 422.
2. **Severidad:** `LOW` / `DEFER`.
3. **Síntoma / evidencia:** S31 devuelve `200` con `total=0` en lugar de un error de validación.
4. **Causa raíz:** `build_filters()` valida formato ISO pero no la relación entre fechas; `apply_filters` descarta naturalmente todos los documentos.
5. **Corrección:** no aplicada: el comportamiento es seguro (sin excepción ni filtrado indebido) y cambiar el contrato de `/search` excede esta tarea.
6. **Verificación:** S31 comprueba explícitamente el manejo seguro y registra `handling`.
7. **Estado / alcance:** `ABIERTO (LOW/DEFER)`, sin `G-10`, sin `RIESGO ACEPTADO`.

### INC-06 — Operation ID duplicado en OpenAPI (preexistente)

1. **ID / título:** `INC-06` · warning de `delete_document` duplicado.
2. **Severidad:** `INFO`.
3. **Síntoma / evidencia:** `UserWarning: Duplicate Operation ID delete_document_api_v1_documents__document_id__delete` al exportar contratos.
4. **Causa raíz:** dos routers registran `DELETE /documents/{id}`; el manifiesto y la guardia SHA-256 siguen válidos.
5. **Corrección:** no aplicada: es preexistente a F05-T02 y no altera el contrato publicado ni la ejecución.
6. **Verificación:** `export-contracts.py --check` sin drift; guardia 4/4; regresión backend en verde.
7. **Estado / alcance:** `INFO`, se recomienda revisión en una tarea de contratos separada.

---

## 5. Demostración de cero muletas

- **Sin interceptaciones:** no aparece `page.route` ni `context.route` en `tests/e2e/**`; el cliente HTTP (`support/api.py`) usa `urllib.request` contra el Uvicorn real y el navegador usa el proxy dev de Vite hacia el mismo backend.
- **Sin mocks ni overrides:** no se desactiva rate-limit ni se sustituye respuesta alguna; OCR, FTS5, embeddings, RBAC, cuotas y Evals se ejecutan con el código de producto. `LLM_ENABLED=false` y cero llamadas externas (`G-5` intacto).
- **Arranque literal:** los comandos son exactamente los del runbook/README; la BD se crea con el mismo DDL FTS5 que `tests/integration/ingestion/conftest.py` y se siembra con `hash_password()` + `seed_database()`.
- **Credenciales:** únicamente sintéticas, definidas en el harness; nunca en producto, reportes ni evidencias.
- **P4 = 0:** rutas normalizadas a `<PROJECT_ROOT>`/`<HOST_PATH>` en results y stack traces; `check-hygiene.py = 0` tras cada escritura de evidencia. Sin `%TEMP%`.
- **Sin Docker** (`G-7` intacto), sin Git push, sin `temporary/`, sin iniciar `F05-T03`.

---

## 6. Teardown y checks finales

- Procesos: ambos árboles terminados con `taskkill /T /F`.
- Puertos: `8000` → 0 listeners · `5173` → 0 listeners.
- Workdir efímero bajo `tests/.tmp/` eliminado.
- `check-hygiene.py`: **0 findings (P4 = 0)**.
- Regresión: backend **368/3 skipped/0**, frontend **95/95**, contract guard **4/4**, `tsc`/`eslint`/`build`/`export --check` en 0.

---

## 7. Handoff

Entregable listo para que el Architect cierre `F05-T02` y el Tester independiente valide `CA-09`/`CA-10`, con el README (CA-08) en manos del Designer. No se emite veredicto de fase desde este rol. Los archivos de producto tocados fueron estrictamente los necesarios para los tres defectos autorizados y sus pruebas/contratos asociados; el resto del ámbito exclusivo se respetó.
