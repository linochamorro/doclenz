# IMP17-T03 — Gate E2E Human-Like: Login compacto, modal ancho, visor sticky, «Ver todos» y fechas

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T03` · **Riesgo:** 3
- **Base:** `HEAD 08579df` (frontend `08579df` + backend `d2ca0a5`) · **Fecha:** `2026-12-10`
- **Alcance modificado:** exclusivamente `tests/e2e/` — 0 cambios en `backend/`, `frontend/`, contratos, dependencias, `STATE.md` ni `docs/sdd/tasks.md`
- **G-11 estricto:** `temporary/` no fue leído, modificado ni eliminado; todo el material efímero vive en el workdir de `tests/.tmp` que gestiona el runtime
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del Gate:** **CONFORME / PASSED — 99/99 nodos** · `0 pageerror` · `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP17/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP17-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks de API, `0` `page.route` funcional, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **619.99 s**; `99` nodos: **98 escenarios + `test_e2e_screenshots`**.
- Resultado: `99 passed, 0 failed` en `619.99 s (0:10:19)`.

## 2. `S92` — `CA-01/02` Login compacto — **PASSED** (`7.17 s`)

| Viewport | Tema | Columnas | Scroll vertical | Overflow X | Hero |
|---|---|---|---|---|---|
| 1440×900 | Claro / Oscuro | 2 (496/496) | **0** (`900/900`) | 0 | 290 px |
| 1366×768 | Claro / Oscuro | 2 (496/496) | **0** (`768/768`) | 0 | 261 px |
| 360×800 | Claro / Oscuro | 1 | Apilado normal | **0** | — |

- `split.centerX == main.centerX` en 1440/1366, centrado horizontal real dentro del área entre topbar y footer.
- Copy exacto ES: `COMPROBANTES SUNAT · BOLETAS Y FACTURAS` / `Organiza tus boletas y facturas en segundos.` / subtítulo con `—`; **sin** «buscables» ni viñetas (`login-hero-point` = 0).
- Copy exacto EN: `SUNAT RECEIPTS · INVOICES & SALES RECEIPTS` / `Organize your receipts and invoices in seconds.`; **sin** «searchable».
- Hero real con `naturalWidth > 0`, tarjeta «Iniciar sesión» intacta y 0 imágenes rotas.
- Capturas: `IMP17-T03-e2e-login-{1440x900,1366x768}-{light,dark}.png` y `IMP17-T03-e2e-login-360-{light,dark}.png`.

## 3. `S93` — `CA-03` Modal «Importar carpeta» — **PASSED** (`8.58 s`)

- 1440×900 y 1366×768: ancho **680 px**, alto 401 px vacío / 507 px con carpeta, `scrollHeight == clientHeight` en ambos estados ⇒ **sin scroll interno**.
- Límites, resumen de carpeta seleccionada y botones `Importar`/`Cancelar` visibles dentro del diálogo y del viewport.
- 360×800: ancho **331 px** (92 vw), 0 overflow horizontal, mismo resumen y botones visibles; el alto apilado fluye sin romper el responsive.
- Capturas: `IMP17-T03-e2e-modal-{1440x900,1366x768,360x800}.png`.

## 4. `S94` — `CA-04` Visor sticky — **PASSED** (`7.81 s`)

- Escritorio 1440×900: `.viewer-pages` con `position: sticky`, `top: 80px`; al hacer `scrollTo(0, 650)` la columna izquierda pasa de `top=225` a **`top=80`** y permanece visible, mientras la derecha baja de `top=225` a **`top=−425`**.
- Zoom real 100→200 % con `_wait_zoom`; `canPan=true`, `scrollWidth > clientWidth`, arrastre `−90/−90` mueve la imagen y `Restablecer` vuelve a 100 %.
- 360×800: `position: static`, una columna, **0 overflow horizontal**.
- Capturas: `IMP17-T03-e2e-sticky-1440-{before,after}.png` y `IMP17-T03-e2e-sticky-360.png`.

## 5. `S95` — `CA-05` «Aplicar» ausente tras el éxito — **PASSED** (`4.83 s`)

- 2 comprobantes seleccionados, `Editar en lote`, campo `issuer_name` aplicado: **1 POST** real a `/api/v1/receipts/bulk-update` con los 2 ids.
- Tras el éxito: `bulk-apply` **no existe** (ni deshabilitado), `bulk-result` visible con «2 comprobantes actualizados.» y `Cerrar` como botón primario.
- `bulk-error` simultáneo = **0**; al cerrar el diálogo desaparecen resultado y error; no se reenvía nada.

## 6. `S96` — `CA-06` «Ver todos» — **PASSED** (`12.34 s`)

- Dataset sintético: **45** documentos en Biblioteca y **22** resultados de búsqueda con el token del lote.
- Biblioteca `10 / 25 / 50 / Todos`: `Todos` envía `GET /api/v1/documents?...page_size=1000`, carga **45/45 filas**, oculta paginación, aplica `table-scroll-all` (`overflow-y:auto`, `max-height:576px`) y permite `library-select-all` + export de las 45 filas.
- `25` y `50` envían su `page_size` y la paginación aparece exactamente cuando `total > tamaño` (45 > 25 ⇒ visible; 45 ≤ 50 ⇒ oculta).
- Búsqueda `20 / 50 / Todos`: `Todos` envía `page_size=1000`, carga **22/22** tarjetas, oculta paginación, aplica `result-list-scroll` (`max-height:558px`, `overflow-y:auto`), selecciona las 22 y habilita export.
- `20` muestra paginación (22 > 20); `50` la oculta (22 ≤ 50), sin perder filtros ni selección.
- 360×800 Oscuro: 0 overflow horizontal y scroll container operativo en Biblioteca y Búsqueda.
- Capturas: `IMP17-T03-e2e-view-all-{library,search}-{1440,360-dark}.png`.

## 7. `S97` — `CA-07` Fechas con `document_date` desfasado — **PASSED** (`3.03 s`)

- PDF 100 % sintético con `issue_date=2026-06-16` y token `ZZIMP17DATE2026UNICO`; tras la ingesta se fuerza `documents.document_date = NULL` en la **BD aislada del workdir E2E** (sin datos reales).
- Búsqueda de texto + rango `2026-01-01..2026-07-31`: el comprobante aparece en **léxico**, **híbrido** y **semántico**.
- `PATCH /api/v1/documents/{id}/receipt` con `issue_date=2026-08-20`: la API responde 200, `receipt.issue_date=2026-08-20` y **`document_date=2026-08-20`** (sincronizado).
- Nueva búsqueda híbrida en `2026-08-01..2026-08-31` lo encuentra; el rango antiguo de julio ya no lo devuelve.
- UI real en modo híbrido con texto + rango de agosto: la tarjeta del comprobante aparece.
- Teardown: documento eliminado y total restaurado.

## 8. Adaptaciones de regresión

| Escenario / helper | Cambio |
|---|---|
| `_login_layout` | Añade `eyebrow`, `summary`, caja del `main`, caja del `split`, altura del hero, `scrollHeight` e `innerHeight`. |
| `S88` | Copy ES/EN vigente de IMP17 y **0 viñetas**; conserva hero/fallback, login real, 360 y 0 overflow. |
| `S91` | Tras el éxito de lote exige `bulk-apply` **ausente**, `Cerrar` primario y ningún segundo POST; mantiene snapshot, refresco y limpieza. |
| `_synthetic_single_factura_pdf` | Parámetros opcionales de fecha y descripción para S97 sin alterar S89. |
| S97 | Helper `_receipt_patch_payload` para enviar el PATCH completo con la tupla de campos del contrato. |

## 9. Consola, red y teardown

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (146): `401` × 137, `404` × 4, `422` × 3, `415` × 2 — todas esperadas por autenticación y rechazos.
- `console_events` (147): solo avisos del navegador por esas respuestas; ningún `console.error` propio.
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images`; capturas ajenas de `IMP13` restauradas.
- `temporary/` **intacto** (G-11; no se tocó ni se ejecutó `Remove-Item`); `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)`; salida de pytest normalizada a `<PROJECT_ROOT>`.

## 10. Evidencias (`reports/implementation/IMP17/evidence/`)

- `IMP17-T03-e2e-results.json` / `.txt` — 98 escenarios + `S30`, con detalle de `S92`..`S97`.
- `IMP17-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP17-T03-e2e-pytest.txt` — salida completa normalizada.
- `IMP17-T03-e2e-green.txt` — resumen GREEN.
- `IMP17-T03-e2e-login-*` — 6 capturas del Login compacto (1440/1366/360, Claro/Oscuro).
- `IMP17-T03-e2e-modal-*` — 3 capturas del modal de carpeta.
- `IMP17-T03-e2e-sticky-*` — visor sticky antes/después y 360.
- `IMP17-T03-e2e-view-all-*` — «Todos» en Biblioteca y Búsqueda a 1440 y 360 Oscuro.
- `IMP16-T02-e2e-login-*` — 5 capturas de regresión de `S88` (prefijo histórico conservado).
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico conservado).

## 11. Conclusión

`IMP17-T03` **CONFORME / PASSED**: el Login cabe sin scroll vertical en 1440×900 y 1366×768, mantiene 2 columnas centradas, hero acotado y copy exacto ES/EN sin «buscables» ni viñetas, con 360 apilado sin overflow X. El modal de carpeta mide 680 px y no scrollea internamente en escritorio; el visor fija la imagen en escritorio sin romper zoom/pan y no es sticky en móvil; «Aplicar» desaparece tras el éxito de lote; «Ver todos» carga 1000 con scroll, selección y export en ambas vistas; y el filtro de fechas usa `issue_date` aunque `document_date` sea NULL/desfasado, sincronizándose al editar. Gate **99/99**, `0 pageerror`, `0 HTTP 5xx`, higiene 0 y `temporary/` intacto.

---

## 12. Loop 1 — `M01` export/bulk por encima de 200

- **Base bajo prueba:** `HEAD 9eeb637` (`fix(IMP17-T01): align bulk caps with view-all page size`), con el fix `L02` documentado.
- **Alcance modificado:** solo `tests/e2e/battery.py` y este reporte/evidencias.
- **Dictamen:** **CONFORME / PASSED — 99/99 nodos** · `0 pageerror` · `0 HTTP 5xx`.

### 12.1 `S96` ampliado — selección >200 con «Ver todos» — **PASSED** (`65.88 s`)

- Se siembran **256 comprobantes sintéticos** por API real (fixture de lote, sin datos reales), además de los documentos previos del Gate.
- Biblioteca: **279** filas con `Todos` (`page_size=1000`), paginación oculta, `table-scroll-all` con `overflow-y:auto` y `scrollHeight=19156`; selección de las 279 y export XLSX con **279 filas** (sin 422).
- Búsqueda: **256** resultados con `Todos` (`page_size=1000`), paginación oculta, `result-list-scroll` con `scrollHeight=76148`; selección de los 256 y export XLSX con **256 filas** (sin 422).
- **Edición en lote >200:** `POST /api/v1/receipts/bulk-update` con 256 ids responde éxito y el diálogo muestra «256 comprobantes actualizados.»; `bulk-apply` ausente y `bulk-error` = 0.
- **Borrado en lote >200:** `POST /api/v1/documents/bulk-delete` con 256 ids responde éxito; el aviso confirma **256** eliminados y no hay 422.
- Con 201+ se mantiene `page_size=1000`, scroll vertical y paginación oculta; `25/50` en Biblioteca y `20/50` en Búsqueda conservan la paginación normal (visible cuando `total > tamaño`).
- Teardown: los 256 documentos sintéticos se eliminan y el total vuelve al valor inicial.

### 12.2 Gate Loop 1, consola y red

- Comando exacto: `DOCLENZ_E2E_EVIDENCE_STEM=IMP17-T03-e2e-loop1`; **99/99 PASSED** en **817.26 s** (`98 escenarios + test_e2e_screenshots`).
- Nodos: `S96 PASSED (65.88 s)`; `S00`..`S97` y `S30`/capturas también `PASSED`.
- `page_errors`: **0** · `HTTP 5xx`: **0** · red: `401 × 138`, `404 × 4`, `422 × 3`, `415 × 2` (los 422 son rechazos esperados de otros escenarios; export/bulk >200 respondieron 200).
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/`, `IMP12` e `IMP13` restaurados; `temporary/` intacto; `check-hygiene.py = 0 (P4 = 0)`.

### 12.3 Evidencias Loop 1 (`reports/implementation/IMP17/evidence/`)

- `IMP17-T03-e2e-loop1-results.json` / `.txt` — 98 escenarios + `S30`, con `over_200` de `S96`.
- `IMP17-T03-e2e-loop1-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP17-T03-e2e-loop1-pytest.txt` — salida completa normalizada.
- `IMP17-T03-e2e-loop1-green.txt` — resumen GREEN.
- `IMP17-T03-e2e-loop1-login-*`, `IMP17-T03-e2e-loop1-modal-*`, `IMP17-T03-e2e-loop1-sticky-*`, `IMP17-T03-e2e-loop1-view-all-*` — capturas del loop.
- `IMP17-T03-e2e-loop1-s88-login-*` - capturas de regresión de `S88`.
- `IMP17-T03-e2e-loop1-IMP5-T04-dev-bootstrap.*` - sonda real de `S29` (nombre histórico conservado).

---

## 13. Loop 2 — `M01-R` exportación por POST para selecciones grandes

- **Base bajo prueba:** `HEAD 0a698dc` (`fix(IMP17-T02): export selected receipts via POST for large selections`).
- **Alcance modificado:** solo `tests/e2e/battery.py` y este reporte/evidencias.
- **Dictamen:** **CONFORME / PASSED — 99/99 nodos** · `0 pageerror` · `0 HTTP 5xx`.

### 13.1 `S96` ampliado — `M01-R` — **PASSED** (`70.67 s`)

- Se siembran **256 comprobantes sintéticos** por API real; Biblioteca queda con **279** filas y Búsqueda con **256** resultados.
- **Export seleccionado >200 desde Biblioteca:** se captura **`POST /api/v1/receipts/export.xlsx`**, con `body.document_ids` de **279** ids, sin `document_ids` en la query; el XLSX descargado contiene **279 filas**.
- **Export seleccionado >200 desde Búsqueda:** **`POST /api/v1/receipts/export.xlsx`** con **256** ids y XLSX de **256 filas**; sin 422 ni límite de URL.
- **GET global por filtro sin selección:** con el filtro `Boletas`, se captura **`GET /api/v1/receipts/export.xlsx?receipt_type=boleta`**, sin `document_ids`; el XLSX contiene **265 filas**. El filtro vuelve a `Todos` después.
- Edición en lote >200: `POST /api/v1/receipts/bulk-update` con 256 ids → éxito; borrado en lote >200: `POST /api/v1/documents/bulk-delete` con 256 ids → éxito.
- «Ver todos» mantiene `page_size=1000`, scroll vertical y paginación oculta; `25/50` y `20/50` conservan la paginación normal.
- **1000 ids:** el E2E se limita a 279 para no alargar el Gate con 1000 subidas; el backend cubre el tope de 1000 en pruebas de integración y el contrato `ExportSelectionRequest` lo declara (`min_length=1, max_length=1000`). Queda documentado como `backend_integration_documented`.

### 13.2 Gate Loop 2, consola y red

- Comando exacto: `DOCLENZ_E2E_EVIDENCE_STEM=IMP17-T03-e2e-loop2`; **99/99 PASSED** en **701.81 s** (`98 escenarios + test_e2e_screenshots`).
- Nodos: `S96 PASSED (70.67 s)`; `S00`..`S97` y `S30`/capturas también `PASSED`.
- `page_errors`: **0** · `HTTP 5xx`: **0** · red: `401 × 137`, `404 × 4`, `422 × 3`, `415 × 2` (los 422 son rechazos esperados de otros escenarios; export POST y bulk >200 respondieron 200).
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/`, `IMP12` e `IMP13` restaurados; `temporary/` intacto; `check-hygiene.py = 0 (P4 = 0)`.

### 13.3 Evidencias Loop 2 (`reports/implementation/IMP17/evidence/`)

- `IMP17-T03-e2e-loop2-results.json` / `.txt` — 98 escenarios + `S30`, con `over_200` y `export_method=POST`.
- `IMP17-T03-e2e-loop2-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP17-T03-e2e-loop2-pytest.txt` — salida completa normalizada.
- `IMP17-T03-e2e-loop2-green.txt` — resumen GREEN.
- `IMP17-T03-e2e-loop2-login-*`, `IMP17-T03-e2e-loop2-modal-*`, `IMP17-T03-e2e-loop2-sticky-*`, `IMP17-T03-e2e-loop2-view-all-*` — capturas del loop.
- `IMP17-T03-e2e-loop2-s88-login-*` — capturas de regresión de `S88`.
- `IMP17-T03-e2e-loop2-IMP5-T04-dev-bootstrap.*` — sonda real de `S29` (nombre histórico conservado).


