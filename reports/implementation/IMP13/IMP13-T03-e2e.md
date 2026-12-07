# IMP13-T03 — Gate E2E: cards, Respaldo/Recuperación, export único y «← Atrás»

- **Bloque:** `P-05-IMP13` · **Tarea:** `IMP13-T03` · **Riesgo:** 3
- **Base:** `HEAD 10f07cb` (fix de producto `H-01`/`H-02`; base previa `7caa1b4`) · **Fecha:** `2026-12-06`
- **Alcance modificado:** exclusivamente `tests/e2e/` — 0 cambios en `backend/`, `frontend/`, contratos ni dependencias
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del Gate (Loop 1):** **CONFORME / PASSED — 83/83 nodos** · `0 pageerror` · `0 HTTP 5xx`
- **Historial:** la corrida inicial en `7caa1b4` quedó RED 82/83 por `H-01` (producto); el fix `10f07cb` se verificó en Loop 1 (§9). `H-02` también quedó resuelto.

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP13/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP13-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks, `0` `page.route`, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **688.07 s**; suma de escenarios: **648.69 s**; `83` nodos recolectados.

## 2. Adaptación del arnés existente

| Cambio | Detalle |
|---|---|
| `S51` | El respaldo se descarga por API y se abre con `zipfile`: `format_version=2`, `database/doclenz.db`, `files/*` (23 entradas) = `manifest.objects` (23), y `metadata.json` con `receipts` (23) y `receipt_items` (45). |
| `S59`/`S65` | La cabecera del visor usa `[data-testid="viewer-back"]` («← Atrás»); el pie conserva `← Volver a Revisión de lote` (1 botón). El diálogo «Cambios sin guardar» se dispara desde `viewer-back`. |
| `S62` | La etiqueta de celda se compara sin distinguir mayúsculas (`ISSUER ADDRESS` por `text-transform`). |
| `S73` | El export de Búsqueda usa el único `[data-testid="search-export"]`; se retiró `search-selection-export`. |
| `S70` | Cabeceras de tabla ya se comparaban sin distinguir mayúsculas (IMP12). |

## 3. Escenarios nuevos

### 3.1 `S76` — `CA-01` cards del visor — **PASSED**

- **5** sub-cards (`receipt-card-header/issuer/customer/amounts/items`) y **20** celdas `.receipt-cell`
  en lectura (`.readonly-value`) y edición (`input|select|textarea`).
- Celdas con `border: 1px solid` (fondo tintado distinto del fondo de página: Claro
  `rgb(241,245,249)` vs `rgb(248,250,252)`; Oscuro `rgb(22,35,58)` vs `rgb(11,18,32)`).
- Valores reales: RUC `20123456786`, `Inversiones Ñandú S.A.C.`, `Juan Pérez`, direcciones
  completas, subtotal `1100.00`, IGV `198.00`, total `1298.00`; 2 ítems.
- **0 overflow** en 1440×900 y 360×800, Claro y Oscuro, lectura y edición.
- **8 capturas**: `IMP13-T03-e2e-cards-{light,dark}-{1440,360}-{read,edit}.png`
  (24 417–106 790 bytes).

### 3.2 `S77` — `CA-02` sin «Proveedor LLM» — **PASSED**

- Admin en `#settings-panel-system`: `#settings-llm-heading` **0**, sin «Proveedor LLM»/«LLM provider»;
  `#settings-backup-heading` y `#settings-restore-heading`/`settings-restore-section` presentes.
- `user`: sin `#settings-tab-system`, sin Recuperación y sin texto LLM.

### 3.3 `S78` — `CA-03` respaldo v2 y Recuperación — **PASSED**

- `POST /api/v1/settings/backup` 200 → fila real en `settings-backups` (nombre `doclenz-backup-<32hex>.zip`,
  fecha y tamaño con `·`).
- Descarga real por UI → ZIP parseado: 26 objetos y 26 entradas `files/`, `database/doclenz.db`,
  `format_version=2`, `receipts`/`receipt_items` presentes.
- Recuperación del mismo ZIP por UI: `restored_documents=26`, `restored_receipts=26`,
  `pre_restore_backup` visible en el éxito y en la lista refrescada; datos coherentes
  (`_total` confirmado igual antes/después y API 200).
- RBAC `user`: **403** en listado, descarga y restore. ZIP corrupto → **422 `RESTORE_INVALID_ZIP`**;
  zip-slip (`files/../evil.pdf`) → **422 `RESTORE_ZIP_SLIP`**, sin alterar documentos ni archivos.

### 3.4 `S79` — `CA-04` export único — **PASSED**

- Estado inicial: `search-export` único, **disabled**, `title` y `search-export-hint` con
  «Selecciona al menos un comprobante para exportar»; `search-selection-export` **0**.
- Con 2 seleccionados: habilitado, descarga XLSX con **exactamente 2 filas**
  (`B010-00092001`, `B010-00092002`); al deseleccionar vuelve a disabled + aviso.

### 3.5 `S80` — `CA-05` «← Atrás» y restauración de Búsqueda — **FAILED (H-01, producto)**

Reproducción real y determinista:

1. Login admin → `/search` → query `COMPROBANTE`, filtro `date_from=2020-01-01`, modo `lexical`.
2. Resultados (23 documentos, 2 páginas); se navega a página 2.
3. Clic en una cita `.citation-link` (es un `<a>` normal: **recarga completa** de la página).
4. En el visor se pulsa `[data-testid="viewer-back"]` («← Atrás»).

Resultado observado:

```text
url final:           http://127.0.0.1:5173/library
history.state:       {"idx": 1, "key": "...", "usr": null, "masked": null}
sessionStorage:      doclenz.searchState.v1 = {
                       "query": "COMPROBANTE",
                       "filters": {"date_from": "2020-01-01", "mode": "lexical", ...},
                       "page": 2,
                       "restoreOnReturn": true
                     }
esperado:            /search con query/filtros/página/resultados restaurados
```

- **Causa raíz:** la cita navega con recarga completa; React Router se reinicializa con
  `location.key="default"` y `history.state.idx=0` (no hay historial propio), por lo que
  `hasBackHistory()` es falso y `BackButton` usa el `fallback` (`/library`) en lugar de
  `navigate(-1)`. El marcador `restoreOnReturn` queda sin consumir porque nadie navega a `/search`.
- **Archivos implicados (producto, no tocados):**
  `frontend/src/features/search/components/CitationLink.tsx:40` (enlace sin `preventDefault`),
  `frontend/src/shared/ui/BackButton.tsx:24-51` (`hasBackHistory`/fallback),
  `frontend/src/features/viewer/DocumentView.tsx:594` (`fallback={backTarget}`).
- **Fix sugerido (no aplicado):** navegación cliente de la cita/resultado (marcar restauración y
  `navigate` al visor) o hacer que el regreso del visor honre `restoreOnReturn`/`document.referrer`
  y vuelva a `/search`; después reejecutar `S80`.
- No se debilitó `S80`: la aserción exige `/search` y conserva query, filtros, página y resultados.

### 3.6 `S80` — resto del alcance no ejecutado

El escenario se detiene en `H-01`; **no se llegaron a validar** en esta corrida el fallback directo
(`/search` → `/library`, `/settings` → `/library`), la no-resurrección desde sidebar ni el regreso
al lote. Quedan implementados en el arnés para la reejecución tras el fix.

**Observación adicional `H-02` (estática, no ejecutada):** `LibraryView.tsx:215` usa
`fallback="/home"`, pero `App.tsx` solo define `/` para Inicio (no existe `/home`); un acceso
directo a `/library` + «← Atrás» terminaría en `NotFoundView`. Se reporta para el Auditor/CTO.

### 3.7 `S81` — `CA-06/CA-07` picker y path policy — **PASSED (con nota de contrato)**

- `DOCLENZ_DISABLE_NATIVE_PICKER=1`: `POST /api/v1/system/pick-folder` → **200**
  `{supported:false, cancelled:false, folder_path:null}` (sin 500); la UI cae a
  `data-picker-source="input"` y no muestra rutas absolutas.
- Preview de la carpeta sintética permitida: **200**, 1 soportado + 1 ignorado, solo nombres.
- `SystemRoot` y raíz de disco: **403 `PROTECTED_PATH`** en preview e import-folder (sin crear nada).
- **Nota:** el brief de T03 citaba `422`; el contrato real de `IMP13-T01` (y sus pruebas) usa
  **403** para denegaciones de `FolderPathError` (protegida/raíz/fuera de allowlist). Se valida el
  **403** exacto: es un rechazo seguro, no un defecto. El foreground del diálogo nativo real queda
  pendiente de validación manual con escritorio (documentado en el retorno del escenario).

## 4. Tabla de nodos (83; Loop 1 = 83/83 PASSED)

`82 passed, 0 failed` + `test_e2e_screenshots` → **83/83** · `counts.total=82` escenarios + `S30` + capturas.
(Los tiempos de `S51`..`S81` son de la corrida inicial; la reejecución Loop 1 y su detalle están en §9.)

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S51` | Respaldo v2 + descarga + receipts/items | PASSED | 5.02 |
| `S56` | Origen único de carpeta | PASSED | 10.31 |
| `S62` | Campos multilínea y nombre completo | PASSED | 9.63 |
| `S64` | Zoom/pan del visor | PASSED | 13.50 |
| `S65` | Editado + aceptar todo el lote | PASSED | 10.45 |
| `S70` | Fecha de carga en hora local | PASSED | 12.09 |
| `S76` | `CA-01` cards del visor | PASSED | 17.33 |
| `S77` | `CA-02` sin Proveedor LLM | PASSED | 5.97 |
| `S78` | `CA-03` backup v2 + restore + RBAC | PASSED | 10.23 |
| `S79` | `CA-04` export único | PASSED | 9.00 |
| `S80` | `CA-05` «← Atrás» + restauración de Búsqueda | **PASSED (Loop 1)** | 18.55 |
| `S81` | `CA-06/07` picker + path policy | PASSED | 3.77 |
| `S30` | Capturas CA-07 (2 + 14) | PASSED | 5.74 |
| `test_e2e_screenshots` | Capturas CA-07 | PASSED | — |

Detalle completo en `IMP13-T03-e2e-results.json`.

## 5. Consola y red

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (109): `401` × 101 (sondeos/login/sesión invalidada), `422` × 3 (rechazos
  esperados), `404` × 3 (documentos ya eliminados por el escenario) y `415` × 2 (`.txt`).
- `console_events` (109): solo los avisos de esas respuestas; ningún `console.error` propio.

## 6. Teardown e higiene

- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images`.
- `temporary/` e `IMP/`/`IMP2/` intactos; `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)`; pytest normalizado a `<PROJECT_ROOT>`.
- Sin cambios de producto, contratos, dependencias, `STATE.md` ni `docs/sdd/tasks.md`.

## 7. Evidencias (`reports/implementation/IMP13/evidence/`)

- `IMP13-T03-e2e-results.json` / `.txt` — 82 escenarios + `S30` (incluye el traceback de `S80`).
- `IMP13-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP13-T03-e2e-pytest.txt` — salida completa de pytest.
- `IMP13-T03-e2e-cards-{light,dark}-{1440,360}-{read,edit}.png` — 8 capturas reales de cards.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico).

## 8. Conclusión de la corrida inicial (`7caa1b4`)

La corrida inicial quedó **RED 82/83** por `H-01` (CA-05): «← Atrás» desde el visor abierto por una
cita no volvía a `/search`. No se modificó producto ni se relajó la aserción. `H-02` (fallback
`/home` inexistente) quedó como observación adicional. El producto corrigió ambos en `10f07cb` y
Loop 1 (§9) verifica el cierre en verde.

## 9. Loop 1 — verificación del fix `H-01`/`H-02` (HEAD `10f07cb`)

### 9.1 Cambios de producto verificados

- `CitationLink` navega por React Router (sin recarga completa); `onOpen` solo en clic primario.
- `DocumentView`: si hay restauración de Búsqueda pendiente, el fallback de «← Atrás» es `/search`;
  `?from=import-review` mantiene prioridad y su regreso al lote.
- `LibraryView`: fallback de «← Atrás» corregido a `/` (resuelve `H-02`).

### 9.2 Ajustes del arnés (sin debilitar S80)

- La espera de página 2 ahora exige un contador estable con `start > 1` (antes bastaba «cambió» y
  podía capturar el transitorio `0–0 de 0`), y al volver se espera el mismo contador antes de
  comparar.
- En el regreso al lote desde un borrador, `viewer-back` abre el diálogo real «Cambios sin guardar»;
  el escenario pulsa `Salir sin guardar` y exige `/import-review` con el batch intacto (mismo flujo
  que `S59`/`S65`).
- No se relajó ninguna aserción: siguen exigiendo `/search`, query, filtro, modo, página y número de
  tarjetas idénticos.

### 9.3 `S80` focalizado (evidencia previa al Gate)

`IMP13-T03-e2e-loop1-s80-focused.txt`: **PASSED** con 21 documentos sembrados por API.
- Búsqueda `COMPROBANTE` + `date_from=2020-01-01`, página 2 (`21–21 de 21`), 1 tarjeta.
- Cita → visor → «← Atrás» → `/search` con query/filtro/modo/página/resultados idénticos.
- Sidebar no resucita la búsqueda; fallback directo `/search → /library` y `/settings → /library`;
  regreso al lote conservado.
- `0 pageerror`, `0 HTTP 5xx`, teardown `0 listeners` y workdir eliminado.

### 9.4 Gate completo Loop 1 — **83/83 PASSED**

Comando exacto (stem `IMP13-T03-e2e-loop1`): `83 passed in 625.74s` · `0 failed` · `0 skipped`.
Suma de escenarios: `610.11 s`.

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S51` | Respaldo v2 + descarga + receipts/items | PASSED | 4.17 |
| `S56` | Origen único de carpeta | PASSED | 10.63 |
| `S64` | Zoom/pan del visor | PASSED | 14.86 |
| `S65` | Editado + aceptar todo el lote | PASSED | 10.42 |
| `S70` | Fecha de carga en hora local | PASSED | 15.67 |
| `S76` | `CA-01` cards del visor | PASSED | 18.75 |
| `S77` | `CA-02` sin Proveedor LLM | PASSED | 5.98 |
| `S78` | `CA-03` backup v2 + restore + RBAC | PASSED | 10.23 |
| `S79` | `CA-04` export único | PASSED | 8.42 |
| `S80` | `CA-05` «← Atrás» + restauración de Búsqueda | **PASSED** | 18.55 |
| `S81` | `CA-06/07` picker + path policy | PASSED | 3.41 |
| `S30` | Capturas CA-07 (2 + 14) | PASSED | 5.72 |
| `test_e2e_screenshots` | Capturas CA-07 | PASSED | — |

`S80` en el Gate: página 2 `21–23 de 23`, 3 tarjetas restauradas; fallback directo y regreso al lote
correctos. `S76` mantiene 5 cards/20 celdas y 0 overflow; `S78` conserva `restored_documents=26`,
`restored_receipts=26`, 403 RBAC y 422 corrupto/zip-slip; `S81` mantiene 403 `PROTECTED_PATH`.

### 9.5 Consola, red y teardown (Loop 1)

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (113): `401` × 104, `404` × 4, `422` × 3, `415` × 2 — todas esperadas.
- `console_events` (113): solo los avisos de esas respuestas.
- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado; `temporary/` e `IMP/`/`IMP2/` intactos; higiene **0 (P4 = 0)**.

### 9.6 Evidencias Loop 1

- `IMP13-T03-e2e-loop1-results.json` / `.txt`, `-console.json` / `.txt`, `-pytest.txt`, `-green.txt`.
- `IMP13-T03-e2e-loop1-s80-focused.txt` — verificación focalizada previa al Gate.
- Capturas de cards regeneradas: `IMP13-T03-e2e-cards-{light,dark}-{1440,360}-read.png`
  (la UI de lectura mantiene 5 cards/20 celdas).

### 9.7 Dictamen final

**`IMP13-T03` CONFORME / PASSED** con `10f07cb`: `H-01` y `H-02` resueltos y verificados; Gate
**83/83**, `0 pageerror`, `0 HTTP 5xx`, higiene 0. Queda únicamente la validación manual del
foreground del picker nativo en escritorio real (fuera de headless) y la revisión del CTO/Lino.
