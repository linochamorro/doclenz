# F04-T01 — Reporte del Tester independiente

- **Fase / tarea:** `F04` / `F04-T01`
- **Paquete:** `docs/sdd/packages/P-04-frontend-ui.md`
- **Rol:** Tester independiente (dictamen único `PASSED` / `NO-PASSED`)
- **Criterios verificados:** `CA-01`, `CA-02`, `CA-03`
- **Fecha:** `2026-11-21`
- **Estado del reporte:** `EMITIDO` (primera versión; append-only)
- **Higiene del reporte:** `P4 = 0` — sin rutas absolutas del host, sin `/@fs/`, sin secretos. La ruta exacta del proyecto se mantuvo únicamente en memoria y solo se usó en invocaciones de herramientas; nunca se escribió en este ni en otros archivos de disco.

---

## 1. Entorno

| Elemento | Valor observado |
|---|---|
| Sistema | Windows (PowerShell), raíz del proyecto `<PROJECT_ROOT>` |
| Node | `v26.13.0` |
| pnpm | `12.15.0` |
| Python | `3.14.6` |
| Vitest (declarado en evidencia y reejecución) | `v4.1.12` |
| Vite (salida de build) | `v7.3.8` |
| Directorio de ejecución de comandos frontend | `frontend/` (ruta relativa) |
| Directorio de ejecución de higiene | raíz del proyecto (ruta relativa) |
| Gates aplicables | `G-1` aprobado, `G-2` ola paralela `F02 || F04`, `G-6` pausado en escritura, `G-8` autorizado para `F04`, `P4 = 0` |
| Riesgo de la tarea | 2 — sin revisión obligatoria de Auditor en `F04-T01` (el Auditor aparece en `F04-T04`) |

No se usaron Docker (`G-7`), servicios externos (`G-5`), secretos ni herramientas fuera de `G-8`. No se ejecutó ningún comando Git de escritura.

## 2. Comandos reejecutados y resultados exactos

Reejecución independiente realizada por este rol; no se tomaron los resultados del reporte del Designer como prueba.

| Comando (directorio relativo) | Resultado exacto | Exit |
|---|---|---|
| `pnpm typecheck` (`frontend/`) | `$ tsc --noEmit` — 0 errores, sin salida de diagnóstico | `0` |
| `pnpm lint` (`frontend/`) | `$ eslint src` — 0 errores, sin salida de diagnóstico | `0` |
| `pnpm test` (`frontend/`) | `RUN v4.1.12` · `Test Files 6 passed (6)` · `Tests 15 passed (15)` · `Start at 18:28:15` · `Duration 6.20s` · **0 fallos** | `0` |
| `pnpm build` (`frontend/`) | `$ tsc --noEmit && vite build` · `✓ 2206 modules transformed` · `dist/index.html 0.44 kB` · `assets/index-GdVozKEe.css 6.11 kB` · `assets/index-B9O_Yy38.js 302.67 kB` · `✓ built in 5.73s` — 0 errores | `0` |
| `pnpm audit` (`frontend/`) | `No known vulnerabilities found` | `0` |
| `python tools/scripts/check-hygiene.py` (raíz) | `check-hygiene: 7 findings` — los 7 en ámbito `F02` (detalle en §5); **0 hallazgos** con ruta `frontend/`, `tests/frontend/`, `docs/architecture/05-ui-design-direction.md` ni `reports/implementation/F04/` | `1` (ver observación O-1) |
| `git diff --exit-code -- frontend/src/shared/api/schema.ts` (raíz) | Sin diferencias | `0` |
| `git status --short` (raíz) | Ver análisis en CA-01 | — |
| Escaneo estático `linear-gradient\|radial-gradient` en `frontend/src/**` y `tests/frontend/**` (todos los `.css/.tsx/.ts/.js/.jsx`) | `GRADIENT_SCAN_DONE` sin coincidencias | — |

Las advertencias `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided` aparecen en la ejecución de Vitest, no son fallos y están mitigadas por el polyfill de `tests/frontend/setup.ts` documentado por el Designer (incidencia 3 de su reporte); las 15 pruebas pasan.

## 3. Verificación de criterios de aceptación

### CA-01 — Paso 0 y confirmación de no tocar archivos fuera de F04 — **PASSED**

- `reports/implementation/F04/F04-T01-task.md §1` registra la lectura íntegra de los cinco contratos de rol, las cuatro skills asignadas y cuatro probes de subagentes independientes con la ruta exacta del proyecto suministrada solo en memoria, sin escritura en disco, sin `%TEMP%` y sin Git. No se decayó a `NEEDS_CONTEXT`.
- Verificación activa propia: `git diff --exit-code -- frontend/src/shared/api/schema.ts` → **exit `0`** (archivo congelado de `F01` intacto).
- `git status --short` muestra cambios acumulados de **ambos** harnesses en paralelo y de gobernanza, no imputables a `F04`: `backend/**`, `tests/unit/ingestion/**`, `tests/integration/ingestion/**`, `reports/audits/F02/**`, `reports/implementation/F02/**` (harness `F02`), y `AGENTS.md`, `STATE.md`, `docs/sdd/tasks.md`. El diff de estos tres últimos confirma que fueron editados por el CTO el `2026-11-21 17:26` para abrir la ola paralela (relevo «CTO (Atenea)» y cambio de gate `G-2`), es decir, **antes** de la implementación de `F04-T01`; `STATE.md` declara además su propia congelación durante el paralelismo.
- Los cambios imputables a `F04` coinciden exactamente con el ámbito exclusivo del paquete §4: `frontend/index.html`, `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/src/App.tsx`, `frontend/src/styles.css`, `frontend/vite.config.ts`, `tests/frontend/App.test.tsx` (modificados) y los archivos nuevos listados en `F04-T01-designer.md §2` (creados), incluidos `docs/architecture/05-ui-design-direction.md` y `reports/implementation/F04/**`. Sin escritura en `.git/`.
- Criterio verificado con evidencia positiva (diff limpio de `schema.ts` + registro documental del Paso 0 + correspondencia uno a uno de la lista de archivos con el ámbito autorizado), no con una mera aserción de ausencia.

### CA-02 — Dirección A aprobada por Lino y coincidencia de tokens — **PASSED**

- `docs/architecture/05-ui-design-direction.md` declara `Estado: APROBADA POR LINO — 2026-11-21`, fuente visual **A · Mesa de trabajo Navy**, y `F04-T01-task.md §3` registra la respuesta exacta de Lino: «A · Mesa de trabajo Navy (Recomendada)». Existen las tres direcciones preparadas y el evidencial comparativo `reports/implementation/F04/evidence/F04-T01-visual-directions.html` (B y C quedan solo como registro, no implementadas), junto con el registro de correcciones de contraste `#D97706 → #B45309` y `#059669 → #047857`.
- Coincidencia verificada token a token entre la tabla §3 del documento y `frontend/src/styles.css`: `:root` contiene los 18 tokens `--color-*` más `--radius: 8px` con los valores claros exactos, y `[data-theme="dark"]` los mismos con los valores oscuros exactos (p. ej. `--color-background #F8FAFC / #0B1220`, `--color-primary #0F172A / #38BDF8`, `--color-warning #B45309 / #FBBF24`, `--color-success #047857 / #34D399`). Tipografía acorde a §2: `--font-heading: "Lexend"`, `--font-body: "Source Sans 3"`, `--font-mono: ui-monospace…`.

### CA-03 — Tokens sin gradientes, cambio en vivo ES/EN y light/dark, shell responsivo, ≥5 pruebas 0 fallos — **PASSED**

- **Cero gradientes (verificación estática positiva y doble):** escaneo propio con `Select-String` sobre todo `.css/.tsx/.ts/.js/.jsx` en `frontend/src/` y `tests/frontend/` → 0 coincidencias de `linear-gradient|radial-gradient`. Además, la prueba permanente `tests/frontend/no-gradients.test.ts` recorre `src/` (`css|tsx`) y aplica la misma expresión; pasa.
- **Cambio en vivo ES/EN:** `tests/frontend/i18n.test.tsx` comprueba click en `English`, sustitución de «Biblioteca» por «Library» y «Inicio» por «Home» sin recarga, actualización de `document.documentElement.lang` a `en` y persistencia en `localStorage`; verifica paridad de claves ES/EN (`> 20` claves, ninguna vacía). `dictionaries.ts` declara `en: Record<TranslationKey, string>`, por lo que la paridad está garantizada también en tiempo de compilación.
- **Cambio en vivo light/dark:** `tests/frontend/theme.test.tsx` comprueba `data-theme="light"` → click en `role="switch"` → `data-theme="dark"`, `aria-checked` `false → true`, persistencia en `localStorage` y respeto a `prefers-color-scheme` sin preferencia guardada. Ambos temas existen como bloques CSS reales (§CA-02).
- **Shell responsivo:** `frontend/src/styles.css` define bloque móvil (drawer con `.sidebar-open` / `.sidebar-backdrop`, botón de menú visible) y media queries positivas `@media (min-width: 768px)` (rail de 72 px, menú oculto), `@media (min-width: 1024px)` (sidebar de 224 px) y `@media (min-width: 1440px)`, más `prefers-reduced-motion`. `tests/frontend/shell.test.tsx` verifica skip-link a `#main-content`, `aria-expanded`/`aria-controls` y activación por teclado (`{Enter}`), y las seis secciones de navegación i18n.
- **Pruebas:** reejecución propia `pnpm test` → **6 archivos / 15 pruebas / 0 fallos** (≥ 5, 0 fallos). `pnpm typecheck`, `pnpm lint`, `pnpm build` y `pnpm audit` en `0`.

## 4. Evidencia TDD cronológica (RED → GREEN → REFACTOR)

| Fase | Archivo | Hora de inicio (evidencia) | Resultado |
|---|---|---|---|
| RED | `reports/implementation/F04/evidence/F04-T01-red.txt` | `18:19:43` | `Test Files 5 failed \| 1 passed (6)`; `Tests 6 failed \| 1 passed (7)`; 2 suites fallidos por módulos de implementación ausentes; `[ELIFECYCLE] Test failed` → fallo real, exit `1` |
| GREEN | `reports/implementation/F04/evidence/F04-T01-green.txt` | `18:22:14` | `Test Files 6 passed (6)`; `Tests 15 passed (15)` → 0 fallos, exit `0` |
| REFACTOR | `reports/implementation/F04/evidence/F04-T01-refactor.txt` | `18:25:48` | `Test Files 6 passed (6)`; `Tests 15 passed (15)` → 0 fallos, exit `0` |
| Réejecución Tester | este reporte §2 | `18:28:15` | `15 passed (15)`, 0 fallos — confirma no regresión tras REFACTOR |

Orden cronológico estricto (`18:19:43 < 18:22:14 < 18:25:48 < 18:28:15`) y coherencia de recuentos: RED falla por módulos ausentes (por eso 2 suites no recogen pruebas y aparecen 7 en lugar de 15), GREEN y REFACTOR consolidan 15 pruebas y la réejecución confirma el mismo número. Las evidencias están saneadas solo para `P4 = 0` (rutas relativas y token sintético acortado), sin alterar resultados ni recuentos.

## 5. Hallazgos y observaciones

**Hallazgos en ámbito F04: NINGUNO.** No se registró ningún fallo bloqueante, aserción de ausencia usada como `PASSED`, revisión de Auditor pendiente aplicable a `F04-T01` ni contradicción material.

Se registran dos observaciones no bloqueantes con el formato obligatorio de siete campos, para dejar constancia append-only de las dos únicas anomalías visibles (ninguna imputable a `F04`):

### O-1 — Salida no cero de `check-hygiene.py` por línea base preexistente de `F02` (no bloqueante)

1. **Problema:** `python tools/scripts/check-hygiene.py` devuelve exit `1` con `check-hygiene: 7 findings`.
2. **Causa:** los 7 hallazgos son la línea base preexistente y ajena a `F04`: uno en `backend/app/adapters/storage/local_quota.py`, uno en `reports/audits/F02/F02-T01-auditor.md` y cinco en `reports/implementation/F02/` (cuatro de ellos bajo `evidence/`). Pertenecen al harness `F02`, que sigue en ejecución; están fuera del ámbito de escritura de `F04` y este rol tiene prohibido corregirlos.
3. **Solución propuesta:** el Architect de `F02` normaliza esas 7 rutas a relativas al cierre de su fase; no aplicar ninguna acción desde `F04`.
4. **Verificación:** se comprobó explícitamente que ninguno de los 7 hallazgos contiene las rutas `frontend/`, `tests/frontend/`, `docs/architecture/05-ui-design-direction.md` ni `reports/implementation/F04/`. **0 hallazgos nuevos en F04.** Los dos hallazgos temporales que el Designer menciona en su incidencia 4 (token sintético) ya no aparecen.
5. **Regresión:** ninguna; el resultado es idéntico a la línea base registrada antes de `F04-T01`.
6. **Alcance:** solo lectura; ningún archivo modificado por este rol.
7. **Límites:** el exit `1` es esperado mientras persista la línea base de `F02`. No habilita ni justifica un `NO-PASSED` de `F04-T01`, cuyo criterio es «ningún hallazgo nuevo en F04». El DoD global «check-hygiene = 0» queda sujeto al cierre de `F02`, fuera de esta tarea.

### O-2 — `git status` con cambios acumulados de la ola paralela (no bloqueante)

1. **Problema:** `git status --short` lista archivos modificados y sin seguimiento fuera de `frontend/`, incluidos `backend/**`, `tests/unit/**`, `tests/integration/**`, `reports/F02/**`, `AGENTS.md`, `STATE.md` y `docs/sdd/tasks.md`.
2. **Causa:** `G-6` mantiene la escritura Git pausada durante `F02 || F04`, por lo que todo el trabajo de ambos harnesses y la actualización de gobernanza del CTO del `2026-11-21 17:26` (apertura de la ola paralela) permanece sin commitear. No es efecto de `F04-T01`.
3. **Solución propuesta:** consolidar los commits ordenados al cierre de la ola, según lo previsto en `STATE.md`; ninguna acción en `F04`.
4. **Verificación:** diff leído de `AGENTS.md`, `STATE.md` y `docs/sdd/tasks.md` → cambios de gate `G-2`/`G-4`/`G-6`/`G-8` y relevo «CTO (Atenea) 17:26», fechados antes de la implementación de `F04-T01`. Diff de `schema.ts` → exit `0`. Lista de archivos `F04` → coincide con el ámbito exclusivo del paquete §4.
5. **Regresión:** ninguna.
6. **Alcance:** solo lectura; sin `git add`, `commit`, `push` ni cambios en `.git/`.
7. **Límites:** este rol no puede atribuir de forma definitiva cambios de otros harnesses; se limita a constatar que los cambios imputables a `F04` están dentro de su ámbito y que `schema.ts` está intacto.

## 6. Teardown

| Comprobación | Resultado |
|---|---|
| Procesos propios (`node`, `tsc`, `eslint`, `vite`, `vitest`) al finalizar | **0** — todos los comandos fueron síncronos y retornaron; no se arrancó ningún servidor ni watcher |
| Listeners / puertos propios | **0** — los puertos listados por `Get-NetTCPConnection` pertenecen a servicios del sistema y del harness (PIDs preexistentes, p. ej. el servicio local del propio harness), ninguno creado por esta verificación |
| Archivos en `%TEMP%` | **0** — no se escribió ningún archivo fuera del proyecto; única salida en disco: este reporte |
| Cambios laterales de este rol | **Ninguno** — no se editó código de producto, pruebas, snapshots, `STATE.md`, `docs/sdd/tasks.md` ni reportes de otros roles |

## 7. Dictamen final

**`PASSED`**

`CA-01` `PASSED` · `CA-02` `PASSED` · `CA-03` `PASSED`. Evidencia TDD cronológica y real, 15 pruebas reejecutadas con 0 fallos, checks en 0, cero gradientes, cero hallazgos de higiene en ámbito `F04`, `schema.ts` intacto y teardown limpio. No existen fallos bloqueantes ni revisión de Auditor obligatoria para `F04-T01` (riesgo 2; el Auditor intervene en `F04-T04`).

Firmado: Tester independiente — `F04-T01`.
