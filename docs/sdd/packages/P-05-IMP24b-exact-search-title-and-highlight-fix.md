# Paquete `P-05-IMP24b` — Selector «Buscar en:» por campo estructurado + fix de «Búsqueda exacta» (sin `document_title` antiguo y frase completa) + release `v1.0.6`

**Proyecto:** DocLenz (`projects/portfolio/doclenz/`)  
**Fecha:** `2026-12-17` · **Base:** `HEAD abbd9c2` (`P-05-IMP24` aprobado por CTO)  
**Aprobación de Lino (`2026-12-17`):** selector **«Buscar en:»** con `Todos los campos` + 6 campos estructurados (`Razón social del emisor`, `RUC del emisor`, `Nombre del cliente`, `Documento del cliente`, `N.º de comprobante`, `Productos / ítems`), excluyendo `document_title` obsoleto, junto al checkbox visible «Búsqueda exacta (distingue tildes)».  
**Harness ejecutor:** OpenCode Harness (`architect` orquestando `developer`, `designer`, `auditor` y `tester` independientes).

---

## 1. Criterios de aceptación (`CA-01`..`CA-03`)

| CA | Requisito aprobado | Resultado verificable |
|---|---|---|
| `CA-01` | Parámetro `field` («Buscar en») + exclusión de `document_title` en backend | `POST /api/v1/search` acepta parámetro opcional retrocompatible `field` (query o DTO; por defecto `"all"`): `all`, `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`, `items`. Cuando se elige un campo concreto (con o sin `exact=True`), la coincidencia evalúa **únicamente** ese campo del comprobante `confirmed` (`JOIN Receipt`) aplicando todos los filtros activos. En `all` + `exact=True`, busca únicamente en esos 6 campos estructurados reales (**excluyendo `document_title`**). Un comprobante con `issuer_name="BOTICA PROCERES FARMA"` y `document.title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` **NO** aparece cuando `exact=True` y `q="BOTICA PRÓCERES FARMA"` (ni con `field="all"` ni con `field="issuer_name"`). Además, el título de la cita del `SearchResult` se construye desde los datos actuales del comprobante cuando existen. |
| `CA-02` | Selector «Buscar en:», checkbox «Búsqueda exacta» visible junto a la barra y resaltado de frase completa | En `SearchView.tsx`, junto a la barra de búsqueda (directamente visible sin entrar a filtros secundarios), se muestran: (a) selector **«Buscar en:»** (`Todos los campos`, `Razón social del emisor`, `RUC del emisor`, `Nombre del cliente`, `Documento del cliente`, `N.º de comprobante`, `Productos / ítems`) y (b) checkbox **«Búsqueda exacta (distingue tildes)»** (`id="search-exact"`, `data-testid="search-exact"`). Ambos se persisten en `searchState.ts` (`sessionStorage`) y se restauran al volver con «← Atrás». Cuando `exact=True`, `SafeHighlight` recibe `[query.trim()]` (frase completa sin partir por espacios) y solo resalta la frase exacta con tildes (`[BOTICA PRÓCERES FARMA]`), nunca palabras sueltas (`[BOTICA]`, `[FARMA]`). Traducido ES/EN, Claro/Oscuro y 360 px sin overflow. |
| `CA-03` | Bump `1.0.6` y actualización directa `v1.0.5 → v1.0.6` (sin reinstalar) | Versión sincronizada a `1.0.6` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`uv lock --check` = 0), `frontend/package.json` y fallback del `Footer`. OpenAPI y tipos TS regenerados (`0` drift, guardia `4/4`). En `dist-releases/` (no versionado, limpiando `v1.0.5`) se dejan únicamente `doclenz-update-v1.0.6.zip` y `doclenz-installer-v1.0.6.zip` listos para actualizar directo `v1.0.5 → v1.0.6`. |

---

## 2. Especificación técnica

### `CA-01` — Campo `field` en búsqueda estructurada (`backend/app/modules/search/`)
- Valores permitidos (`Literal`):
  - `"all"` (por defecto): los 6 campos reales abajo (sin `document.title`).
  - `"issuer_name"`: `Receipt.issuer_name`.
  - `"issuer_ruc"`: `Receipt.issuer_ruc`.
  - `"customer_name"`: `Receipt.customer_name`.
  - `"customer_doc_number"`: `Receipt.customer_doc_number`.
  - `"receipt_number"`: `Receipt.receipt_number`, `Receipt.series`, `Receipt.correlative` (y `f"{series}-{correlative}"` si aplica).
  - `"items"`: descripciones de `ReceiptItem.description`.
- Comportamiento por combinación:
  - **`exact=True`** (con cualquier `field`): coincidencia literal `needle = q.strip().casefold()` (preserva tildes/diacríticos, insensible a mayúsculas/minúsculas) solo sobre los valores del `field` elegido. Sin FTS5 ni semántica.
  - **`exact=False` + `field != "all"`**: coincidencia sobre el `field` elegido normalizando tildes/diacríticos (`NFKD` sin marcas combinatorias + `casefold()`) para que filtrar por un campo concreto (p. ej. `RUC del emisor` o `Productos / ítems`) sin exigir tildes exactas también sea 100 % preciso sobre ese campo y no mezcle resultados de otros campos.
  - **`exact=False` + `field == "all"`**: conserva el flujo híbrido RRF existente sin regresiones.
- En todos los casos: solo comprobantes `confirmed` (`JOIN Receipt`), aplicando todos los filtros estructurados activos (tipo, rango de fechas, rango de montos, etc.), `total` exacto, orden determinista y paginación (`page_size <= 1000`).
- **Citas coherentes:** al emitir `document_title` en `SearchResult` cuando el comprobante tiene `Receipt`, derivarlo del `receipt_type` + `receipt_number` + `issuer_name` actuales si difieren de un `document.title` obsoleto, evitando contradicciones en la tarjeta.

### `CA-02` — UI en `SearchView.tsx` + `searchState.ts` + `SafeHighlight.tsx`
- Controles en la zona superior de búsqueda (inmediatamente bajo la caja de texto, visibles sin desplegar filtros):
  - `<select id="search-field" data-testid="search-field">` («Buscar en» / «Search in») con las 7 opciones (`all` + 6 campos).
  - `<input id="search-exact" data-testid="search-exact" type="checkbox">` («Búsqueda exacta (distingue tildes)» / «Exact match (accent-sensitive)»).
- `searchState.ts`: persistir `field` y `exact` en `sessionStorage` y restaurarlos al volver con «← Atrás».
- `SafeHighlight.tsx` / `SearchView.tsx`: con `exact=True`, pasar `[query.trim()]` en lugar de palabras partidas por espacio.

### `CA-03` — Versión `1.0.6` y paquetes en `dist-releases/`
- Sincronizar `1.0.6` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` y fallback `Footer`.
- Limpiar `dist-releases/` de `v1.0.5` y generar únicamente `doclenz-update-v1.0.6.zip` y `doclenz-installer-v1.0.6.zip` (no versionados), verificando `manifest.json`, SHA-256 y `0` prohibidos.

---

## 3. Plan de tareas (`IMP24B-T01`..`IMP24B-T02`)

1. **`IMP24B-T01` (Developer + Designer — Backend `field` + Frontend + Bump `1.0.6`):**
   - Implementar `CA-01`, `CA-02` y `CA-03`, regenerar `contracts/openapi.json` y tipos TS (`0` drift, guardia `4/4`).
   - TDD (RED → GREEN):
     - `issuer_name="BOTICA PROCERES FARMA"` + `document.title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` excluido en `exact=True` con `field="all"` y `field="issuer_name"`.
     - `field="issuer_name"` no devuelve coincidencias que solo existen en `items` o `customer_name`.
     - `field="items"` devuelve solo comprobantes con ese producto en `receipt_items`.
     - `field="receipt_number"`, `field="issuer_ruc"`, `field="customer_name"`, `field="customer_doc_number"` verificados.
     - `SafeHighlight` con `exact=True` resalta solo la frase completa `[BOTICA PRÓCERES FARMA]`, nunca `[BOTICA]`/`[FARMA]` sueltos.
2. **`IMP24B-T02` (Auditor + Tester independientes + Gate E2E + Paquetes `v1.0.6` + Cierre):**
   - Auditoría independiente (`reports/audits/IMP24b/IMP24b-auditor.md`, 0 CRITICAL/HIGH/MEDIUM).
   - Tester independiente con Playwright CLI real (verificando selector «Buscar en:», checkbox visible junto a la barra, exclusión del `document.title` antiguo con tilde, resaltado de frase completa, persistencia tras «← Atrás» y edición en lote) + Gate E2E Human-Like 100 % `PASSED` + suites completas (`backend`, `frontend`, `ruff`, `mypy --strict`, `tsc`, `eslint`, `build`, `uv lock --check`, `uv audit`, `pnpm audit`, contratos `0` drift / guardia `4/4`).
   - Dejar en `dist-releases/` únicamente `doclenz-update-v1.0.6.zip` y `doclenz-installer-v1.0.6.zip`, `check-hygiene.py = 0 (P4 = 0)`, `0` listeners propios, `temporary/` y `tests/.tmp/` ausentes, `0` `git push`.
   - Cierre con guía corta `v1.0.5 → v1.0.6` en `reports/verification/P05-IMP24b-architect.md`, actualizar `STATE.md` y `docs/sdd/tasks.md`, commit local limpio.

---

## 4. Restricciones y gates obligatorios

- **NO tocar `<CLEAN_INSTALL_ROOT>` real de Lino.**
- **`temporary/` y `tests/.tmp/` ausentes al cierre.**
- **`G-12` CERRADO:** prohibido configurar remoto o ejecutar `git push`.
- **Sin Docker (`G-7`), sin APIs LLM reales (`G-5`), 100 % datos sintéticos.**
- **`check-hygiene.py = 0 (P4 = 0)`**, `0` listeners propios al cierre, `dist-releases/` no versionado.
