# IMP15-T01 — Backend: OCR EXIF/filas y parser SUNAT multi-formato

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T01` · **Riesgo:** 3
- **Base:** `77d88a7` · **Fecha:** `2026-12-07` · **P4 = 0**
- **G-11 ESTRICTO:** NO tocar ni borrar `temporary/` (ni `Remove-Item` sobre él).
- **Paquete:** `docs/sdd/packages/P-05-IMP15-ocr-sunat-formats-date-dupes-ux.md`

## 1. OCR (`backend/app/adapters/ocr/local_ocr.py`)
- Aplicar `PIL.ImageOps.exif_transpose()` al cargar imágenes (y antes de `_recognize`) para fotos rotadas 90/180/270.
- Reforzar la reconstrucción de líneas lógicas por fila visual (tolerancia proporcional a altura, orden por `x`) para que bloques A4 de 2 columnas conserven `Etiqueta: Valor` en la misma línea; cubrir con pruebas de tokens sintéticos (misma fila, filas separadas, alturas distintas).

## 2. Parser (`backend/app/domain/receipts.py`)
- **Fechas:** variantes `Fecha de Emisión`, `F. Emisión`, `Fec. Emisión`, `Fecha Emisión`, `F. de Emisión`, `Emitido el`, `Fecha de Vencimiento`, `F. Vencimiento`, `Fec. Venc.`, `Vencimiento`; formatos `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY` y español (`07 de diciembre de 2026`, `07 Dic 2026`). Emparejamiento posicional de bloques de 2 columnas (`k` etiquetas seguidas de `k` valores) y búsqueda acotada en cabecera antes de ítems; nunca confundir emisión con vencimiento.
- **Montos:** `_SUBTOTAL_LABELS` con plurales (`OPERACIONES GRAVADAS`, `OP. GRAVADAS`, `TOTAL OP. GRAVADAS`, `TOTAL VALOR VENTA`, `VALOR VENTA`), `_IGV_LABELS` (`IGV 18%`, `I.G.V.`, `IGV (18.00%)`, `IMPUESTO GENERAL`), `_TOTAL_LABELS` (`IMPORTE TOTAL`, `PRECIO DE VENTA TOTAL`, `TOTAL A PAGAR`, `MONTO TOTAL`, `TOTAL VENTA`, `TOTAL`), `_DISCOUNT_LABELS` y `_OTHER_LABELS` (`ICBPER`, `ISC`, `OTROS CARGOS`, `OTROS TRIBUTOS`), con montos en línea o en bloque de valores separado.
- **Moneda/pago:** `SOL`, `SOLES`, `NUEVOS SOLES`, `PEN`, `S/`, `USD`, `US$`, `DOLARES`, `EUR`; `CONDICION DE PAGO` y métodos `AL CONTADO`, `CONTADO`, `CREDITO`, `TRANSFERENCIA`, `DEPOSITO`, `EFECTIVO`, `TARJETA`, `YAPE`, `PLIN`.
- **Ítems:** layout A4 6 columnas sin unidad (`Cant. | Descripción | Precio base | IGV | Precio unitario | Subtotal`), cantidades hasta 4 decimales, descripción multilínea; variantes Nubefact/Efact/Facturalo/Mifact/SUNAT SOL con unidades `NIU`, `ZZ`, `UND`, `KGM`, `CJA` y código; no romper layouts existentes.

## 3. TDD
- Nueva suite 100 % sintética (cero datos reales) con **6 arquetipos**: ticket 80 mm, A4 2 columnas con etiquetas/valores separados, A4 Nubefact, A4 Efact/OSE, A4 SUNAT SOL y factura al crédito con vencimiento. Verificar serie-correlativo, emisión, moneda, pago, emisor, cliente, subtotal, IGV, total e ítems.
- RED real antes del código; GREEN después; mantener suite existente de receipts/OCR sin regresión.
- Backend canónico e invertido, `ruff`, `mypy --strict`, contratos (sin cambios esperados, 0 drift/guardia 4/4), `check-hygiene.py = 0`.
- Reporte `reports/implementation/IMP15/IMP15-T01-developer.md` + evidencias `IMP15-T01-*`. Sin commit/push.

## Prohibiciones
`frontend/`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, **`temporary/`**; Docker; LLM; datos reales; rutas de host. No te autoapruebes.

- Architect: `architect` · `2026-12-07`
