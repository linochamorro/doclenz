# IMP15-T01 — Cierre del Architect — OCR EXIF/filas y parser SUNAT multi-formato

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T01` · **Riesgo:** 3
- **Base:** `77d88a7` · **Commit:** `3b74d98` · **Fecha:** `2026-12-07` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **OCR:** `ImageOps.exif_transpose()` en imágenes y PDF escaneado antes del OCR, con revalidación del límite de píxeles; filas lógicas con tolerancia `max(0.6·mediana, 0.6·max(altura token, altura línea))` para mantener `Etiqueta: Valor` de A4 en la misma línea sin fusionar filas separadas.
- **Fechas:** variantes SUNAT/PSE y formatos ISO, `/`, `-`, `.` y español completo/abreviado; emisión vs vencimiento; bloques de 2 columnas (k etiquetas + k valores) y búsqueda acotada a cabecera.
- **Montos:** plurales de subtotal, IGV con tasas, totales ampliados, descuentos e `ICBPER`/`ISC`/`OTROS`; moneda `SOL`, `PEN`, `USD`, `US# IMP15-T01 — Cierre del Architect — OCR EXIF/filas y parser SUNAT multi-formato

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T01` · **Riesgo:** 3
- **Base:** `77d88a7` · **Commit:** `3b74d98` · **Fecha:** `2026-12-07` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **OCR:** `ImageOps.exif_transpose()` en imágenes y PDF escaneado antes del OCR, con revalidación del límite de píxeles; filas lógicas con tolerancia `max(0.6·mediana, 0.6·max(altura token, altura línea))` para mantener `Etiqueta: Valor` de A4 en la misma línea sin fusionar filas separadas.
- **Fechas:** variantes SUNAT/PSE y formatos ISO, `/`, `-`, `.` y español completo/abreviado; emisión vs vencimiento; bloques de 2 columnas (k etiquetas + k valores) y búsqueda acotada a cabecera.
- **Montos:** plurales de subtotal, IGV con tasas, totales ampliados, descuentos e `ICBPER`/`ISC`/`OTROS`; moneda , `DOLARES`, `EUR`; pago con `AL CONTADO/CREDITO/TRANSFERENCIA/DEPOSITO/EFECTIVO/TARJETA/YAPE/PLIN`.
- **Ítems:** A4 6 columnas sin unidad, cantidades de hasta 4 decimales, descripción multilínea y unidades `NIU/ZZ/UND/KGM/CJA` con código (Nubefact/Efact/Facturalo/Mifact/SUNAT SOL).
- **TDD:** suite sintética de 6 arquetipos + variantes (90 pruebas); backend **905+905** (+3 skipped); `ruff`/`mypy --strict` (96) 0; contratos 0 drift/guardia 4/4 (42 `operationId`); higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L01` LOW: tolerancia de fila puede fusionar dos filas si un valor muy alto comparte fila (regresión sintética reproducible).
- `L02` LOW: fechas impresas después de la tabla de ítems no se buscan (instrucción de cabecera acotada).
- `L04` LOW: posible doble conteo de `OTROS CARGOS` + `ICBPER`/`ISC` si el recibo los anida.
- `I03` INFO: falta cubrir 270°/espejadas en EXIF.

- Architect: `architect` (OpenCode Harness) · `2026-12-07`
