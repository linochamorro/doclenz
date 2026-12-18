# IMP24B-T01 — Designer: selector «Buscar en:», checkbox visible, persistencia, resaltado de frase completa y versión 1.0.6

- **Estado:** `DONE`
- **Fecha:** `2026-12-17` · **Base:** `HEAD abbd9c2` · **Paquete:** `P-05-IMP24b` (`docs/sdd/packages/P-05-IMP24b-exact-search-title-and-highlight-fix.md`).
- **Gates:** `G-12` cerrado (sin remoto, sin commit, sin push); sin Docker (`G-7`); sin LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real de Lino en disco `C:` no accedida, no leída ni ejecutada; sin scratch en `%TEMP%`; `.pi/` no tocado; `dist-releases/` no tocado.

## 1. Resumen de entrega

Se ejecutó únicamente la parte **Designer** de `IMP24B-T01` (`CA-02` frontend + `CA-03` confirmación/adaptación de versión y Footer) con TDD real RED → GREEN:

- **Controles visibles bajo la barra (`SearchFilters.tsx`):** inmediatamente después de `input#search-query` y antes de `<fieldset class="filter-fieldset">` se añadió la fila `.search-scope-row` con:
  - `<select id="search-field" data-testid="search-field">` bajo `<label htmlFor="search-field">` «Buscar en:» / «Search in:» (`search.filter.field`) con exactamente 7 opciones (`all`, `issuer_name`, `issuer_ruc`, `customer_name`, `customer_doc_number`, `receipt_number`, `items`) y textos ES/EN exactos aprobados.
  - Una única instancia de `<input id="search-exact" data-testid="search-exact" type="checkbox">` con «Búsqueda exacta (distingue tildes)» / «Exact match (accent-sensitive)» (`search.filter.exact`), `label htmlFor`, `aria-describedby="search-exact-hint"` hacia `search.filter.exactHint`, foco visible global `:focus-visible` y operable con teclado. Se retiró la copia del fieldset inferior.
- **Estado y filtros activos (`SearchFilters.tsx`):** `FilterValues` añade `field: SearchField` con default `"all"` en `emptyFilters()`; `hasActiveFilters`/`hasSearchInput` no cuentan `field` ni `exact`, por lo que elegir campo o marcar exacta sin texto/filtros sigue mostrando `search.validation.required` sin lanzar búsqueda.
- **Persistencia y sanitización (`searchState.ts`):** `field` y `exact` se guardan dentro de `filters` y `submitted.filters` en `sessionStorage` (`doclenz.searchState.v1`). `field` solo se restaura si pertenece a los 7 valores de `SEARCH_FIELDS` (cualquier otro valor, incluidos `document_title`, `issuer_address`, `customer_address`, mayúsculas, espacios o tipos no cadena, cae a `"all"`); `exact` solo se restaura con `record.exact === true` booleano estricto. Se restauran con «← Atrás» solo con `restoreOnReturn`; sin marcador no se rehidrata.
- **Cliente API (`v1-planned-types.ts` / `endpoints.ts` / `hooks.ts`):**
  - `SearchField` (unión de 7 valores) y `SearchRequest.field?: SearchField`.
  - `endpoints.search(exact = false, field = "all")` devuelve `search` sin query por defecto, `?exact=true` si `exact`, `?field=<valor>` si `field != "all"` y `?exact=true&field=<valor>` (orden estable exact → field) cuando aplican ambos.
  - `SearchView.baseRequest` incluye `field: submitted?.filters.field ?? "all"`; `useSearch` llama `endpoints.search(req.exact === true, req.field ?? "all")`.
  - `toSearchWire` construye explícitamente el cuerpo JSON permitido y omite `exact`, `field` y `receipt_type`; ambos viajan solo como query params de `POST api/v1/search`.
  - `keys.search` serializa el request completo y distingue cada combinación de `field`/`exact` (sin canonizar defaults explícitos, conservando el comportamiento previo).
- **Resaltado de frase completa (`SearchView.tsx` + `SafeHighlight.tsx`):** con `exact=True`, `SearchView` pasa `[query.trim()]` como términos (frase completa sin partir por espacios): con `q="BOTICA PRÓCERES FARMA"` solo se envuelve `<mark>BOTICA PRÓCERES FARMA</mark>` y nunca `BOTICA`/`FARMA` sueltos; la variante sin tilde no coincide. Con `exact=False` se conserva `termsFromQuery` (palabras y frases entre comillas). `SafeHighlight` conserva render React seguro, escape de regex y `highlightFlags(exact)` (`giu`/`gi`); `ResultCard` sigue propagando `exact`.
- **i18n y estilos:** claves nuevas ES/EN en paridad tipada (`search.filter.field`, `search.field.all`, `search.field.issuer_name`, `search.field.issuer_ruc`, `search.field.customer_name`, `search.field.customer_doc_number`, `search.field.receipt_number`, `search.field.items`). `.search-scope-row` es flex con `flex-wrap: wrap`, `min-width: 0`, `max-width: 100%`; `.search-scope-row .field` con `flex: 1 1 220px` y `min-width: 0`; `.search-scope-row select` con `width/max-width: 100%` y `min-width: 0`; `.search-scope-exact` con `min-width: 0`, `max-width: 100%`; apilado a `max-width: 640px` para 360 px sin overflow horizontal; sin gradientes y con tokens semánticos (`--color-accent`, `--color-muted-foreground`) en Claro/Oscuro.
- **Versión 1.0.6 y Footer:** el fallback del Footer sigue leyendo `version` desde `frontend/package.json` (`1.0.6`, ya bumped por Developer, sin hardcodes en `frontend/src`). Se actualizaron `imp23-t02-footer.test.tsx` y el mock de versión de `imp22-t02-footer.test.tsx` a `1.0.6` sin debilitar aserciones; `imp24-t02-update-progress.test.tsx` no requirió cambios (su `1.0.5` es versión sintética de mock del actualizador, no fallback de build).
- **Documentación:** `docs/architecture/04-api-and-component-contract.md` añade la sección 26 (`IMP24b`) con contrato de UI, estado, API, resaltado, versión 1.0.6 y pruebas.

## 2. Archivos tocados (ámbito exclusivo Designer)

**Frontend**
- `frontend/src/features/search/components/SearchFilters.tsx` — `field` en `FilterValues`/`emptyFilters`, `SEARCH_FIELDS`, fila `.search-scope-row` con selector y checkbox único; retirada la copia del fieldset.
- `frontend/src/features/search/searchState.ts` — sanitización estricta de `field` (7 valores) y `exact` (`true` booleano) en `filters`/`submitted.filters`.
- `frontend/src/features/search/SearchView.tsx` — `field` en `baseRequest`; términos `[query.trim()]` con `exact=True`; `termsFromQuery` con `exact=False`.
- `frontend/src/shared/api/v1-planned-types.ts` — `SearchField` y `SearchRequest.field?: SearchField`.
- `frontend/src/shared/api/endpoints.ts` — `endpoints.search(exact, field)` con query params estables.
- `frontend/src/shared/api/hooks.ts` — `toSearchWire` sin `field`/`exact`, `useSearch` con `field`, comentario/uso de `keys.search`.
- `frontend/src/shared/i18n/dictionaries.ts` — claves ES/EN en paridad tipada.
- `frontend/src/styles.css` — `.search-scope-row`, `.search-scope-row .field`, `.search-scope-row select`, `.search-scope-exact` y apilado móvil.

**Documentación**
- `docs/architecture/04-api-and-component-contract.md` — sección 26 `IMP24B-T01`.

**Pruebas frontend**
- Nuevas: `tests/frontend/imp24b-t01-search-field-ui.test.tsx` (11 pruebas) y `tests/frontend/imp24b-t01-search-field-api.test.tsx` (5 pruebas); total nuevo **16**.
- Adaptadas sin debilitar: `tests/frontend/imp23-t02-footer.test.tsx` (literales y descripción a `1.0.6`, regex de versiones viejas ampliada a `0|1|2|5`) y `tests/frontend/imp22-t02-footer.test.tsx` (mock de health `v1.0.5` → `v1.0.6` manteniendo normalización `v` y `vv`).

**Reportes y evidencias**
- `reports/implementation/IMP24b/IMP24B-T01-designer.md`.
- `reports/implementation/IMP24b/evidence/IMP24B-T01-designer-tdd-red-green.txt`, `IMP24B-T01-designer-suites.txt`, `IMP24B-T01-designer-static.txt`, `IMP24B-T01-designer-higiene-teardown.txt`.

**No tocado:** `backend/`, `VERSION`, `frontend/package.json`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `tools/`, `dist-releases/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `STATE.md`, `docs/sdd/`, `reports/audits/`, `reports/verification/`, `temporary/`, `.pi/`.

## 3. TDD RED → GREEN

- **RED real (antes de implementar):** pruebas nuevas `imp24b-t01-search-field-{ui,api}.test.tsx` → **2 archivos fallidos, 15 failed | 1 passed (16)**, `EXIT=1`. Fallos de comportamiento: `endpoints.search(false, "issuer_name")` devolvía `search` sin `field`; `toSearchWire` filtraba `field` en el JSON; `keys.search` no distinguía `field`; no existía `[data-testid="search-field"]`; `emptyFilters()` sin `field`; `SearchRequest` sin `field`; `searchState` dejaba `field` en `undefined`; con `exact=True` se resaltaban `BOTICA`/`FARMA` sueltos en lugar de la frase completa; faltaba `.search-scope-row` en CSS. El caso `exact=False` por palabras ya pasaba antes de implementar (1 passed esperado).
- **GREEN focalizado:** nuevos + `t03-safe-highlight.test.tsx` + `imp24-t02-exact-search-{ui,api}.test.tsx` = **5 archivos / 33 pruebas passed** (11 UI nueva + 5 API nueva + 3 resaltado seguro + 10 UI IMP24 + 4 API IMP24), `EXIT=0`. Evidencia: `evidence/IMP24B-T01-designer-tdd-red-green.txt`.
- **GREEN suite completa:** `pnpm --dir frontend test` = **102 archivos / 843 pruebas passed**, `EXIT=0`; aritmética: base 100/827 + 2/16 nuevos = 102/843. Evidencia: `evidence/IMP24B-T01-designer-suites.txt`.

## 4. Resultado UI verificado

| Área | Verificado |
|---|---|
| Selector «Buscar en:» | `#search-field` / `data-testid="search-field"` en `.search-scope-row` justo después del `.field` de `#search-query` y antes de `.filter-fieldset`; etiqueta ES «Buscar en:» / EN «Search in:»; 7 opciones exactas en ES/EN; default `all`. |
| Checkbox «Búsqueda exacta» | Una sola instancia `#search-exact` / `data-testid="search-exact"`, fuera del fieldset; nombre accesible ES/EN; `aria-describedby="search-exact-hint"`; Space lo alterna; foco visible; sin copia duplicada. |
| Guardia de búsqueda vacía | Con `field=issuer_ruc` y `exact=true` sin texto ni filtros, «Buscar» no llama a `useSearch` y muestra `search.validation.required`. |
| Envío | `SearchView` emite `field` (default `all`) y `exact`; `useSearch` añade `?field=...` y/o `?exact=true` a `POST api/v1/search`; el cuerpo JSON no contiene `field`, `exact` ni `receipt_type`. |
| Persistencia/restauración | `field=issuer_ruc` y `exact=true` persisten en `filters` y `submitted.filters`; al abrir un documento y volver con «← Atrás» se restauran selector y checkbox y la petición conserva ambos; sin `restoreOnReturn` no rehidrata y vuelve a `all`/false. |
| Sanitización | Los 7 valores válidos se conservan; `document_title`, `issuer_address`, `customer_address`, mayúsculas, vacío, espacios, números, `null`, booleanos y objetos caen a `"all"`; `exact` solo acepta `true` booleano (`"true"`/`1` → false) en `filters` y `submitted.filters`. |
| Resaltado frase completa | `exact=True` + `q="BOTICA PRÓCERES FARMA"`: todos los `<mark>` son exactamente `BOTICA PRÓCERES FARMA`, ninguno `BOTICA`/`FARMA`/`PROCERES`; con `q="BOTICA PROCERES FARMA"` no se resalta la frase con tilde; `exact=False` resalta `BOTICA`, `PRÓCERES` y `FARMA` por separado. `SafeHighlight` conserva escape regex, render sin HTML y flags `giu`/`gi`. |
| 360 px / temas / gradientes | `.search-scope-row` flex + `flex-wrap: wrap`, `min-width: 0`, `max-width: 100%`; select `width/max-width: 100%`; exact `min-width: 0`; apilado a `max-width: 640px`; `overflow-wrap: anywhere` en el toggle; cero gradientes; tema oscuro aplica `data-theme="dark"` con controles operables. |

## 5. Versiones 1.0.6 y Footer

| Artefacto | Resultado |
|---|---|
| `frontend/package.json` (`version`) | `1.0.6` (bumped por Developer; Designer no lo tocó) |
| `Footer.tsx` fallback | Lee la versión desde `frontend/package.json`; sin hardcodes de versión en `frontend/src` |
| `imp23-t02-footer.test.tsx` | Espera `1.0.6` en `package.json`, texto visible, `aria-label` ES/EN y fallback en carga/error; regex de versiones viejas ampliada a `0|1|2|5` |
| `imp22-t02-footer.test.tsx` | Mock de normalización `v` usa `v1.0.6` y comprueba ausencia de `vv1.0.6`; resto de aserciones intactas |
| `imp24-t02-update-progress.test.tsx` | Sin cambios: pasó en la suite completa con su versión sintética de mock |

## 6. Suites, estáticos, contratos e higiene

| Verificación | Resultado | Evidencia |
|---|---|---|
| Focalizado nuevo + `t03-safe-highlight` + `imp24-t02-*` | **5 archivos / 33 passed**, EXIT=0 | `IMP24B-T01-designer-tdd-red-green.txt` |
| Suite frontend completa (`pnpm --dir frontend test`) | **102 archivos / 843 passed** (99.51 s), EXIT=0 | `IMP24B-T01-designer-suites.txt` |
| `pnpm --dir frontend typecheck` | `tsc --noEmit`, EXIT=0 | `IMP24B-T01-designer-static.txt` |
| `pnpm --dir frontend lint` | `eslint src`, EXIT=0 | `IMP24B-T01-designer-static.txt` |
| `pnpm --dir frontend build` | `tsc --noEmit && vite build`, 2258 módulos, EXIT=0 (aviso preexistente de chunk > 500 kB) | `IMP24B-T01-designer-static.txt` |
| `export-contracts.py --check` | `Contratos sincronizados y hashes validos`, EXIT=0 | `IMP24B-T01-designer-static.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** tras cada evidencia y al cierre, EXIT=0 | `IMP24B-T01-designer-higiene-teardown.txt` |

## 7. Higiene y teardown

- `temporary/` ausente (`False`); `tests/.tmp/` ausente (`False`).
- `check-hygiene.py = 0 findings (P4=0)` tras cada evidencia y al cierre; evidencias normalizadas sin rutas absolutas del host ni rutas API con barra inicial.
- 0 procesos/listeners propios al cierre; el puerto `8000` (PID `19252`) es preexistente del usuario y no fue iniciado, detenido ni tocado.
- Sin `git commit`, sin `git push`, sin remoto configurado (`G-12` cerrado); sin dependencias nuevas; sin Docker; sin LLM reales; instalación real de Lino no accedida, no leída ni ejecutada; `.pi/` no tocado.

## 8. Riesgos / observaciones

1. **Consulta exacta con comillas:** por contrato `SearchView` pasa `[query.trim()]` literal cuando `exact=True`; si el usuario escribe comillas alrededor de la frase, las comillas forman parte del término de resaltado y no coinciden con el texto del comprobante, aunque la búsqueda use `phrase`. Es el comportamiento literal especificado (`[query.trim()]`); se deja documentado por si en una iteración futura se decide limpiar comillas también en modo exacto.
2. **`toSearchWire` explícito:** al omitir `exact`/`field`/`receipt_type` se enumeran los campos vigentes de `SearchRequest`; cualquier campo nuevo futuro del DTO debe añadirse allí (el contrato congelado actual está cubierto y verificado por las pruebas de cuerpo JSON).
3. **`imp24-t02-update-progress.test.tsx`:** conserva su versión sintética `1.0.5` en mocks del actualizador; no lee la versión de build ni debilita aserciones. La suite completa confirma 0 regresiones.
