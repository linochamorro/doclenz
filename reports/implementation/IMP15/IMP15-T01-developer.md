# IMP15-T01 — Backend: OCR EXIF/filas y parser SUNAT multi-formato

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T01` · **Rol:** `developer`
- **Base:** `77d88a7` · **Fecha:** `2026-12-07` · **Estado:** `DONE`
- **Paquete:** `docs/sdd/packages/P-05-IMP15-ocr-sunat-formats-date-dupes-ux.md`
- **Contrato de tarea:** `reports/implementation/IMP15/IMP15-T01-task.md`
- **P4 = 0** · `0` `git commit` / `0` `git push` · Sin Docker, LLM reales ni datos reales.
- **Alcance:** `backend/` y `tests/` (más este reporte y sus evidencias). No se editó `frontend/`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/` ni `temporary/`.
- **G-11:** `temporary/` no fue leído, modificado ni eliminado; las pruebas usan `tests/.tmp` propio de pytest.
- **No autoevaluación:** la conformidad final corresponde a `Tester`, `Auditor` y CTO.

## 1. Resultado por criterio (TDD RED → GREEN)

| Criterio | Resultado | Evidencia |
|---|---|---|
| **CA-03 (OCR)** — `ImageOps.exif_transpose` y filas lógicas con tolerancia por altura | **GREEN** | `evidence/IMP15-T01-red.txt`, `IMP15-T01-green-focused.txt` |
| **CA-03 (parser)** — fechas, montos, moneda/pago e ítems SUNAT multi-formato | **GREEN** | `evidence/IMP15-T01-red.txt`, `IMP15-T01-green-focused.txt`, `IMP15-T01-backend-canonical.txt` |
| **TDD 6 arquetipos sintéticos** (ticket 80 mm, A4 2 columnas, Nubefact, Efact/OSE, SUNAT SOL, crédito con vencimiento) | **GREEN 90/90** | `IMP15-T01-red.txt`, `IMP15-T01-green-focused.txt` |
| **Contratos** (0 drift, guardia 4/4) | **GREEN sin regeneración** | `evidence/IMP15-T01-contracts.txt` |

### RED real (antes del código productivo)

Se escribieron las dos suites nuevas y se ejecutaron sobre `HEAD 77d88a7` con el
código productivo **sin modificar** (stash temporal de `local_ocr.py` y
`receipts.py`, restaurado después): **44 failed, 46 passed**
(`evidence/IMP15-T01-red.txt`).

Fallos por arquetipo/variante:

| Bloque | RED (fallos / pruebas) | Motivo raíz observado |
|---|---|---|
| Ticket 80 mm | 1 / 3 | `F. Emisión:` no reconocida como fecha de emisión |
| A4 2 columnas (bloques) | 3 / 3 | etiquetas y valores en bloques separados no se emparejaban |
| A4 Nubefact | 2 / 3 | fecha en español (`07 de diciembre de 2026`) e ítems con unidad/código no extraídos |
| A4 Efact/OSE | 2 / 3 | `F. Vencimiento:` no reconocida; nombre del cliente perdido |
| A4 SUNAT SOL | 3 / 3 | `F. de Emisión:`/`Vencimiento` y cantidades `1.0000` no soportadas |
| Factura al crédito | 3 / 3 | `Emitido el:`/`Fec. Venc.`, tabla de 6 columnas y bloque de montos |
| Variantes (fechas/montos/moneda/pago/ítems) | 27 / 63 | plurales, `DD.MM.YYYY`, español, `TRANSFERENCIA`/`DEPOSITO`, layout ancho |
| OCR | 3 / 7 | EXIF 90° sin transponer; par de 2 columnas partido por caja alta; fecha no leída |

Nota honesta: algunas pruebas pasaban ya (formatos previos, montos singulares y
unidades `UNI`) porque el parser existente cubría esos casos; se conservaron como
regresión dentro de la misma suite.

### GREEN

- Suites nuevas: **90/90** (`83` parser + `7` OCR) en `IMP15-T01-green-focused.txt`.
- Backend completo: **905 passed, 3 skipped** canónico e invertido (`+90`
  respecto de la línea base `815`).

## 2. CA-03 — OCR (`backend/app/adapters/ocr/local_ocr.py`)

- **Orientación EXIF:** al cargar una imagen se valida el tamaño original y se
  aplica `PIL.ImageOps.exif_transpose()` antes de `_recognize`; se revalida el
  límite de píxeles tras la transposición. El mismo enderezado se aplica a la
  imagen renderizada de un PDF escaneado.
- **Filas lógicas:** `_render_visual_tokens` conserva la agrupación por `y` y el
  orden por `x`, pero la tolerancia pasa a ser
  `max(0.6 × altura mediana, 0.6 × max(altura del token, altura de la línea))`.
  Así un valor A4 con caja más alta que su etiqueta permanece en la misma línea
  lógica, sin fusionar filas verticalmente separadas.
- **Pruebas:** rotación EXIF 90° (200×120 → 120×200), EXIF 180° (dimensiones
  intactas), imagen sin EXIF (intacta), par 2 columnas con valor alto, filas
  separadas que no se fusionan, orden izquierda→derecha y reconstrucción de
  cabecera A4 que alimenta al parser (fecha + moneda).

## 3. CA-03 — Parser (`backend/app/domain/receipts.py`)

### Bloques de 2 columnas

- `_merge_scalar_blocks` detecta `k ≥ 2` etiquetas consecutivas seguidas de `k`
  valores y solo fusiona cuando cada valor encaja con el tipo de su etiqueta
  (fecha, moneda, pago, tipo/número de documento, nombre, dirección o monto).
  Con una sola etiqueta se mantiene la lógica previa «misma línea o línea
  siguiente», por lo que tickets y layouts previos no cambian.
- La búsqueda de fechas se acota a la cabecera previa a la tabla de ítems
  (`_header_end` sobre las líneas ya normalizadas).

### Fechas

- Etiquetas de emisión: `Fecha de Emisión`, `Fecha Emisión`, `F. Emisión`,
  `Fec. Emisión`, `F. de Emisión`, `Emitido el` y `Fecha` genérica.
- Etiquetas de vencimiento: `Fecha de Vencimiento`, `Fecha Vencimiento`,
  `F. Vencimiento`, `Fec. Venc.`, `Vencimiento`.
- La extracción de emisión excluye explícitamente líneas de vencimiento: una
  factura con solo `Fecha de Vencimiento` deja `issue_date = None` y llena
  `due_date`.
- Formatos: `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY`, español con
  mes completo (`07 de diciembre de 2026`) y abreviado (`07 Dic 2026`).

### Montos y tributos

- `_SUBTOTAL_LABELS`: `OPERACIONES GRAVADAS`, `OP. GRAVADAS`, `TOTAL OP.
  GRAVADAS`, `TOTAL VALOR VENTA`, `VALOR VENTA`, singulares y `SUB TOTAL`.
- `_IGV_LABELS`: `IGV 18%`, `I.G.V.`, `IGV (18.00%)`, `IMPUESTO GENERAL` (las
  tasas entre paréntesis o con `%` nunca se toman como importe).
- `_TOTAL_LABELS`: `IMPORTE TOTAL`, `PRECIO DE VENTA TOTAL`, `TOTAL A PAGAR`,
  `MONTO TOTAL`, `TOTAL VENTA`, `TOTAL`.
- `_DISCOUNT_LABELS` acepta `DESCUENTO(S)`/`TOTAL DESCUENTOS`;
  `ICBPER`, `ISC`, `OTROS CARGOS` y `OTROS TRIBUTOS` se **suman** en
  `other_charges` (antes solo se capturaba la primera etiqueta).
- `_amounts_for_labels` conserva la prioridad por patrón (subtotal/IGV/total
  toman el primero) y mantiene la suma de cargos adicionales.

### Moneda y pago

- Moneda: `SOL`, `SOLES`, `NUEVOS SOLES`, `PEN`, `S/`, `USD`, `US$`, `DOLARES`,
  `DOLARES AMERICANOS` y `EUR`, tanto en `Moneda:` como en el texto completo.
- Pago: `CONDICION DE PAGO`, `FORMA DE PAGO`, `MEDIO DE PAGO` con `AL CONTADO`,
  `CONTADO`, `CREDITO`, `TRANSFERENCIA`, `DEPOSITO`, `EFECTIVO`, `TARJETA`,
  `YAPE` y `PLIN` (métodos específicos se evalúan antes que `CREDITO`).

### Ítems

- `_parse_wide_item` soporta filas con importes al final:
  `[N°] Cant. [Unid.] [Código] Descripción Precio base IGV P. Unit. Subtotal`,
  `Cant. Descripción Precio Unitario Importe` y variantes con
  `NIU/ZZ/UND/KGM/CJA`; ignora el código numérico y toma
  `amounts[-2]` como precio unitario y `amounts[-1]` como importe.
- `_parse_quantity` interpreta correctamente cantidades con hasta 4 decimales
  (`1.0000`, `2.5000`), que `_parse_amount` habría leído como miles.
- Se conserva la descripción multilínea (continuación tras el ítem) y los
  layouts previos: térmico POS, retail con código inicial, OSE con unidad al
  final y A4 SUNAT SOL.

## 4. Contratos

No se modificó ningún schema ni `operationId`. Verificación:
`export-contracts.py --check` → **contratos sincronizados y hashes válidos**;
`test_contract_guard.py` → **4/4 PASSED** (0 drift).

## 5. Verificación ejecutada

| Comprobación | Comando | Resultado |
|---|---|---|
| RED nuevas suites | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit/ingestion/test_imp15_*.py -q` (código productivo en stash) | **44 failed, 46 passed** |
| GREEN nuevas suites | mismo comando con el código final | **90 passed** |
| Backend canónico | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/unit tests/integration tests/evals -q` | **905 passed, 3 skipped** |
| Backend invertido | `uv run --project backend python -m pytest -c backend/pyproject.toml tests/evals tests/integration tests/unit -q` | **905 passed, 3 skipped** |
| Regresión ingestión/OCR | `pytest tests/unit/ingestion -q` | **322 passed, 2 skipped** |
| Ruff (config del proyecto) | `uv run --project backend ruff check backend <suites nuevas>` | **All checks passed** |
| Ruff aislado en suites nuevas | `uv run --project backend ruff check --isolated <suites nuevas>` | **All checks passed** |
| Mypy estricto | `uv run --project backend mypy --strict backend/app tools/scripts` | **96 archivos, 0 errores** |
| Contratos | `export-contracts.py --check` + `test_contract_guard.py -q` | **0 drift, 4/4** |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Desglose aritmético de la suite nueva: **90 = 83 parser + 7 OCR**;
parser **83 = 18 arquetipos (6 × 3) + 65 variantes**
(18 fechas, 22 montos/tributos, 18 moneda/pago, 7 ítems).

## 6. Evidencias

- `reports/implementation/IMP15/evidence/IMP15-T01-red.txt`
- `reports/implementation/IMP15/evidence/IMP15-T01-green-focused.txt`
- `reports/implementation/IMP15/evidence/IMP15-T01-backend-canonical.txt`
- `reports/implementation/IMP15/evidence/IMP15-T01-backend-inverted.txt`
- `reports/implementation/IMP15/evidence/IMP15-T01-static.txt`
- `reports/implementation/IMP15/evidence/IMP15-T01-contracts.txt`
- `reports/implementation/IMP15/evidence/IMP15-T01-hygiene.txt`

Todas las evidencias están normalizadas (`<PROJECT_ROOT>`/`<VENV>`), sin rutas
absolutas del host, secretos ni datos reales.

## 7. Incidencias y observaciones

1. **Alcance concurrente:** la sesión de `IMP15-T02` (Designer) modificó
   `frontend/` y `tests/frontend/` durante esta tarea. No se tocó ese código ni
   sus artefactos; el árbol compartido queda tal como estaba.
2. **Ruff `FURB157`/`I001` en las suites nuevas:** se normalizaron imports y
   constructores `Decimal` en los dos archivos nuevos; `backend/` no requirió
   cambios de estilo adicionales.
3. **Límite del emparejamiento 2 columnas:** se exige un bloque de `k ≥ 2`
   etiquetas consecutivas y `k` valores compatibles. Una etiqueta aislada con el
   valor dos o más líneas después sigue dependiendo de la lógica previa
   «misma línea / línea siguiente»; los documentos sintéticos y la suite
   existente quedan verdes, pero es el residual natural de esta heurística.
4. **Búsqueda de fechas acotada:** por contrato, solo se buscan fechas antes de
   la tabla de ítems; una fecha impresa después de los totales no se usará como
   emisión/vencimiento.
5. **Sin `RIESGO ACEPTADO`** ni `G-10`; los residuales quedan para la revisión de
   `Tester`/`Auditor`.

No se realizó commit ni push. La validación independiente queda pendiente de
`Tester`, `Auditor` y del CTO.
