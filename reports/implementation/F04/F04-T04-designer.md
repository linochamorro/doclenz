# F04-T04 — Reporte del Designer (Evals, Configuración y QA accesible)

- **Fase / tarea:** `F04` / `F04-T04` · **Rol:** Designer · **Fecha:** `2026-11-21` · **P4 = 0`
- **Estado:** `DONE` — entregable visual completo, **sin `PASSED`/`NO-PASSED`** (dictamen reservado a Tester y Auditor).
- **Criterios atendidos por este rol:** `CA-08` (14 pruebas nuevas ≥ 6). `CA-09` y `CA-10` se verifican con Auditor/Tester; este rol aporta auto-QA estático y checks.
- **Dirección visual aplicada:** A · *Mesa de trabajo Navy* (`docs/architecture/05-ui-design-direction.md`), sin gradientes y con tokens Claro/Oscuro.
- **Safety:** `G-5` permanece `NO AUTORIZADO`; el panel LLM es solo lectura, sin activación ni llamadas reales. Sin Docker, Git, `%TEMP%` ni secretos.

---

## 1. Resultado

Se implementaron el panel de *Evals* y el menú de Configuración contra las interfaces congeladas (`hooks.ts`, `v1-planned-types.ts`, `rbac.ts`, `AuthProvider`, `I18nProvider`, `ThemeProvider`) sin redefinirlas. Evals muestra los cuatro grupos de métricas exigidos por RF-08 sobre `EvalsMetrics`, historial con selección de corrida y ejecución condicionada a `canRunEvals`. Configuración separa *Personal* (idioma/tema en vivo y cambio de contraseña vía `PATCH /api/v1/auth/me/preferences`) de *Sistema* (ruta/cuota con mínimo 512 MB, alerta 85 %, bloqueo 100 % y reserva 2 GB; LLM solo lectura por `G-5`; respaldo con confirmación). Las pestañas son accesibles por teclado y el diálogo de respaldo usa `aria-modal`.

## 2. Archivos entregados (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `frontend/src/features/evals/EvalsView.tsx` | `useEvalsRuns` + `useEvalsRun(id)` + `useCreateEvalsRun`; cuatro grupos (OCR, Extracción, Recuperación, Citas) con seis valores; tabla de historial con `<th scope="col">`; estados normal/vacío/carga/error; botón «Ejecutar corrida» solo si `canRunEvals(user)`, aviso i18n para `user`. Sin nada fuera de la API v1. |
| `frontend/src/features/settings/SettingsView.tsx` | Pestañas `role="tablist"`/`role="tab"` con `aria-selected`, `aria-controls`, roving `tabIndex` y flechas/Home/End; *Sistema* solo si `canManageSystem(user)`; panel con `role="tabpanel"` y `aria-labelledby`. |
| `frontend/src/features/settings/components/PersonalTab.tsx` | Idioma ES/EN y tema claro/oscuro mediante los providers existentes; cambio de contraseña con validación (requeridos y ≥ 8 caracteres), estados carga/éxito/error y `request("PATCH", endpoints.preferences(), PreferencesUpdate)` — no existe `useUpdatePreferences` en la capa congelada. |
| `frontend/src/features/settings/components/SystemTab.tsx` | Ruta y cuota (`useSystemSettings`/`useUpdateSystemSettings`), helpers puros `quotaStatus` y `validateQuotaInput`, avisos de reserva 2 GB/alerta 85 %/bloqueo 100 %, LLM solo lectura (`G-5`), respaldo `useBackup` con diálogo `role="dialog" aria-modal="true"` y resultado. Acepta `usedMb` (por defecto 0) porque `SystemSettings` no expone consumo. |
| `frontend/src/App.tsx` | Sustitución de los *placeholders* de `/evals` y `/settings` por `EvalsView` y `SettingsView` en `ProtectedView` (heredan `RequireAuth`). |
| `frontend/src/styles.css` | Bloque final: rejilla de métricas, pestañas, formularios, avisos de cuota, diálogo y media query a 768 px. Solo tokens semánticos; cero gradientes y cero sombras decorativas. |
| `frontend/src/shared/i18n/dictionaries.ts` | Claves `evals.*` y `settings.*` en `es` y `en` con paridad tipada (`en: Record<TranslationKey, string>`). |
| `tests/frontend/t04-evals.test.tsx` | 7 pruebas de Evals (hooks mockeados). |
| `tests/frontend/t04-settings.test.tsx` | 7 pruebas de Configuración (hooks y `request` mockeados). |
| `reports/implementation/F04/F04-T04-designer.md`, `evidence/F04-T04-{red,green,refactor}.txt`, `evidence/F04-T04-qa-browser.md` | Reporte, evidencia TDD y auto-QA. |

## 3. Evidencia TDD

Cronología real `RED → GREEN → REFACTOR` en `reports/implementation/F04/evidence/`:

| Fase | Archivo | Resultado |
|---|---|---|
| RED | `F04-T04-red.txt` | 2 suites nuevas sin cargar (`Failed to resolve import` de `EvalsView`, `SettingsView`, `PersonalTab`, `SystemTab`); exit 1, 0 pruebas ejecutadas. |
| GREEN | `F04-T04-green.txt` | 2 suites / 14 pruebas en verde. |
| REFACTOR | `F04-T04-refactor.txt` | Suite completa: 17 archivos / 69 pruebas / 0 fallos; helpers puros extraídos y verificados. |

Cobertura: cuatro grupos de métricas y seis valores porcentuales; tabla con encabezados; estados vacío/carga/error; ejecución admin vs. solo lectura de `user`; selección de corrida; pestañas accesibles con flechas y `aria-selected`; pestaña Sistema oculta para `user`; cuota mínima y alerta/bloqueo; idioma/tema/contraseña; respaldo con confirmación y resultado; LLM sin control de activación.

## 4. Desglose de pruebas por criterio (aprendizaje de `F04-T03`)

Aplicando la corrección del aprendizaje de T03, el recuento se desglosa y comprueba aritméticamente **antes** de marcar el criterio:

| Criterio | Pruebas nuevas | Umbral | Aritmética | Estado del recuento |
|---|---:|---:|---|---|
| `CA-08` — Evals | 7 (`t04-evals`) | — | 7 | — |
| `CA-08` — Configuración | 7 (`t04-settings`) | — | 7 | — |
| **`CA-08` — total** | **14** | **≥ 6** | **7 + 7 = 14 ≥ 6** (margen +8) | **Umbral alcanzado** |
| `CA-09` — Auditoría | 0 propias | — | — | Verificación por Auditor (`F04-T04-auditor.md`), no por este rol |
| `CA-10` — Higiene/DoD | 0 propias | — | — | Verificación por Tester + Architect; este rol ejecuta los checks del §6 |

La línea base antes de esta tarea era de **15 archivos / 55 pruebas**; tras ella es de **17 archivos / 69 pruebas**: +2 archivos y +14 pruebas, sin borrar ni debilitar ninguna prueba previa. `no-gradients.test.ts` sigue en verde dentro de la suite.

## 5. Cobertura QA (CA-09 / CA-10, aporte del Designer)

Detalle completo en `evidence/F04-T04-qa-browser.md`. Resumen: foco visible y skip-link; pestañas con flechas/Home/End y roving tabindex; tabla con `th scope="col"`; diálogo `aria-modal`; `role="status"`/`alert`/`note`; contraste AA por reutilización de tokens aprobados; `prefers-reduced-motion` global; cero gradientes y cero `dangerouslySetInnerHTML`; estados normal/vacío/carga/error en Evals y carga/error/permisos en Configuración; reglas responsive para 375/768/1024/1440.

**Declarado explícitamente como NO ejecutado:** servidor y navegador reales, capturas, viewports renderizados, lector de pantalla, focus trap, axe/Lighthouse/impeccable engine, consola/red reales, Gate E2E Human-Like y cualquier llamada LLM (G-5). No se emite dictamen de CA-09/CA-10.

## 6. Checks ejecutados

| Comando | Resultado |
|---|---|
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores** |
| `pnpm test` (en `frontend/`) | **17 archivos / 69 pruebas / 0 fallos** |
| `pnpm build` (en `frontend/`) | **OK** — 2231 módulos, 18.69 kB CSS, 384.53 kB JS |
| `pnpm audit` (en `frontend/`) | **No known vulnerabilities found** |
| `python tools/scripts/check-hygiene.py` (raíz) | **0 findings** (P4 = 0) |
| `no-gradients.test.ts` | en verde: cero `linear-gradient`/`radial-gradient` |

## 7. Incidencias y resolución (7 campos obligatorios)

### Incidencia 1 — RED esperado por ausencia de vistas

- **Identificación:** `INC-01` · `2026-11-21` · `F04-T04` · RED · alcance `frontend/src/features/{evals,settings}/`.
- **Problema:** `vitest run t04` terminó con exit 1; las 2 suites nuevas no cargaron por `Failed to resolve import` de los cuatro módulos de vista.
- **Causa:** las pruebas se escribieron deliberadamente antes que los componentes, según SDD + TDD.
- **Solución:** implementar las vistas contra las interfaces congeladas sin reescribir las pruebas.
- **Verificación:** GREEN 14/14 y REFACTOR 69/69; las 55 pruebas de la línea base intactas.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** conservar el RED por import-failure como evidencia válida cuando las vistas aún no existen.

### Incidencia 2 — Import de tipo sin uso en `SystemTab`

- **Identificación:** `INC-02` · `2026-11-21` · `F04-T04` · GREEN · alcance `frontend/src/features/settings/components/SystemTab.tsx`.
- **Problema:** `pnpm typecheck` falló con `TS6196: 'SystemSettings' is declared but never used`.
- **Causa:** el tipo se importó para la firma del estado local, que finalmente se infiere de `settingsQuery.data`.
- **Solución:** retirar el import sin uso y conservar solo `BackupResponse` y `SystemSettingsUpdate`.
- **Verificación:** `pnpm typecheck = 0 errores`, 14/14 pruebas nuevas.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** el typecheck estricto detecta deuda de imports antes del build.

### Incidencia 3 — Falso positivo P4 por ruta en comentario

- **Identificación:** `INC-03` · `2026-11-21` · `F04-T04` · REFACTOR · alcance `PersonalTab.tsx` y evidencias de TDD.
- **Problema:** `check-hygiene.py` reportó 1 hallazgo `host path` en `PersonalTab.tsx:3`.
- **Causa:** el comentario documentaba la ruta de preferencias sin el prefijo de API; el detector interpreta esa ruta de dos segmentos como ruta absoluta del host. Las evidencias crudas también contenían la raíz del runner.
- **Solución:** escribir el contrato completo `PATCH /api/v1/auth/me/preferences` en el comentario y curar las tres evidencias sustituyendo la raíz del proyecto por `<PROJECT_ROOT>` y eliminando códigos ANSI.
- **Verificación:** `check-hygiene.py = 0 findings`; 69/69 pruebas en verde.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** capturar evidencia curada desde el primer RED ahorra un ciclo de higiene.

### Incidencia 4 — Doble render en la prueba de cuota

- **Identificación:** `INC-04` · `2026-11-21` · `F04-T04` · GREEN · alcance `tests/frontend/t04-settings.test.tsx`.
- **Problema:** al renderizar dos veces `SystemTab` en el mismo caso, las consultas `getByText` podían encontrar nodos duplicados del panel oculto.
- **Causa:** Testing Library acumula contenedores dentro de un mismo test si no se desmonta el primero.
- **Solución:** capturar el resultado del primer `renderSystem(900)`, hacer `unmount()` y luego renderizar el caso de bloqueo `renderSystem(1100)`.
- **Verificación:** 7/7 pruebas de Configuración y 69/69 totales.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** desmontar explícitamente entre variantes de estado dentro de un mismo caso evita falsos duplicados.

### Incidencia 5 — Tipo `React.ReactNode` sin importar en la prueba

- **Identificación:** `INC-05` · `2026-11-21` · `F04-T04` · GREEN · alcance `tests/frontend/t04-settings.test.tsx`.
- **Problema:** el helper `withProviders` usaba `React.ReactNode` sin importar el espacio de nombres `React`.
- **Causa:** el proyecto compila con el runtime JSX automático, por lo que `React` no está en el ámbito global de los archivos de prueba.
- **Solución:** importar `type { ReactNode } from "react"` y usar `ReactNode` directamente.
- **Verificación:** suite 69/69 y build correcto.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** preferir imports de tipo explícitos en pruebas con runtime JSX automático.

### Incidencia 6 — Aviso experimental de `localStorage` en Vitest

- **Identificación:** `INC-06` · `2026-11-21` · `F04-T04` · todas las fases · alcance entorno de pruebas (sin cambio de archivo).
- **Problema:** `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided.` aparece en las salidas de Vitest.
- **Causa:** aviso del entorno Node/jsdom; `tests/frontend/setup.ts` ya instala el fallback en memoria desde `F04-T01`.
- **Solución:** no modificar código; documentarlo como esperado y benigno.
- **Verificación:** 14/14 en GREEN y 69/69 en REFACTOR sin fallos.
- **Pendientes:** ninguno; conocido desde tareas anteriores de `F04`.
- **Aprendizaje candidato:** evitar que el Tester lo interprete como regresión.

### Incidencia 7 — Umbral numérico de `CA-08` (preventivo, aprendizaje de T03)

- **Identificación:** `INC-07` · `2026-11-21` · `F04-T04` · planificación · alcance `tests/frontend/t04-*.test.tsx`.
- **Problema:** en `F04-T03` un criterio con mínimo numérico (`CA-07 ≥ 5`) se marcó atendido con solo 4 pruebas y exigió un ciclo correctivo.
- **Causa:** se contabilizaron pruebas de un archivo vecino dentro del criterio equivocado, sin comprobación aritmética previa.
- **Solución:** asignar cada prueba nueva a un único criterio, desglosar el recuento en el §4 y verificar `7 + 7 = 14 ≥ 6` antes de dar por atendido `CA-08`.
- **Verificación:** §4 de este informe; 14 pruebas nuevas, umbral superado por 8.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** mantener el desglose por criterio como requisito de reporte en futuras tareas con umbral numérico.

## 8. Límites y handoff

No se modificaron `frontend/src/shared/api/**` (incluido `schema.ts`, sin diff), `shared/domain/**`, `shared/theme/**`, otras features salvo `App.tsx`/`styles.css`/`dictionaries.ts`, `backend/**`, `tests/unit/**`, `tests/integration/**`, `STATE.md`, `tasks.md`, Git, Docker ni `%TEMP%`. Sin gradientes, sin `dangerouslySetInnerHTML`, sin rutas absolutas del host, sin APIs LLM reales y sin dependencias de `temporary/`. `G-5` sigue sin autorizar. Queda a disposición del Auditor el dictamen de `CA-09` y del Tester independiente el de `CA-08`/`CA-10`; este rol no emite `PASSED`/`NO-PASSED`.

**Limitaciones funcionales documentadas:** el tipo congelado `EvalsMetrics` no separa precisión y recall (un único `extraction_accuracy` etiquetado «Precisión / Recall»); `SystemSettings` no incluye bytes consumidos, por lo que el porcentaje de cuota se calcula con el opcional `usedMb` (0 por defecto en `SettingsView`) hasta que la capa de datos aporte el consumo real. Ninguna de las dos limitaciones modifica contratos congelados ni requiere decisión de diseño.
