# IMP25-T01 — Designer: `/search` simplificado, «Limpiar filtros», aviso + recarga automática y versión 1.0.7

- **Estado:** `DONE`
- **Fecha:** `2026-12-20` · **Paquete:** `P-05-IMP25` (`docs/sdd/packages/P-05-IMP25-search-cleanup-autoreload-reports-prune.md`).
- **Alcance ejecutado:** únicamente la parte **Designer** de `IMP25-T01` (`CA-01`, `CA-02`, `CA-03` frontend y `CA-05` frontend/Footer) con TDD real RED → GREEN.
- **Gates:** `G-12` cerrado (sin remoto, sin commit, sin push); sin Docker (`G-7`); sin LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real de Lino no accedida, no leída ni ejecutada; sin scratch en `%TEMP%`; `.pi/` no tocado; `dist-releases/` no tocado.

## 1. Archivos tocados (ámbito exclusivo Designer)

**Frontend**
- `frontend/src/features/search/components/SearchFilters.tsx` — retirados «Frase exacta» (`#search-phrase`) y «Modo» (`#search-mode`, `MODES`); `FilterValues`/`emptyFilters()` con los 7 filtros visibles (`receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max`, `exact`, `field`); helper `hasClearableSearch`; botón `data-testid="search-clear-filters"` con `search.action.clear`.
- `frontend/src/features/search/SearchView.tsx` — `baseRequest` envía `mode: "hybrid"` fijo y `phrase` solo desde comillas (`parseQuery`) o `null`; `handleClearFilters` limpia consulta, filtros, `submitted`, `page=1`, `submitCount`, `requiredError`, `clearSearchState()`; botón deshabilitado si no hay nada que limpiar.
- `frontend/src/features/search/searchState.ts` — elimina `phrase`/`mode` del estado vigente e ignora valores legacy en `sessionStorage` sin romper.
- `frontend/src/features/settings/components/SystemTab.tsx` — prop opcional `reload` (por defecto `window.location.reload()` real); `UPDATE_APPLIED_NOTICE_KEY = "doclenz.updateAppliedNotice.v1"`; helpers `saveUpdateAppliedNotice`, `clearUpdateAppliedNotice`, `consumeUpdateAppliedNotice` tolerantes a errores/SSR; guardado + recarga única al confirmar `100 %` (inmediato y polling); consumo único al montar; `handleUpdateFileChange` limpia aviso/estado/flag.
- `frontend/src/shared/i18n/dictionaries.ts` — clave nueva `search.action.clear` («Limpiar filtros» / «Clear filters»); retiradas `search.filter.phrase`, `search.filter.mode`, `search.mode.*` en ES/EN con paridad tipada.
- `frontend/src/styles.css` — `.search-clear-filters` con `min-width: 0`, `max-width: 100%`, `overflow-wrap: anywhere`; sin gradientes y con tokens semánticos.

**Documentación**
- `docs/architecture/04-api-and-component-contract.md` — sección nueva `27` (`IMP25`) con UI simplificada, limpiar filtros, `no-cache` en `index.html`, aviso + recarga automática, versión `1.0.7` y pruebas.

**Pruebas frontend**
- Nuevas: `tests/frontend/imp25-t01-search-cleanup.test.tsx` (8 pruebas) y `tests/frontend/imp25-t01-update-autoreload.test.tsx` (9 pruebas); total nuevo **17**.
- Adaptadas sin debilitar: `t03-search.test.tsx`, `imp24-t02-exact-search-ui.test.tsx`, `imp12-t02-pase-a.test.tsx`, `imp24-t02-update-progress.test.tsx`, `imp20-t02-update-ui.test.tsx`, `imp20-t02-loop2.test.tsx`, `imp22-t02-footer.test.tsx`, `imp23-t02-footer.test.tsx`.
- `imp24b-t01-search-field-ui.test.tsx` pasó sin cambios; los fixtures sintéticos históricos de versión (`1.0.5`/`1.0.6` en mocks de actualizador) no se alteraron.

**Reporte**
- `reports/implementation/IMP25/IMP25-T01-designer.md` (sin carpeta `evidence/` ni archivos sueltos).

**No tocado:** `backend/`, `VERSION`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `README.md`, `tools/`, `dist-releases/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `STATE.md`, `docs/sdd/`, `reports/audits/`, `reports/verification/`, `temporary/`, `.pi/`.

## 2. TDD RED → GREEN

- **RED real (antes de implementar):** `imp25-t01-search-cleanup.test.tsx` e `imp25-t01-update-autoreload.test.tsx` → **2 archivos fallidos, 14 failed | 3 passed (17)**, `EXIT=1`. Fallos de comportamiento: faltaba `[data-testid="search-clear-filters"]`; seguían visibles `#search-phrase`/`#search-mode`; `FilterValues` conservaba `phrase`/`mode`; no existían la clave/ayudas de aviso ni la recarga inyectada; el CSS no tenía `.search-clear-filters`. El caso de contrato retrocompatible (`mode: "hybrid"` y `phrase` por comillas) ya pasaba por diseño.
- **GREEN focalizado nuevo:** **2 archivos / 17 pruebas passed**, `EXIT=0`.
- **GREEN regresiones ajustadas + nuevas:** **13 archivos / 133 pruebas passed**, `EXIT=0`.
- **GREEN suite frontend completa:** `pnpm test` en `frontend/` → **104 archivos / 860 pruebas passed**, `EXIT=0` (base 102/843 + 2/17 nuevos).

## 3. Resultado UI `/search` y «Limpiar filtros»

| Área | Verificado |
|---|---|
| Controles visibles ES/EN | `#search-query` («Texto de búsqueda»/«Search text»), `#search-field` («Buscar en:»/«Search in:», 7 opciones), `#search-exact`, `#search-receipt-type`, `#search-date-from`, `#search-date-to`, `#search-amount-min`, `#search-amount-max`, botones «Buscar»/«Search» y «Limpiar filtros»/«Clear filters». |
| Retirada de controles | No existen `#search-phrase`, `#search-mode`, textos «Frase exacta»/«Exact phrase» ni «Modo»/«Mode» en ES/EN; claves `search.filter.phrase`, `search.filter.mode` y `search.mode.*` eliminadas de ambos diccionarios. |
| Contrato retrocompatible | `SearchView` envía `mode: "hybrid"` fijo; sin comillas `phrase: null`; con `"Suiza Labs" contrato` envía `query: "contrato"` y `phrase: "Suiza Labs"`. `exact`/`field` siguen como query params y fuera del JSON. |
| Estado persistido | `emptyFilters()` contiene solo `receipt_type`, `date_from`, `date_to`, `amount_min`, `amount_max`, `exact`, `field`. `searchState.ts` restaura filtros vigentes e ignora `phrase`/`mode` legacy de `sessionStorage`. |
| Habilitación de limpiar | Deshabilitado con texto vacío, filtros visibles vacíos, `field="all"`, `exact=false` y sin envío. Habilitado con texto, tipo/fechas/montos, `field`, `exact` o búsqueda enviada (incluso si luego se borra el texto). |
| Acción de limpiar | Limpia `query`, `filters`, `submitted` (vuelve a `search-initial` sin consultar), `page=1`, `submitCount`, `requiredError` y errores de validación; llama `clearSearchState()` (clave `doclenz.searchState.v1` ausente); al desmontar `SearchResults` desaparecen selección/barra/cola; sin nuevas llamadas a `useSearch`; siguiente búsqueda usa `page=1`, `phrase=null`, `mode="hybrid"`, `field="all"`. |
| Temas y 360 px | `.search-clear-filters` con `min-width: 0`, `max-width: 100%`, `overflow-wrap: anywhere` dentro de `.form-actions` con `flex-wrap: wrap`; cero gradientes; operable en tema oscuro (`data-theme="dark"`). |

## 4. Resultado auto-recarga tras actualizar

| Área | Verificado |
|---|---|
| Aviso y clave | `UPDATE_APPLIED_NOTICE_KEY = "doclenz.updateAppliedNotice.v1"`; guarda `target_version`; lectura/escritura/borrado tolerantes a SSR y a excepciones de `sessionStorage`. |
| `applied` inmediato | Al confirmar `100 %` pinta barra/banner, guarda `1.0.7` y llama una sola vez a la recarga inyectada; el botón «Aplicar actualización» queda deshabilitado. |
| Polling | Durante `40 %` y `45 %` no recarga ni guarda aviso; al confirmar `current_version` igual a la versión objetivo guarda `1.0.7`, pinta `100 %`/banner y recarga una sola vez. |
| Tras recarga simulada | Montar `SystemTab` con el aviso pendiente restaura `appliedVersion`, muestra `[data-testid="update-applied"]` ES/EN (`Actualización aplicada. Nueva versión: v1.0.7.` / `Update applied. New version: v1.0.7.`), elimina la clave y no recarga; un segundo montaje no repite el banner. |
| Aviso inválido | Valores vacíos o corruptos (`"{corrupto"`) se consumen/eliminan sin banner ni recarga. |
| `.zip` nuevo | Tras restaurar el aviso, elegir otro `.zip` limpia el banner/aviso y rehabilita «Aplicar actualización». |
| Error / timeout | `UPDATE_HASH_MISMATCH` y `restartTimeout` no guardan aviso, no recargan y mantienen el error existente. |
| Pruebas existentes | `imp24-t02-update-progress`, `imp20-t02-update-ui`, `imp20-t02-loop2` e `imp22-t02-footer` pasan la recarga inyectada sin debilitar aserciones. |

## 5. Versión 1.0.7 y Footer

| Artefacto | Resultado |
|---|---|
| `frontend/package.json` | `1.0.7` (actualizado por Developer; Designer no lo tocó). |
| `Footer.tsx` | Fallback leído de `frontend/package.json`; sin hardcodes de versión en `frontend/src`. |
| `imp23-t02-footer.test.tsx` | Espera `1.0.7` en `package.json`, texto visible, `aria-label` ES/EN y fallback en carga/error; regex de versiones viejas ampliada a `0|1|2|5|6`. |
| `imp22-t02-footer.test.tsx` | Mock de normalización `v` actualizado a `v1.0.7` y comprobación de ausencia de `vv1.0.7`; resto de aserciones intactas. |

## 6. Suites, estáticos y contratos

| Verificación | Resultado |
|---|---|
| Focalizado nuevo | `2 archivos / 17 pruebas passed`, `EXIT=0`. |
| Focalizado ajustado + nuevo | `13 archivos / 133 pruebas passed`, `EXIT=0`. |
| Suite frontend completa (`pnpm test`) | `104 archivos / 860 pruebas passed`, `EXIT=0` (105.80 s). |
| `pnpm typecheck` | `tsc --noEmit`, `EXIT=0`. |
| `pnpm lint` | `eslint src`, `EXIT=0`. |
| `pnpm build` | `tsc --noEmit && vite build`, 2258 módulos, `EXIT=0` (aviso preexistente de chunk > 500 kB). |
| `export-contracts.py --check` | `Contratos sincronizados y hashes válidos`, `EXIT=0`. |

## 7. Higiene y teardown

- `check-hygiene.py` → **0 findings (P4=0)**, `EXIT=0` tras escribir este reporte y al cierre.
- `temporary/` ausente (`False`); `tests/.tmp/` ausente (`False`).
- Sin `git commit`, sin `git push`, sin remoto configurado (`G-12` cerrado); sin dependencias nuevas; sin Docker; sin LLM reales; sin listeners propios iniciados; instalación real de Lino no accedida, no leída ni ejecutada; `.pi/` no tocado.

## 8. Riesgos / observaciones

1. **Doble render en StrictMode:** el aviso se consume en `useEffect` de montaje y solo se asigna si sigue ausente; el segundo efecto de StrictMode ya no encuentra la clave y no pisa el estado. En montaje real la clave queda eliminada al primer efecto.
2. **Recarga en navegador real:** la prop `reload` por defecto llama a `window.location.reload()`; en pruebas unitarias se inyecta un espía/no-op para conservar el DOM y verificar el banner posterior al `100 %`.
3. **Aviso limpiado al cambiar de `.zip`:** `handleUpdateFileChange` limpia el aviso pendiente y el flag de recarga para que un paquete nuevo no resucite el éxito anterior si la recarga no llegó a ocurrir.
4. **Mocks históricos de actualizador:** `imp24-t02-update-progress.test.tsx` y `imp22-t02-footer.test.tsx` conservan versiones sintéticas de actualizador (`1.0.5`, `1.0.6`, `v1.0.6`) ajenas al fallback de build `1.0.7`.
