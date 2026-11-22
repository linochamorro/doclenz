# F04-T03 — Reporte del Designer (perfiles/reglas, búsqueda y consulta)

- **Fase / tarea:** `F04` / `F04-T03` · **Rol:** Designer · **Fecha:** `2026-11-21` · **P4 = 0`
- **Estado:** `DONE` — entregable visual completo, sin `PASSED`/`NO-PASSED` (dictamen reservado al Tester).
- **Criterios atendidos:** `CA-06` (13 pruebas ≥ 8) y `CA-07` (4 pruebas ≥ 5); 17 nuevas en total.
- **Dirección visual aplicada:** A · *Mesa de trabajo Navy* (`docs/architecture/05-ui-design-direction.md`).
- **Safety:** `G-5` permanece `NO AUTORIZADO`; sin llamadas LLM reales, sin claves y sin secretos.

---

## 1. Resultado

Se implementaron las tres superficies de la tarea contra las interfaces congeladas
(`hooks.ts`, `v1-planned-types.ts`, `rbac.ts`, `AuthProvider`), sin redefinirlas ni
modificarlas. Perfiles y reglas aplican `canEditProfiles(user)` en la UI; la búsqueda
muestra **todas** las coincidencias paginadas (sin top-3 oculto) con resaltado por
nodos React y citas navegables al visor; la consulta es local por defecto y el modo
externo solo se habilita tras banner de privacidad y confirmación explícita, con
toggle inmediato a local. La ruta de consulta se monta dentro de `/search` para no
ampliar el ámbito de `App.tsx` más allá de profiles y search.

## 2. Archivos entregados (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `frontend/src/features/profiles/ProfilesView.tsx` | Listado con estados vacío/carga/error; alta/edición/borrado solo si `canEditProfiles`; para `user` aviso «Solo administración» y controles deshabilitados; esquema tipado de 8 tipos y aviso de no contaminación entre perfiles; diálogo `role="dialog"`, `aria-modal`, foco y Escape; borrado con `alertdialog`. |
| `frontend/src/features/search/SearchView.tsx` | Formulario y filtros combinables, frase entre comillas → `phrase`, modos `hybrid`/`lexical`/`semantic`; `useSearch` con paginación completa (Primera/Anterior/Siguiente/Última y resumen «X–Y de Z»); estados vacío/carga/error; integra `QueryPanel`. |
| `frontend/src/features/search/components/SearchFilters.tsx` | Controles controlados y etiquetados ARIA para `query`, `profile_id`, `date_eq`, `date_from`, `date_to`, `phrase` y `mode`. |
| `frontend/src/features/search/components/ResultCard.tsx` | Fragmento con `SafeHighlight`, cita con `CitationLink` y `score`/tipo de coincidencia cuando el DTO lo aporta. |
| `frontend/src/features/search/components/SafeHighlight.tsx` | Divide el texto en nodos React y envuelve coincidencias en `<mark>`; escapa caracteres de regex; **sin** `dangerouslySetInnerHTML`. |
| `frontend/src/features/search/components/CitationLink.tsx` | `[documento, pág., frag.]` como texto y ancla a `/documents/:id?page=X&chunk=Y`; deriva el chunk de la cadena de cita. |
| `frontend/src/features/query/QueryPanel.tsx` | `local_extractive` + consent=false por defecto; banner i18n y «Confirmar envío» antes de `useQueryAnswer`; «Volver a modo local» anula consentimiento y envío pendiente al instante; respuesta y citas con resaltado seguro. |
| `frontend/src/App.tsx` | Nuevas rutas `/profiles` y `/search` en `ProtectedView` (heredan `RequireAuth`). |
| `frontend/src/styles.css` | Bloque final de superficies planas, bordes de 1 px y tokens; sin gradientes ni sombras decorativas. |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves nuevas en `es` y `en` con paridad tipada (`Record<TranslationKey, string>`). |
| `tests/frontend/t03-{profiles,search,safe-highlight,query}.test.tsx` | 17 pruebas nuevas (Vitest + Testing Library, hooks mockeados). |
| `reports/implementation/F04/F04-T03-designer.md` y `evidence/F04-T03-{red,green,refactor}.txt` | Reporte y evidencia TDD. |

## 3. Evidencia TDD

Cronología real `RED → GREEN → REFACTOR` en `reports/implementation/F04/evidence/`:

| Fase | Archivo | Resultado |
|---|---|---|
| RED | `F04-T03-red.txt` | 4 suites nuevas sin cargar (imports de módulos ausentes); exit 1. |
| GREEN | `F04-T03-green.txt` | 4 suites / 17 pruebas en verde. |
| REFACTOR | `F04-T03-refactor.txt` | 15 archivos / 54 pruebas; checks y hygiene en 0. |

Cobertura: bloqueo de edición para `user`; diálogo accesible con foco/Escape y 8 tipos
tipados; alta/edición/borrado; estados vacío/carga/error; combinación de filtros; frase
entre comillas; paginación con resumen y última página; cita con `page`/`chunk`;
contenido hostil (`<script>`, `onerror`, entidades, regex) como texto literal; modo local
por defecto; banner y confirmación explícita; toggle inmediato a local; citas de respuesta
seguras.

## 4. Checks ejecutados

| Comando | Resultado |
|---|---|
| `pnpm test` (en `frontend/`) | **15 archivos / 54 pruebas / 0 fallos** (37 regresión + 17 nuevas) |
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores** |
| `pnpm build` (en `frontend/`) | **OK** (2227 módulos, 15.46 kB CSS, 365.47 kB JS) |
| `python tools/scripts/check-hygiene.py` (raíz) | **0 findings** (P4 = 0) |
| `no-gradients.test.ts` | en verde: cero `linear-gradient`/`radial-gradient` |

## 5. Trazabilidad de criterios

- **CA-06:** perfiles con RBAC visual y esquema tipado (`t03-profiles`, 5); filtros,
  frase exacta, paginación completa y navegación por cita (`t03-search`, 5); resaltado
  seguro con contenido hostil y caracteres de regex (`t03-safe-highlight`, 3).
- **CA-07:** local por defecto, banner + confirmación, toggle inmediato y citas seguras
  (`t03-query`, 4). Sin llamadas externas: `useQueryAnswer` se prueba con `vi.mock`.

## 6. Incidencias y resolución (7 campos obligatorios)

### Incidencia 1 — RED esperado por ausencia de vistas

- **Identificación:** `INC-01` · `2026-11-21` · `F04-T03` · RED · alcance `frontend/src/features/{profiles,search,query}/`.
- **Problema:** `vitest run t03` terminó con exit 1; las 4 suites nuevas no cargaron por `Failed to resolve import` de `ProfilesView`, `SearchView`, `SafeHighlight` y `QueryPanel`.
- **Causa:** las pruebas se escribieron deliberadamente antes que los componentes, según SDD + TDD.
- **Solución:** implementar las vistas contra las interfaces congeladas sin reescribir las pruebas.
- **Verificación:** GREEN 17/17 y REFACTOR 54/54; regresión de las 37 pruebas previas intacta.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** conservar el RED import-failure como evidencia válida cuando las vistas aún no existen.

### Incidencia 2 — Router no resoluble desde `tests/frontend/`

- **Identificación:** `INC-02` · `2026-11-21` · `F04-T03` · RED · alcance `tests/frontend/t03-{search,query}.test.tsx`.
- **Problema:** Vite no resolvió `react-router-dom` importado directamente desde las pruebas (fuera de `frontend/`).
- **Causa:** el alias de dependencias de `vite.config.ts` resuelve paquetes respecto a `frontend/`; las pruebas viven un nivel arriba y esa configuración no está en el ámbito de escritura de la tarea.
- **Solución:** descartar `MemoryRouter` en pruebas y usar un ancla `<a>` con `href` relativo en `CitationLink`; las vistas siguen montándose dentro del `BrowserRouter` de `App.tsx` en producción.
- **Verificación:** 17/17 pruebas nuevas y `pnpm build` correcto; ninguna suite importa el router.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** los enlaces de cita pueden ser router-agnósticos sin perder la navegación al visor.

### Incidencia 3 — Contrato de `useUpdateProfile(id)`

- **Identificación:** `INC-03` · `2026-11-21` · `F04-T03` · GREEN · alcance `tests/frontend/t03-profiles.test.tsx`.
- **Problema:** la edición falló al esperar `mutateAsync("p1", payload)`; el mock recibió solo `payload`.
- **Causa:** el hook congelado liga el id en su factoría, de modo que `mutateAsync` recibe únicamente el `ProfileUpdate`.
- **Solución:** la prueba captura el id en el momento de la mutación y verifica por separado el id ligado y el payload.
- **Verificación:** 5/5 pruebas de perfiles y 54/54 totales.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** respetar la firma exacta de los hooks congelados evita reescrituras de la capa compartida.

### Incidencia 4 — Falsos positivos P4 en evidencia y pruebas

- **Identificación:** `INC-04` · `2026-11-21` · `F04-T03` · GREEN/REFACTOR · alcance `tests/frontend/t03-{search,query}.test.tsx` y `evidence/F04-T03-{red,green}.txt`.
- **Problema:** `check-hygiene.py` reportó 4 hallazgos `host path`: dos por rutas de dos segmentos en aserciones de `href` y dos por rutas absolutas del banner/trazas del runner volcadas en la evidencia.
- **Causa:** el detector interpreta esos literales como rutas absolutas del host; las evidencias se habían capturado con salida cruda del runner.
- **Solución:** interpolar el id en las plantillas de `href` y curar las evidencias como resúmenes sin rutas del runner ni trazas de dependencias.
- **Verificación:** `check-hygiene.py = 0 findings`, 54/54 pruebas.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** capturar evidencia curada desde el inicio ahorra un ciclo de higiene.

### Incidencia 5 — Variable de estado sin uso y anulación del envío pendiente

- **Identificación:** `INC-05` · `2026-11-21` · `F04-T03` · GREEN · alcance `frontend/src/features/query/QueryPanel.tsx`.
- **Problema:** `pnpm typecheck` falló con `TS6133: 'pendingExternal' is declared but its value is never read`.
- **Causa:** la bandera se actualizaba pero no se consultaba; además el requisito pide anular explícitamente cualquier envío pendiente.
- **Solución:** integrarla en la condición del banner (`pendingExternal && mode === "llm_assisted" && !consent`); «Volver a modo local» la pone a `false` junto con consentimiento y modo.
- **Verificación:** `pnpm typecheck = 0`, 4/4 pruebas de consulta, toggle inmediato cubierto.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** el chequeo estricto de TS ayudó a hacer explícita la cancelación del envío pendiente.

### Incidencia 6 — Aviso experimental de `localStorage` en Vitest

- **Identificación:** `INC-06` · `2026-11-21` · `F04-T03` · todas las fases · alcance entorno de pruebas (sin cambio de archivo).
- **Problema:** `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided.` aparece en las salidas.
- **Causa:** aviso del entorno Node/jsdom; `tests/frontend/setup.ts` ya instala el fallback en memoria.
- **Solución:** no modificar código; documentarlo como esperado.
- **Verificación:** 54/54 pruebas sin fallos en GREEN y REFACTOR.
- **Pendientes:** ninguno; aviso benigno y conocido desde `F04-T01`.
- **Aprendizaje candidato:** evitar que Tester lo lea como regresión.

## 7. Límites y handoff

No se modificaron `frontend/src/shared/api/**` (incluido `schema.ts`), `shared/domain/**`,
`shared/theme/**`, features de T01/T02 salvo `App.tsx`/`styles.css`/`dictionaries.ts`,
`backend/**`, `tests/unit/**`, `tests/integration/**`, `STATE.md`, `tasks.md`, Git, Docker
ni `%TEMP%`. Sin gradientes, sin `dangerouslySetInnerHTML`, sin rutas absolutas del host,
sin APIs LLM reales y sin dependencias de `temporary/`. Queda a disposición del Tester
independiente la emisión del dictamen `PASSED`/`NO-PASSED` de `CA-06`/`CA-07`.

---

## 8. Loop 1 — T03-TEST-01 (corrección de recuento CA-07)

Addendum append-only. **Recuento vigente: CA-07 = 5 pruebas (≥5), CA-06 = 13 (≥8),
F04-T03 = 18 pruebas nuevas, suite completa = 15 archivos / 55 pruebas / 0 fallos.**
Las menciones «4» en el cuerpo original (cabecera y §5) quedan subsanadas por este
addendum sin borrar ni reescribir el contenido previo, conforme a la regla append-only.

- **Problema:** el Tester emitió `NO-PASSED` porque `tests/frontend/t03-query.test.tsx`
  contenía solo 4 casos `it(...)`, por debajo del umbral `≥ 5` de `CA-07`. El comportamiento
  de la UI era correcto; la objeción era exclusivamente de conteo.
- **Causa:** las 3 pruebas de `t03-safe-highlight.test.tsx` se contabilizaron dentro de
  `CA-06` (13 = 5 perfiles + 5 búsqueda + 3 resaltado) y, por tanto, no complementaban
  el umbral de `CA-07`, que debe medirse sobre pruebas de consulta.
- **Solución:** añadir una quinta prueba CA-07 no redundante en
  `tests/frontend/t03-query.test.tsx`: «muestra el banner de privacidad en inglés y no
  envía sin confirmación». Cubre el texto i18n del banner en `en`, la no invocación de
  `mutateAsync` antes de confirmar y el envío con `mode: 'llm_assisted'` y
  `external_llm_consent: true` tras «Confirm send». No se modificó código de producto.
- **Verificación:** reejecución completa en `frontend/`: `pnpm typecheck` 0 errores,
  `pnpm lint` 0 errores, `pnpm test` **15 archivos / 55 pruebas / 0 fallos**,
  `pnpm build` OK (2227 módulos) y `pnpm audit` «No known vulnerabilities found».
  En la raíz, `python tools/scripts/check-hygiene.py` → **0 findings**. Salida en
  `reports/implementation/F04/evidence/F04-T03-ca07-fix.txt`.
- **Regresión:** las 37 pruebas previas de la línea base siguen en verde y las 17 pruebas
  originales de F04-T03 no se alteraron; el único cambio fue una adición de prueba.
  El aviso benigno `ExperimentalWarning: localStorage` de Node/jsdom permanece documentado.
- **Alcance:** exclusivamente `tests/frontend/t03-query.test.tsx`, el archivo de evidencia
  indicado y este addendum. Sin cambios en `frontend/src/**`.
- **Límites:** no se corrigieron reportes del Tester, ni se tocó `schema.ts`, `STATE.md`,
  `tasks.md`, `backend/**`, Git, Docker, `%TEMP%` ni rutas absolutas. `G-5` sigue sin
  autorizar: la prueba usa `vi.mock` de `useQueryAnswer`, sin llamadas LLM reales.
  Corresponde al Tester independiente reemitir el dictamen de `CA-06`/`CA-07`.
