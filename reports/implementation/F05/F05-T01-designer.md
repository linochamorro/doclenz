# F05-T01 — Reporte del Designer (integración frontend y a11y)

- **Fase / tarea:** `F05` / `F05-T01` · **Rol:** Designer · **Fecha:** `2026-11-22` · **P4 = 0**
- **Estado:** `DONE` — entregable visual y de accesibilidad completo, **sin `PASSED`/`NO-PASSED`** (dictamen reservado al Tester independiente).
- **Criterios atendidos por este rol:** `CA-05` (cliente frontend conectado a la API real, sin mocks en producto, descarga autenticada `INFO-01`) y `CA-06` (a11y diferida de `F04`: *focus trap* en diálogos `aria-modal` y sidebar móvil `inert`, **5 pruebas ≥ 4**, 0 fallos). `CA-07` se cubre con los cinco checks frontend. El montaje de routers en `backend/app/main.py`, la regeneración de contratos y la CI dual son responsabilidad del Developer; el dictamen final, del Tester.
- **Dirección visual aplicada:** A · *Mesa de trabajo Navy* (`docs/architecture/05-ui-design-direction.md`): superficies planas, tokens semánticos, tipografía Lexend/Source Sans 3, **0 gradientes**, ES/EN y Claro/Oscuro intactos.
- **Safety:** sin mocks en producto (solo en `tests/frontend/`), sin rutas de host en disco (`<PROJECT_ROOT>`), sin `backend/**`, sin contratos congelados (`openapi-v1.json`, `contracts-manifest.json`, `schema.ts`), sin `STATE.md`/`tasks.md`, sin Git push, Docker, APIs LLM reales (`G-5`) ni `%TEMP%`.

---

## 1. Resultado

El cliente frontend consume exclusivamente la API real: los **25** hooks de `hooks.ts` pasan por `request<T>()` (base `/api/v1`, Bearer de sesión, limpieza en 401) y por el catálogo centralizado `endpoints.ts`. No hay respuesta simulada, `vi.*`, `msw` ni adaptadores mock en `frontend/src/**`.

La descarga del visor (`INFO-01`) dejó de ser un `<a href download>`: ahora es un botón que usa `requestBlob()`, con el mismo Bearer y semántica de error que `request`, construye un `Blob`, lee el nombre del `Content-Disposition` del backend (prioridad `filename*=UTF-8''…`) y dispara la descarga con `saveBlobAs()`, revocando la URL objeto. Están cubiertos el estado de carga (`Descargando…`, `aria-busy`, botón deshabilitado) y los errores `401` (sesión caducada + limpieza), `403` (sin permiso) y genérico, todos con claves i18n `es`/`en`.

Se centralizó el confinamiento de foco en `useFocusTrap` y se aplicó a los **cinco** diálogos `aria-modal` del producto (los dos citados por el Auditor de `F04` más los tres restantes). Cada uno atrapa `Tab`/`Shift+Tab`, cierra con `Escape`, conserva `role`/`aria-modal`/`aria-labelledby` y devuelve el foco al disparador. La sidebar móvil cerrada se marca con `inert` mediante `useMediaQuery("(max-width: 767px)")`; en escritorio, donde siempre es visible, nunca se marca, por lo que no se rompe la navegación de teclado.

## 2. Archivos entregados (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `frontend/src/shared/a11y/useFocusTrap.ts` | **Nuevo.** Hook reutilizable: focos tabulables, `Tab`/`Shift+Tab` confinados en captura, `Escape`, foco inicial configurable (`first`/`container`/ref) y restauración al disparador. |
| `frontend/src/shared/a11y/useMediaQuery.ts` | **Nuevo.** Media query reactiva con degradación segura cuando no hay `window.matchMedia`. |
| `frontend/src/shared/api/client.ts` | Añadidos `sanitizeFilename`, `filenameFromContentDisposition`, `requestBlob` (Bearer + 401/403 + Blob) y `saveBlobAs`. Sin tocar `request` ni los contratos. |
| `frontend/src/features/viewer/DocumentView.tsx` | Botón de descarga autenticada con estados normal/carga/error; diálogo de borrado migrado a `useFocusTrap`. |
| `frontend/src/features/settings/components/SystemTab.tsx` | Diálogo de respaldo migrado a `useFocusTrap` (foco inicial y restauración). |
| `frontend/src/features/profiles/ProfilesView.tsx` | Editor y confirmación de borrado de perfiles migrados a `useFocusTrap`. |
| `frontend/src/features/library/components/ImportFolderDialog.tsx` | Trap ad-hoc eliminado; usa el hook compartido conservando el foco inicial en el campo de ruta. |
| `frontend/src/features/shell/Sidebar.tsx` | `inert` condicional solo en móvil cerrado, sin alterar CSS ni animación. |
| `frontend/src/shared/i18n/dictionaries.ts` | 4 claves `viewer.download.*` en `es` y `en`, con paridad tipada (`en: Record<TranslationKey, string>`). |
| `docs/architecture/04-api-and-component-contract.md` | §5: contrato de cliente HTTP, catálogo de rutas, descarga autenticada y a11y consolidada (5 diálogos + sidebar inerte). |
| `tests/frontend/f05-t01-a11y.test.tsx` | **Nuevo.** 5 pruebas de `CA-06`. |
| `tests/frontend/f05-t01-download.test.tsx` | **Nuevo.** 8 pruebas de `CA-05`/`INFO-01`. |
| `reports/implementation/F05/F05-T01-designer.md`, `evidence/F05-T01-ui-{red,green,refactor,frontend-checks}.txt` | Reporte y evidencias TDD + checks con P4 normalizado. |

## 3. Evidencia TDD

Cronología real `RED → GREEN → REFACTOR` en `reports/implementation/F05/evidence/`:

| Fase | Archivo | Resultado |
|---|---|---|
| RED | `F05-T01-ui-red.txt` | 2 suites / **12 fallos**, 1 pasa: sin `requestBlob`/`filenameFromContentDisposition`, sin botón de descarga, sin trap ni foco devuelto, sidebar sin `inert`. |
| GREEN | `F05-T01-ui-green.txt` | 2 suites / **13 pruebas en verde**, exit 0. |
| REFACTOR | `F05-T01-ui-refactor.txt` | Trap duplicado consolidado, Bearer centralizado y saneamiento normalizado; 13/13 y suite completa en verde. |
| Checks | `F05-T01-ui-frontend-checks.txt` | `typecheck`, `lint`, `test`, `build`, `audit` e higiene, todos a 0. |

## 4. Desglose aritmético de `CA-06` y `CA-05`

| Criterio | Pruebas nuevas | Umbral | Aritmética | Estado del recuento |
|---|---:|---:|---|---|
| `CA-06` — focus trap (visor, respaldo, perfiles, importación) | 4 | — | 4 | — |
| `CA-06` — sidebar móvil `inert` | 1 | — | 1 | — |
| **`CA-06` — total** | **5** | **≥ 4** | **4 + 1 = 5 ≥ 4** (margen +1) | **Umbral alcanzado**, 0 fallos |
| `CA-05`/`INFO-01` — descarga autenticada y helpers | 8 | — | 8 | 0 fallos |

Línea base: **18 archivos / 79 pruebas**. Tras la entrega: **20 archivos / 92 pruebas** (`79 + 13 = 92`), sin borrar ni debilitar ninguna prueba previa. Las 5 nuevas de `CA-06` verifican el orden real de foco con teclado, no solo atributos estáticos.

## 5. Atención a los concerns del Auditor de `F04`

| Hallazgo | Tratamiento en este entregable |
|---|---|
| `AUD-F04-T04-03` — diálogos `aria-modal` sin *focus trap* | Resuelto en los 5 diálogos mediante `useFocusTrap`: Tab/Shift+Tab confinados, Escape y foco devuelto al disparador; ARIA conservado. |
| `AUD-F04-T04-04` — enlaces del sidebar móvil cerrado enfocables | Resuelto con `inert` solo en `(max-width: 767px)` y `open === false`; escritorio no se ve afectado. |
| `INFO-01` — descarga por ancla sin Bearer explícito | Resuelto: `requestBlob` envía el `Authorization: Bearer`, maneja 401/403 y usa Blob + nombre del `Content-Disposition`. |

`AUD-F04-T04-01` (higiene de evidencia de `F02`) y `AUD-F04-T04-02` (token en `localStorage`, `DEFER` bajo contrato F01) quedan fuera del ámbito de este rol; no se ha declarado `RIESGO ACEPTADO`.

## 6. Checks ejecutados

| Comando | Resultado |
|---|---|
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores / 0 advertencias** |
| `pnpm test` (en `frontend/`) | **20 archivos / 92 pruebas / 0 fallos** |
| `pnpm build` (en `frontend/`) | **OK** — 2235 módulos, 19.40 kB CSS, 397.83 kB JS |
| `pnpm audit` (en `frontend/`) | **No known vulnerabilities found** |
| `python tools/scripts/check-hygiene.py` (raíz) | **0 findings** (P4 = 0), tras cada escritura y al cierre |

Comprobaciones estáticas adicionales: 0 `vi.*`/`msw` en producto, 25 hooks usando `request`, 5 `aria-modal` con `useFocusTrap`, 0 `linear-gradient`/`radial-gradient`, paridad de claves `es`/`en`. Se cotejó el catálogo `endpoints.ts` contra las **20 rutas** del `openapi-v1.json` regenerado por el Developer: las 20 coinciden (incluidas `documents/{document_id}/download`, `documents/import-folder`, `settings/system`, `settings/backup`, `evals/runs`), sin rutas huérfanas en el cliente.

## 7. Incidencias y resolución (7 campos obligatorios)

### Incidencia 1 — RED esperado por functions y módulos aún no creados

- **Identificación:** `INC-01` · `2026-11-22` · `F05-T01` · RED · alcance `tests/frontend/f05-t01-{a11y,download}.test.tsx`.
- **Problema:** `vitest run` terminó con exit 1: `filenameFromContentDisposition is not a function`, `requestBlob is not a function`, ausencia del botón «Descargar original» y fallos de foco/`inert`.
- **Causa:** las pruebas se escribieron deliberadamente antes que la implementación, según SDD + TDD.
- **Solución:** implementar el hook, el helper y los cambios de componentes contra el contrato HTTP existente, sin reescribir ni debilitar las pruebas.
- **Verificación:** `F05-T01-ui-green.txt` (13/13) y `F05-T01-ui-refactor.txt` (13/13).
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** conservar el RED por símbolo inexistente como evidencia válida de TDD.

### Incidencia 2 — `react-router-dom` no resoluble desde `tests/frontend/`

- **Identificación:** `INC-02` · `2026-11-22` · `F05-T01` · RED · alcance `f05-t01-a11y.test.tsx`.
- **Problema:** `Failed to resolve import "react-router-dom"` al importar `Sidebar` directamente desde la carpeta de pruebas (el paquete vive bajo `frontend/node_modules`).
- **Causa:** las pruebas residen fuera del árbol `frontend/`, por lo que la resolución de módulos desnudos difiere de la de `frontend/src/**`.
- **Solución:** no añadir dependencias ni rutas de host; renderizar `<App />` (que importa el router desde `frontend/src/`) y comprobar `#app-sidebar`, con `AuthProvider` de paso en el mock.
- **Verificación:** 5/5 pruebas de a11y en verde; sin cambios en `package.json`.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** para componentes que dependen del router, probarlos a través del shell real en lugar de importar el router desde `tests/`.

### Incidencia 3 — Mock de `AuthProvider` incompleto

- **Identificación:** `INC-03` · `2026-11-22` · `F05-T01` · RED · alcance `f05-t01-a11y.test.tsx` (prueba 5).
- **Problema:** `[vitest] No "AuthProvider" export is defined on the mock`.
- **Causa:** el mock inicial solo exponía `useAuth`, pero `App` también monta el proveedor.
- **Solución:** añadir un `AuthProvider` de paso (`({ children }) => children`) al mock, manteniendo aislada la prueba del cliente HTTP.
- **Verificación:** 5/5 pruebas de a11y en verde.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** al moquear un módulo, enumerar todos los símbolos que consumen sus importadores.

### Incidencia 4 — Errores de TypeScript por estrechamiento en closures

- **Identificación:** `INC-04` · `2026-11-22` · `F05-T01` · GREEN · alcance `DocumentView.tsx` y `useFocusTrap.ts`.
- **Problema:** `TS18048: 'detail' is possibly 'undefined'` y `TS18047: 'node' is possibly 'null'` dentro de funciones diferidas.
- **Causa:** TypeScript no conserva el estrechamiento de variables capturadas por una función que puede ejecutarse después del `if` de guarda.
- **Solución:** `detail?.title ?? "document"` en el fallback del nombre, y leer de nuevo `containerRef.current` dentro del manejador de teclado (sin aserciones no nulas).
- **Verificación:** `pnpm typecheck` a 0; 92/92 pruebas en verde.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** en hooks con manejadores registrados en `document`, revalidar la ref dentro del callback.

### Incidencia 5 — `no-control-regex` en el saneamiento de nombres

- **Identificación:** `INC-05` · `2026-11-22` · `F05-T01` · GREEN · alcance `client.ts` (`sanitizeFilename`).
- **Problema:** ESLint rechazó el regex con `\x00-\x1f` (`Unexpected control character(s) in regular expression: \x00, \x1f`).
- **Causa:** la regla `no-control-regex` prohíbe rangos de control literales aunque el objetivo sea precisamente filtrarlos.
- **Solución:** filtrar por `charCodeAt` (`code > 31 && code !== 127`) antes de reemplazar separadores; misma cobertura funcional sin regex de control.
- **Verificación:** `pnpm lint` a 0; pruebas 1 (saneado) y 5 (nombre correcto) en verde.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** preferir filtros por código de carácter sobre regex de control en utilidades de saneamiento.

### Incidencia 6 — Falso positivo P4 por literal de ruta en la prueba de descarga

- **Identificación:** `INC-06` · `2026-11-22` · `F05-T01` · GREEN · alcance `tests/frontend/f05-t01-download.test.tsx`.
- **Problema:** `check-hygiene.py` reportó 1 hallazgo `host path` en la suite nueva.
- **Causa:** el patrón `_POSIX_ROOT_PATH` interpreta el literal de tres segmentos usado para la ruta de descarga como ruta POSIX absoluta; el prefijo `/api/v1` sí está exento.
- **Solución:** sustituir los literales por `endpoints.documentDownload("doc-1")`, que compone la ruta en tiempo de ejecución desde segmentos y además comprueba el catálogo real.
- **Verificación:** `check-hygiene.py = 0 findings`; 8/8 pruebas de descarga en verde.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** construir las rutas de prueba con los helpers de `endpoints.ts` desde el primer RED.

### Incidencia 7 — Aviso experimental de `localStorage` en Vitest

- **Identificación:** `INC-07` · `2026-11-22` · `F05-T01` · REFACTOR · alcance salida de `pnpm test`.
- **Problema:** `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided`.
- **Causa:** bandera experimental del runtime de Node; el proyecto ya provee el *polyfill* en `tests/frontend/setup.ts`.
- **Solución:** no modificar código ni scripts; documentarlo como esperado y benigno.
- **Verificación:** 92/92 pruebas en verde y build correcto; el aviso no afecta al resultado.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** mantener el *polyfill* de setup y no introducir banderas de Node.

## 8. Límites y handoff

No se modificaron `backend/**`, contratos congelados, `STATE.md`, `tasks.md`, reportes ajenos ni configuración Git. No se emite `PASSED`/`NO-PASSED`: el dictamen de `CA-05`, `CA-06` y `CA-07` corresponde al Tester independiente. No se ejecutaron navegador real, lector de pantalla, axe/Lighthouse, capturas `docs/images/`, E2E Human-Like (`CA-09`), benchmark (`CA-11`) ni CI dual (`CA-07`/Developer): quedan para `F05-T02`/`F05-T03` y sus responsables. La verificación de la descarga se realizó a nivel de API con `fetch` y `Content-Disposition` reales del contrato, stubados en `tests/frontend/`; la corrida en vivo contra el servidor integrado corresponde al Tester.
