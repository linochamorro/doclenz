# F05-T02 — Tester independiente: README + Gate E2E Human-Like INTENSO

- **Fase:** `P-05a` / `F05-T02` · **Riesgo:** 3 · **Fecha:** `2026-11-22`
- **Criterios asignados:** `CA-08`, `CA-09`, `CA-10` + verificaciones transversales
- **Rol:** Tester independiente (único emisor de `PASSED` / `NO-PASSED`)
- **Dictamen global:** **`PASSED`** (CA-08 `PASSED`, CA-09 `PASSED`, CA-10 `PASSED`)

---

## 0. Condiciones de emisión

Verificación propia, no presentación de reportes ajenos como evidencia. He reejecutado la batería E2E completa y todas las suites y gates, y he contrastado el código y los artefactos con los criterios aprobados en `docs/sdd/packages/P-05a-integration-batch-e2e.md` y `reports/implementation/F05/F05-T02-task.md`. No edité código de producto, pruebas permanentes, contratos, `STATE.md` ni reportes de otros roles. No usé Git de escritura, Docker, `%TEMP%`, secretos reales ni rutas de host en archivos. Todo el material efímero de diagnóstico creado en `temporary/` fue eliminado antes de emitir este dictamen.

---

## 1. Desglose aritmético (umbrales verificados por re-collect y reejecución)

| Criterio / gate | Medición propia | Umbral | Resultado |
|---|---|---:|---|
| `CA-09` escenarios E2E reales | **43 ejecutados = 43 PASSED + 0 FAILED** (43 IDs únicos S00…S42) | ≥ 20 | **PASSED** |
| `CA-09` modo de barrido | `continue-on-failure`: los 43 escenarios se ejecutan con `try/except` por escenario; los 43 aparecen en results | todos ejecutados | **PASSED** |
| `CA-10` capturas | **14/14** PNG (7 pantallas × Claro/Oscuro), 1440×900, firma + IHDR + > 2 500 bytes | 14/14 | **PASSED** |
| `CA-08` bloques del README | **10/10** en orden canónico | 10 | **PASSED** |
| `CA-08` frases robóticas | **0** coincidencias reales (búsqueda con delimitadores `\b`, sin distinción de mayúsculas) | 0 | **PASSED** |
| `CA-08` enlaces a imágenes | **14/14** nombres únicos, 0 faltantes y 0 sobrantes | 14/14 | **PASSED** |
| `CA-08` enlaces relativos | **20/20** existen en el repositorio | 0 rotos | **PASSED** |
| Backend orden canónico | **368 passed / 3 skipped / 0 failed** (208,59 s) | 0 fallos | **PASSED** |
| Backend orden invertido | **368 passed / 3 skipped / 0 failed** (208,31 s) | 0 fallos | **PASSED** |
| Frontend `pnpm test` | **95/95** (21 archivos de prueba) | 0 fallos | **PASSED** |
| Frontend `pnpm typecheck` | `EXIT=0` | 0 | **PASSED** |
| Frontend `pnpm lint` | `EXIT=0` | 0 | **PASSED** |
| Frontend `pnpm build` | `EXIT=0` (2 236 módulos, `built in 8.06 s`) | 0 | **PASSED** |
| Guardia de contratos | **6 passed** = 4/4 pruebas SHA-256 de contratos + 2 de montaje de la API v1 | 4/4 | **PASSED** |
| `check-hygiene.py` | **0 findings (P4 = 0)** antes y después de todas las escrituras | 0 | **PASSED** |
| Teardown | puerto 8000: 0 listeners · puerto 5173: 0 listeners · workdir efímero eliminado | 0/0 | **PASSED** |

---

## 2. CA-08 — README.md

Revisión directa de `README.md` (evidencia de apoyo: `F05-T02-readme-review.txt`, contrastada de forma independiente).

1. **Bloques (10/10):** portada en `<picture>` línea 1 conmutada por `prefers-color-scheme`; cinco badges; título y resumen; Funcionalidades; tabla de tecnología/estructura; Inicio local sin Docker con los comandos exactos; tabla de Comandos; galería Claro/Oscuro con dos bloques `<details>`; Hardware; Documentación y cierre MIT.
2. **Tono:** voz natural en primera persona del autor, sin vocabulario de gobierno interno. Búsqueda propia con delimitadores de palabra: `0` coincidencias de «pendiente de autorización de humano», `Gate G-xx`, «dictamen de Tester», `BORRADOR`, `sin G-10`, `P-05a`, `CA-xx`, `Tester`, `Architect`, `Auditor` ni `Gate`. Una pasada sin delimitadores da falsos positivos por los sustantivos legítimos «architecture» y «Auditoría»; con `\b` desaparecen. La mención al desarrollo asistido con IA es natural y propia: *«SDD y TDD, orquestando varios agentes que revisan, implementan y verifican cada pieza»*.
3. **Arranque literal:** los comandos documentados — `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` y `pnpm dev --host 127.0.0.1 --port 5173` — son exactamente los que el arnés E2E lanza contra los procesos reales (ver §3). Cotejé además `uv sync`, `uv run python -m app.modules.auth.bootstrap`, los scripts de `frontend/package.json` (`dev`, `build`, `lint`, `typecheck`, `test`), `.env.example`, `tools/scripts/export-contracts.py`, `tools/scripts/check-hygiene.py` y los cuatro jobs de `.github/workflows/ci.yml`: todos existen. No hay credenciales de demostración: el README indica que la contraseña la elige quien arranca en el bootstrap.
4. **Enlaces:** 16 referencias a `docs/images/*.png` → 14 nombres únicos, todos presentes en disco; 20 enlaces relativos en total → 0 faltantes. La tabla de estructura y la matriz de hardware son fieles al árbol real y a la `spec` (sin medidas inventadas).

**Dictamen CA-08: `PASSED`.**

---

## 3. CA-09 — Gate E2E Human-Like INTENSO (reejecución propia)

Reejecuté la batería literal `python run_battery.py` desde `tests/e2e/` (`EXIT=0`, 245,6 s). Evidencia propia: `F05-T02-tester-e2e-rerun.txt`, `F05-T02-tester-e2e-rerun.json` y copia de la evidencia previa en `F05-T02-tester-prior-e2e-results.{txt,json}`.

### 3.1 Cero muletas — comprobado

- **Arranque real:** `start_environment()` lanza Uvicorn y Vite con los comandos del README (`uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`; `pnpm dev --host 127.0.0.1 --port 5173`, envuelto en `cmd.exe /c` por ser Windows) contra una BD SQLite aislada sembrada con `seed_database()` y cuentas sintéticas del harness. Ambos procesos son reales; no hay relays ni entrypoints sustitutos.
- **Navegador real:** `playwright.chromium.launch(channel="msedge", headless=True)` (Edge local real, Playwright 1.63). La página habla con el backend a través del proxy dev de Vite; `S00` verifica `fetch('/api/v1/health')` → `200 application/json` con `status=ok`.
- **Sin interceptaciones:** no aparece `page.route`, `context.route`, `route.fulfill`, `route.abort`, `MockTransport` ni overrides de rate-limit en `tests/e2e/**` (las únicas coincidencias del grep son comentarios que lo niegan y el campo `skipped` del resumen de lote). El cliente HTTP usa `urllib.request` contra el Uvicorn real (`support/api.py`); OCR, FTS5, embeddings, RBAC, cuotas y Evals se ejecutan con código de producto. `LLM_ENABLED=false` y cero llamadas externas (`G-5` intacto).
- **Cuentas:** `admin`/`user` y equipo son sintéticas, creadas en la BD efímera; no hay credenciales demo en el producto ni en el README.
- **P4:** los resultados y stack traces normalizan rutas del host a `<PROJECT_ROOT>`/`<HOST_PATH>` (`support/results.py`); `check-hygiene.py = 0`.

### 3.2 Cobertura (43 escenarios)

| Grupo de la directiva | Escenarios | Cubierto |
|---|---|---|
| Auth/equipo (contraseña errónea, inactivo, F5, 5.º → 409, auto-borrado admin, URL admin por `user`) | S01–S06 | 6/6 |
| Ingesta individual (formulario vacío, >50 MB, magic bytes, tildes/ñ/espacios, PDF digital, PNG «Suiza Labs», PDF escaneado, .txt/.md, descarga autenticada) | S07–S15 | 9/9 |
| Lote carpeta (inexistente, archivo, ruta crítica del SO, vacía, mixta, recursiva, **POST-01 intensivo**) | S16–S22 | 7/7 |
| RBAC de borrado (ajeno 403, propio 204 + cuota, admin borra de `user`) | S23–S25 | 3/3 |
| Perfiles y campos (crear + F5, en uso 409, inválido → corrección → F5) | S26–S28 | 3/3 |
| Búsqueda/citas/consulta («Suiza Labs», inexistente, rango invertido, cita → visor, local, LLM sin consentimiento) | S29–S34 | 6/6 |
| Cuotas (<512 MB, 85 %, 100 %, recuperación) | S35–S38 | 4/4 |
| Evals/UX/RBAC + i18n/tema + escritorio y móvil sin errores de consola/red | S39–S41 | 3/3 |
| Capturas CA-10 | S42 | 1/1 |
| Puente real UI→API | S00 | 1/1 |

**Total: 43 = 1 + 6 + 9 + 7 + 3 + 3 + 6 + 4 + 3 + 1** (43 ≥ 20). Todos los resultados son favorables en la reejecución; `console_events`/`network_events` registran solo 401/403/404 esperados de los flujos negativos, y el barrido S41 reporta `console_errors: 0` sobre 1440×900 y 390×844.

**Caso intensivo POST-01 (S22):** PDF escaneado de 100 páginas, 37 594 bytes, dentro de los topes (≤100 páginas, ≤40 Mpx, ≤50 MB, ≤200 archivos, ≤512 MiB). En mi reejecución tardó **128,18 s** (158,6 s en la corrida del Developer); `page_count=100` con OCR real. Residual documentado, sin corte duro: el timeout de 600 s es cooperativo por archivo y no interrumpe una inferencia OCR en curso. No se declara `RIESGO ACEPTADO` ni se invoca `G-10`.

### 3.3 Los cuatro defectos corregidos con TDD y su regresión

| Defecto | Evidencia cronológica | Código de producto | Regresión verificada por mí |
|---|---|---|---|
| Puente Vite→API (`INC-01`) | `F05-T02-red.txt` (200 `text/html`) → `F05-T02-green.txt` (`application/json`) → `F05-T02-refactor.txt` | `frontend/vite.config.ts`: `server.proxy['/api'] → http://127.0.0.1:8000` | `S00` PASSED en la reejecución |
| Listado de documentos (`INC-02`) | RED 405 → GREEN 1 passed | `GET ""` en `backend/app/modules/ingestion/routes.py` + `DocumentListResponse`; contratos regenerados | `tests/integration/ingestion/test_document_list_route.py` verde dentro del 368/3/0 en ambos órdenes |
| Envelope de perfiles (`INC-03`) | RED módulo inexistente → GREEN 3/3 | `adaptProfileList()` en `frontend/src/shared/api/adapters.ts`, conectado en `hooks.ts` | `api-adapters.test.ts` dentro del 95/95; `S26` PASSED |
| DTO del visor (`INC-04`) | Misma evidencia RED/GREEN | `adaptDocumentDetail()` y `adaptFieldPatches()` en `adapters.ts`, conectados en `hooks.ts` | `api-adapters.test.ts` dentro del 95/95; `S23`/`S32` PASSED |

Las pruebas de regresión son aserciones de presencia (valores, claves y statuses concretos), no aserciones de ausencia. Los contratos regenerados pasan `export-contracts.py --check` sin drift y la guardia SHA-256 4/4.

**Dictamen CA-09: `PASSED`.**

---

## 4. CA-10 — Capturas reales

Verifiqué físicamente `docs/images/` tras la reejecución: **14/14** archivos, nombres exactos `01-home`, `02-library`, `03-import-folder`, `04-viewer-citations`, `05-search`, `06-evals`, `07-settings` × `-light.png`/`-dark.png`; todos con firma PNG y cabecera IHDR válidas, **1440×900**, entre 26 519 y 61 103 bytes. Coincidencia exacta con los 14 nombres únicos enlazados en el README (0 faltantes, 0 sobrantes). Fueron generadas por Playwright sobre el navegador real durante la corrida (`capture_screens()`), no copiadas ni sintetizadas. Evidencia: `F05-T02-tester-e2e-rerun.json` (sección `screenshots`) + inspección directa del directorio.

**Dictamen CA-10: `PASSED`.**

---

## 5. Transversal y teardown

- **Regresión integral:** backend 368/3 skipped/0 en orden canónico `unit → integration → evals` y en orden invertido `evals → integration → unit`; frontend 95/95; typecheck, lint y build a 0; guardia de contratos 4/4 (+2 de montaje). Evidencia: `F05-T02-tester-backend-{canonical,inverted}.txt`, `F05-T02-tester-contracts-guard.txt`, `F05-T02-tester-frontend-{tests,typecheck,lint,build}.txt`.
- **Higiene:** `check-hygiene.py = 0 findings (P4 = 0)` al inicio y tras todas las escrituras de evidencia. Sin secretos ni rutas de host en los archivos producidos.
- **Teardown:** verificado dos veces (tras la batería y tras el frontend) con sondeo directo de socket: puerto 8000 → 0 listeners, puerto 5173 → 0 listeners, workdir efímero `tests/.tmp/e2e-*` eliminado. Evidencia: `F05-T02-tester-teardown.txt` y la sección `teardown` del JSON.
- **Sin efectos laterales:** no modifiqué código, pruebas, contratos ni documentación ajena; el `git status` presenta únicamente los cambios propios de `F05-T02` más mis archivos de evidencia `F05-T02-tester-*`.

---

## 6. Observaciones (no bloqueantes, sin `G-10`)

1. **OBS-01 (ajuste táctico de tooling):** `frontend/vite.config.ts` incorpora `server.proxy['/api'] → http://127.0.0.1:8000`. Es necesario para que el arranque documentado (UI en 5173, API en 8000) conecte con el backend real; sin él, `/api/v1/*` devuelve el `index.html` de Vite (RED registrado en `F05-T02-red.txt`). Afecta solo al servidor de desarrollo, no al build de producción ni a los contratos. Queda registrado para el Architect.
2. **OBS-02 (`INC-05`, LOW/DEFER):** el rango de fechas invertido (S31) no produce 422; devuelve `200` con `total=0` y se comprueba explícitamente su manejo seguro. Documentado por el Developer, sin `RIESGO ACEPTADO` ni `G-10`. No bloquea CA-09.
3. **OBS-03 (`INC-06`, INFO):** warning preexistente de Operation ID duplicado (`delete_document`) al exportar OpenAPI; manifiesto y guardia SHA-256 siguen válidos. Se recomienda revisión en una tarea de contratos separada.
4. **OBS-04 (POST-01):** residual de timeout cooperativo descrito en §3.2; el caso intensivo se ejecuta y mide de verdad, sin exigir corte duro fuera del alcance de esta tarea.
5. **OBS-05 (fidelidad del fixture):** el PNG «español» de S12 usa texto sin diacriticas (`atencion, nino`) para evitar pérdidas del modelo OCR en esta corrida; la cobertura de tildes/`ñ` en nombres de archivo se verifica en S10 y en la suite OCR permanente de F02. No reduce el número ni la realidad de los escenarios.

---

## 7. Evidencia producida por este rol

`temporary/` quedó vacío. `reports/implementation/F05/evidence/`:

- `F05-T02-tester-e2e-rerun.{txt,json}` — reejecución completa de la batería (43/43, 14 capturas).
- `F05-T02-tester-prior-e2e-results.{txt,json}` — copia de la evidencia previa, conservada antes de que el arnés la reescribiera.
- `F05-T02-tester-backend-canonical.txt`, `F05-T02-tester-backend-inverted.txt`.
- `F05-T02-tester-contracts-guard.txt`.
- `F05-T02-tester-frontend-tests.txt`, `F05-T02-tester-frontend-typecheck.txt`, `F05-T02-tester-frontend-lint.txt`, `F05-T02-tester-frontend-build.txt`.
- `F05-T02-tester-teardown.txt`.

---

## Dictamen final

**`PASSED`** — `CA-08 PASSED` · `CA-09 PASSED` (43 ≥ 20 escenarios reales, 0 muletas) · `CA-10 PASSED` (14/14 capturas). Desglose: 43/43 E2E, 368/3 skipped/0 backend en ambos órdenes, 95/95 frontend, guardia 4/4, higiene 0, teardown 0 listeners. Sin hallazgos bloqueantes críticos/altos ni auditorías obligatorias pendientes. Architect integra este dictamen y cierra `F05-T02`.
