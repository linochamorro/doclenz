# IMP24B-T01 — Developer + Designer: selector «Buscar en:» por campo + exclusión de `document_title` + frase completa en `SafeHighlight` + bump `1.0.6`

- **Paquete:** `docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md` (`CA-01`..`CA-03`; base `HEAD abbd9c2`). **Riesgo:** 2. **Fecha:** `2026-12-17`.
- **Roles y orden:** primero `Developer` (backend, contratos, versión, pruebas backend) y después `Designer` (UI, estado, resaltado, i18n, estilos, pruebas frontend y documentación visual). El Designer puede apoyarse en los contratos ya regenerados por el Developer.
- **Gates comunes:** NO tocar, leer ni ejecutar la instalación real de Lino en el disco `C:`; `G-12` CERRADO (sin remoto, sin commit, sin push); sin Docker (`G-7`), sin LLM reales (`G-5`), 100 % datos sintéticos; sin dependencias nuevas (`G-8`); sin scratch en `%TEMP%`; `temporary/` ausente; `tests/.tmp/` temporal de pruebas y eliminado al cierre; `check-hygiene.py = 0 (P4 = 0)` tras cada evidencia y al cierre. En documentos/evidencias no escribir rutas absolutas del host ni rutas API con barra inicial: usar `<PROJECT_ROOT>`, rutas relativas y `api/v1/search` (sin barra inicial). No tocar `.pi/`.

## 1. Developer — alcance exclusivo de escritura

`backend/app/domain/search.py` (si hace falta), `backend/app/modules/search/`, `backend/app/core/version.py`, `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json` (solo campo `version`), `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (solo si lo regenera el contrato), `tools/dist/README-INSTALACION.txt`, `tests/unit/` (backend), `tests/integration/` (backend, distinto de `tests/e2e/`), `reports/implementation/IMP24b/IMP24B-T01-developer.md` y `reports/implementation/IMP24b/evidence/IMP24B-T01-developer-*`.

**No tocar:** `frontend/src/` funcional (salvo `schema.ts` regenerado), `tests/frontend/`, `tests/e2e/`, `docs/architecture/04-api-and-component-contract.md`, `docs/sdd/`, `STATE.md`, `reports/audits/`, `reports/verification/`, `dist-releases/`, `temporary/`.

## 2. Designer — alcance exclusivo de escritura

`frontend/src/features/search/` (`SearchView.tsx`, `searchState.ts`, `components/SearchFilters.tsx`, `components/SafeHighlight.tsx`, `components/ResultCard.tsx` si aplica), `frontend/src/shared/api/{v1-planned-types,endpoints,hooks}.ts`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `docs/architecture/04-api-and-component-contract.md`, `tests/frontend/`, `reports/implementation/IMP24b/IMP24B-T01-designer.md` y `reports/implementation/IMP24b/evidence/IMP24B-T01-designer-*`.

**No tocar:** `backend/`, `VERSION`, `frontend/package.json`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `tools/`, `dist-releases/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `STATE.md`, `docs/sdd/tasks.md`, `reports/audits/`, `reports/verification/`, `temporary/`.

## 3. `CA-01` — Backend: parámetro `field` + exclusión de `document_title`

1. **Tipo y ruta:** añade `SearchField = Literal["all", "issuer_name", "issuer_ruc", "customer_name", "customer_doc_number", "receipt_number", "items"]` (dominio o servicio). En `POST api/v1/search` (`backend/app/modules/search/routes.py`) añade query param retrocompatible `field: Annotated[SearchField, Query()] = "all"` (mantén `exact: Annotated[bool, Query()] = False` y el cuerpo `SearchRequest` sin campos nuevos). El OpenAPI debe exponer `field` como query param opcional con enum de 7 valores y `default: "all"`.
2. **Comportamiento por combinación** (siempre solo comprobantes `confirmed` con `JOIN Receipt`, aplicando todos los filtros estructurados activos: `profile_id`/`receipt_type`, `date_eq`, `date_from`, `date_to` sobre `coalesce(Receipt.issue_date, Document.document_date)`, `amount_min`/`amount_max`, `phrase`, RBAC existente, `total` exacto, orden determinista, paginación `page_size <= 1000`, sin FTS5 ni embeddings en los caminos por campo):
   - **`exact=True` (cualquier `field`):** `needle = q.strip().casefold()` (conserva tildes/diacríticos, insensible a mayúsculas Unicode) como subcadena **únicamente** sobre los valores del `field` elegido:
     - `"all"`: exactamente los 6 campos reales: `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number` (incluye `Receipt.receipt_number`, `Receipt.series`, `Receipt.correlative` y `f"{series}-{correlative}"` si aplica) e `items.description` (`ReceiptItem.description`). **EXCLUIR `document_title`/`Document.title`, `issuer_address` y `customer_address`.**
     - `"issuer_name"`: solo `Receipt.issuer_name`.
     - `"issuer_ruc"`: solo `Receipt.issuer_ruc`.
     - `"customer_name"`: solo `Receipt.customer_name`.
     - `"customer_doc_number"`: solo `Receipt.customer_doc_number`.
     - `"receipt_number"`: `Receipt.receipt_number`, `Receipt.series`, `Receipt.correlative` y `f"{series}-{correlative}"` si aplica.
     - `"items"`: solo `ReceiptItem.description`.
     - Caso real obligatorio: `issuer_name="BOTICA PROCERES FARMA"` + `document.title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` **NO** aparece con `exact=True`, `q="BOTICA PRÓCERES FARMA"`, ni con `field="all"` ni con `field="issuer_name"`.
   - **`exact=False` + `field != "all"`:** coincidencia solo sobre el `field` elegido normalizando tildes/diacríticos con `NFKD` sin marcas combinatorias + `casefold()` (`normalize_text` existente) para que filtrar por un campo concreto no mezcle resultados de otros campos y no exija tildes exactas. Usa el mismo camino estructurado (sin FTS5/semántica) y los mismos campos por `field`.
   - **`exact=False` + `field == "all"`:** conserva intacto el flujo híbrido RRF actual (FTS5 + semántica) sin regresiones.
   - **`phrase`:** en los caminos por campo, aplícala con la misma regla (`casefold()` literal si `exact=True`; `normalize_text` si `exact=False`) sobre los mismos valores del `field`.
   - **Consulta vacía (`q.strip()==""`):** mantiene el comportamiento de solo filtros (`_filter_only_candidates`) sin inventar coincidencias; no romper la retrocompatibilidad.
3. **Título coherente en `SearchResult`:** al construir `SearchResult` en `routes.py`, cuando exista `Receipt`, deriva el título desde los datos actuales del comprobante (`receipt_type` → Boleta/Factura + `receipt_number` o `series-correlative` + `issuer_name` actual) para que refleje el `issuer_name` real actual y no un `document.title` obsoleto; úsalo también en la cita (`format_citation`) de forma coherente. Si no hay `Receipt`, conserva `document.title`. Documenta/verifica con el caso real anterior: tras editar `issuer_name` a `"BOTICA PROCERES FARMA"`, el título/cita refleja `BOTICA PROCERES FARMA` (sin tilde) y no el título viejo.
4. **TDD real RED → GREEN (backend):**
   - Caso real `issuer_name="BOTICA PROCERES FARMA"` + `document.title="Boleta B001-00025891 — BOTICA PRÓCERES FARMA"` excluido en `exact=True` con `field="all"` y `field="issuer_name"`.
   - Aislamiento por cada uno de los 6 campos (`issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`, `items`): un término que solo existe en otro campo no devuelve el comprobante; un término del campo elegido sí.
   - `field="items"` devuelve solo comprobantes con ese producto en `receipt_items`.
   - `field="receipt_number"` verifica `receipt_number`, `series`, `correlative` y `series-correlative`.
   - `exact=False` + `field != "all"` normaliza tildes (p. ej. `PROCERES` encuentra `PRÓCERES` en `issuer_name`) y no contamina con otros campos; `exact=True` + `field != "all"` sí distingue tildes.
   - Filtros combinados (`profile_id`, fechas, montos, `phrase`), `total`/paginación, orden determinista, solo `confirmed`, RBAC (`401`/`200`/`422`), retrocompatibilidad de `exact=False`/`field="all"` y sin invocación de embeddings en los caminos estructurados.
   - Integración API real (`tests/integration/search/`) cubriendo `POST api/v1/search?field=...&exact=...`.
   - Evidencia RED (fallos reales por comportamiento antes de implementar) → GREEN en `reports/implementation/IMP24b/evidence/IMP24B-T01-developer-tdd-red-green.txt`.
5. **Contratos:** regenera `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json` y `frontend/src/shared/api/schema.ts` con `backend/.venv/Scripts/python.exe -B tools/scripts/export-contracts.py`; valida `--check` = `0` drift, guardia `4/4` (`tests/unit/test_contract_guard.py`) y los `operationId` únicos esperados (49).

## 4. `CA-02` — Frontend: «Buscar en:» + checkbox visible + `SafeHighlight` frase completa

1. **Controles visibles inmediatamente bajo la barra de búsqueda** (sin desplegar filtros; dentro de `SearchFilters.tsx`, justo después del `input#search-query` y antes del fieldset de filtros):
   - `<select id="search-field" data-testid="search-field">` con etiqueta **«Buscar en:»** / **«Search in:»** y exactamente 7 opciones:
     - `all`: `Todos los campos` / `All fields`
     - `issuer_name`: `Razón social del emisor` / `Issuer legal name`
     - `issuer_ruc`: `RUC del emisor` / `Issuer RUC`
     - `customer_name`: `Nombre del cliente` / `Customer name`
     - `customer_doc_number`: `Documento del cliente` / `Customer document`
     - `receipt_number`: `N.º de comprobante` / `Receipt number`
     - `items`: `Productos / ítems` / `Products / items`
   - Checkbox `<input id="search-exact" data-testid="search-exact" type="checkbox">` con texto **«Búsqueda exacta (distingue tildes)»** / **«Exact match (accent-sensitive)»** (puede reutilizar la clave existente `search.filter.exact`), colocado junto al selector bajo la barra y **una sola instancia** (retira la copia del fieldset inferior). Mantén accesibilidad (`label htmlFor`, `aria-describedby`, foco visible, operable por teclado).
   - `field` no cuenta como filtro activo para permitir búsqueda vacía (`hasSearchInput`/`hasActiveFilters` se conservan); `exact` tampoco.
2. **Estado y persistencia:** añade `field` a `FilterValues` (`emptyFilters()` default `"all"`); persiste `query`, `filters` (incluidos `field` y `exact`), `submitted` y `page` en `searchState.ts` (`sessionStorage`, sanitización estricta: `field` solo entre los 7 valores válidos, si no `"all"`; `exact` solo `true`) y restáuralos al volver con «← Atrás» (marcador `restoreOnReturn`; sin marcador no rehidrata).
3. **Cliente API:** añade `field?: SearchField` a `SearchRequest` en `v1-planned-types.ts`; `SearchView` incluye `field: submitted?.filters.field ?? "all"` en `baseRequest`. `endpoints.search(exact, field)` envía `?exact=true` cuando corresponde y `field=<valor>` cuando `field != "all"` (o siempre que sea distinto de `all`); `toSearchWire` elimina `exact` y `field` del cuerpo JSON; `keys.search` distingue la combinación completa.
4. **Resaltado de frase completa:** cuando `exact=True`, `SearchView` pasa `[query.trim()]` como términos a `SafeHighlight` (frase completa, sin partir por espacios); con `q="BOTICA PRÓCERES FARMA"` debe resaltar solo `[BOTICA PRÓCERES FARMA]`, nunca `[BOTICA]`/`[FARMA]` sueltos. Con `exact=False` conserva `termsFromQuery` actual. Mantén render React seguro, escape de regex y `highlightFlags`.
5. **UI/UX:** ES/EN con paridad tipada; Claro/Oscuro con tokens semánticos; 360 px sin overflow horizontal; cero gradientes; actualiza `docs/architecture/04-api-and-component-contract.md` (nueva sección para `IMP24b`).
6. **TDD real RED → GREEN (frontend):**
   - Selector `#search-field` con las 7 opciones y etiqueta ES/EN; checkbox `#search-exact` visible directamente bajo la barra (en el mismo bloque que el selector, fuera del fieldset de filtros), una sola instancia, accesible por teclado.
   - Envío de `field` y `exact` en la petición (`?field=issuer_name&exact=true` según corresponda) sin `field`/`exact` en el cuerpo JSON; persistencia/restauración con «← Atrás» y sanitización.
   - `SafeHighlight`/`ResultCard`/`SearchView` con `exact=True`: solo se resalta la frase completa `[BOTICA PRÓCERES FARMA]`, nunca `[BOTICA]`/`[FARMA]`; con/sin tilde; con `exact=False` se conserva el comportamiento por palabras.
   - Ajusta pruebas frontend de versión/Footer a `1.0.6` sin debilitar (p. ej. `imp23-t02-footer.test.tsx`, `imp22-t02-footer.test.tsx` y `imp24-t02-*` que correspondan).
   - Evidencia RED → GREEN en `reports/implementation/IMP24b/evidence/IMP24B-T01-designer-tdd-red-green.txt`.

## 5. `CA-03` — Bump `1.0.6` (reparto)

- **Developer:** sincroniza `1.0.6` en `VERSION`, `backend/pyproject.toml`, `backend/uv.lock` (`doclenz-backend`; `uv lock --check` = 0), `frontend/package.json` (solo `version`) y `backend/app/core/version.py` (`_FALLBACK_VERSION`); actualiza `tools/dist/README-INSTALACION.txt` con coherencia para `1.0.6` manteniendo referencias históricas. Adapta sin debilitar las pruebas backend que fijaban `1.0.5` (`test_imp23_scripts_and_release.py`, `test_imp20_production_mode.py`, `test_imp20_updater.py`, `test_imp23b_managed_windows.py` con par real `1.0.6 → 1.0.7` si corresponde, y cualquier otra afectada).
- **Designer:** confirma que el fallback del `Footer` lee `1.0.6` desde `frontend/package.json` (sin hardcodes) y actualiza las pruebas frontend de versión/Footer sin debilitar.
- Los ZIP `doclenz-update-v1.0.6.zip` y `doclenz-installer-v1.0.6.zip` y la limpieza de `dist-releases/` se realizan en `IMP24B-T02`; no tocarlos aquí.

## 6. Verificación exigida a cada rol

- **Developer:** TDD real RED→GREEN; focalizados nuevos + regresiones de búsqueda/versión; suite backend canónica e invertida completas (`tests/unit tests/integration tests/evals` y orden invertido, con `managed=True` real Windows incluido); `ruff check .`; `mypy --strict`; `export-contracts.py --check` (0 drift, guardia 4/4, 49 `operationId`); `uv lock --check`; `uv audit`; `check-hygiene.py = 0`; `Test-Path temporary == False`; `tests/.tmp` ausente; 0 listeners/procesos propios; sin commit ni push.
- **Designer:** TDD real RED→GREEN; focalizados nuevos + `t03-safe-highlight.test.tsx` + `imp24-t02-*`; suite frontend completa (`pnpm test`); `pnpm typecheck`; `pnpm lint`; `pnpm build`; `export-contracts.py --check`; `check-hygiene.py = 0`; `Test-Path temporary == False`; `tests/.tmp` ausente; 0 listeners/procesos propios; sin commit ni push.
- Ambos: reporte propio en `reports/implementation/IMP24b/IMP24B-T01-{developer,designer}.md` con estado `DONE`/`DONE_WITH_CONCERNS`, archivos tocados, RED→GREEN, resultados, estáticas, higiene/teardown y riesgos; evidencias normalizadas en `reports/implementation/IMP24b/evidence/IMP24B-T01-{developer,designer}-*` con `check-hygiene.py = 0` tras escribirlas.
