# IMP18-T03 — Gate E2E Human-Like: pestañas con zoom, modal 760, contador y respaldos diarios

- **Bloque:** `P-05-IMP18` · **Tarea:** `IMP18-T03` · **Riesgo:** 3
- **Base:** `HEAD 4262ad0` (frontend `4262ad0` + backend `63e5b44`) · **Fecha:** `2026-12-11`
- **Alcance modificado:** exclusivamente `tests/e2e/` — 0 cambios en `backend/`, `frontend/`, contratos, dependencias, `STATE.md` ni `docs/sdd/tasks.md`
- **G-11 estricto:** `temporary/` no fue leído, modificado ni eliminado; todo el material efímero vive en el workdir de `tests/.tmp` que gestiona el runtime
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del Gate:** **CONFORME / PASSED — 102/102 nodos** · `0 pageerror` · `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP18/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP18-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks de API, `0` `page.route` funcional, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **772.41 s**; `102` nodos: **101 escenarios + `test_e2e_screenshots`**.
- Resultado: `102 passed, 0 failed` en `772.41 s (0:12:52)`.

## 2. Adaptación de `S93` — `CA-02` modal 760 px — **PASSED** (`22.63 s`)

- 1440×900 y 1366×768: ancho **760 px**, **2 columnas** (319 + 383 px), `scrollHeight == clientHeight` en estado vacío, carpeta seleccionada e **importando**.
- Estado importando: «Importando…» visible, barra de progreso visible, botones `Importando…`/`Cancelar` dentro del diálogo y sin scroll interno (`525 == 525`).
- La importación real de `review_folder` se completa, se obtienen los ids del lote y se eliminan para no alterar el estado del Gate.
- 360×800: ancho **328 px**, **1 columna**, `scrollHeight == clientHeight`, 0 overflow horizontal y botones visibles.
- Capturas: `IMP18-T03-e2e-modal-{1440x900,1366x768}-{selected,importing}.png` y `IMP18-T03-e2e-modal-360x800-selected.png`.

## 3. Adaptación de respaldos — `S51`, `S78`, `S84`

- **S51:** el respaldo se llama `doclenz-backup-AAAAMMDD-NN.zip`; la UI muestra `Respaldo AAAAMMDD-01 creado` y el `backup_id` legible; el ZIP v2 sigue descargable y con SHA-256.
- **S78:** fila visible con nombre diario (`doclenz-backup-20261211-02.zip`), restauración desde ZIP con `pre_restore_backup = None`, éxito sin «Respaldo preventivo:», lista con **una fila más** que antes (solo el respaldo manual) y sin `.pre-restore`.
- **S84:** restauración settings-safe con `pre_restore_backup = None`, éxito limpio y lista con el respaldo manual visible; se conservan cuota, `storage_path` y `semantic_enabled`.
- Se mantienen RBAC, ZIP corrupto/zip-slip y todas las aserciones de integridad.

## 4. `S98` — `CA-01` pestañas y zoom — **PASSED** (`15.45 s`)

- En 1440×900 y 360×800, Claro y Oscuro, se recorren **100 / 125 / 200 / 300 %**.
- En cada nivel: pestañas **42 px** con «Imagen» y «Texto OCR» completos, barra de zoom **40 px** con el porcentaje correcto, `stage` con `overflow-y: auto` y **0 overflow global**.
- Desde 125 % el `stage` tiene scroll interno (`scrollHeight`/`scrollWidth` > cliente); a 300 % el `scrollHeight` llega a 2257 px en 1440.
- A 200 % se verifica `canPan=true` y el arrastre real mueve la imagen; `Restablecer` vuelve a 100 %.
- Capturas: `IMP18-T03-e2e-zoom300-{1440x900,360x800}-{light,dark}.png`.

## 5. `S99` — `CA-04` contador de Biblioteca — **PASSED** (`6.59 s`)

- Dataset real: **35** comprobantes totales, **17** boletas y **18** facturas.
- Vista 10: `Mostrando 10 de 35`; «Todos»: `Mostrando 35 comprobantes`.
- Filtro `Boletas`: `Mostrando 17 comprobantes`; filtro `Facturas`: `Mostrando 18 comprobantes`; cada cambio actualiza el contador con `aria-live="polite"`.
- EN: `Showing 35 receipts`; 360×800 Oscuro con 0 overflow horizontal y contador visible.
- **Singular:** no viable con el dataset del Gate (17/18 > 1); queda cubierto por pruebas deterministas y se documenta como `singular=false`.
- Captura: `IMP18-T03-e2e-counter-360-dark.png`.

## 6. `S100` — `CA-05` respaldos diarios y preventivo oculto — **PASSED** (`8.58 s`)

- Se limpian los respaldos sintéticos previos del workdir y se crea un documento sintético.
- Primer respaldo manual: **`doclenz-backup-20261211-01.zip`** (`backup_id=20261211-01`).
- Se borra el documento; la restauración por UI del respaldo devuelve el documento y `pre_restore_backup` es **`null`**.
- `GET /api/v1/settings/backups` devuelve **exactamente 1** respaldo visible; no aparece `.pre-restore` ni en API ni en la UI; el éxito usa el copy «cleaned» sin «Respaldo preventivo:».
- Segundo respaldo manual del día: **`doclenz-backup-20261211-02.zip`**; el listado pasa a 2 respaldos.
- Teardown: documento eliminado y total restaurado.

## 7. Consola, red y teardown

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (151): `401` × 143, `422` × 3, `404` × 3, `415` × 2 — todas esperadas por autenticación y rechazos de otros escenarios.
- `console_events` (152): solo avisos del navegador por esas respuestas; ningún `console.error` propio.
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/`, `IMP12` e `IMP13` restaurados; `temporary/` **intacto** (G-11; no se tocó ni se ejecutó `Remove-Item`).
- `check-hygiene.py = 0 (P4 = 0)`; salida de pytest normalizada a `<PROJECT_ROOT>`.

## 8. Evidencias (`reports/implementation/IMP18/evidence/`)

- `IMP18-T03-e2e-results.json` / `.txt` — 101 escenarios + `S30`, con detalle de `S93`, `S98`..`S100`.
- `IMP18-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP18-T03-e2e-pytest.txt` — salida completa normalizada.
- `IMP18-T03-e2e-green.txt` — resumen GREEN.
- `IMP18-T03-e2e-modal-*` — 5 capturas del modal (seleccionado/importando, 1440/1366/360).
- `IMP18-T03-e2e-zoom300-*` — 4 capturas del visor a 300 % (1440/360, Claro/Oscuro).
- `IMP18-T03-e2e-counter-360-dark.png` — contador en móvil Oscuro.
- `IMP16-T02-e2e-login-*`, `IMP17-T03-e2e-login-*`, `IMP17-T03-e2e-sticky-*` y `IMP17-T03-e2e-view-all-*` — capturas de regresión de `S88`/`S94`/`S96` con sus prefijos históricos.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico conservado).

## 9. Conclusión

`IMP18-T03` **CONFORME / PASSED**: las pestañas y la barra de zoom permanecen visibles y completas en 100/125/200/300 % con scroll solo dentro del stage; el modal de carpeta mide 760 px, usa 2 columnas y no scrollea en 1440/1366 incluso importando, con 360 en 1 columna; el contador de Biblioteca refleja vista, filtros y EN/360; y los respaldos usan `AAAAMMDD-01/-02`, el preventivo queda oculto/limpiado, `pre_restore_backup` es `null` y tras restaurar se ve exactamente un respaldo. Gate **102/102**, `0 pageerror`, `0 HTTP 5xx`, higiene 0 y `temporary/` intacto.
