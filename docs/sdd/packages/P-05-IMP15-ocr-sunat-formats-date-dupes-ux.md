# Paquete P-05-IMP15 — Limpieza de botones duplicados en lote, fechas sin ícono superpuesto y mejora integral del parser OCR para formatos SUNAT Perú (A4, PSE/OSE y tickets)

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP15 (pulido de UX y cobertura multi-formato OCR SUNAT previo a `P-05b`)
- **Base verificada:** `HEAD 77d88a7` (`P-05-IMP14` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-07)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP14`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (**PROHIBIDO tocar o borrar `temporary/`**), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 3 mejoras concretas detectadas en la validación manual con comprobantes reales de nuevos formatos peruanos:

1. **Eliminar botones redundantes en alertas de duplicado de «Revisión de lote» (`/import-review`):** retirar **`Cargar nuevamente`** y **`Eliminar del lote`** que se confunden con `Volver a cargar` y `Eliminar` de la fila.
2. **Retirar el ícono de calendario en «Fecha de emisión» y «Vencimiento» (`ReceiptEditor.tsx`):** evitar que el ícono tape el año (`2026` / `aaaa`), mostrando siempre la fecha completa y legible.
3. **Ampliar y robustecer el pipeline OCR + parser SUNAT Perú (`local_ocr.py` + `receipts.py`):** soportar correctamente formatos A4 (2 columnas clave-valor), PSE/OSE peruanos (Nubefact, Efact, Sistedent, Facturalo, Mifact, SUNAT SOL) y tickets 80 mm, incluyendo fotos rotadas (EXIF), etiquetas plurales/variantes y tablas de ítems con 4–7 columnas.

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-03`)

### `CA-01` — Eliminar botones redundantes en «Posible duplicado» (`/import-review`)
- En `frontend/src/features/library/ImportReviewView.tsx` y `dictionaries.ts`:
  - Retirar los botones **`Cargar nuevamente`** y **`Eliminar del lote`** del bloque de alerta `Posible duplicado` (ya existen `Volver a cargar` y `Eliminar` en la misma fila).
  - Dejar acciones claras y sin duplicación:
    - En la alerta de duplicado: **`Conservar ambos`** (`Keep both` — decide conservar este comprobante junto al existente) y **`Reemplazar anterior`** (`Replace existing` — reemplaza el existente al guardar el lote, respetando RBAC `can_replace`).
    - El botón **`Eliminar`** de la fila sirve directamente para descartar el borrador del lote (sin botón duplicado «Eliminar del lote»), y **`Volver a cargar`** reemplaza el archivo de esa fila.
  - Mantener el bloqueo de «Aceptar y guardar todo el lote» hasta que cada duplicado restante tenga una decisión elegida (`Conservar ambos` o `Reemplazar anterior`) o sea eliminado con el botón `Eliminar` de la fila.

### `CA-02` — Campos «Fecha de emisión» y «Vencimiento» sin ícono de calendario superpuesto
- En `frontend/src/features/viewer/ReceiptEditor.tsx` y `frontend/src/styles.css`:
  - Retirar el ícono de calendario que tapa parte del año en **`Fecha de emisión`** y **`Vencimiento`** (usando `<input type="text" placeholder="AAAA-MM-DD" inputMode="numeric" />` con validación de fecha ISO `YYYY-MM-DD` — o eliminando el indicador nativo en todos los navegadores y asegurando ancho suficiente — de forma que **`2026-05-22`** se visualice 100 % completo y sin ningún ícono superpuesto en Chrome, Edge, Firefox y Safari).
  - Validar formato de fecha en cliente (mostrando error claro si la fecha ingresada no es válida `AAAA-MM-DD`) y mantener compatibilidad total con `PATCH /api/v1/documents/{id}/receipt` (que espera ISO `YYYY-MM-DD` o `null`).

### `CA-03` — Mejora integral del OCR y parser para formatos peruanos SUNAT (A4, PSE/OSE y tickets 80 mm)
- **Diagnóstico técnico de fallos reales:**
  1. En comprobantes A4 con bloques clave-valor de 2 columnas (p. ej. `Señores:` / `Dirección:` / `DNI` / `Fecha de emisión:` / `Moneda:` a la izquierda y sus valores a la derecha), el OCR puede separar etiquetas y valores en bloques consecutivos o en líneas separadas por más de 1 línea; `_extract_date()` hoy solo busca en `index` e `index + 1` y pierde `Fecha de emisión`.
  2. `_SUBTOTAL_LABELS` solo reconoce singular (`OPERACION GRAVADA`), fallando ante plurales frecuentes en PSE/OSE peruanos (`OPERACIONES GRAVADAS`, `OP. GRAVADAS`, `TOTAL OP. GRAVADAS`, `TOTAL VALOR VENTA`).
  3. `_extract_currency()` no reconoce `\bSOL\b` singular ni `PEN` / `NUEVOS SOLES` / `USD` / `DOLARES AMERICANOS`.
  4. `_PAYMENT_LABELS` / `_PAYMENT_METHODS` debe cubrir `CONDICION DE PAGO`, `AL CONTADO`, `CREDITO`, `TRANSFERENCIA`, `DEPOSITO`, `YAPE`, `PLIN`, `TARJETA`, `EFECTIVO`.
  5. Tablas de ítems en formatos A4 PSE/OSE (Sistedent, Nubefact, Efact, Facturalo, Mifact, SUNAT SOL): soportar layouts con `Cant. | Descripción | Precio base | IGV | Precio unitario | Subtotal` (sin columna de unidad), `Cant. | Unid. (NIU/ZZ/UND) | Código | Descripción | Valor Unit. | P. Unit. | Importe`, cantidades con hasta 4 decimales (`1.0000`) y descripciones multilínea.
  6. Fotos de comprobantes con rotación EXIF (90°/180°/270°): asegurar `ImageOps.exif_transpose()` en el preprocesamiento de imágenes de `local_ocr.py` y mejorar la reconstrucción por filas horizontales (`y`) para que las columnas izquierda/derecha de una misma fila A4 se reconstruyan en la misma línea lógica antes del parsing.
- **Solución requerida (100 % determinista, local y con pruebas sintéticas):**
  - **`backend/app/adapters/ocr/local_ocr.py`:**
    - Aplicar `ImageOps.exif_transpose()` al cargar imágenes antes del OCR.
    - Reconstruir líneas lógicas agrupando cajas OCR por coordenada vertical (`y` dentro de tolerancia proporcional a la altura de línea) ordenadas de izquierda a derecha (`x`), preservando en la misma línea pares `Etiqueta:   Valor` de comprobantes A4 de 2 columnas.
  - **`backend/app/domain/receipts.py`:**
    - **Fechas (`_extract_date` + `_DATE_LABELS`):** soportar variantes SUNAT/PSE (`Fecha de Emisión`, `F. Emisión`, `Fec. Emisión`, `Fecha Emisión`, `F. de Emisión`, `Emitido el`, `Fecha de Vencimiento`, `F. Vencimiento`, `Fec. Venc.`, `Vencimiento`), formatos `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD.MM.YYYY` y fecha en español (`07 de diciembre de 2026` / `07 Dic 2026`). Añadir emparejamiento de bloques clave-valor separados en 2 columnas (cuando `k` etiquetas van seguidas por `k` valores) y búsqueda acotada en cabecera antes de la tabla de ítems (sin confundir fecha de vencimiento con fecha de emisión).
    - **Montos y etiquetas tributarias:** ampliar `_SUBTOTAL_LABELS` (`OPERACIONES GRAVADAS`, `OP. GRAVADAS`, `OP. GRAVADA`, `GRAVADA`, `SUB TOTAL`, `SUBTOTAL`, `VALOR VENTA`, `TOTAL VALOR VENTA`), `_IGV_LABELS` (`IGV 18%`, `I.G.V.`, `IGV (18.00%)`, `IMPUESTO GENERAL`), `_TOTAL_LABELS` (`IMPORTE TOTAL`, `PRECIO DE VENTA TOTAL`, `TOTAL A PAGAR`, `MONTO TOTAL`, `TOTAL VENTA`, `TOTAL`), `_DISCOUNT_LABELS` y `_OTHER_LABELS` (`ICBPER`, `ISC`, `OTROS CARGOS`, `OTROS TRIBUTOS`), con soporte de bloques 2 columnas cuando etiqueta y monto queden separados.
    - **Moneda y forma de pago:** reconocer `SOL`, `SOLES`, `NUEVOS SOLES`, `PEN`, `S/`, `USD`, `US$`, `DOLARES`, `EUR` y `CONDICION DE PAGO` (`AL CONTADO`, `CONTADO`, `CREDITO`, `TRANSFERENCIA`, `DEPOSITO`, `EFECTIVO`, `TARJETA`, `YAPE`, `PLIN`).
    - **Ítems multi-formato:** añadir soporte al layout A4 de 6 columnas (`Cant. | Descripción | Precio base | IGV | Precio unitario | Subtotal`, sin unidad, con cantidades de hasta 4 decimales y descripción multilínea) y variantes Nubefact/Efact/Facturalo/SUNAT SOL (`NIU`, `ZZ`, `UND`, `KGM`, `CJA`, etc.).
    - **Pruebas TDD (100 % sintéticas — CERO datos privados reales):** añadir suite dedicada en `tests/unit/` cubriendo los 6 arquetipos peruanos SUNAT (ticket térmico 80 mm, A4 2 columnas estilo Sistedent/clínica con etiquetas y valores separados, A4 Nubefact, A4 Efact/OSE, A4 SUNAT SOL y factura al crédito con vencimiento), verificando extracción completa de serie-correlativo, fecha de emisión, moneda, forma de pago, emisor, cliente, subtotal, IGV, total e ítems.

---

## 3. Plan de tareas sugerido

1. **`IMP15-T01` (Backend — OCR orientación/reconstrucción de filas + parser SUNAT multi-formato + TDD):**
   - `CA-03` en `local_ocr.py` y `receipts.py` con batería completa de pruebas sintéticas TDD (RED→GREEN) cubriendo los formatos A4, PSE/OSE y tickets 80 mm.
2. **`IMP15-T02` (Frontend — limpiar botones redundantes en duplicados + quitar ícono de calendario en fechas + TDD):**
   - `CA-01` en `ImportReviewView.tsx` y `CA-02` en `ReceiptEditor.tsx` / `styles.css` bajo TDD (RED→GREEN) en `tests/frontend/`.
   - Actualizar/ampliar cobertura E2E real para `CA-01..CA-03`.
3. **`IMP15-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión del `Auditor` (seguridad/regresiones del parser/OCR, a11y/i18n/Claro/Oscuro).
   - Verificación independiente del `Tester` con Playwright CLI real (Gate E2E Human-Like sin muletas cubriendo `CA-01..CA-03` + regresión completa; **prohibido tocar o borrar `temporary/`**), `pytest` canónico e invertido, `vitest`, `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, `uv audit`, `pnpm audit`, contratos 0 drift / guardia 4/4, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP15/`, `reports/audits/IMP15/` y cierre en `reports/verification/P05-IMP15-architect.md` + actualización de `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP15`

- `CA-01` a `CA-03` `PASSED` por Tester independiente con evidencia real.
- `Auditor`: sin `CRITICAL`/`HIGH`.
- Backend (canónico e invertido), frontend, Gate E2E Human-Like, lint/typecheck/build, `uv audit`, contratos (0 drift, guardia 4/4) y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` **no modificado** (`G-11` cerrado), `0` `git push` (`G-12` cerrado), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para revisión del CTO y validación manual de Lino antes de abrir `P-05b`.
