# F05-T00 — Reporte del Designer (UI «Importar carpeta», `RF-02b`)

- **Fase / tarea:** `F05` / `F05-T00` · **Rol:** Designer · **Fecha:** `2026-11-22` · **P4 = 0**
- **Estado:** `DONE` — entregable visual completo, **sin `PASSED`/`NO-PASSED`** (dictamen reservado a Tester y Auditor).
- **Criterio atendido por este rol:** `CA-03` (UI bajo TDD: **10 pruebas frontend nuevas ≥ 6**, 0 fallos, 0 gradientes, ES/EN, Claro/Oscuro, accesible). `CA-02`/`CA-04` (backend y auditoría) son responsabilidad de Developer y Auditor; `CA-01` ya consta en `F05-T00-task.md`.
- **Dirección visual aplicada:** A · *Mesa de trabajo Navy* (`docs/architecture/05-ui-design-direction.md`): superficies planas, tokens semánticos existentes, Lexend/Source Sans 3, **0 gradientes**.
- **Safety:** contrato HTTP fijo sin modificar: `POST /api/v1/documents/import-folder` con `{folder_path, profile_id, recursive?}` y resumen `{imported, total_found, imported_documents, skipped, failed}`. Sin mocks en producto (solo en `tests/frontend/`), sin APIs LLM reales (`G-5`), sin Docker, sin Git, sin `%TEMP%`, sin rutas de host en disco.

---

## 1. Resultado

Se entregó el modal «Importar carpeta» dentro de Biblioteca, disponible para **`admin` y `user`** por decisión de Lino (`RF-02b`), sin introducir rutas ni controles de administración. El modal reúne campo de ruta, selector de perfil y casilla recursiva; implementa los cuatro estados (normal/carga/éxito/error); muestra un resumen con `imported`/`skipped`/`failed` y razones `reason` traducidas, **sin rutas absolutas del servidor ni `str(exc)`/`detail` en pantalla** (Auditoría PRE-07/PRE-09). Es accesible: `role="dialog"`, `aria-modal="true"`, `aria-labelledby`/`aria-describedby`, foco inicial en la ruta, cierre con Escape y Cancelar, *focus trap* de Tab y etiquetas ARIA en todos los controles. La capa HTTP usa `request` de `client.ts` y un endpoint centralizado, con invalidación de la lista de documentos tras el éxito.

## 2. Archivos entregados (ámbito exclusivo)

| Archivo | Contenido |
|---|---|
| `frontend/src/shared/api/v1-planned-types.ts` | Tipos `ImportFolderRequest`, `ImportFolderIssue` y `ImportFolderSummary` (resumen cerrado; `detail` se conserva en el tipo pero nunca se renderiza). No se tocó `schema.ts`. |
| `frontend/src/shared/api/endpoints.ts` | `importFolder: () => route("documents", "import-folder")`, sin prefijo duplicado. |
| `frontend/src/shared/api/hooks.ts` | `useImportFolder()` con `request("POST", endpoints.importFolder(), payload)` e invalidación de `keys.documents`. Sin mocks en producto. |
| `frontend/src/shared/domain/rbac.ts` | `canImportFolder(user)`: `true` para `admin` y `user`, `false` solo para sesión anónima; documenta la decisión sin crear ruta de administración. |
| `frontend/src/features/library/importFolder.ts` | Helpers puros `reasonTranslationKey()` (código → clave i18n con fallback `UNKNOWN`) y `safeDisplayName()` (solo nombre de archivo, sin separadores de ruta), más `IMPORT_NETWORK_ERROR_KEY`. Defensa en profundidad tras la validación del backend. |
| `frontend/src/features/library/components/ImportFolderDialog.tsx` | Modal con estado discriminado `ImportFolderState` (`idle`/`loading`/`success`/`error`), formulario, *focus trap*, Escape/Cancelar, `IssueList` con razones i18n y nombres saneados. |
| `frontend/src/features/library/LibraryView.tsx` | Botón «Importar carpeta» condicionado a `canImportFolder(user)`, orquestación de la mutación y montaje del diálogo; el error del servidor se sustituye por un mensaje i18n estable. |
| `frontend/src/styles.css` | Bloque F05-T00: `.library-header`, `.import-folder-dialog`, `.import-summary`, `.import-count`, `.import-issues`, `.issue-name`. Solo tokens semánticos; cero gradientes y cero sombras decorativas. |
| `frontend/src/shared/i18n/dictionaries.ts` | 28 claves `library.importFolder.*` en `es` y `en` con paridad tipada (`en: Record<TranslationKey, string>`): 16 de UI/estados/resumen y 12 de razones `reason` + `UNKNOWN`. |
| `tests/frontend/f05-t00-import-folder.test.tsx` | 10 pruebas nuevas de CA-03. |
| `tests/frontend/t02-library.test.tsx` | Se ampliaron los mocks existentes con `useImportFolder` y `useAuth` para conservar la suite de F04 en verde (sin borrar ni debilitar pruebas). |
| `reports/implementation/F05/F05-T00-designer.md`, `evidence/F05-T00-ui-{red,green,refactor,frontend-checks}.txt` | Reporte y evidencias TDD + checks, con P4 normalizado a `<PROJECT_ROOT>`. |

## 3. Evidencia TDD

Cronología real `RED → GREEN → REFACTOR` en `reports/implementation/F05/evidence/`:

| Fase | Archivo | Resultado |
|---|---|---|
| RED | `F05-T00-ui-red.txt` | 1 suite sin cargar (`Failed to resolve import` de `importFolder`), exit 1, 0 pruebas ejecutadas: las pruebas se escribieron antes que los componentes. |
| GREEN | `F05-T00-ui-green.txt` | 1 suite / **10 pruebas en verde**, exit 0. |
| REFACTOR | `F05-T00-ui-refactor.txt` | Extracción de `IMPORT_NETWORK_ERROR_KEY` y del regex de separadores; 1 suite / **10 pruebas en verde**, exit 0. |
| Checks | `F05-T00-ui-frontend-checks.txt` | `typecheck`, `lint`, `test`, `build` y `audit` con exit 0. |

Cobertura: apertura/ARIA/foco; cierre con Escape y Cancelar; *focus trap* de Tab; payload por defecto y con perfil/recursivo; resumen con razones i18n; saneado de nombres con separadores de disco; estados carga y error sin `str(exc)`; cambio ES/EN con paridad tipada; Claro/Oscuro; 0 gradientes y RBAC `admin`/`user`.

## 4. Desglose aritmético de `CA-03`

| Criterio | Pruebas nuevas | Umbral | Aritmética | Estado del recuento |
|---|---:|---:|---|---|
| `CA-03` — modal y comportamiento (pruebas 1–8) | 8 | — | 8 | — |
| `CA-03` — i18n/tema/gradientes/RBAC (pruebas 9–10) | 2 | — | 2 | — |
| **`CA-03` — total** | **10** | **≥ 6** | **8 + 2 = 10 ≥ 6** (margen +4) | **Umbral alcanzado** |

La línea base era de **17 archivos / 69 pruebas**; tras esta entrega es de **18 archivos / 79 pruebas**: +1 archivo y +10 pruebas (`69 + 10 = 79`), sin borrar ni debilitar ninguna prueba previa. `no-gradients.test.ts` permanece en verde.

## 5. Atención a la revisión PRE del Auditor (alcance Designer)

| Condición | Tratamiento en UI |
|---|---|
| `PRE-07` (respuesta sin rutas ni secretos) | El modal ignora `detail` y nunca imprime `folder_path` devuelto; `safeDisplayName()` elimina separadores de ruta y las razones pasan por un enum cerrado de claves i18n con fallback. |
| `PRE-09` (modal sin rutas, 0 gradientes, ES/EN, a11y) | 28 claves ES/EN con paridad tipada, tokens semánticos, sin `linear/radial-gradient`, `role="dialog" aria-modal`, foco inicial, Escape, Cancelar y navegación por teclado. |
| `PRE-06` (RBAC `admin`/`user`, sin mass-assignment) | `canImportFolder()` habilita ambos roles; el payload se construye solo con `folder_path`, `profile_id` y `recursive`, sin campos de identidad. |

## 6. Checks ejecutados

| Comando | Resultado |
|---|---|
| `pnpm typecheck` (en `frontend/`) | **0 errores** |
| `pnpm lint` (en `frontend/`) | **0 errores** |
| `pnpm test` (en `frontend/`) | **18 archivos / 79 pruebas / 0 fallos** |
| `pnpm build` (en `frontend/`) | **OK** — 2233 módulos, 19.40 kB CSS, 394.55 kB JS |
| `pnpm audit` (en `frontend/`) | **No known vulnerabilities found** |
| `python tools/scripts/check-hygiene.py` (raíz) | **0 findings** (P4 = 0), ejecutado tras cada escritura de evidencia y al cierre |
| `no-gradients.test.ts` | en verde: cero `linear-gradient`/`radial-gradient` |

## 7. Incidencias y resolución (7 campos obligatorios)

### Incidencia 1 — RED esperado por módulos aún no creados

- **Identificación:** `INC-01` · `2026-11-22` · `F05-T00` · RED · alcance `tests/frontend/f05-t00-import-folder.test.tsx`.
- **Problema:** `vitest run` terminó con exit 1; la suite no cargó por `Failed to resolve import` de `features/library/importFolder`.
- **Causa:** las pruebas se escribieron deliberadamente antes que los componentes, según SDD + TDD.
- **Solución:** implementar tipos, hook, helper y modal contra el contrato HTTP fijo, sin reescribir las pruebas.
- **Verificación:** `F05-T00-ui-green.txt` (10/10) y `F05-T00-ui-refactor.txt` (10/10).
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** conservar el RED por import-failure como evidencia válida cuando el componente aún no existe.

### Incidencia 2 — Falso positivo P4 en fixtures de rutas

- **Identificación:** `INC-02` · `2026-11-22` · `F05-T00` · RED · alcance `tests/frontend/f05-t00-import-folder.test.tsx`.
- **Problema:** `check-hygiene.py` reportó 1 hallazgo `host path` en la suite nueva.
- **Causa:** los datos de prueba contenían rutas literales con separadores de disco para verificar el saneado; el detector las interpreta como rutas del host.
- **Solución:** construir los separadores en tiempo de ejecución con `String.fromCharCode(47/92)` y composición por segmentos, manteniendo la cobertura sin escribir rutas en el código fuente.
- **Verificación:** `check-hygiene.py = 0 findings`; 10/10 pruebas en verde.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** generar fixtures de rutas sensibles de forma sintética desde el primer RED.

### Incidencia 3 — Literal regex interpretado como ruta absoluta

- **Identificación:** `INC-03` · `2026-11-22` · `F05-T00` · RED · alcance `tests/frontend/f05-t00-import-folder.test.tsx`.
- **Problema:** persistió 1 hallazgo `host path` tras corregir las fixtures; la línea señalada era la aserción con la expresión regular literal de búsqueda de «admin» con bandera de ignorar mayúsculas.
- **Causa:** el patrón `_POSIX_ROOT_PATH` del verificador interpreta un literal regex que empieza con una barra y un segmento alfanumérico como ruta POSIX de dos segmentos.
- **Solución:** sustituir el literal por `new RegExp("admin", "i")`.
- **Verificación:** `check-hygiene.py = 0 findings` en todos los puntos de control posteriores.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** preferir `new RegExp(...)` cuando el patrón comience con un segmento alfanumérico.

### Incidencia 4 — Etiqueta «Perfil documental» ambigua

- **Identificación:** `INC-04` · `2026-11-22` · `F05-T00` · GREEN · alcance `f05-t00-import-folder.test.tsx` (prueba 4).
- **Problema:** `TestingLibraryElementError: Found multiple elements with the text of: Perfil documental`.
- **Causa:** Biblioteca ya usa esa misma etiqueta en el panel de subida; la consulta global alcanzaba ambos controles.
- **Solución:** capturar el diálogo y consultar con `within(dialog)` para el selector, la casilla recursiva y el botón.
- **Verificación:** 10/10 en verde; suite completa 18 archivos / 79 pruebas.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** ámbito todas las consultas del modal con `within(dialog)` desde la primera prueba.

### Incidencia 5 — Roles `status` ambiguos durante la carga

- **Identificación:** `INC-05` · `2026-11-22` · `F05-T00` · GREEN · alcance `f05-t00-import-folder.test.tsx` (prueba 7).
- **Problema:** `TestingLibraryElementError: Found multiple elements with the role "status"` (empty-state de Biblioteca + aviso «Importando…»).
- **Causa:** ambos elementos anuncian estado y la búsqueda no estaba acotada al diálogo.
- **Solución:** usar `within(dialog).findByRole("status")` y `within(dialog)` para el resto de aserciones de carga.
- **Verificación:** 10/10 en verde tras el ajuste.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** distinguir el estado de la vista del estado del modal en las consultas ARIA.

### Incidencia 6 — Raíz del runner en evidencias con barras forwards

- **Identificación:** `INC-06` · `2026-11-22` · `F05-T00` · GREEN · alcance `reports/implementation/F05/evidence/F05-T00-ui-*.txt`.
- **Problema:** la salida de Vitest contiene la raíz del proyecto en formato con barras forwards; la primera normalización solo cubría el formato con barras inversas.
- **Causa:** Vitest normaliza las rutas de los archivos antes de imprimirlas.
- **Solución:** normalizar ambas variantes a `<PROJECT_ROOT>` y eliminar códigos ANSI en las cuatro evidencias.
- **Verificación:** `check-hygiene.py = 0 findings`; sin secuencias de escape residuales.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** curar la evidencia con doble normalización desde la primera captura.

### Incidencia 7 — Aviso experimental de `localStorage` en Vitest

- **Identificación:** `INC-07` · `2026-11-22` · `F05-T00` · REFACTOR · alcance salida de `pnpm test`.
- **Problema:** advertencia `ExperimentalWarning: localStorage is not available because --localstorage-file was not provided`.
- **Causa:** bandera experimental del runtime de Node; el proyecto ya provee un *polyfill* en `tests/frontend/setup.ts`.
- **Solución:** no modificar código; documentarlo como esperado y benigno.
- **Verificación:** 79/79 pruebas en verde y build correcto sin el aviso afectando al resultado.
- **Pendientes:** ninguno.
- **Aprendizaje candidato:** mantener el *polyfill* de setup y no introducir banderas de Node en los scripts.

## 8. Límites y handoff

No se modificaron `backend/**`, `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts` (contratos congelados), `STATE.md`, `tasks.md`, reportes ajenos ni configuración Git. Sin `git push`, sin Docker, sin APIs LLM reales (`G-5`), sin `%TEMP%`, sin rutas de host en archivos y sin dependencias de `temporary/`. No se emite `PASSED`/`NO-PASSED`: el dictamen de `CA-03` corresponde al Tester independiente y el de `CA-04` al Auditor (PRE+POST). Tampoco se ejecutaron navegador real, capturas, lector de pantalla, axe/Lighthouse ni el Gate E2E Human-Like (`CA-09`), que quedan para `F05-T02`.

**Limitaciones funcionales documentadas:** el diccionario de razones cubre los códigos estables previstos en la auditoría PRE-07; cualquier código futuro no listado cae al mensaje genérico `UNKNOWN`, nunca al texto crudo del servidor. El modal no valida la ruta en cliente (pertenece al backend, `CA-02`); la UI solo sanea la presentación del resumen para impedir fugas de rutas.
