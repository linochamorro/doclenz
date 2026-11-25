# Paquete de fase — `P-05-IMP2`: Extractor SUNAT multi-formato, reconstrucción visual OCR/PDF y Visor limpio

- **Proyecto:** DocLenz (`T2` — Webapp fullstack)
- **Fase / Bloque:** Fase Final — Bloque de Mejora 2 **`P-05-IMP2`** (`IMP2-T01`..`IMP2-T03`)
- **Harness asignado:** `OpenCode` (único harness activo; 0 paralelismo)
- **Riesgo máximo del bloque:** `2` (sin cambios de esquema de BD ni nuevas dependencias; toca pipeline OCR/PDF, dominio de extracción SUNAT, endpoint de re-extracción y Visor frontend)
- **Fecha de emisión:** `2026-11-24` · **Aprobado por Lino:** `2026-11-24` (Opción 2: estrictamente **Boletas y Facturas SUNAT Perú**; constancias de pasarela de pago sin serie SUNAT se rechazan como `NOT_A_RECEIPT`)
- **Carpeta de reportes del bloque:** `reports/implementation/IMP2/` · **Cierre de bloque:** `reports/verification/P05-IMP2-architect.md`

---

## 1. Objetivo verificable del bloque

Resolver todos los hallazgos detectados en la Ronda 2 de pruebas exploratorias de Lino con comprobantes reales peruanos:
1. Reconstruir líneas visuales por coordenadas `(y, x)` en `LocalOcrAdapter` (tanto para `RapidOCR` usando `bbox` como para `PyMuPDF` usando ordenamiento visual) para que etiquetas, montos y tablas de ítems conserven su alineación real.
2. Corregir el algoritmo oficial del dígito verificador RUC SUNAT Perú `(5, 4, 3, 2, 7, 6, 5, 4, 3, 2)` y la regla `10 → 0 / 11 → 1` (eliminando falsos positivos en RUCs válidos).
3. Mejorar `backend/app/domain/receipts.py` para extraer automáticamente todos los campos principales e ítems en los **4 formatos reales de Boletas y Facturas SUNAT Perú** (ticket térmico POS, PDF OSE/efact, PDF retail multicolumna con código de producto y Factura Electrónica A4 SUNAT SOL/Nubefact al contado o crédito), manteniendo rechazo estricto de no-comprobantes (incluyendo constancias de pasarela de pago sin serie SUNAT → `422 NOT_A_RECEIPT`) e ilegibles (`422 UNREADABLE_RECEIPT`).
4. Exponer `POST /api/v1/documents/{document_id}/reextract`, regenerar contratos OpenAPI/TS y limpiar `DocumentView.tsx` retirando la tarjeta vacía heredada «Campos extraídos» para mostrar «Datos del comprobante» directamente en la columna derecha junto al texto OCR, con botón «Re-extraer datos».
5. Verificar todo con pruebas TDD 100 % **sintéticas** (jamás datos privados reales), Gate E2E Human-Like real, capturas renovadas del Visor y DoD en `0`. **Detenerse al cerrar `IMP2-T03`** para validación de Lino antes de `P-05b` (`F05-T05`, `G-11`, `G-12`).

---

## 2. Alcance y exclusiones

### Incluye (`IMP2-T01`..`IMP2-T03`)
- **Backend:** `backend/app/adapters/ocr/local_ocr.py`, `backend/app/domain/receipts.py`, `backend/app/modules/receipts/`, `backend/app/modules/ingestion/`, `backend/app/modules/evals/`, `tests/{unit,integration,evals,e2e}/`.
- **Contratos:** `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`.
- **Frontend:** `frontend/src/features/viewer/`, `frontend/src/shared/api/`, `frontend/src/shared/i18n/`, `frontend/src/styles.css`, `tests/frontend/`.
- **Evidencia y estado:** `docs/images/imp-05-viewer-receipt-items-{light,dark}.png`, `docs/sdd/tasks.md`, `STATE.md`, `reports/implementation/IMP2/`, `reports/verification/P05-IMP2-architect.md`.

### Excluye (PROHIBIDO en `P-05-IMP2`)
- **NO** aceptar constancias de pasarela de pago (PayU/Niubiz/etc.) sin serie SUNAT: solo **`boleta`** y **`factura`** SUNAT Perú.
- **NO** incluir datos privados ni archivos reales en el repositorio, pruebas, capturas ni reportes (100 % datos sintéticos).
- **NO** ejecutar `F05-T05`, **NO** borrar `temporary/` (`G-11`), **NO** hacer `git push` ni crear remoto (`G-12`), **NO** instalar paquetes nuevos (`G-8`), **NO** usar Docker (`G-7`), **NO** llamar APIs LLM reales (`G-5`), **NO** escribir en `%TEMP%`.

---

## 3. Especificación técnica detallada por tarea

### `IMP2-T01` — Backend: Reconstrucción visual OCR/PDF + Extractor SUNAT multi-formato + Fix RUC + Endpoint `reextract` (`Riesgo 2`)
1. **Reconstrucción visual por coordenadas `(y, x)` en `backend/app/adapters/ocr/local_ocr.py`:**
   - En `_recognize(image)`: leer cada `item = [bbox, text, score]` de RapidOCR, calcular centro vertical `y_mid` y altura de caja, agrupar en líneas visuales las cajas cuya distancia vertical esté dentro de una tolerancia proporcional a la altura de línea (ej. `<= 0.6 * median_height`), ordenar las líneas de arriba a abajo y los tokens dentro de cada línea de izquierda a derecha (`x_min`), uniéndolos con espacio simple (o separador de columna consistente).
   - En `_extract_pdf(content)`: usar `page.get_text("words")` (o `sort=True` con agrupación por coordenada `y` y orden `x`) para reconstruir líneas en orden de lectura visual real, evitando que los encabezados de tabla aparezcan debajo de las filas o que columnas adyacentes se mezclen. Mantener fallback a OCR si el PDF no tiene capa de texto.
2. **Fix oficial de RUC SUNAT Perú (`backend/app/domain/receipts.py`):**
   - Corregir `_FACTOR_WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)`.
   - Corregir cálculo: `diff = 11 - (weighted % 11)`; `expected = 0 if diff == 10 else (1 if diff == 11 else diff)`.
   - Mantener `INVALID_RUC_CHECK_DIGIT` como warning no bloqueante (nunca rechaza un comprobante).
3. **Series y correlativos SUNAT reales (estrictamente `boleta` y `factura`):**
   - Aceptar series SUNAT alfanuméricas reales de 4 caracteres: `([FB][A-Z0-9]{3}|E[B0-9][0-9]{2})` (ej. `F001`, `FA01`, `FE01`, `E001`, `B001`, `B202`, `BH37`, `BA01`, `EB01`) seguidas de separador `-` (con espacios opcionales) y correlativo de **1 a 8 dígitos** (`\d{1,8}`).
   - Exigir además al menos una señal estructural fuerte (marcador `BOLETA`/`FACTURA`, RUC de 11 dígitos o etiqueta de monto/IGV/total).
   - Rechazar como `422 NOT_A_RECEIPT` tanto documentos ajenos (cartas, contratos, historias) como **constancias de pasarela de pago** (que tengan «transacción aprobada» / «referencia de pago» / «total pagado» pero carezcan de tipo y serie SUNAT).
4. **Extractor SUNAT consciente de secciones y multilínea (`backend/app/domain/receipts.py`):**
   - **Separación de zonas Emisor vs. Cliente:**
     - *Emisor:* buscar razón social por etiqueta (`Razón Social:`, `Emisor:`, `Empresa:`, `Proveedor:`) o, si no tiene etiqueta, tomar las líneas limpias de cabecera previas al primer `RUC:` (ignorando slogans/etiquetas cortas y duplicados). Capturar `issuer_ruc` desde la zona del emisor (junto a `RUC:` / `R.U.C.:` en cabecera o caja de comprobante). Capturar `issuer_address` aceptando `Dom. Fiscal:`, `Domicilio Fiscal:`, `Dirección:`, `Dir.:` **solo dentro de la zona del emisor** (antes de `Señor(es):`/`Cliente:`/`Tipo de Doc:`), uniendo continuación multilínea cuando la línea siguiente no comienza con nueva etiqueta (p. ej. distrito/ciudad como `de surco` o `Lima-Lima-Surquillo`).
     - *Cliente / Receptor:* detectar inicio por `Señor(es):`, `Cliente:`, `Adquirente:`, `Tipo de Doc:`, `DOCUMENTO:`, `DNI/RUC:`, `N° Documento:`. Soportar valor en la **misma línea o en la línea siguiente** (sin consumir otra etiqueta como valor). En **Facturas**, extraer el **segundo RUC** (el del cliente) sin pisar `issuer_ruc`. Mapear `DOC. NACIONAL DE IDENTIDAD` / `DNI` (u 8 dígitos) → `DNI`; `RUC` (u 11 dígitos) → `RUC`; `CE` / `CARNET` → `CE`; `PASAPORTE` → `PASAPORTE`. Capturar `customer_address` desde `Dirección del Cliente:` o `Dirección:` dentro de la zona del cliente (si está vacía, devolver `None` y **nunca** capturar encabezados como `PRODUCTO`).
   - **Fechas, hora, moneda y forma de pago:**
     - `issue_date`: `Fecha de Emisión:` / `Fecha:` en la misma línea o la siguiente (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`).
     - `issue_time`: `HH:MM`, `HH:MM:SS` o `HH:MM AM/PM` (convertida a formato 24h `HH:MM`, p. ej. `01:04 PM` → `13:04`).
     - `due_date`: `Fecha de Vencimiento:` / `Vencimiento:` (incluyendo facturas al crédito).
     - `currency`: detectar desde `Tipo de Moneda:` / `Moneda:` (`SOLES`/`NUEVOS SOLES`/`PEN` → `PEN`; `DOLARES`/`DÓLARES AMERICANOS`/`USD` → `USD`; `EUROS`/`EUR` → `EUR`), o inferir de `SON: ... SOLES` / `S/` / `S/.` vs `US$` / `DOLARES`.
     - `payment_method`: detectar `Forma de pago:`, `Condición:`, `Condicion:`, `Medio de pago:` (misma línea o siguiente: `Contado`, `Crédito`, `Efectivo`, `Tarjeta`, `Yape`, `Plin`, etc.).
   - **Montos multilínea tolerantes a formato y ruido OCR:**
     - Aceptar el valor en la misma línea **o** en la línea siguiente, tolerando prefijos `S/`, `S/.`, `US$`, `$`, ruido OCR común `Si` (cuando sustituye a `S/`), paréntesis de porcentaje `(18.00)` / `(18%)` y separadores de miles.
     - `subtotal`: `Op. Gravada`, `Operación Gravada`, `OP. GRAVADAS`, `Gravada`, `Sub Total Ventas`, `Sub Total`, `Subtotal`, `Valor Venta`.
     - `tax_igv`: `IGV(18.00)`, `I.G.V. (18%)`, `IGV 18%`, `IGV S/`, `IGV`.
     - `discount_amount`: `Descuento Global`, `Total Descuentos`, `Descuento`, `Dscto`.
     - `other_charges`: suma o valor de `Otros Cargos`, `ISC`, `ICBPER`, `Otros Tributos` cuando > 0 (o `0.00` si presente).
     - `total_amount`: `IMPORTE TOTAL`, `TOTAL A PAGAR`, `MONTO TOTAL`, `TOTAL VENTA`, `TOTAL`.
   - **Extractor multi-layout de ítems (`receipt_items`):**
     - Localizar bloque entre el encabezado de tabla (`PRODUCTO`/`DESCRIPCIÓN`/`CÓDIGO`/`ITEM`/`CANT`) y la sección de totales (`SON:`, `Exonerada`, `Inafecta`, `Gravada`, `Operación Gravada`, `Op. Gravada`, `Sub Total`, `Valor Venta`, `IGV`, `TOTAL`, `FORMA DE PAGO`).
     - Soportar los 4 formatos reales:
       1. **Retail con código inicial:** `<código_8-14d> <descripción> <cant> <unidad> <p_unit> [<p_unit_x_cant>] [<descuento>] <importe_total>`.
       2. **OSE / efact (y columnas con valor unitario/bruto/descuento/UM/importe):** `<item_n> <cant> <descripción> <p_unit> [<val_unit>] [<v_bruto>] [<desc>] <UM> <importe>` (tanto en línea visual unificada como en bloque columnar).
       3. **Factura A4 clásica (SUNAT SOL / Nubefact):** `<cant> <unidad> <descripción> <p_unit> <importe>` (incluyendo continuación de descripción en línea siguiente).
       4. **Ticket térmico POS:** bloque `PRODUCTO / CANT / U.M / P.UN / IMP` tanto en filas unificadas por `bbox` como en bloques verticales de líneas consecutivas (descripción + cantidad + unidad + precio unitario + importe + continuación de descripción).
     - Numerar `line_number` secuencialmente `1..N`, evitando capturar encabezados o ruido de 1 letra como `"D"`.
5. **Nuevo endpoint `POST /api/v1/documents/{document_id}/reextract`:**
   - Autenticado (`Depends(current_user)`, disponible para `admin` y `user`), con origen protegido igual que `PATCH`.
   - Re-ejecuta la extracción desde el archivo almacenado en `StoragePort` (o páginas almacenadas si el archivo no requiere re-OCR), actualiza `receipts` + `receipt_items` + `documents.title`/`document_date` + chunk estructurado de búsqueda, fija `is_manually_edited = False` y `updated_by = user.id`, y devuelve `DocumentDetailResponse`.
   - Si el archivo almacenado no clasifica (caso extremo), devuelve `422` con código estable sin corromper los datos existentes.
6. **Pruebas TDD 100 % sintéticas y *Evals*:**
   - Añadir fixtures sintéticos de los 4 layouts reales (ticket térmico POS sintético con ruido `Si` + continuación de dirección + ítem multilínea, PDF OSE/efact sintético, PDF retail 8 columnas con serie alfanumérica `BH37-12345`, Factura A4 SUNAT SOL sintética con 2 RUCs + `E001-1472` + crédito/vencimiento) + negativo sintético de pasarela de pago (`NOT_A_RECEIPT`).
   - Actualizar *Evals* (`synthetic-receipts-evals-v1`) incluyendo estos layouts sintéticos y verificando precisión de extracción sin regresión.

### `IMP2-T02` — Contratos OpenAPI/TS + Visor Limpio + Botón «Re-extraer datos» (`Riesgo 2`)
1. **Regenerar contratos congelados:** `openapi-v1.json`, `frontend/src/shared/api/schema.ts`, `contracts-manifest.json`; verificar `export-contracts.py --check = 0` y `test_contract_guard.py` en verde.
2. **Limpieza del Visor (`frontend/src/features/viewer/DocumentView.tsx` y `ReceiptEditor.tsx`):**
   - Cuando `receipt !== null`, **ocultar por completo** la tarjeta legacy vacía «Campos extraídos» (`viewer-fields`) y colocar **`ReceiptEditor` («Datos del comprobante»)** directamente en la columna derecha del `.viewer-grid` junto al panel de páginas/texto OCR (manteniendo diseño responsive limpio en móvil `390×844` y escritorio `1440×900`, cero gradientes, WCAG AA Claro/Oscuro).
   - Añadir botón **«Re-extraer datos» / «Re-extract data»** en el encabezado de `ReceiptEditor` (o acciones del visor) conectado al hook `useReextractReceipt(id)` → `POST /api/v1/documents/{id}/reextract`, con estados normal, cargando (`aria-busy`), confirmación y error traducidos en ES/EN.
   - Asegurar que los campos extraídos (cabecera, emisor, cliente, montos, tabla de ítems y alertas) se sincronizan correctamente cuando llegan del backend o tras «Re-extraer datos» (sin quedarse en blanco por estado desactualizado de `useEffect`).
3. **Pruebas frontend TDD (`tests/frontend/`):** verificar que para un comprobante no aparece «Campos extraídos» legacy, que «Datos del comprobante» aparece directamente con todos los campos e ítems poblados y que «Re-extraer datos» invoca el endpoint y refresca el formulario.

### `IMP2-T03` — Gate E2E Human-Like real + Capturas del Visor + DoD (`Riesgo 2`)
1. **Ampliar Gate E2E Human-Like (`tests/e2e/`, `continue-on-failure`, 0 muletas, 0 `page.route`, 0 mocks):**
   - Subir en navegador real los **4 tipos sintéticos realistas** (Boleta ticket térmico PNG renderizada con ruido/layout vertical, Boleta PDF estilo OSE, Boleta PDF retail serie `BH37-12345`, Factura PDF A4 SUNAT SOL con 2 RUCs + serie `E001-1472` + crédito) y verificar en pantalla que **todos los campos e ítems aparecen auto-rellenados** (emisor, RUC sin falsa alerta, dirección, cliente, subtotal, IGV, total e ítems) y que **no existe** la tarjeta vacía «Campos extraídos».
   - Subir una **constancia de pago de pasarela sintética (PDF)** y verificar rechazo `422 NOT_A_RECEIPT` en la UI sin guardar fila ni archivo.
   - Probar en vivo el botón **«Re-extraer datos»** en el visor tras editar manualmente un campo y comprobar que restaura los valores extraídos y persiste tras F5.
2. **Renovar capturas del Visor:** actualizar `docs/images/imp-05-viewer-receipt-items-light.png` y `docs/images/imp-05-viewer-receipt-items-dark.png` mostrando el nuevo visor limpio lado a lado con datos e ítems reales sintéticos auto-completados.
3. **DoD completo y parada obligatoria:**
   - Suite backend completa en orden canónico e invertido (`0 failed`), frontend (`0 failed`), E2E (`0 failed`), `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` tras cada escritura de evidencia, y teardown (`0` listeners en 8000/5173, `0` archivos en `%TEMP%`).
   - Entregar `reports/verification/P05-IMP2-architect.md`, actualizar `docs/sdd/tasks.md` y `STATE.md`, commit local sin push y **detenerse** para que Lino valide sus comprobantes reales antes de `P-05b`.

---

## 4. Criterios de aceptación verificables (`CA-01`..`CA-09`)

| ID | Criterio verificable | Verifica | Evidencia |
|---|---|---|---|
| `CA-01` | Reconstrucción visual `(y, x)` en `LocalOcrAdapter` (RapidOCR `bbox` y PyMuPDF) + fix algoritmo RUC SUNAT `(5,4,3,2,7,6,5,4,3,2)` con regla `10→0/11→1` (≥ 8 pruebas) | Tester | `reports/implementation/IMP2/IMP2-T01-tester.md` |
| `CA-02` | Extractor SUNAT captura automáticamente cabecera, emisor, dirección, cliente/DNI/RUC (incluyendo 2 RUCs en facturas), moneda, forma de pago, montos multilínea e ítems en los 4 layouts sintéticos reales (térmico POS, OSE, retail `BH37`, factura A4 `E001`), y rechaza pasarela de pago sin serie SUNAT como `NOT_A_RECEIPT` (≥ 20 pruebas) | Tester | `reports/implementation/IMP2/IMP2-T01-tester.md` |
| `CA-03` | `POST /api/v1/documents/{id}/reextract` funciona para `admin` y `user`, actualiza BD e índice sin huérfanos, y *Evals* actualizados pasan sin regresión (≥ 6 pruebas + suite backend completa en ambos órdenes `0 failed`) | Tester | `reports/implementation/IMP2/IMP2-T01-tester.md` |
| `CA-04` | Contratos OpenAPI/TS regenerados sin drift (`export-contracts.py --check = 0`) y guardia SHA-256 `4/4` | Tester | `reports/implementation/IMP2/IMP2-T02-tester.md` |
| `CA-05` | Visor limpio (`DocumentView.tsx`): sin tarjeta vacía legacy «Campos extraídos» en comprobantes, «Datos del comprobante» directamente en columna derecha con datos/ítems poblados y botón «Re-extraer datos» funcional en ES/EN y Claro/Oscuro (≥ 8 pruebas frontend + suite frontend `0 failed`) | Tester | `reports/implementation/IMP2/IMP2-T02-tester.md` |
| `CA-06` | Gate E2E Human-Like real (`continue-on-failure`, 0 muletas): los 4 layouts SUNAT sintéticos se auto-rellenan en el visor sin falsa alerta de RUC, la constancia de pasarela sintética es rechazada sin guardar y «Re-extraer datos» funciona tras F5 (≥ 36 escenarios totales o todos los previos + ≥ 6 escenarios nuevos, 100 % `PASSED`) | Tester | `reports/implementation/IMP2/IMP2-T03-tester.md` |
| `CA-07` | Capturas `imp-05-viewer-receipt-items-{light,dark}.png` renovadas mostrando el visor limpio lado a lado | Tester | `reports/implementation/IMP2/IMP2-T03-tester.md` |
| `CA-08` | `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit` y `check-hygiene.py` todos en `0` (`P4 = 0`, cero datos reales en repo/pruebas) | Tester / Architect | `reports/verification/P05-IMP2-architect.md` |
| `CA-09` | Teardown `0` (puertos 8000/5173 libres, 0 `%TEMP%`), `temporary/` intacto (`G-11`), 0 `git push` (`G-12`) y detención formal antes de `P-05b` | Architect | `reports/verification/P05-IMP2-architect.md` |

---

## 5. Reglas de verificación aritmética, higiene continua y commits
1. En todo criterio `≥ N`, el Tester verifica aritmética real por **re-collect y reejecución** (`archivo::test`, sin duplicar conteos).
2. Normalizar rutas del host a `<PROJECT_ROOT>` y `<VENV>` en todo volcado o stack trace en `evidence/`.
3. Ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` (`0 findings`) tras cada escritura de reporte o evidencia.
4. Regla **«sin reportes, no hay commit»**: commit local en `main` al cerrar cada tarea, **sin `git push`**.
