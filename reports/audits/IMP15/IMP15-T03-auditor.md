# Auditoría estática y de seguridad — `IMP15-T03` (`P-05-IMP15`: duplicados sin botones redundantes, fechas ISO sin calendario y parser OCR SUNAT multi-formato)

- **Tarea:** `IMP15-T03` · **Bloque:** `P-05-IMP15` · **Riesgo:** `3` (auditoría estática y de seguridad de un cambio de parser/OCR + UI).
- **Rol:** `Auditor` independiente en sesión hija separada. Solo lectura de producto, pruebas, contratos, evidencias y estado; únicamente se escribieron este reporte y tres evidencias en `reports/audits/IMP15/`.
- **Base auditada:** `HEAD d9429ba` (`test(IMP15-T03): cover duplicate actions, date inputs and sunat formats`), producto `627decf` (`feat IMP15-T02`) + `3b74d98` (`feat IMP15-T01`) sobre `77d88a7` (cierre `P-05-IMP14`). Sin remoto y sin `push`.
- **Rango de diff:** `77d88a7..d9429ba` — 6 archivos de producto, 7 de pruebas, el paquete SDD, los reportes/evidencias de `IMP15` y este dictamen.
- **Fecha:** `2026-12-07` · **P4 = 0** · 100 % datos sintéticos · sin secretos · sin `G-10`.
- **Dictamen:** **`READY_WITH_CONCERNS`** — **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM` / 4 `LOW` / 7 `INFO`**; **0 `RIESGO ACEPTADO`** (no existe `G-10`).
- **Evidencias (misma carpeta, `P4 = 0`):** `IMP15-T03-auditor-static.txt`, `IMP15-T03-auditor-ocr-rows.txt`, `IMP15-T03-auditor-scope.txt`.
- **G-11:** `temporary/` no fue leído, modificado ni eliminado.

> La conformidad funcional (`PASSED`/`NO-PASSED`) es del Tester independiente y del Gate E2E; este informe no la emite y no ejecutó Gate, suites, servidores ni `pnpm build`.

---

## 1. Alcance, método y cobertura

**Leído (solo lectura):** `AGENTS.md`, `STATE.md`, `.agents/roles/auditor.md`, el paquete `P-05-IMP15`, `IMP15-T0{1,2,3}-task.md`, `IMP15-T01-developer.md`, `IMP15-T02-designer.md`, `IMP15-T03-e2e.md`; backend `app/adapters/ocr/local_ocr.py` y `app/domain/receipts.py` (diff completo); frontend `features/library/ImportReviewView.tsx`, `features/viewer/ReceiptEditor.tsx`, `features/receipts/receiptModel.ts`, `shared/i18n/dictionaries.ts`, `styles.css`; pruebas `tests/unit/ingestion/test_imp15_*.py`, `tests/frontend/imp15-t02-designer.test.tsx`, ajustes `imp7-t02`/`imp7-t03`/`imp12-t02`, `tests/e2e/battery.py`; contratos `docs/architecture/openapi-v1.json`; evidencias `IMP15-T0{1,2,3}-*`.

**Checks ejecutados (sin Gate, suites, servidores ni `pnpm build`):**

| Check | Resultado real |
|---|---|
| `check-hygiene.py` | **0 findings** (`P4 = 0`) sobre el árbol completo |
| `ruff check backend` + las 2 suites nuevas (config del proyecto) | `All checks passed!` |
| `mypy --strict backend/app tools/scripts` | **0 issues, 96 archivos** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| Contratos (cálculo propio sobre `openapi-v1.json`) | **42 operaciones / 42 `operationId` únicos, 0 duplicados** |
| Alcance | 0 cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`; 0 dependencias nuevas; 0 Docker; 0 LLM |
| Reproducción OCR sintética | Script propio en memoria (sin ficheros): confirma un caso de fusión de filas con caja alta → `L01` |

**Cobertura y límites:**

- **Git:** `HEAD d9429ba` + diff completo desde `77d88a7`; sin remoto.
- **Ejecución funcional:** Tester en paralelo; aquí solo lectura de evidencias. Los agregados E2E se recalcularon desde `IMP15-T03-e2e-results.json`: **88/88 `outcome = PASSED`** + `test_e2e_screenshots` = **89/89**; `IMP15-T03-e2e-console.json` → **0 `page_errors`**, **0 respuestas ≥500**.
- **Backend/frontend:** las cifras `905 passed, 3 skipped` y `600/600` se leen de las evidencias del bloque; no se re-ejecutaron suites por contrato de esta auditoría.
- **Navegador:** se inspeccionaron las capturas reales `IMP15-T02-{fechas,duplicados}-360-light.png` (fecha `2026-05-22` completa sin icono; alerta con 2 acciones y fila con `Volver a cargar`/`Eliminar`).
- **Cobertura estática:** `SUFFICIENT` (OCR, parser, UI, i18n/a11y, contratos, higiene, alcance). **Cobertura de ejecución:** `LIMITED` (delegada al Tester).

---

## 2. Veredicto por criterio

### `CA-01` — Alerta de duplicado sin botones redundantes — **CONFORME**

- **Solo dos decisiones en la alerta:** `ImportReviewView.tsx:291-322` renderiza `import-duplicate-actions` con exclusivamente **`Conservar ambos`** (`duplicates.keep`, `aria-pressed`) y **`Reemplazar anterior`** (`duplicates.replace`). El botón `onRemove`/`Eliminar del lote` fue retirado del componente y de su llamada (`ImportReviewView.tsx:242-250,913-915` en el diff).
- **Fila intacta:** `Volver a cargar <archivo>` y `Eliminar <archivo>` siguen en `.import-review-actions` (`ImportReviewView.tsx:1101-1118`); `Eliminar` descarta el borrador vía `handleDelete` y re-evalúa los duplicados restantes (`:747-760`).
- **Bloqueo del lote correcto:** `unresolvedDuplicates = unresolvedDuplicateCount(rows, duplicates)` (`:829,1175-1183`) bloquea ambas instancias de «Aceptar y guardar todo el lote» y muestra `import-save-blocked` (`:1144-1153`); se desbloquea al decidir o al eliminar la fila. Verificado en `S85` (bloqueado con 2 pendientes y con 1, desbloqueado tras eliminar) y en la captura 360.
- **RBAC:** `setDuplicateDecision` sigue exigiendo `can_replace` para `replace` (`:483-485`); `S58` confirma `user` con `Reemplazar anterior` deshabilitado y motivo visible, y descarte por el `Eliminar` de la fila.
- **i18n:** `view.importReview.duplicates.remove` eliminada de ES/EN (`dictionaries.ts:450,1220` sin la clave) y su ausencia se afirma en pruebas (`imp15-t02-designer.test.tsx:507-508`, `imp7-t02-ui.test.tsx:528-529`); el texto `replaceBlockedTaken` ya no cita el botón retirado (`dictionaries.ts:456-458`).
- **E2E sin muletas:** `tests/e2e/battery.py` sustituye `_DUPLICATE_REMOVE` por el `Eliminar` de fila (`battery.py:334,3715,8284`) y conserva `_DUPLICATE_KEEP = ^(Conservar ambos|Keep both)$`; grep del arnés → **0 `page.route`, 0 `force=True`**.

### `CA-02` — Fechas ISO de texto, sin ícono y con validación estricta — **CONFORME** con reservas `LOW`/`INFO`

- **Sin selector nativo:** `ReceiptEditor.tsx:263-275` usa `<input type="text" inputMode="numeric" class="receipt-date-input" placeholder={t("receiptField.datePlaceholder")}>`; no queda `type="date"` en el editor (prueba `imp15-t02-designer.test.tsx:493-524` y aserción E2E `.receipt-editor input[type=date] = 0` en `S86`).
- **Valor completo y ancho:** `.receipt-date-input { width:100%; min-width:12ch; font-variant-numeric:tabular-nums }` (`styles.css:2714-2720`); `S86` mide `scrollWidth <= clientWidth + 1` para `2026-05-22` y la captura 360 Claro lo muestra íntegro, sin solapamiento.
- **Validación estricta real:** `validateIsoDate` (`ReceiptEditor.tsx:172-203`) exige `^\d{4}-\d{2}-\d{2}$`, rango de mes/día y round-trip con `Date.UTC`, por lo que rechaza `2026-02-30`, `2026-13-01`, `2026-2-3`, `20260522` y `2026/05/22`; se aplica en `save()` a los campos con `date: true` (`:600-615`) y **no se emite PATCH** con error.
- **Error accesible:** `aria-invalid` + `aria-describedby` al `span#receipt-<campo>-error` con `role="alert"` y mensaje ES/EN (`ReceiptEditor.tsx:272-281`; `dictionaries.ts:173-175,945-947`); el error se retira al corregir (`:511-521`).
- **PATCH ISO/null:** `toPatchPayload` conserva `issue_date`/`due_date` como `YYYY-MM-DD` u `null` vía `optionalText` (`receiptModel.ts:160-167`); prueba 9 fija `due_date: null` y E2E `S86` verifica persistencia tras `F5`.
- **Reservas:** `I01` (teclado numérico móvil sin guion), `I06` (matriz de navegadores limitada a `msedge`).

### `CA-03` — OCR EXIF/reconstrucción de filas + parser SUNAT multi-formato — **CONFORME** con reservas `LOW`/`INFO`

**OCR (`local_ocr.py`):**

- **EXIF:** `ImageOps.exif_transpose` se aplica a imágenes (`:252`) y a la página renderizada de PDF escaneado (`:284`), con `_validate_pixel_dimensions` antes y después de la transposición (`:248-254`). Pruebas: orientación 6 → (120,200), orientación 3 → dimensiones intactas, sin EXIF → intacta.
- **Filas lógicas:** `_render_visual_tokens` mantiene agrupación por `y`, orden por `x` y tolerancia `max(base, 0.6 × max(token.height, line_height))` (`:56-76`). El caso objetivo (valor más alto que su etiqueta en la misma fila) queda cubierto y pasa; el límite superior se analiza en `L01`.

**Parser (`receipts.py`):**

- **Fechas:** `_DATE_ISSUE_LABEL`/`_DATE_DUE_LABEL` cubren `Fecha de Emisión`, `Fecha Emisión`, `F. Emisión`, `Fec. Emisión`, `F. de Emisión`, `Emitido el`, `Fecha`, y las variantes de vencimiento (`:428-448`); `_extract_labeled_date` excluye explícitamente la etiqueta de vencimiento al buscar emisión y no salta de línea cuando la siguiente contiene otra etiqueta de fecha (`:634-670`). Formatos `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY`, español completo y abreviado (`:277-300`). La búsqueda se acota a la cabecera previa a la tabla de ítems (`_header_end`, `:1125-1131`; cabecera y campos en `:1291-1293,1307-1309`).
- **Bloques de 2 columnas:** `_merge_scalar_blocks` solo fusiona `k ≥ 2` etiquetas consecutivas seguidas de `k` valores compatibles con su tipo (fecha, moneda, pago, documento, nombre, dirección, monto) (`:585-631`), sin alterar tickets ni tablas; los ítems se siguen extrayendo de las líneas originales (`:1324`).
- **Montos/tributos:** plurales de subtotal (`OPERACIONES GRAVADAS`, `OP. GRAVADAS`, `TOTAL OP. GRAVADAS`, `TOTAL VALOR VENTA`, `VALOR VENTA`, `GRAVADAS`) (`:389-401`), IGV con tasas entre paréntesis o `%` (`_amount_from_line`, `:344-357`), totales (`IMPORTE TOTAL`, `PRECIO DE VENTA TOTAL`, `TOTAL A PAGAR`, `MONTO TOTAL`, `TOTAL VENTA`, `TOTAL`), descuentos y `ICBPER/ISC/OTROS CARGOS/OTROS TRIBUTOS` sumados en `other_charges` (`:414-416,1301`). Pruebas de 22 variantes y bloque de montos en dos columnas.
- **Moneda/pago:** `SOL`, `SOLES`, `NUEVOS SOLES`, `PEN`, `S/`, `USD`, `US$`, `DOLARES`, `DOLARES AMERICANOS` y `EUR` (`:675-692`) y `CONDICION DE PAGO/FORMA/MEDIO` con `AL CONTADO/CONTADO/CREDITO/TRANSFERENCIA/DEPOSITO/EFECTIVO/TARJETA/YAPE/PLIN` (`:449-467`); métodos específicos se evalúan antes que `CREDITO`.
- **Ítems:** `_parse_wide_item` cubre `[N°] Cant. [Unid.] [Código] Descripción Precio base IGV P. Unit. Subtotal` con importes al final y unidades `NIU/ZZ/UND/KGM/CJA` (`:974-1013`); `_parse_quantity` interpreta `1.0000`/`2.5000` como cantidades y no como miles (`:261-276`); se conserva el encadenado de descripción multilínea y los layouts previos (retail con código, OSE con unidad final, SUNAT SOL).
- **Regresión:** la suite previa de ingestión queda dentro del backend **905 passed, 3 skipped** declarado y evidenciado; este Auditor no la re-ejecutó.
- **Datos sintéticos:** suites con RUC válidos módulo 11 y nombres inventados (`test_imp15_sunat_formats.py:6,17-18`; `test_imp15_ocr_orientation.py:17`); 0 datos privados. Reserva `I02` por nombres de marcas reales usados como emisores ficticios.

### Contratos, seguridad y alcance — **CONFORME**

- **Contratos:** 0 drift (`export-contracts.py --check`) y **42 operaciones / 42 `operationId` únicos** (cálculo propio). La guardia 4/4 consta en `IMP15-T01-contracts.txt` (leída, no re-ejecutada).
- **Seguridad:** sin cambios en validación de archivos, RBAC ni rutas; la transposición EXIF ocurre después del límite de píxeles y se revalida después, por lo que no abre una vía de *image bomb* nueva; sin `dangerouslySetInnerHTML` añadido (el texto del comprobante se renderiza como texto React); sin secretos ni rutas del host (higiene 0).
- **Privacidad/LLM:** 0 llamadas LLM; 0 Docker.
- **Dependencias:** sin cambios en `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` ni `pnpm-lock.yaml`.
- **Alcance:** `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` y `temporary/` sin cambios (`IMP15-T03-auditor-scope.txt`); árbol limpio salvo `.pi/` local.

---

## 3. Hallazgos por severidad

### `L01` — `LOW` · La tolerancia por altura de línea puede fusionar dos filas distintas cuando un valor alto comparte fila

- **Activo:** fidelidad de la reconstrucción de filas A4 (`local_ocr.py`) y, por derivación, de dirección/cliente extraídos.
- **Escenario:** un valor de la misma fila ocupa ≥ ~2.5 líneas de texto (p. ej. dirección larga en caja alta). La tolerancia de la línea pasa a `0.6 × 45 px` y absorbe la fila siguiente situada a ~22 px.
- **Evidencia:** `REPRODUCED` en `IMP15-T03-auditor-ocr-rows.txt` con tokens sintéticos sobre `HEAD d9429ba`:
  `'Direccion: Fecha de Emision: Av. Los Sauces 123, Urb. Santa Rosa, Lima 03/06/2026'`
  (con valor de 2 líneas la salida es correcta). Código: `backend/app/adapters/ocr/local_ocr.py:56,61-76`. Cobertura actual solo con alturas homogéneas: `tests/unit/ingestion/test_imp15_ocr_orientation.py:94-105`.
- **Causa raíz:** la tolerancia se calcula con la altura **máxima** de la línea y se propaga a todos los tokens siguientes, en lugar de medir el hueco vertical entre cajas o acotarse por la altura mediana.
- **Impacto:** dos filas lógicas se unen y las etiquetas se intercalan; la fecha sigue siendo extraíble, pero la dirección puede quedar contaminada con el texto contiguo. **Probabilidad:** baja (exige caja ≥ 2.5× el paso vertical). **Confianza:** alta (reproducción determinista). **Cobertura:** `SUFFICIENT` para el riesgo, `LIMITED` para la frecuencia en documentos reales (0 fixtures reales por diseño).
- **Recomendación:** `REMEDIATE` (o `DEFER` a `P-05b` si el CTO prioriza): acotar la tolerancia por hueco borde-borde o a un múltiplo de la altura mediana y añadir una regresión con valor de 3 líneas + fila siguiente a 1.47× de paso. No bloquea el cierre (no es `CRITICAL`/`HIGH`).

### `L02` — `LOW` · Una fecha impresa después de la tabla de ítems ya no se usa como emisión/vencimiento

- **Activo:** extracción de `issue_date`/`due_date` en tickets y A4 híbridos que imprimen la fecha bajo los totales.
- **Escenario:** el documento tiene una línea de cabecera de tabla (`CANT/DESCRIPCION/...`), por lo que `_header_end` corta antes de los ítems (`receipts.py:1125-1131`); una fecha posterior a los totales ya no se busca (`:1291-1293,1307-1309`), antes sí se encontraba en todo el texto.
- **Evidencia:** `CORROBORATED` por lectura del código y por el residual declarado en `IMP15-T01-developer.md §7.4`; no se reprodujo con fixture (prohibido usar datos reales y las suites no se ejecutan aquí).
- **Causa raíz:** la búsqueda acotada a cabecera se implementó sin *fallback* al texto completo cuando la cabecera no aporta fecha.
- **Impacto:** el comprobante conserva la advertencia `MISSING_ISSUE_DATE` y el campo editable; no se pierde el documento ni se guarda una fecha errónea. **Probabilidad:** media en tickets de POS con fecha al pie; **Confianza:** media-alta; **Cobertura:** `LIMITED`.
- **Recomendación:** `REMEDIATE` en `P-05b`: si la búsqueda en cabecera devuelve `None`, repetir sobre el texto completo (manteniendo la exclusión emisión/vencimiento) y añadir prueba de ticket con fecha al pie. La restricción a cabecera es una instrucción explícita del paquete, por lo que no se considera incumplimiento del `CA-03`.

### `L03` — `LOW` · El contrato de componentes documentado sigue describiendo las tres acciones retiradas

- **Activo:** documentación canónica `docs/architecture/` (fuente para futuros agentes y para `P-05b`).
- **Escenario:** `docs/architecture/04-api-and-component-contract.md:121` afirma que el grupo `import-duplicate-actions` contiene `Cargar nuevamente`, `Reemplazar anterior` y `Eliminar del lote`; el producto ya solo expone `Conservar ambos` y `Reemplazar anterior`, y el descarte se hace con el `Eliminar` de la fila.
- **Evidencia:** `CORROBORATED`: `docs/architecture/04-api-and-component-contract.md:121` frente a `frontend/src/features/library/ImportReviewView.tsx:291-322,1101-1118`. El propio `IMP15-T02-designer.md §7.4` lo declara pendiente para el cierre.
- **Causa raíz:** la tarea prohibía editar contratos/documentación al Designer y el cierre documental de `T03` no incluyó explícitamente este archivo.
- **Impacto:** deriva documental, sin efecto en runtime ni en los contratos OpenAPI/TS (0 drift). **Probabilidad:** determinista; **Confianza:** alta; **Cobertura:** `SUFFICIENT`.
- **Recomendación:** `REMEDIATE` en el cierre de `T03` (Architect): actualizar la línea a las dos decisiones y a las acciones de fila, sin tocar `docs/sdd/packages/P-05-IMP7-*` (histórico append-only).

### `L04` — `LOW` · `other_charges` suma todas las etiquetas y puede duplicar un cargo anidado

- **Activo:** `other_charges` del comprobante y, por derivación, la coherencia subtotal+IGV+cargos frente al total.
- **Escenario:** un comprobante imprime a la vez `OTROS CARGOS 1.00` e `ICBPER 1.00` cuando el segundo ya está incluido en el primero; el nuevo `sum(_amounts_for_labels(..., _OTHER_LABELS))` produce `2.00`.
- **Evidencia:** `INDICATIVE` por lectura del código: `backend/app/domain/receipts.py:414-416,1301` (suma de 4 patrones); la prueba `tests/unit/ingestion/test_imp15_sunat_formats.py:520-525` valida etiquetas por separado, no su coexistencia anidada.
- **Causa raíz:** se pasó de «primer importe encontrado» a «suma de todos los patrones», que es correcto cuando los cargos son independientes (caso SUNAT habitual) pero no distingue anidamiento.
- **Impacto:** `other_charges` inflado en casos concretos y posible advertencia de inconsistencia con el total; el `total_amount` sigue tomándose de la etiqueta `TOTAL`. **Probabilidad:** baja-media; **Confianza:** media; **Cobertura:** `LIMITED`.
- **Recomendación:** `DEFER` a `P-05b` con prueba de coexistencia `OTROS CARGOS` + `ICBPER`/`ISC` y regla de no duplicar el importe contenido.

### `I01` — `INFO` · `inputMode="numeric"` dificulta escribir el guion de la fecha en móvil

- **Evidencia:** `ReceiptEditor.tsx:266`. Es la solución pedida por el paquete (`CA-02`), y la validación exige `YYYY-MM-DD` con guiones; en teclados numéricos el guion no siempre está disponible.
- **Recomendación:** `DEFER`: valorar `inputMode="text"` o autoformato de dígitos a ISO en `P-05b`, sin cambiar el comportamiento de escritorio.

### `I02` — `INFO` · Los fixtures usan nombres de marcas peruanas reales como emisores sintéticos

- **Evidencia:** `tests/unit/ingestion/test_imp15_sunat_formats.py:86,111,136,162` (`NUBEFACT SOLUCIONES S.A.C.`, `Efact Servicios S.A.C.`, `SERVICIOS SUNAT S.A.C.`). No hay datos personales ni RUC reales (los RUC son sintéticos válidos módulo 11).
- **Recomendación:** `DEFER`: renombrar a «Nubefact Demo S.A.C.»/«Facturadora Sintética» para que ninguna evidencia pueda confundirse con un comprobante real.

### `I03` — `INFO` · Cobertura EXIF parcial: orientaciones 6, 3 y sin EXIF

- **Evidencia:** `tests/unit/ingestion/test_imp15_ocr_orientation.py:54-78`. `ImageOps.exif_transpose` cubre 1-8, pero no se prueba 270° (8) ni espejadas (2/4/5/7).
- **Recomendación:** `DEFER`: añadir parametrización 8 y una espejada en `P-05b`.

### `I04` — `INFO` · Mezcla de artefactos entre commits por el árbol compartido

- **Evidencia:** `git show --stat 3b74d98` incluye las capturas `IMP15-T02-*` y el paquete; `627decf` incluye `IMP15-T03-task.md`. Sin impacto en producto ni en pruebas; atribución de autoría imprecisa.
- **Recomendación:** `DEFER` (proceso): separar artefactos por tarea al commitear en bloques con sesiones concurrentes.

### `I05` — `INFO` · `ruff` sobre `tests/` con la config del proyecto arrastra 58 findings preexistentes

- **Evidencia:** `IMP15-T03-auditor-static.txt §6`: I001/RUF100/FURB157/F401/PERF102 en archivos ajenos a IMP15; los dos archivos nuevos no aparecen. Con el alcance canónico (`ruff check backend`) y `--isolated` el resultado es 0.
- **Recomendación:** `DEFER`: definir en `P-05b` el alcance de `ruff` para `tests/` para que la deuda no oculte regresiones nuevas.

### `I06` — `INFO` · Matriz de navegadores de `CA-02` limitada a Edge/Chromium

- **Evidencia:** `IMP15-T03-e2e.md §1` (navegador real `msedge`). Al ser `type="text"`, la ausencia de icono es estructural en todos los motores, pero Firefox/Safari no se ejercitaron.
- **Recomendación:** `DEFER`: si Lino lo requiere, añadir una comprobación visual en Firefox en `P-05b`.

### `I07` — `INFO` · Otros campos de fecha de la app siguen usando el selector nativo

- **Evidencia:** `frontend/src/features/search/components/SearchFilters.tsx:192,203` (`type="date"`). Fuera del alcance de `CA-02` (solo editor de comprobante), pero el mismo patrón visual podría repetirse.
- **Recomendación:** `DEFER`: evaluar consistencia en `P-05b` sin reabrirlo ahora.

---

## 4. Verificación de afirmaciones del bloque

| Afirmación del bloque | Verificación del Auditor | Estado |
|---|---|---|
| Gate E2E 89/89 (88 escenarios + capturas) | Recalculado desde `IMP15-T03-e2e-results.json`: 88 `PASSED`, 0 no-`PASSED`; capturas 16 | `CORROBORATED` |
| 0 `pageerror`, 0 HTTP 5xx | `IMP15-T03-e2e-console.json`: 0 y 0 | `CORROBORATED` |
| Backend 905 passed, 3 skipped (canónico e invertido) | Evidencias `IMP15-T01-backend-{canonical,inverted}.txt` | `CORROBORATED` (no re-ejecutado) |
| Frontend 600/600 | `IMP15-T02-tdd.txt` | `CORROBORATED` (no re-ejecutado) |
| Contratos 0 drift y guardia 4/4 | `--check` propio = 0 drift; 42/42 `operationId`; guardia leída | `REPRODUCED` + `CORROBORATED` |
| Higiene 0 (P4 = 0) | `check-hygiene.py` propio = 0 | `REPRODUCED` |
| 100 % datos sintéticos | Inspección de las 3 suites nuevas y capturas | `CORROBORATED` |
| Sin `temporary/`, sin `STATE.md`/`tasks.md`/`docs/images` | Diff y `git status` propios | `REPRODUCED` |
| E2E sin mocks/muletas | Grep de `battery.py`: 0 `page.route`, 0 `force=True`; escenarios usan API real | `CORROBORATED` |

---

## 5. Confirmaciones (sin hallazgo)

- **`CA-01`:** exactamente 2 acciones en la alerta y ausencia real de `Cargar nuevamente`/`Eliminar del lote` en la alerta y en la fila (código, prueba unitaria, `S85` y captura 360).
- **`CA-02`:** sin `type="date"` en el editor, fecha completa visible, validación estricta de fecha real, error accesible y PATCH ISO/`null`.
- **`CA-03`:** EXIF enderezado en imagen y PDF escaneado con doble validación de píxeles; 6 arquetipos SUNAT + 65 variantes en 90 pruebas; la suite previa no se declara rota.
- **Seguridad:** sin rutas del host, secretos, XSS nuevo, dependencias nuevas, Docker ni LLM; RBAC de reemplazo intacto.
- **Alcance:** sin escrituras en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`; `HEAD d9429ba`, 0 `push`.

---

## 6. Recomendaciones y notas para el cierre (`P-05b`)

1. `L01`/`L02`/`L04`: `REMEDIATE`/`DEFER` con regresiones descritas; ninguna bloquea `P-05-IMP15` (no hay `CRITICAL`/`HIGH`).
2. `L03`: sincronizar `docs/architecture/04-api-and-component-contract.md:121` **antes** de cerrar `T03`, porque es documentación canónica del producto.
3. `I01`–`I07`: registrar en la deuda de `P-05b`; no se acepta ningún riesgo (`0` `RIESGO ACEPTADO`, no hay `G-10`).
4. La conformidad funcional y el conteo definitivo de suites corresponden al Tester independiente y al Gate E2E en curso; este dictamen es estático y no los sustituye.

---

## 7. Firma

- **Auditor:** `auditor` (OpenCode Harness, sesión hija separada) · `2026-12-07`
- Solo lectura de producto/pruebas/contratos; únicamente se escribieron este reporte y tres evidencias en `reports/audits/IMP15/`.
- `P4 = 0` · datos 100 % sintéticos · `temporary/` intacto · sin `Docker`/`LLM` · **0 commit, 0 push**.
