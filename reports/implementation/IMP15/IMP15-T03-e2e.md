# IMP15-T03 — Gate E2E Human-Like: duplicados simplificados, fechas ISO de texto y formatos SUNAT/EXIF

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T03` · **Riesgo:** 3
- **Base:** `HEAD 627decf` (backend `3b74d98` + frontend `627decf`) · **Fecha:** `2026-12-07`
- **Alcance modificado:** exclusivamente `tests/e2e/` — 0 cambios en `backend/`, `frontend/`, contratos, dependencias, `STATE.md` ni `docs/sdd/tasks.md`
- **G-11 estricto:** `temporary/` no fue leído, modificado ni eliminado; todo el material efímero vive en el workdir de `tests/.tmp` que gestiona el runtime
- **P4 = 0:** sin rutas del host, sin secretos y sin datos reales en arnés, reporte ni evidencias
- **Dictamen del Gate:** **CONFORME / PASSED — 89/89 nodos** · `0 pageerror` · `0 HTTP 5xx`

## 1. Ejecución

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP15/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP15-T03-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

- Navegador real `msedge` headless sobre **Uvicorn** y **Vite** reales con SQLite aislada.
- `0` mocks, `0` `page.route`, `0` `continue-on-failure` artificial, `0` clics forzados.
- Duración: **636.27 s**; `89` nodos recolectados: **88 escenarios + `test_e2e_screenshots`**.
- Resultado: `89 passed, 0 failed` en `636.27 s (0:10:36)`.

## 2. Adaptación de escenarios existentes

| Escenario / helper | Cambio |
|---|---|
| `_DUPLICATE_KEEP` | Ahora resuelve **`Conservar ambos`** / `Keep both` (antes `Cargar nuevamente`). |
| `_DUPLICATE_REMOVE` | Se elimina: la alerta ya no expone `Eliminar del lote`; el descarte se hace con el botón **`Eliminar <archivo>`** de la fila. |
| `_click_pending_keep_both` / `_resolve_duplicates_keep_both` | Documentación y flujo actualizados a `Conservar ambos`; la decisión sigue desbloqueando «Aceptar y guardar todo el lote». |
| `S39`, `S65` | Se conserva la resolución de duplicados con `Conservar ambos`; sin cambios de cobertura más allá del texto nuevo. |
| `S58` | La alerta exige **exactamente 2 acciones** (`Conservar ambos`, `Reemplazar anterior`), ambas habilitadas para `admin`; se afirma la ausencia de `Cargar nuevamente` y `Eliminar del lote` en la fila. En RBAC, `user` conserva `Conservar ambos` habilitado y descarta el borrador con el **`Eliminar`** de la fila, no con una acción de la alerta. |
| Fechas del visor | Los campos `#receipt-issue_date` / `#receipt-due_date` se validan como `input type="text"` con `inputmode="numeric"` y `placeholder="AAAA-MM-DD"`; ninguna aserción espera ya `type=date`. |

## 3. Escenarios nuevos

### 3.1 `S85` — `CA-01` Duplicados sin acciones redundantes — **PASSED** (`9.38 s`)

- Lote real de 2 boletas sintéticas idénticas: 2 filas con alerta «Posible duplicado».
- `import-duplicate-actions` contiene **solo 2 botones**: `Conservar ambos` y `Reemplazar anterior`; `inner_text` de `Conservar ambos` exacto.
- La fila conserva sus acciones propias: **`Volver a cargar`** y **`Eliminar <archivo>`**; `Cargar nuevamente` y `Eliminar del lote` no aparecen en el texto de la fila.
- Con 2 decisiones pendientes, `import-save-blocked` está visible y «Aceptar y guardar todo el lote» está deshabilitado.
- Tras `Conservar ambos` en la primera fila (`aria-pressed="true"`), el lote **sigue bloqueado** porque queda 1 duplicado pendiente.
- Tras **`Eliminar`** la segunda fila, el borrador desaparece (`GET /api/v1/documents/{id}` → **404**) y el lote se **desbloquea**; el resumen queda con 1 documento.
- «Aceptar y guardar todo el lote» confirma el comprobante restante (`review_status=confirmed`) y el teardown restaura el total inicial.

### 3.2 `S86` — `CA-02` Fechas ISO como texto, validación y persistencia — **PASSED** (`5.55 s`)

- En el visor editable: `#receipt-issue_date` y `#receipt-due_date` son `INPUT`, `type="text"`, `inputmode="numeric"`, `placeholder="AAAA-MM-DD"`; `.receipt-editor input[type=date]` = **0**.
- `2026-05-22` se muestra completo, sin recorte (`scrollWidth <= clientWidth + 1`).
- `2026-02-30` (fecha inexistente): el error `#receipt-issue_date-error` aparece con «La fecha debe ser una fecha real con formato AAAA-MM-DD», `aria-invalid="true"`, `aria-describedby` correcto y **0 PATCH** enviados.
- Fechas válidas `2026-05-22` / `2026-06-30`: **1 PATCH 200** y persistencia verificada por API (`issue_date`, `due_date`) y tras `F5` en el visor.
- Teardown: documento y total restaurados.

### 3.3 `S87` — `CA-03` PDF A4 sintético a 2 columnas y OCR con EXIF — **PASSED** (`6.97 s`)

- PDF A4 **100 % sintético** generado con PyMuPDF en el workdir: cabecera a 2 columnas (etiqueta/valor), meses en texto (`03/06/2026`, `03/07/2026`), moneda `SOL`, pago `CREDITO`, RUC válido módulo 11, ítems en 6 columnas y montos separados (`200.00`, `36.00`, `236.00`).
- Subido por API real: `review_status=confirmed`, `factura`, `E001-00000042`, `issue_date=2026-06-03`, `due_date=2026-07-03`, `PEN`, `Crédito`, `subtotal=200.00`, `IGV=36.00`, `total=236.00`; 2 ítems (`Servicio de consultoría`, `Licencia anual`) con cantidades `1.000` y `2.000`.
- Visor real: mismos valores en `#receipt-issue_date`, `#receipt-due_date`, moneda, pago, subtotal, IGV y total; 2 ítems visibles.
- Imagen sintética rotada y guardada con **EXIF Orientation = 6**: el OCR la endereza (`ImageOps.exif_transpose`) y extrae `B002-00000077`, total `59.00`, 2 ítems con `RapidOCR ONNX CPU`.
- Regresión de parser: suite enfocada de `IMP15-T01` en `tests/unit/ingestion/` → **90 passed** (6 arquetipos SUNAT + matriz de variantes + orientación EXIF).
- Teardown: ambos documentos eliminados y total restaurado.

## 4. Tabla de nodos (89/89)

`88 escenarios PASSED` + `test_e2e_screenshots` → **89/89** · `counts.total=88` + capturas.

| Nodo | Escenario | Resultado | s |
|---|---|---|---|
| `S58` | Duplicados confirmados/intra-lote, RBAC y reemplazo seguro | PASSED | 11.86 |
| `S65` | «Editado» y confirmación del lote con duplicados | PASSED | 9.27 |
| `S85` | `CA-01` Duplicados sin acciones redundantes | PASSED | 9.38 |
| `S86` | `CA-02` Fechas ISO de texto | PASSED | 5.55 |
| `S87` | `CA-03` SUNAT A4 2 columnas + EXIF | PASSED | 6.97 |
| `S30` | Capturas CA-07 (2 + 14) | PASSED | 5.01 |
| `test_e2e_screenshots` | Capturas CA-07 (16) | PASSED | — |

El resto de los 82 escenarios previos también pasó. Detalle completo en `IMP15-T03-e2e-results.json`.

## 5. Consola y red

- `page_errors`: **0** · `HTTP 5xx`: **0**.
- `network_events` (121): `401` × 112, `404` × 4, `422` × 3, `415` × 2 — todas esperadas por los flujos de autenticación y rechazo.
- `console_events` (121): solo avisos del navegador por esas respuestas; ningún `console.error` propio ni excepción no capturada.

## 6. Teardown e higiene

- `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes`.
- `docs/images/` restaurado con `git checkout -- docs/images`; capturas ajenas de `IMP13` restauradas.
- `temporary/` **intacto** (G-11; no se tocó ni se ejecutó `Remove-Item`); `.pi/` local no versionado.
- `check-hygiene.py = 0 (P4 = 0)`; salida de pytest normalizada a `<PROJECT_ROOT>`.

## 7. Evidencias (`reports/implementation/IMP15/evidence/`)

- `IMP15-T03-e2e-results.json` / `.txt` — 88 escenarios + `S30`, con detalle de `S85`..`S87`.
- `IMP15-T03-e2e-console.json` / `.txt` — consola, `pageerror`, red y teardown.
- `IMP15-T03-e2e-pytest.txt` — salida completa normalizada.
- `IMP15-T03-e2e-green.txt` — resumen GREEN.
- `IMP15-T03-e2e-sunat-focused.txt` — 90 pruebas unitarias SUNAT/EXIF de `IMP15-T01` en verde.
- `IMP5-T04-dev-bootstrap.json` / `.txt` — sonda real de `S29` (nombre histórico conservado).

## 8. Conclusión

`IMP15-T03` **CONFORME / PASSED**: la alerta de duplicados expone solo `Conservar ambos` y `Reemplazar anterior`, mientras la fila conserva `Volver a cargar` y `Eliminar`, y el lote permanece bloqueado hasta resolver o descartar cada duplicado. Las fechas del visor son texto ISO sin calendario nativo, muestran el valor completo, rechazan fechas imposibles sin PATCH y persisten las válidas. El parser SUNAT y el OCR enderezan formatos A4 de 2 columnas e imágenes con EXIF. Gate **89/89**, `0 pageerror`, `0 HTTP 5xx`, higiene 0 y `temporary/` intacto.
