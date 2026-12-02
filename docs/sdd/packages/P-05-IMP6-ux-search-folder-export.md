# Paquete P-05-IMP6 — Navegación del visor, selector nativo de carpetas, búsqueda estructurada, filtros ordenados y exportación a Excel

- **Proyecto:** DocLenz
- **Fase:** P-05-IMP6 (mejoras de UX y exportación previas a `P-05b`)
- **Base verificada:** `HEAD a9946a5` (`P-05-IMP5` cerrado y aprobado por CTO)
- **Autorización:** Lino (2026-12-01)
- **Política de metodología:** SDD + TDD estricto, cero regresiones sobre `P-05-IMP5`, Gate E2E Human-Like real en Playwright CLI, Auditor estático y `check-hygiene.py = 0 (P4 = 0)`.
- **Gates vigentes:** `G-5` cerrado (0 llamadas LLM reales), `G-7` cerrado (0 Docker), `G-11` cerrado (NO borrar `temporary/`), `G-12` cerrado (NO hacer `git push`).

---

## 1. Objetivo

Resolver 5 mejoras funcionales y de UX detectadas en la validación manual previa al cierre `P-05b`:

1. **Navegación de regreso en el visor (`/documents/:id`):** botón explícito para volver a `/library` tras revisar o confirmar un comprobante.
2. **Selector nativo de carpeta en «Importar carpeta»:** reemplazar la entrada manual de ruta como flujo principal por el explorador nativo de carpetas del navegador, con validación de límites y feedback claro.
3. **Resultados de búsqueda basados en datos estructurados confirmados/editados:** dejar de mostrar el volcado de texto OCR crudo en las tarjetas de `/search` y presentar los datos estructurados limpios del comprobante (`receipts` + `receipt_items`).
4. **Filtros de búsqueda ordenados + rango de montos:** eliminar la desorganización visual de fechas (`Desde`/`Hasta` en filas distintas y redundancia de `Fecha exacta`) y añadir filtro por rango de monto (`Monto mínimo` / `Monto máximo`).
5. **Exportación a Excel (`.xlsx`):** permitir descargar un libro Excel debidamente estructurado y ordenado con todos los datos confirmados/editados de la base de datos (`Comprobantes` + `Ítems`).

---

## 2. Requisitos y criterios de aceptación (`CA-01` a `CA-05`)

### `CA-01` — Botón «Volver a Biblioteca» en el visor (`/documents/:id`)
- En `frontend/src/features/viewer/DocumentView.tsx`:
  - Añadir acción **`← Volver a Biblioteca`** (ES) / **`← Back to Library`** (EN) en la cabecera del visor (junto a `Descargar original`), navegando a `/library`.
  - Añadir botón **`Volver a Biblioteca`** (ES) / **`Back to Library`** (EN) en la barra de acciones inferior del panel derecho (junto a `Editar` y `Eliminar` en modo lectura) para facilitar el retorno tras revisar los ítems al final del scroll.
  - En modo edición (`isEditing`), no destruir cambios sin guardar silenciosamente (respetar el flujo explícito de `Guardar` / `Cancelar`).
  - Responsive correcto en escritorio (1440×900) y móvil (360×800), temas Claro/Oscuro e i18n ES/EN.

### `CA-02` — Selector nativo de carpeta en «Importar carpeta»
- En `frontend/src/features/library/components/ImportFolderDialog.tsx`:
  - El flujo principal debe abrir el explorador nativo de carpetas del sistema operativo mediante `<input type="file" webkitdirectory multiple />` (con botón visible **`Seleccionar carpeta`** / **`Select folder`**) para que el usuario navegue y elija una carpeta sin escribir rutas manualmente.
  - Mostrar claramente el nombre de la carpeta elegida y el conteo de archivos detectados (soportados vs. ignorados) antes de pulsar **`Importar`**.
  - Validar y notificar con mensajes claros (ES/EN):
    - Si la selección está vacía, no corresponde a una carpeta válida o no contiene archivos soportados (PDF, PNG, JPG/JPEG, WEBP).
    - Respetar el checkbox **`Incluir subcarpetas (recursivo)`** (corrigiendo además su alineación visual horizontal junto a la etiqueta): cuando está desmarcado, incluir solo archivos del primer nivel dentro de la carpeta elegida; cuando está marcado, incluir subcarpetas hasta 5 niveles de profundidad.
    - Respetar límites del lote: hasta 200 archivos, 50 MB por archivo y 512 MB en total.
- En backend (`backend/app/modules/ingestion/`):
  - Incorporar endpoint `POST /api/v1/documents/import-batch` (`multipart/form-data`, autenticado con cookie HttpOnly + verificación CSRF `Origin`) que reciba múltiples archivos subidos desde la carpeta seleccionada, aplique el mismo pipeline de validación/OCR/extracción en modo `draft` (`as_draft=true`) y devuelva un `ImportFolderSummary` compatible (importados, omitidos, fallidos, `batch_id` / `document_ids`) para abrir `/import-review` con el mismo flujo existente.
  - Conservar `POST /api/v1/documents/import-folder` en backend para no romper compatibilidad de contratos ni pruebas existentes.
  - Sincronizar OpenAPI (`contracts/openapi.v1.json`) y tipos frontend (`schema.ts` / `v1-planned-types.ts`) con 0 drift y `operationId` únicos.

### `CA-03` — Búsqueda sobre y mostrando datos estructurados del comprobante
- Problema actual: las tarjetas de `/search` muestran el volcado de texto OCR en bruto (`document_chunks.content`), incluyendo ruido/typos de OCR y pies de página SUNAT, aunque el usuario haya corregido el comprobante en `receipts`.
- Solución requerida:
  - **Backend (`backend/app/modules/search/`):**
    - Enriquecer `SearchResult` con un bloque estructurado opcional `receipt` (campos confirmados/editados de `receipts` + ítems relevantes de `receipt_items`: `receipt_type`, `series`, `correlative`, `receipt_number`, `issue_date`, `issuer_ruc`, `issuer_name`, `customer_doc_type`, `customer_doc_number`, `customer_name`, `currency`, `subtotal`, `tax_igv`, `total_amount`, `matched_items`).
    - Asegurar que el texto estructurado confirmado/editado del comprobante (`SUMMARY_CHUNK_INDEX`, regenerado en ingesta y en `PATCH /receipts`) participe de forma prioritaria en la búsqueda (léxica, semántica e híbrida) y que cuando el usuario edite un campo (p. ej. RUC, emisor, descripción de ítem o monto), la búsqueda encuentre los datos actualizados y construya un `snippet` limpio a partir de los campos estructurados del comprobante en lugar de volcar el OCR crudo.
    - Conservar el texto OCR original únicamente para la pestaña «Texto OCR» del visor (`/documents/:id`) y auditoría de lectura.
  - **Frontend (`frontend/src/features/search/components/ResultCard.tsx`):**
    - Mostrar cada resultado como una ficha limpia y escaneable con los datos estructurados del comprobante: badge de tipo (`Boleta`/`Factura`), serie-correlativo, **Emisor** y **RUC**, **Fecha de emisión**, **Moneda y Total** (con subtotal e IGV), y los ítems/campos coincidentes con resaltado seguro (`SafeHighlight`).
    - Mantener el enlace de cita/apertura directa al visor `/documents/:id` y la puntuación/modo sin volcar bloques gigantes de OCR crudo.

### `CA-04` — Filtros de búsqueda ordenados + rango de montos
- En `frontend/src/features/search/components/SearchFilters.tsx` y `frontend/src/styles.css`:
  - Reorganizar el grid de filtros en filas lógicas y alineadas (escritorio y móvil):
    - **Fila 1 (Clasificación y modo):** `Tipo de comprobante` (Todos / Boleta / Factura) · `Frase exacta` · `Modo` (Híbrido / Léxico / Semántico).
    - **Fila 2 (Rango de fechas, juntos en la misma fila):** `Fecha desde` · `Fecha hasta` (retirar el campo redundante `Fecha exacta` de la UI; el backend puede conservar `date_eq` opcional para compatibilidad).
    - **Fila 3 (Rango de montos, juntos en la misma fila):** `Monto mínimo` · `Monto máximo` (campos numéricos con paso `0.01`, mínimo `0`).
  - Validación en UI y backend:
    - Rechazar montos negativos y rango invertido (`amount_min > amount_max` o `date_from > date_to`) con mensaje claro (ES/EN) sin romper la pantalla.
    - Permitir ejecutar búsqueda filtrada incluso cuando el campo de texto esté vacío si hay al menos un filtro activo (tipo, rango de fechas o rango de montos).
- En backend (`backend/app/modules/search/`):
  - Añadir `amount_min: Decimal | None = None` y `amount_max: Decimal | None = None` a `SearchRequest` y aplicarlos sobre `receipts.total_amount` (solo comprobantes confirmados).

### `CA-05` — Exportación de comprobantes a Excel (`.xlsx`)
- Dependencia backend:
  - Añadir `openpyxl` a `backend/pyproject.toml` (verificar `uv audit = 0` vulnerabilidades).
- Endpoint backend:
  - `GET /api/v1/receipts/export.xlsx` (autenticado con cookie HttpOnly, solo comprobantes confirmados con `JOIN receipts`).
  - Aceptar filtros opcionales (`receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max`, `q`) para exportar toda la biblioteca o el subconjunto filtrado.
  - Ordenamiento determinista: por `receipt_type` (`boleta`, `factura`), `issue_date DESC` (nulos al final), `issuer_name ASC`, `receipt_number ASC`.
  - Estructura del libro `.xlsx`:
    - **Hoja 1 (`Comprobantes`):** `Tipo`, `Serie`, `Correlativo`, `N.º Comprobante`, `Fecha de emisión`, `Hora`, `Vencimiento`, `RUC Emisor`, `Empresa Emisora`, `Dirección Emisor`, `Tipo Doc. Cliente`, `N.º Doc. Cliente`, `Cliente`, `Moneda`, `Forma de pago`, `Subtotal`, `IGV`, `Descuentos`, `Otros cargos`, `Total`, `Editado manualmente`.
    - **Hoja 2 (`Ítems`):** `Tipo`, `N.º Comprobante`, `Fecha de emisión`, `RUC Emisor`, `Empresa Emisora`, `N.º Ítem`, `Cantidad`, `Unidad`, `Descripción`, `Precio unitario`, `Importe`.
  - Formato profesional: fila de cabecera estilizada (negrita, relleno suave, congelada `freeze_panes = "A2"`, autofiltro habilitado), formato numérico `#,##0.00` para montos y `#,##0.###` para cantidades, anchos de columna legibles.
  - **Seguridad obligatoria:** sanitizar cualquier cadena de texto que inicie con `=`, `+`, `-`, `@`, `\t` o `\r` (prevención de Excel Formula Injection) y devolver headers seguros (`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, `Content-Disposition: attachment; filename="doclenz-comprobantes-YYYY-MM-DD.xlsx"`, `X-Content-Type-Options: nosniff`).
- Frontend:
  - Añadir botón **`Exportar a Excel`** (`Export to Excel`) en `/library` (junto a `Importar carpeta`) y en `/search` (exportando con los filtros activos).
  - Deshabilitar durante la descarga con feedback claro y manejo de errores sin romper la vista.

---

## 3. Plan de tareas sugerido

1. **`IMP6-T01` (Backend — contratos, ingesta de lote por archivos, búsqueda estructurada + rango de montos y exportación `.xlsx`):**
   - `openpyxl` en `backend/pyproject.toml` + `uv lock` + `uv audit`.
   - `POST /api/v1/documents/import-batch`, enriquecimiento estructurado y `amount_min`/`amount_max` en `POST /api/v1/search`, y `GET /api/v1/receipts/export.xlsx` con protección contra Formula Injection.
   - Regeneración de `contracts/openapi.v1.json` y `frontend/src/shared/api/schema.ts` (0 drift, `operationId` únicos).
   - Pruebas unitarias/integración TDD (RED→GREEN) en `tests/unit/` cubriendo todos los endpoints y casos borde (rangos invertidos, carpeta vacía/no soportada, edición reflejada en búsqueda, `.xlsx` válido leído con `openpyxl`, formula injection neutralizada).
2. **`IMP6-T02` (Frontend — Visor, Importar carpeta nativo, Búsqueda estructurada/filtros y botón Exportar Excel):**
   - `DocumentView.tsx` (`CA-01`), `ImportFolderDialog.tsx` + `LibraryView.tsx` (`CA-02`, `CA-05`), `SearchFilters.tsx` + `ResultCard.tsx` + `SearchView.tsx` (`CA-03`, `CA-04`, `CA-05`), i18n ES/EN y estilos responsivos Claro/Oscuro.
   - Pruebas Vitest/Testing Library TDD (RED→GREEN) para los 5 `CA`.
3. **`IMP6-T03` (Auditoría estática + Gate E2E Human-Like + cierre documental):**
   - Revisión independiente del `Auditor` (seguridad de `import-batch`, Formula Injection en `.xlsx`, contratos, i18n/a11y).
   - Verificación independiente del `Tester` con Playwright CLI real (sin muletas) sobre `CA-01..CA-05` + regresión completa de la suite E2E, backend canónico e invertido, frontend, lint/typecheck/build, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` y teardown de puertos 8000/5173.
   - Reportes en `reports/implementation/IMP6/`, `reports/audits/IMP6/` y cierre en `reports/verification/P05-IMP6-architect.md` + `STATE.md`.

---

## 4. Criterios de salida de `P-05-IMP6`

- `CA-01` a `CA-05` verificados con evidencia real (`PASSED` por Tester independiente).
- `Auditor`: `READY` sin hallazgos `CRÍTICA`/`ALTA`.
- Suite backend (canónica e invertida), frontend, Gate E2E Human-Like, `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit`, contrato/guardia y `check-hygiene.py = 0 (P4 = 0)` en verde.
- `temporary/` intacto (`G-11`), `0` `git push` (`G-12`), árbol limpio (salvo `.pi/` local no versionado).
- Pausa para validación manual de Lino y revisión del CTO antes de abrir `P-05b`.
