# IMP24-T02 — Designer: barra de progreso de actualización + «Búsqueda exacta» + Footer `1.0.5`

- **Estado:** `DONE` (TDD frontend RED → GREEN; listo para `IMP24-T03`).
- **Fecha:** `2026-12-17` · **Base:** `HEAD d82ba97` + `IMP24-T01` · **Paquete:** `docs/sdd/packages/P-05-IMP24-update-progress-and-exact-search.md`.
- **Alcance:** `CA-01` (frontend `SystemTab.tsx`), `CA-02` (frontend `/search`) y fallback visual del `Footer` en `1.0.5`.
- **Gates:** `G-12` cerrado (sin commit, sin push, sin remoto); sin Docker (`G-7`); sin LLM reales (`G-5`); sin dependencias nuevas (`G-8`); 100 % datos sintéticos; instalación real de Lino no accedida, no leída ni ejecutada; sin scratch en `%TEMP%`; `temporary/` y `tests/.tmp/` ausentes al cierre.

## 1. Resumen de entrega

Se entregó la interfaz de `IMP24-T02` respetando la Dirección A · Mesa de trabajo Navy (sin gradientes, Claro/Oscuro con tokens semánticos, ES/EN y 360 px sin overflow):

- **`CA-01`:** barra de progreso determinada en `SystemTab.tsx` con etapas `15 % → 40 % → 45–90 % → 100 %`, `<progress>` con `value`, `max`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`, contenedor `role="status"` + `aria-live="polite"`, porcentaje visible y etiqueta traducida; `100 %` pintado con `flushSync` antes del banner de éxito; limpieza de la barra en error/timeout; botón «Aplicar actualización» deshabilitado tras éxito hasta elegir un `.zip` nuevo.
- **`CA-02`:** checkbox accesible «Búsqueda exacta (distingue tildes)» / «Exact match (accent-sensitive)» con `label htmlFor`, persistencia de `exact` en `searchState.ts`, envío de `exact=true` como query param de `POST api/v1/search` (fuera del cuerpo JSON), `keys.search` diferenciado y resaltado exacto propagado por `ResultCard` a `SafeHighlight`.
- **Footer:** fallback visual sincronizado a `1.0.5` vía `frontend/package.json` (sin `1.0.3` hardcodeado en `frontend/src`); pruebas de Footer actualizadas sin debilitar aserciones.

## 2. Archivos tocados

**Producto (`frontend/src/`)**
- `frontend/src/features/settings/components/SystemTab.tsx` — estado/etapas de progreso, helpers `updateProgressPercentForAttempt`/tipos, `flushSync` para `100 %`, limpieza en error/timeout y `disabled` del botón con `appliedVersion`.
- `frontend/src/features/search/components/SearchFilters.tsx` — `FilterValues.exact`, `emptyFilters().exact = false`, checkbox `#search-exact` con `htmlFor` y pista descrita; `hasSearchInput`/`hasActiveFilters` no cuentan `exact` como filtro activo.
- `frontend/src/features/search/searchState.ts` — sanitización `record.exact === true` al cargar; persistencia de `exact` dentro de `filters`/`submitted.filters`.
- `frontend/src/features/search/SearchView.tsx` — `exact` en `baseRequest` desde `submitted.filters.exact` y prop `exact` hacia `ResultCard`.
- `frontend/src/features/search/components/SafeHighlight.tsx` — prop `exact?: boolean` (default `false`), render seguro React y regex escapada; sensible a tildes con `i`.
- `frontend/src/features/search/components/ResultCard.tsx` — prop `exact` propagada a las tres llamadas de `SafeHighlight` (fragmento, contexto y descripción de ítems).
- `frontend/src/shared/api/endpoints.ts` — `endpoints.search(exact = false)` añade `?exact=true` solo cuando corresponde.
- `frontend/src/shared/api/hooks.ts` — `useSearch` usa `endpoints.search(req.exact === true)`; `toSearchWire` elimina `exact` del cuerpo JSON.
- `frontend/src/shared/api/v1-planned-types.ts` — `SearchRequest.exact?: boolean`.
- `frontend/src/shared/i18n/dictionaries.ts` — claves ES/EN en paridad para progreso (`settings.system.update.progress.*`) y búsqueda exacta (`search.filter.exact`, `search.filter.exactHint`).
- `frontend/src/styles.css` — `.update-progress*` (sin gradientes, tokens, `min-width: 0`, `flex-wrap`, `overflow-wrap: anywhere`) y `.search-exact-toggle` (flex-wrap, 360 px sin overflow, `accent-color`).

**Documentación**
- `docs/architecture/04-api-and-component-contract.md` — nueva sección §25 con el contrato visual/UI de `IMP24-T02` (sin rutas del host).

**Pruebas (`tests/frontend/`)**
- Nuevas: `imp24-t02-update-progress.test.tsx` (8 pruebas), `imp24-t02-exact-search-ui.test.tsx` (9 pruebas), `imp24-t02-exact-search-api.test.tsx` (4 pruebas).
- Actualizadas: `imp23-t02-footer.test.tsx` (versión `1.0.5` en expectativas y textos, mismas aserciones), `imp22-t02-footer.test.tsx` (mocks de versión `1.0.5` y expectativa de barra completada al 100 %), `imp20-t02-update-ui.test.tsx` e `imp20-t02-loop2.test.tsx` (etapas/role de la nueva barra y botón deshabilitado tras éxito, sin debilitar aserciones).

**Reportes y evidencias**
- `reports/implementation/IMP24/IMP24-T02-designer.md` (este reporte).
- `reports/implementation/IMP24/evidence/IMP24-T02-designer-tdd-red-green.txt`.
- `reports/implementation/IMP24/evidence/IMP24-T02-suites.txt`.
- `reports/implementation/IMP24/evidence/IMP24-T02-static.txt`.

## 3. TDD RED → GREEN

- **RED real (antes de implementar):** comando focalizado sobre las 3 suites nuevas + `imp23-t02-footer.test.tsx` → **4 archivos fallidos, 21 failed | 5 passed (26)**. Fallos por comportamiento/contrato ausente: sin export `updateProgressPercentForAttempt`, sin claves i18n `settings.system.update.progress.*`, sin bloque/ARIA de progreso ni botón deshabilitado, sin checkbox `search-exact`, sin prop `exact` en `SearchRequest`/`SafeHighlight`, sin query `?exact=true` en `useSearch`, y Footer esperando `1.0.3` frente al `package.json` ya en `1.0.5`. Evidencia completa normalizada en `IMP24-T02-designer-tdd-red-green.txt`.
- **GREEN focalizado:** 7 archivos relacionados (3 nuevos + 4 ajustados) → **7 archivos / 59 pruebas PASSED** (`EXIT=0`).
- **GREEN completo:** `pnpm test` desde `frontend/` → **100 archivos / 826 pruebas PASSED** (`EXIT=0`, duración ~90 s). Evidencia en `IMP24-T02-suites.txt`.

## 4. Resultado `CA-01` (etapas / ARIA / botón)

| Verificación | Resultado |
|---|---|
| Etapa `15 %` al iniciar envío | `Validando paquete y creando respaldo preventivo…` / `Validating package and creating preventive backup…`; badge visible `15 %`. |
| Etapa `40 %` al recibir `restarting`/`restart_required` | `Aplicando actualización y reiniciando DocLenz…` / `Applying update and restarting DocLenz…`; badge `40 %`. |
| Polling `45 % → 90 %` | `updateProgressPercentForAttempt(1) = 45`, `updateProgressPercentForAttempt(60) = 90`, monótono y acotado; etiqueta `Esperando reconexión del servidor… (XX %)` / `Waiting for server reconnection… (XX %)`. |
| Confirmación de versión | Tras health + `update/status` coincidente con la versión objetivo (o `status === "applied"` inmediato) se pinta `100 %` / `Actualización completada (100 %).` con `flushSync` antes de asignar `appliedVersion` y mostrar `[data-testid="update-applied"]`. |
| ARIA/estructura | `[data-testid="update-restarting"]` con `role="status"` y `aria-live="polite"`; `<progress data-testid="update-progress-bar" value max="100" aria-valuenow aria-valuemin="0" aria-valuemax="100">`; etiqueta y porcentaje visibles. |
| Error y timeout | Error de `apply` y agotamiento de 60 intentos limpian la barra y muestran `role="alert"` (`updateErrorKey`/`restartTimeout`). |
| Botón tras éxito | `[data-testid="update-apply"]` queda `disabled` para el archivo aplicado; `handleUpdateFileChange` limpia `appliedVersion`/progreso y lo rehabilita al inspeccionar un `.zip` nuevo. |
| ES/EN, temas y 360 px | Textos en ambos idiomas con paridad tipada; `.update-progress*` con tokens semánticos Claro/Oscuro, `min-width: 0`, `max-width: 100%`, `flex-wrap: wrap`, `overflow-wrap: anywhere`, `width: 100%` en la barra y 0 gradientes. |

## 5. Resultado `CA-02` (checkbox / persistencia / query / resaltado)

| Verificación | Resultado |
|---|---|
| Checkbox accesible | `input#search-exact[type="checkbox"]` dentro de `<label htmlFor="search-exact">`; ES `Búsqueda exacta (distingue tildes)`, EN `Exact match (accent-sensitive)`; operable con teclado (`Espacio`), foco visible global y pista `aria-describedby`. |
| Guardia de búsqueda vacía | Marcar solo el checkbox y pulsar «Buscar» no emite petición y muestra `search.validation.required` en ES/EN; `hasSearchInput` se conserva. |
| Persistencia/restauración | `exact` viaja en `filters` y `submitted.filters` dentro de `doclenz.searchState.v1`; sanitización acepta solo `record.exact === true` (rechaza `"true"`/`1`). Al abrir un comprobante y volver se restauran checkbox marcado, consulta y petición con `exact: true`; sin marcador de restauración no se rehidrata. |
| Query param | `endpoints.search(true)` → `search?exact=true`; `endpoints.search(false)`/ausente → `search`. `useSearch` llama `POST api/v1/search?exact=true` y el cuerpo JSON **no** contiene `exact`; `keys.search` distingue `exact`. |
| Resaltado exacto | `SafeHighlight exact` con términos `PRÓCERES` resalta `PRÓCERES`/`próceres` y **no** `PROCERES`/`Proceres`; `ResultCard` propaga `exact`; render seguro React sin HTML y escape de regex intactos; sin `exact` se conserva el comportamiento actual. |
| Combinación y lote | Se combina con texto, tipo, fechas, montos y modo; selección y edición en lote sobre resultados exactos abren el modal y envían `document_ids` + campos correctos. |
| Tema/CSS | `.search-exact-toggle` con `display: flex`, `flex-wrap: wrap`, `min-width: 0`, `max-width: 100%`, `overflow-wrap: anywhere` y `accent-color`; verificado en tema oscuro y sin gradientes. |

## 6. Footer `1.0.5`

- `frontend/src/features/shell/Footer.tsx` ya lee `package.json` (`1.0.5` fijado por `IMP24-T01`); `frontend/src/` no contiene `1.0.3` hardcodeado.
- `tests/frontend/imp23-t02-footer.test.tsx` actualizado a `1.0.5` en todas sus expectativas (ES/EN, `aria-label`, fallback con `/health` cargando o fallando y estilos); `tests/frontend/imp22-t02-footer.test.tsx` actualizó sus mocks de versión `1.0.5`. Aserciones conservadas/endurecidas.

## 7. Suites y estáticos

| Verificación | Resultado | Evidencia |
|---|---|---|
| Nuevas + ajustadas focalizadas | **7 archivos / 59 pruebas PASSED** | `IMP24-T02-designer-tdd-red-green.txt` |
| Suite frontend completa (`pnpm test`) | **100 archivos / 826 pruebas PASSED** (`EXIT=0`) | `IMP24-T02-suites.txt` |
| `pnpm typecheck` (`tsc --noEmit`) | `EXIT=0` | `IMP24-T02-static.txt` |
| `pnpm lint` (`eslint src`) | `EXIT=0` | `IMP24-T02-static.txt` |
| `pnpm build` (`tsc --noEmit && vite build`) | `EXIT=0` (aviso informativo de chunk > 500 kB, sin error) | `IMP24-T02-static.txt` |
| `export-contracts.py --check` | `Contratos sincronizados y hashes válidos`, `EXIT=0` | `IMP24-T02-static.txt` |
| `check-hygiene.py` | **0 findings (P4=0)** al cierre | verificación final en consola |

## 8. Autoauditoría visual (skill `impeccable`, modo `audit`/`harden` manual)

- **Detector:** `engine-probe` → `impeccable: engine 0.1.5 no disponible`; se declara no disponible y se aplica el procedimiento manual sin descargar ni instalar binarios.
- **Dirección A preservada:** sin gradientes (verificado por lectura de `styles.css` y suite global `no-gradients`), tipografía y paleta existentes, componentes sobrios coherentes con `UploadProgressMeter`/`ImportFolderDialog`.
- **Claro/Oscuro:** barra y toggle usan variables semánticas (`--color-tint`, `--color-foreground`, `--color-muted`, `--color-accent`, `--color-border`, `--color-muted-foreground`); contraste alto por tokens existentes AA; sin colores fijos nuevos.
- **Accesibilidad:** `role="status"` + `aria-live="polite"` en el bloque; `<progress>` etiquetado con `aria-label` y valores ARIA; checkbox con label real, foco visible global y operable por teclado.
- **Responsive:** `min-width: 0`, `max-width: 100%`, `flex-wrap: wrap`, `overflow-wrap: anywhere` y barra `width: 100%`; sin anchos fijos nuevos que fuercen overflow a 360 px.
- **Límite:** jsdom no ejecuta layout real; las comprobaciones de 360 px y temas son deterministas sobre CSS/DOM y quedan cubiertas en vivo por el Tester en `IMP24-T03`.

## 9. Higiene, teardown y gates

- `check-hygiene.py = 0 findings (P4=0, no secrets or prohibited indexed files)` al cierre; evidencias normalizadas sin rutas absolutas del host ni ANSI.
- `Test-Path temporary = False`; `Test-Path tests/.tmp = False`; sin scratch en `%TEMP%`.
- Sin commit, sin push, sin configurar remoto (`G-12` cerrado); sin tocar `backend/`, `VERSION`, `frontend/package.json`, `tools/`, `dist-releases/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `STATE.md`, `docs/sdd/`, `reports/audits/`, `reports/verification/`, `.pi/` ni dependencias.
- No quedaron procesos/servidores iniciados por esta tarea.

## 10. Riesgos / observaciones para `IMP24-T03`

1. **`data-testid="update-restarting"`:** se conservó como identificador del bloque de progreso para no romper consumidores existentes; ahora permanece visible como etapa `completed` al `100 %` junto al banner (antes se desmontaba). `imp20-t02-loop2`, `imp20-t02-update-ui` e `imp22-t02-footer` se ajustaron a este comportamiento real y a las nuevas etapas.
2. **Fórmula de progreso:** se usa `45 + floor((attempts - 1) * 45 / (MAX_ATTEMPTS - 1))` para alcanzar exactamente `90 %` en el intento 60 (la división por `MAX_ATTEMPTS` del ejemplo llegaría a `89 %`); es monótona y queda acotada a `[45, 90]`.
3. **`SafeHighlight`:** la regex `gi` ya distinguía tildes; `exact` se añadió como prop explícita y propagada, con pruebas que fijan ambos modos (`PRÓCERES` frente a `PROCERES`). No se alteró el comportamiento sin `exact` ni el render seguro.
4. **Evidencia RED:** corresponde al estado previo a la implementación; los tests de API se ajustaron luego para considerar el prefijo `API_BASE` en el `fetch` real (comportamiento normal de `request`), sin cambiar la regla de wire verificada.
5. **Pendiente fuera de alcance:** verificación en vivo con Playwright real, contraste/overflow medidos en navegador, generación de ZIP `1.0.5`, actualización real `1.0.4 → 1.0.5` y Gate E2E corresponden a `IMP24-T03`.

## Loop 1 — `SafeHighlight` con flags reales (`2026-12-17`, append-only)

- **Hallazgo:** `new RegExp(..., exact ? "gi" : "gi")` tenía ramas idénticas y `exact` no producía efecto real en el flags del resaltado.
- **Corrección (`frontend/src/features/search/components/SafeHighlight.tsx`):** helper exportado `highlightFlags(exact)` → `"giu"` cuando `exact=true` y `"gi"` cuando `exact=false`; `SafeHighlight` usa `new RegExp` con el patrón escapado y `highlightFlags(exact)`. Con `u` se activa plegado Unicode (`K` Kelvin U+212A / `ſ` U+017F) sin normalizar tildes; sin `exact` se conserva exactamente el comportamiento previo (`gi`). El escape de regex es compatible con `u` (metacaracteres, paréntesis y corchetes literales).
- **Prueba nueva (`tests/frontend/imp24-t02-exact-search-ui.test.tsx`, caso 6b):** verifica `highlightFlags(true) === "giu"` y `highlightFlags(false) === "gi"`, diferencia observable con `K` Kelvin (resaltado solo con `exact`), escape de `a.b`, `(x)`, `[100]` bajo `u` y sensibilidad a tildes (`PRÓCERES`/`próceres` sí; `PROCERES`/`Proceres` no). Las pruebas existentes (`t03-safe-highlight`, `imp24-t02-exact-search-ui`, `imp24-t02-update-progress`, `imp24-t02-exact-search-api`) permanecen verdes sin debilitar aserciones.
- **Verificación Loop 1:**
  - Focalizado: **4 archivos / 25 pruebas PASSED** (`EXIT=0`, incluye `t03-safe-highlight.test.tsx`).
  - Suite frontend completa: `pnpm test` → **100 archivos / 827 pruebas PASSED** (`EXIT=0`).
  - `pnpm typecheck` `EXIT=0`; `pnpm lint` `EXIT=0`; `pnpm build` `EXIT=0` (aviso informativo de chunk > 500 kB); `export-contracts.py --check` `EXIT=0`; `check-hygiene.py` = **0 findings (P4=0)** `EXIT=0`.
  - Teardown: `temporary/` ausente y `tests/.tmp/` ausente; sin commit, sin push ni remoto; sin cambios en `backend/`, `VERSION`, `frontend/package.json`, `tools/`, `dist-releases/`, `tests/unit/`, `tests/integration/`, `tests/e2e/`, `STATE.md`, `docs/sdd/`, `.pi/` ni dependencias.
- **Evidencia:** `reports/implementation/IMP24/evidence/IMP24-T02-designer-loop1.txt` (salidas normalizadas de focalizado, suite completa, typecheck, lint, build, contratos, higiene y teardown).
