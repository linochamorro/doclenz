# IMP6-T02 — Frontend: API/tipos, visor, importar carpeta nativo, búsqueda/filtros y exportación

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T02` · **Riesgo:** 2
- **Roles:** `Developer` (API/tipos/hooks) → `Designer` (UI/UX/a11y/i18n) → `Tester`/Auditor en T03.
- **Base:** HEAD `ea1ffa2` · **Fecha:** `2026-12-01` · **P4 = 0**.
- **Secuencial** para evitar conflictos: Developer primero, Designer después.

---

## 1. Fase Developer — capa API/tipos

- `frontend/src/shared/api/endpoints.ts`: `importBatch()` (`/api/v1/documents/import-batch`), `exportReceiptsXlsx(params)` (`/api/v1/receipts/export.xlsx` con query `receipt_type/date_from/date_to/amount_min/amount_max/q`).
- `frontend/src/shared/api/hooks.ts`:
  - `useImportBatch()` con `FormData` multipart (`files`, `recursive`, `as_draft=true`), cookie, progreso si es viable con `requestWithProgress`, y errores tipados.
  - `useExportReceiptsXlsx()` que descarga el blob con `requestBlob` + `saveBlobAs`, nombre `doclenz-comprobantes-YYYY-MM-DD.xlsx` o el `filename` del backend, y estado `isPending`.
- `frontend/src/shared/api/v1-planned-types.ts`: tipos de `SearchResult.receipt` (estructurado + `matched_items`), `ImportBatch`/`ImportFolderSummary` si hace falta, y params de export.
- Pruebas `tests/frontend/imp6-t02-api.test.ts*` (URLs, FormData, as_draft, export query/blob/filename, errores).
- No tocar componentes UI (Designer).

## 2. Fase Designer — UI/UX

### `CA-01` Visor
- `DocumentView.tsx`: `← Volver a Biblioteca` / `← Back to Library` en cabecera (junto a Descargar) y `Volver a Biblioteca` / `Back to Library` en la barra inferior del panel derecho (modo lectura, junto a Editar/Eliminar). En edición, no destruir cambios sin guardar (respetar Guardar/Cancelar). Responsive 1440×900 y 360×800, Claro/Oscuro, ES/EN.

### `CA-02` Importar carpeta nativo
- `ImportFolderDialog.tsx`: flujo principal `<input type="file" webkitdirectory multiple />` + botón `Seleccionar carpeta`/`Select folder`; nombre de carpeta y conteo soportados/ignorados antes de Importar; mensajes de vacío/no carpeta/sin soportados; checkbox `Incluir subcarpetas` alineado horizontalmente (1 nivel vs hasta 5); límites 200/50 MB/512 MB; usa `useImportBatch` y navega a `/import-review`. Mantén la ruta manual como opción secundaria/compatibilidad si el diseño lo permite.
- `LibraryView.tsx`: integración del botón de importación y `Exportar a Excel` (CA-05).
- `SearchView.tsx`/`ResultCard.tsx`/`SearchFilters.tsx` según CA-03/04/05.

### `CA-03` Búsqueda estructurada
- `ResultCard.tsx`: ficha limpia con badge Boleta/Factura, serie-correlativo, emisor/RUC, fecha, moneda/total (subtotal/IGV), ítems/campos coincidentes con `SafeHighlight`; enlace al visor; sin OCR crudo; usa `SearchResult.receipt`.

### `CA-04` Filtros ordenados + montos
- `SearchFilters.tsx` + `styles.css`: Fila 1 Tipo/Frase/Modo; Fila 2 Fecha desde + Fecha hasta juntos (sin Fecha exacta en UI); Fila 3 Monto mínimo + Monto máximo juntos; `step=0.01`, `min=0`; validación negativos/rango invertido (fechas y montos) con mensaje ES/EN; permitir buscar solo con filtros activos y texto vacío.

### `CA-05` Exportar Excel
- Botón `Exportar a Excel`/`Export to Excel` en `/library` (junto a Importar carpeta) y `/search` (con filtros activos); `useExportReceiptsXlsx`, deshabilitado mientras descarga, feedback y errores sin romper la vista.

### i18n/a11y
- Claves ES/EN nuevas; labels, roles, foco y contraste; 0 gradientes; responsive.

### Pruebas
- `tests/frontend/imp6-t02-ui.test.tsx` cubriendo CA-01..CA-05 (≥ 15 pruebas) con RED→GREEN.
- Suite completa, typecheck, lint, build.

---

## 3. Criterios (`CA-01..CA-05`)
- CA-01 botones y flujo de edición; CA-02 selector nativo/validaciones/límites/recursivo; CA-03 tarjetas estructuradas; CA-04 layout/validación/búsqueda solo filtros; CA-05 botones y descarga.
- Tester/ Auditor en T03; no se cierra sin Gate E2E real.

## 4. Límites
Prohibido: `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`/`IMP2/`, `temporary/`, datos reales, dependencias, Docker, LLM reales, `%TEMP%`, `git push`.
