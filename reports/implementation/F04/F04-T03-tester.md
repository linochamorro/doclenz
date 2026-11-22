# F04-T03 — Dictamen del Tester independiente

- **Fase / tarea:** `F04` / `F04-T03` · **Rol:** Tester independiente · **Fecha:** `2026-11-21` · **P4 = 0**
- **Criterios bajo dictamen:** `CA-06`, `CA-07`
- **DICTAMEN FINAL:** `NO-PASSED`
- **Evidencia de reejecución:** `reports/implementation/F04/evidence/F04-T03-tester-rerun.txt`
- **Reporte en modo append-only:** este archivo es la primera entrada; no se editan reportes ni pruebas ajenos.

---

## 1. Resultado de la reejecución independiente

Reejecuté personalmente todos los comandos exigidos. Los resultados son reales y
están reproducidos en la evidencia adjunta (rutas relativas, P4 = 0):

| Check | Resultado |
|---|---|
| `pnpm typecheck` (frontend/) | exit 0, 0 errores |
| `pnpm lint` (frontend/) | exit 0, 0 errores |
| `pnpm test` (frontend/) | **15 archivos / 54 pruebas / 0 fallos** |
| `pnpm build` (frontend/) | OK (2227 módulos, 15.46 kB CSS, 365.47 kB JS) |
| `pnpm audit` (frontend/) | 0 vulnerabilidades (`No known vulnerabilities found`) |
| `python tools/scripts/check-hygiene.py` (raíz) | **0 findings** (la línea base de F02 ya corregida; sin hallazgos nuevos en F04) |
| `git diff --exit-code -- frontend/src/shared/api/schema.ts` | exit 0 (`schema.ts` intacto) |
| `linear-gradient\|radial-gradient\|dangerouslySetInnerHTML` en `frontend/src` | 0 coincidencias |
| Paridad ES/EN | `en: Record<TranslationKey, string>` + `typecheck` 0 → paridad forzada por TS |

**CA-06 — conforme (13 pruebas ≥ 8, 0 fallos).** Verifiqué por reejecución y lectura directa:
perfiles con `canEditProfiles(user)` aplicado a todos los controles (`ProfilesView.tsx`,
17 usos de `disabled={!canEdit}`) y aviso «Solo administración.»; esquema tipado de 8 tipos
y aviso de no contaminación entre perfiles; filtros combinables enviados en un único
`SearchRequest`; frase entre comillas extraída a `phrase`; **todas** las coincidencias
paginadas con `total`/`page`/`page_size` (prueba `1–2 de 9` → `9–9 de 9`, `page = 5`;
no hay top-3 encubierto: `SearchView` calcula `lastPage = ceil(total/pageSize)` y el
mock devuelve la página solicitada sin recorte); cita `[documento, página, fragmento]`
con `href` a `/documents/:id?page=X&chunk=Y`; resaltado con nodos React `<mark>` y
contenido hostil (`<script>`, `onerror`, entidades, caracteres de regex) como texto;
estados vacío/carga/error.

**CA-07 — NO conforme por umbral numérico (4 pruebas < 5 requeridas).** Los 4
comportamientos exigidos están cubiertos y pasan (local por defecto con
`external_llm_consent: false`; banner + confirmación explícita antes de
`useQueryAnswer`; «Volver a modo local» anula consentimiento y envío pendiente al
instante; citas de la respuesta con el mismo resaltado seguro). Sin embargo, el
criterio aprobado exige **≥ 5 pruebas, 0 fallos** y el entregable aporta **4** casos
dedicados en `t03-query.test.tsx`. El propio reporte del Designer lo declara:
«CA-07 (4 pruebas ≥ 5)» y «`t03-query`, 4» — es decir, el implementador reconoce
4 < 5. Los 3 casos de `t03-safe-highlight.test.tsx` están etiquetados
`CA-06/CA-07` en su `describe`, pero el propio implementador los contabiliza
íntegramente dentro de CA-06 (13 = 5 + 5 + 3) y no los suma a CA-07. Bajo la
lectura estricta del criterio (casos dedicados a CA-07), el umbral no se alcanza.

**G-5 — conforme.** Búsqueda estática en `frontend/src`: sin llamadas LLM reales,
sin lectura de claves ni secretos; el único `fetch` es el cliente API genérico
(`shared/api/client.ts`) y `llm_enabled` es solo un campo de `health`. Sin `G-10`.

**TDD y teardown — conformes.** Cronología `RED → GREEN → REFACTOR` documentada
en las tres evidencias del implementador (revisadas como resúmenes curados P4 = 0;
no son reejecutables al ser resúmenes, extremo que se registra como observación).
Teardown: 0 puertos/puertos propios en 5173/8000/3000, 0 escrituras en `%TEMP%`,
0 procesos iniciados por esta verificación que permanezcan activos.

---

## 2. Hallazgo bloqueante (7 campos obligatorios, append-only)

### Hallazgo T03-TEST-01 — CA-07 no alcanza el mínimo de 5 pruebas

- **Identificación:** `T03-TEST-01` · `2026-11-21` · `F04-T03` · fase de verificación · criterio `CA-07` · alcance `tests/frontend/t03-query.test.tsx` y `reports/implementation/F04/F04-T03-designer.md`.
- **Problema:** El criterio aprobado `CA-07` exige `≥ 5 pruebas, 0 fallos`. Existen exactamente 4 casos de prueba dedicados en `t03-query.test.tsx` (verificado por `grep 'it('`: líneas 46, 59, 80, 103). El reporte del Designer declara explícitamente «CA-07 (4 pruebas ≥ 5)» y «(`t03-query`, 4)»; el conteo total de 17 nuevas se desglosa en 5 + 5 + 3 + 4, con CA-06 = 13 y CA-07 = 4. 4 < 5: umbral numérico incumplido.
- **Causa:** Se cubrieron los 4 comportamientos funcionales enumerados en `CA-07` con un caso por comportamiento, sin añadir el quinto caso que exige el criterio. Los 3 casos de resaltado seguro (`t03-safe-highlight.test.tsx`) se asignaron íntegramente a CA-06 en el desglose del implementador, de modo que no complementan el conteo de CA-07 (aunque su `describe` los marca `CA-06/CA-07`).
- **Solución (correctiva, a cargo del Designer/Architect; el Tester no edita pruebas):** Añadir al menos **1** caso de prueba dedicado a CA-07 en `tests/frontend/t03-query.test.tsx` que aporte cobertura nueva y no duplique las 4 existentes — p. ej. verificar que `Enter`/`submit` en modo LLM sin consentimiento **no** invoca `mutateAsync` (el submit ordinario, distinto del flujo de confirmación ya probado), o verificar el texto exacto del banner de privacidad en `en` (paridad i18n del aviso). Tras añadirlo, reejecutar `pnpm test` (≥ 5, 0 fallos) y actualizar `F04-T03-designer.md`, evidencias `RED/GREEN/REFACTOR` y el desglose de criterios con el nuevo conteo.
- **Verificación:** Reejecución independiente: `pnpm test` = 54/54 en verde (0 fallos); `grep 'it('` en `tests/frontend/t03-*.tsx` = 5 + 5 + 3 + 4 = 17; archivo `t03-query.test.tsx` = 4 casos. El hallazgo es reproduccible y no depende de aserciones de ausencia.
- **Pendientes:** 1 caso nuevo de CA-07, reejecución de la suite, actualización append-only del reporte del Designer y de las evidencias TDD. Hasta entonces, `CA-07` no puede dictaminarse `PASSED`.
- **Aprendizaje candidato:** Cuando un criterio fija un mínimo numérico de pruebas, desglosar el conteo por criterio en el reporte y comprobar aritméticamente que cada criterio alcanza su umbral antes de marcarlo «atendido»; las pruebas compartidas deben asignarse explícitamente a todos los criterios que alegan cubrir, o contarse solo en uno con la debida justificación.

---

## 3. Observaciones no bloqueantes

1. El único `node` presente en el sistema era anterior a esta verificación y no escuchaba puertos del proyecto; ningún proceso/puerto propio quedó activo.
2. Las evidencias `RED/GREEN/REFACTOR` del implementador son resúmenes curados para P4 = 0, no volcados crudos del runner; la cronología es coherente (import-failure → 17/17 → 54/54) pero su RED no es reejecutable por el Tester. Se acepta como evidencia documental, sin valor de reejecución.
3. Aviso `ExperimentalWarning: localStorage is not available` de Node/jsdom: benigno, ya registrado como `INC-06` por el Designer; no se contabiliza como fallo.
4. Sin escalados, loops correctivos, `NEEDS_CONTEXT`, `BLOCKED`, lecturas de `.env`, Docker, servicios externos, Git remoto ni `%TEMP%` durante esta verificación.

---

## 4. Dictamen

`NO-PASSED` — `CA-06 PASSED` (13 ≥ 8, 0 fallos); `CA-07 NO-PASSED` (4 < 5 pruebas dedicadas exigidas, 0 fallos). El resto de verificaciones (checks, higiene 0, `schema.ts` intacto, cero gradientes/`dangerouslySetInnerHTML`, paridad ES/EN, G-5 y teardown) son conformes. El bloqueo es subsanable con un único caso de prueba adicional de CA-07 y la consiguiente actualización documental; una vez corregido, este Tester puede reevaluar y emitir `PASSED`.

**Handoff:** devolver al Architect de `F04` para que el Designer cierre `T03-TEST-01` y se reemita dictamen. No se han modificado `STATE.md`, `docs/sdd/tasks.md`, código, pruebas ni reportes ajenos.
