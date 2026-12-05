# IMP12-T03 — Gate E2E Human-Like: pulido visual, picker nativo, acciones en lote y sin puntuación

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T03` · **Riesgo:** 3
- **Base:** `HEAD 6e709b9` (backend `IMP12-T01` `aef8a8e` + frontend Pases A/B) · **Fecha:** `2026-12-05`
- **Alcance modificado:** exclusivamente `tests/e2e/` (`battery.py`, `support/runtime.py`) — 0 cambios en `backend/`, `frontend/`, contratos ni dependencias
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del arnés:** `PASSED` — Gate E2E **77/77 nodos** (`75` escenarios + `S30` capturas + `test_e2e_screenshots`), `0 pageerror`, `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP12/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP12-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks, `0` `page.route`, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **447.47 s**; suma de escenarios: **430.66 s**.

## 2. Adaptación del arnés existente

| Cambio | Detalle |
|---|---|
| `_VIEW_FULL_NAME` | `^(Revisar|Review)$`; por fila se usa `_VIEW_FULL_ROW_NAME` (`^(Revisar|Review)\b`) porque el `aria-label` añade el archivo. |
| `_SAVE_BATCH_NAME` | `^(Aceptar y guardar todo el lote|Accept & save all)$`. |
| `_ACCEPT_ALL_TOP/BOTTOM` | `import-accept-all-top` / `import-accept-all-bottom`; los helpers usan el superior para evitar ambigüedad de `get_by_role`. |
| `_assert_accept_all_state` | Exige ambos botones, mismo texto, mismo `disabled` y, opcionalmente, mismo estado/bloqueo (`import-save-blocked`). |
| `_resolve_duplicates_keep_both` | Espera el par habilitado y sin aviso de bloqueo antes de aceptar todo. |
| `S39`/`S42`/`S58`/`S65` | Ejecutan la acción inferior (S39/S42/S58) y la superior (S65), demostrando que ambas confirman el mismo lote; `S58` verifica además el bloqueo compartido. |
| `S59` | «Ver completo» → «Revisar» con el nuevo nombre accesible. |
| `S56` | Selector `import-folder-select`, contenedor `import-folder-picker` con `data-picker-source="none"`, sin «Seleccionar archivos»/`import-files-input`/`import-files-hint`. |
| `S70` | Cabeceras de tabla comparadas en minúsculas: el pulido visual las renderiza en mayúsculas (`FECHA DE CARGA`). |
| `support/runtime.py` | `DOCLENZ_DISABLE_NATIVE_PICKER=1` en el entorno de Uvicorn para que el picker no abra un diálogo real. |
| Puntuación | No había aserciones de «Puntuación»/«Score»; se añade `S75` para exigir su ausencia. |

## 3. Escenarios nuevos

### 3.1 `S71` — `CA-01` contraste real en Claro/Oscuro y 1440/360

`getComputedStyle` mide el color de borde contra el fondo efectivo (propio o ancestro) y calcula
WCAG 2.1 con la fórmula `(L1+0.05)/(L2+0.05)`. **18 muestras por combinación = 72**:

`Importar carpeta`, `Exportar a Excel`, paginación, `Seleccionar carpeta`, `Cancelar`, `Revisar`,
`Volver a cargar`, `Volver a Biblioteca`, `−`, `+`, `Restablecer`, `Re-extraer datos`, input y
textarea del comprobante, input y selects de Búsqueda.

| Combinación | Muestras | Ratio mínimo | Ratio máximo |
|---|---|---|---|
| 1440×900 Claro | 18 | **4.76:1** | 6.39:1 |
| 1440×900 Oscuro | 18 | **3.59:1** | 7.97:1 |
| 360×800 Claro | 18 | **4.76:1** | 6.39:1 |
| 360×800 Oscuro | 18 | **3.59:1** | 7.97:1 |

- `.import-limits`: fondo tintado distinto del fondo de página (Claro `rgb(241,245,249)` vs
  `rgb(248,250,252)`; Oscuro `rgb(22,35,58)` vs `rgb(11,18,32)`), borde completo `solid` en los
  cuatro lados, `border-left: 4px` con color de acento distinto del borde superior.
  Contraste de texto **6.92:1** (Claro) / **7.63:1** (Oscuro); título **16.3:1** / **14.35:1**.
- Foco por teclado: `:focus-visible` real, `outline: solid 2px` (sin `box-shadow`) en los cuatro casos.
- Overflow global: **0** en Biblioteca, diálogo, Revisión de lote, Visor y Búsqueda.
- `0 pageerror` y `0 HTTP 5xx` durante el escenario.
- Capturas en `reports/implementation/IMP12/evidence/`:

| Archivo | Bytes |
|---|---|
| `IMP12-T03-e2e-ui-light-1440.png` | 32 395 |
| `IMP12-T03-e2e-ui-dark-1440.png` | 32 571 |
| `IMP12-T03-e2e-ui-light-360.png` | 26 753 |
| `IMP12-T03-e2e-ui-dark-360.png` | 27 025 |

### 3.2 `S72` — `CA-02` picker nativo no soportado y fallback transparente

- `import-folder-picker` inicia en `data-picker-source="none"`.
- Clic real en `import-folder-select` → `POST /api/v1/system/pick-folder` **200** con
  `{supported:false, cancelled:false, folder_path:null}`; sin 500.
- La UI pasa a `data-picker-source="input"`, sin `import-native-preview` ni
  `import-native-error`; el DOM no contiene rutas absolutas ni UNC.
- El input conserva `webkitdirectory`; carpeta real con 2 soportados + 1 ignorado →
  `Carpeta: …`, 2/1, envío real con 2 POST `import-batch` → `/import-review`
  (3 encontrados / 2 importados / 1 omitido), limpieza de los 2 borradores.
- Segunda apertura cancelada: **0** peticiones y total sin cambios.

### 3.3 `S73` — `CA-04` exportar seleccionados a Excel

- `/search`: 2 resultados marcados con comprobante → `search-selection-export` descarga real.
- openpyxl: 2 hojas, cabecera `Fecha de carga`, **exactamente 2 filas** con
  `B010-00092001` y `B010-00092002`.
- `/library`: mismas 2 filas marcadas → `selection-export` descarga real; **2 filas**, 2 hojas y
  `Fecha de carga`.

### 3.4 `S74` — `CA-05` edición masiva con RBAC

- Admin: 2 seleccionados, `bulk-count` = «2 comprobantes seleccionados», 9 checkboxes de campo
  desmarcados, referencia del primer comprobante precargada. Marca `Razón social del emisor`,
  aplica un valor sintético y `bulk-result` confirma «2 comprobantes actualizados.».
- API: ambos `receipt.issuer_name` cambiados, `is_manually_edited=true`,
  `updated_by=<admin>`; las tarjetas refrescadas muestran el nuevo emisor sin perder la consulta
  y la selección queda limpia.
- `user`: propio + ajeno → aviso «1 seleccionados no se modificarán por permisos.»; al aplicar,
  `updated=1`, `forbidden=1`, el propio cambia (`updated_by=<user>`) y el ajeno permanece intacto.

### 3.5 `S75` — `CA-06` sin «Puntuación» y DTO intacto

- `/search`: 0 ocurrencias de «Puntuación:» (ES) y «Score:» (EN) en `.result-card`.
- `POST /api/v1/search` real: todos los ítems conservan `score` numérico (DTO intacto).

## 4. Tabla de nodos (77/77)

`77 passed in 447.47s` · `0 failed` · `0 skipped`.

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S56` | Origen único de carpeta + picker (`data-picker-source`) | PASSED | 8.13 |
| `S64` | Zoom/pan real con ratón | PASSED | 12.16 |
| `S65` | Botón único `Guardar` + aceptar todo el lote (top) | PASSED | 7.83 |
| `S68` | Checklists y borrado en Biblioteca | PASSED | 10.97 |
| `S69` | Selección y cola en Búsqueda | PASSED | 11.33 |
| `S70` | Fecha de carga en hora local | PASSED | 8.88 |
| `S71` | `CA-01` contraste, límites y foco | PASSED | 31.06 |
| `S72` | `CA-02` picker nativo y fallback | PASSED | 8.42 |
| `S73` | `CA-04` export de seleccionados | PASSED | 5.41 |
| `S74` | `CA-05` edición masiva + RBAC | PASSED | 9.16 |
| `S75` | `CA-06` sin puntuación | PASSED | 3.63 |
| `S30` | CA-07: 2 capturas renovadas + 14 verificadas | PASSED | 4.72 |
| `test_e2e_screenshots` | Capturas CA-07 (2 + 14 = 16) | PASSED | — |

El detalle completo de los 76 escenarios está en `IMP12-T03-e2e-results.json`.

## 5. Consola y red

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (98): `401` × 90 (sondeos sin sesión, login fallido y sesión invalidada),
  `422` × 3 (rechazos esperados), `404` × 3 (documentos ya eliminados por el propio escenario)
  y `415` × 2 (`.txt` rechazado).
- `console_events` (98): solo los avisos del navegador por esas respuestas; ningún
  `console.error` propio de la aplicación.

## 6. Teardown e higiene

- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images` tras la corrida.
- `temporary/` e `IMP/`/`IMP2/` intactos (0 rutas propias); `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)`; salida de pytest normalizada a `<PROJECT_ROOT>`.
- Sin cambios de producto, contrato, dependencias ni `STATE.md`/`docs/sdd/tasks.md`.

## 7. Evidencias (`reports/implementation/IMP12/evidence/`)

- `IMP12-T03-e2e-results.json` / `.txt` — 76 escenarios + `S30`, con el detalle de `S71`..`S75`.
- `IMP12-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP12-T03-e2e-pytest.txt` — salida completa normalizada.
- `IMP12-T03-e2e-green.txt` — resumen GREEN.
- `IMP12-T03-e2e-ui-{light,dark}-{1440,360}.png` — capturas reales del diálogo/Biblioteca.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico conservado).

## 8. Observaciones

- El pulido visual renderiza las cabeceras de tabla en mayúsculas (`text-transform`); `S70` se
  ajustó a comparación insensible a mayúsculas **sin debilitar** la verificación de columnas.
- Las descargas de Chrome llegan sin extensión en `download.path()`; openpyxl abre los bytes en
  memoria (no se copia ningún archivo).
- El picker nativo real no puede abrirse en headless; con `DOCLENZ_DISABLE_NATIVE_PICKER=1` se
  valida exactamente el contrato de degradación (`supported:false`) y el fallback de un solo gesto.
- `pnpm audit` LOW (`minimatch`, `D-02` del Tester) se documenta, no se parchea: no se tocaron
  dependencias en este bloque.
- Sin defectos de producto detectados durante el Gate.
