# IMP11-T03 — Auditoría estática y de seguridad independiente (`P-05-IMP11`)

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T03` (auditoría) · **Rol:** `auditor`
- **Fecha:** `2026-12-04` · **Riesgo:** 2 · **Idioma:** español (tú)
- **HEAD auditado:** `2666887` · **Base del diff:** `54f0834` · **Addendum `S67`:** `9f06ab3` (base `2666887`, producto `a2ed6c7` sin cambios) · **Raíz lógica:** `<PROJECT_ROOT>`
- **Alcance:** revisión estática del diff `54f0834..2666887` (producto `a2ed6c7`, arnés `2666887`) y de las evidencias committed de `IMP11-T03`.
- **Cobertura:** `SUFFICIENT` para código, referencias retiradas, a11y/i18n, alcance, seguridad e higiene del diff; `LIMITED` para comportamiento en ejecución (no se ejecutaron Gate E2E, servidores, `pytest`, `vitest`, `tsc`, `eslint` ni `build`; el Tester los corre en paralelo).
- **P4 = 0:** este reporte y sus evidencias no contienen rutas absolutas del host, secretos, tokens ni datos reales. El contenido versionado en `HEAD` está limpio; el escaneo global en el instante de la auditoría registró **1 hallazgo transitorio** en una evidencia cruda que el Tester escribía en paralelo y que no forma parte de `HEAD` (ver §5). No se modificó producto, pruebas, contratos, `STATE.md`, `docs/sdd/tasks.md` ni `docs/images/`.

---

## 1. Resumen ejecutivo

`IMP11-T03` retira por completo el origen «Seleccionar archivos» del diálogo **«Importar carpeta»** y deja la carpeta como único origen, sin tocar la DropZone/carga individual:

- **Retirada completa:** 0 referencias en `frontend/src` a `summarizeBatchSelection`, `BatchSelectionSource`, `import-files-input`, `import-files-hint`, `selectFiles`, `filesHint`, `limits.textFiles`, `selection.labelFiles`, `selection.files`, `selection.emptyFiles` y `selection.noSupportedFiles`. También desaparecen `source`, `selectedFiles`, `filesInputRef` y `handleFilesChange`. Las únicas apariciones en pruebas son aserciones de **ausencia** intencionales.
- **Regresión funcional:** el origen carpeta conserva `webkitdirectory`, `multiple`, nota de confirmación asociada (`aria-describedby="import-folder-hint"` → `#import-folder-hint`), checkbox recursivo (profundidad 5 en límites y en `summarizeFolderSelection`), ruta manual (`onImport`), progreso real, estados normal/carga/éxito/error, foco inicial y submit real (`onImportBatch`). `DropZone.tsx` no aparece en el diff.
- **A11y/i18n/temas:** un solo control accionable por botón, ids ARIA sin huérfanos, ES/EN sin las claves retiradas, tokens semánticos, 0 gradientes y regla móvil a ≤640 px (cubre 360 px).
- **Pruebas:** RED real (`10 failed | 52 passed`) y GREEN (`62/62` focalizado, `497/497` suite); `S56` del Gate exige ausencia **y** envío real (2 POST `import-batch`, 3 encontrados / 2 importados / 1 omitido) más cancelación sin peticiones y DropZone intacta. Gate committed: `72/72`.

**Conteo de hallazgos:** `0 CRITICAL` · `0 HIGH` · `0 MEDIUM` · `1 LOW` · `3 INFO`.

**Dictamen:** **`READY_WITH_CONCERNS`** (`0 CRITICAL`/`0 HIGH`).

No hay bloqueante de seguridad, contrato ni funcional. La `LOW` es un desfase documental en una sección histórica del contrato de UI; las `INFO` son limpieza/trazabilidad. No se emite `RIESGO ACEPTADO`; cualquier aceptación explícita exige decisión de Lino con ID `G-10`. El `PASSED` funcional de `CA-01` corresponde al Tester independiente.

---

## 2. Alcance, método y verificaciones ejecutadas

### 2.1 Commits y árbol

| Commit | Contenido | Revisión |
|---|---|---|
| `a2ed6c7` | Producto `IMP11-T03`: diálogo de origen único, `importFolder.ts`, i18n, estilos, contrato de UI y pruebas frontend | Diff completo por archivo |
| `2666887` | Arnés E2E: reescritura de `S56`, retirada de `_select_import_files` y evidencias | Diff completo + artefactos |

`git log --oneline 54f0834..HEAD` devuelve exactamente esos 2 commits. `git remote -v` está vacío: **0 `git push`**. El árbol de trabajo solo muestra `?? .pi/` (local no versionado) y, en el momento de la auditoría, las evidencias vivas que el Tester escribe en paralelo (no forman parte de `HEAD`). `temporary/` no se tocó.

### 2.2 Comprobaciones ejecutadas por el Auditor

| Comprobación | Comando | Resultado |
|---|---|---|
| Higiene P4 | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 en `HEAD` y en los entregables del Auditor**; 1 hallazgo transitorio en una evidencia sin versionar del Tester en curso (ver §5) |
| Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | **0 drift**, hashes válidos |
| Lint backend | `uv run --project backend ruff check backend` | **0** |
| Tipos backend | `uv run --project backend mypy --strict backend/app` | **0** en **87 archivos** |
| Alcance | `git diff --name-only 54f0834..2666887` | Solo producto (diálogo, `importFolder`, i18n y estilos), tests, contrato de UI y reportes/evidencias |
| Rutas prohibidas | `git diff --name-only ... -- STATE.md docs/sdd/tasks.md docs/images backend .../DropZone.tsx *.json *.lock .github` | **Vacío** |
| Whitespace | `git diff --check 54f0834..2666887` | 3 blancos EOF en evidencias nuevas (ver `A03`, INFO) |
| Referencias retiradas | `git grep -E "summarizeBatchSelection|BatchSelectionSource|import-files-input|..."` en `frontend/src` | **0** en producto |
| Lint de tests (fuera del DoD) | `ruff check backend tests` | 101 hallazgos **preexistentes** de estilo en arnés/pruebas; **0** en las líneas añadidas de `S56` ni en los tests frontend modificados |

No se ejecutaron servidores, Gate E2E, `pytest` completo, `vitest`, `tsc`, `eslint`, `build`, `uv audit` ni `pnpm audit`: el encargo lo prohíbe para no colisionar con el Tester. Se leyeron las evidencias committed (`IMP11-T03-designer-*`, `IMP11-T03-e2e-*`).

### 2.3 Evidencias de auditoría

- `reports/implementation/IMP11/evidence/IMP11-T03-auditor-static.txt` — higiene, ruff, mypy y contratos.
- `reports/implementation/IMP11/evidence/IMP11-T03-auditor-scope.txt` — HEAD/base, commits, archivos, rutas prohibidas, remoto, `diff --check` y estado del árbol.
- `reports/implementation/IMP11/evidence/IMP11-T03-auditor-refs.txt` — referencias retiradas, claves i18n, claves sin consumidor, gradientes y DropZone.
- `reports/implementation/IMP11/evidence/IMP11-T03-auditor-a11y-e2e.txt` — ids ARIA, foco inicial, breakpoint móvil, `S56` y resumen E2E.

### 2.4 Evidencias del bloque revisadas

- `IMP11-T03-designer-{red,green,static,hygiene}.txt`
- `IMP11-T03-e2e-{results.json,results.txt,console.json,console.txt,pytest.txt,green.txt}`

---

## 3. Hallazgos

### 3.1 Tabla resumen

| ID | Severidad | Ubicación | Hallazgo | Estado |
|---|---|---|---|---|
| `A01` | **LOW** | `docs/architecture/04-api-and-component-contract.md:119,130,135-139` vs `:150-156` | La sección histórica §11 sigue describiendo dos orígenes (`import-files-input`, `summarizeBatchSelection`, `selection.labelFiles`) sin la nota de supersesión que usa el resto del documento; §13 la contradice | ABIERTO · `CORROBORATED` |
| `A02` | INFO | `frontend/src/shared/i18n/dictionaries.ts:294,967` | Clave `library.importFolder.field.profile` sin consumidor (preexistente en `54f0834`); no la introduce este diff | ABIERTO · `CORROBORATED` |
| `A03` | INFO | `IMP11-T03-designer-{green,red,static}.txt` (EOF) | `git diff --check` reporta `new blank line at EOF` en 3 evidencias nuevas; sin efecto funcional ni de higiene P4 | ABIERTO · `CORROBORATED` |
| `A04` | INFO | `tests/frontend/imp6-t02-ui.test.tsx:426,455-463` | El título «importa el primer nivel» ya no coincide con el fixture (archivos en la raíz); la regla de profundidad se cubre en el test 7 y en `imp9-t01` test 5 | ABIERTO · `CORROBORATED` |

### 3.2 Detalle por hallazgo (7 campos)

#### A01 — `LOW` — contrato de UI histórico sin nota de supersesión

1. **Problema:** el contrato consolidado mantiene §11 (`IMP9-T01`) afirmando que coexisten «Seleccionar archivos» y «Seleccionar carpeta», que existe `summarizeBatchSelection(files, recursive, source)` y que `import-files-input` es un testid conservado. Esas afirmaciones son falsas tras `IMP11-T03`. §13 sí describe el estado actual, pero §11 no incluye la anotación «Superado por …» que el propio documento usa en §9/§10/§12.
2. **Ubicación:** `docs/architecture/04-api-and-component-contract.md:119` (§9 remite a §11), `:130` (§10 anota «Superado por IMP9-T01»), `:135-139` (§11, estados y testids ya inexistentes) frente a `:150-156` (§13, estado real).
3. **Causa:** al añadir §13 no se anotó la supersesión de §11, a diferencia de las correcciones anteriores del mismo archivo.
4. **Impacto:** solo trazabilidad/documentación. Un lector que busque `import-files-input` encuentra una descripción contradictoria; no afecta a producto, pruebas, seguridad ni al cierre funcional.
5. **Evidencia (`CORROBORATED`):** `IMP11-T03-auditor-refs.txt` confirma 0 referencias en producto; `git grep` del texto «Seleccionar archivos» solo devuelve §11/§13, el arnés y las aserciones de ausencia. El diff añade §13 sin tocar §11.
6. **Remediación:** añadir a §11 una línea «Superado por `IMP11-T03` (§13)» (y, si se desea, marcar `import-files-input` como retirado). Recomendación: **`REMEDIATE`** (cambio documental de una línea) o **`DEFER`** a `P-05b`; no bloquea.
7. **Estado:** ABIERTO.

#### A02 — `INFO` — clave i18n sin consumidor preexistente

1. **Problema:** `library.importFolder.field.profile` («Perfil documental» / «Document profile») no tiene consumidor en `frontend/src`.
2. **Ubicación:** `frontend/src/shared/i18n/dictionaries.ts:294,967`.
3. **Causa:** residuo de la retirada del selector legacy de perfil en `IMP4`; ya estaba sin uso en `54f0834`.
4. **Impacto:** nulo funcional; solo inventario i18n. No hay claves nuevas huérfanas por `IMP11-T03` (las 7 retiradas desaparecen de ES y EN).
5. **Evidencia (`CORROBORATED`):** `IMP11-T03-auditor-refs.txt` lista exactamente esa clave como única sin consumidor entre las `library.importFolder.*`; `git grep` en `54f0834` ya la mostraba solo en el diccionario.
6. **Remediación:** retirarla en la limpieza de claves de `P-05b` (o documentar su reserva). Recomendación: **`DEFER`**.
7. **Estado:** ABIERTO.

#### A03 — `INFO` — blancos al final de archivo en evidencias nuevas

1. **Problema:** `git diff --check` reporta `new blank line at EOF` en tres evidencias del Designer.
2. **Ubicación:** `IMP11-T03-designer-green.txt:130`, `IMP11-T03-designer-red.txt:406`, `IMP11-T03-designer-static.txt:24`.
3. **Causa:** captura literal de salidas de terminal con salto final adicional.
4. **Impacto:** solo estilo; `check-hygiene.py` no lo considera y no afecta a producto ni a la evidencia.
5. **Evidencia (`CORROBORATED`):** `IMP11-T03-auditor-scope.txt` §`git diff --check`.
6. **Remediación:** limpiar en housekeeping o dejarlo como está si el CTO evita reescribir evidencias auditadas. Recomendación: **`DEFER`**.
7. **Estado:** ABIERTO.

#### A04 — `INFO` — título de prueba desalineado con su fixture

1. **Problema:** el test 6 de `imp6-t02-ui` se titula «importa el primer nivel», pero el fixture ya no incluye subcarpeta: usa `Datos/a.pdf`, `Datos/b.pdf`, `Datos/c.png` en la raíz y espera 2 soportados + 1 ignorado. Las aserciones siguen siendo válidas (submit real, `recursive=false`, navegación), pero el título sugiere una comprobación de profundidad que ese test ya no hace.
2. **Ubicación:** `tests/frontend/imp6-t02-ui.test.tsx:426` (título) y `:455-477` (fixture/aserción).
3. **Causa:** ajuste del fixture durante el GREEN para alinear conteos con el nuevo diálogo.
4. **Impacto:** claridad de la prueba; no hay pérdida de cobertura porque la profundidad sigue cubierta por el test 7 (`:485-506`: nivel 5 incluido con recursivo, nivel 6 descartado) y por `imp9-t01-import-origins` test 5 (`:137-165`: nivel 5 ignorado sin recursivo).
5. **Evidencia (`CORROBORATED`):** lectura de los tres tests y `IMP11-T03-auditor-refs.txt`.
6. **Remediación:** renombrar el test a «selecciona una carpeta, muestra conteos y envía la raíz» o devolver una subcarpeta al fixture. Recomendación: **`DEFER`** (housekeeping de pruebas).
7. **Estado:** ABIERTO.

---

## 4. Evaluación por punto del encargo

### 4.1 Retirada completa

- **Producto:** `ImportFolderDialog.tsx` solo conserva el bloque de carpeta (`:226-254`): botón `Seleccionar carpeta` (`:228-237`), input `import-folder-input` con `webkitdirectory`/`multiple` (`:238-249`) y nota `folderPermissionNote` (`:251-253`). No hay segundo botón, input, hint ni estado `source`.
- **Lógica pura:** `importFolder.ts` elimina `BatchSelectionSource`, `source` y la rama `"files"`; `summarizeFolderSelection` (`:156-205`) exige jerarquía de carpeta y aplica profundidad 0 o hasta 5 con recursivo. `FolderSelectionSummary` ya no lleva `source` (`:139-147`).
- **Referencias muertas:** `git grep` en `frontend/src` = **0** para las 11 cadenas del encargo; `source`/`selectedFiles`/`filesInputRef`/`handleFilesChange` = **0** en `features/library`. i18n: las 7 claves retiradas aparecen **0** veces en producto.
- **Pruebas:** las referencias a `import-files-input`/`import-files-hint` que quedan en tests son aserciones explícitas de ausencia (`expect(...).toBeNull()`, `count() == 0`), no dependencias del producto.

### 4.2 Regresión funcional del origen carpeta

- **Selector:** `type=file`, `multiple`, `webkitdirectory` y `directory` (`:122-126,238-249`); sin `accept`, coherente con `SUPPORTED_BATCH_EXTENSIONS` (PDF/PNG/JPG/JPEG/WEBP) en `importFolder.ts:118`.
- **Nota y asociación:** `aria-describedby="import-folder-hint"` (`:234`) apunta al `<p id="import-folder-hint">` (`:251`); el diálogo conserva `aria-labelledby="import-folder-title"` (`:207`) y `aria-describedby="import-folder-description"` (`:208`) con ambos ids presentes (`:212-213`).
- **Resumen:** siempre `selection.label` («Carpeta seleccionada») + `selection.folder` («Carpeta: {name}») + soportados/ignorados + error accionable (`:256-285`); el nombre solo se pinta si `folderName` existe.
- **Recursivo:** checkbox `#import-folder-recursive` (`:287-298`) siempre visible; al cambiar recalcula el resumen con los mismos `File` (`:182-187`). `BATCH_MAX_DEPTH = 5` (`importFolder.ts:116`) aplicado en `summarizeFolderSelection:171-174`.
- **Ruta manual:** `<details>` (`:300-319`) con `onImport({folder_path, recursive})` (`:198`); sigue funcionando sin selección previa (`manualReady`, `:152-153`).
- **Progreso y estados:** `loading` con progreso real o indeterminado (`:321-348`), `error` (`:350-354`), `success` con totales/listas (`:356-380`); `role="status"`/`role="alert"` intactos.
- **Foco:** `initialFocusRef: selectFolderRef` (`:143-148`) sobre el botón (`:229`); `useFocusTrap` enfoca la ref y mantiene el confinamiento (`useFocusTrap.ts:60-63`).
- **Submit real:** `batchReady && selection` → `onImportBatch({files: folderFiles, recursive})` (`:194-196`); ambos consumidores lo pasan (`LibraryView.tsx:436-438`, `HomeView.tsx:234-236`). `S56` mide 2 POST reales a `import-batch` y `/import-review` con 3/2/1/0.
- **DropZone:** `frontend/src/features/library/components/DropZone.tsx` no figura en el diff; `S56` comprueba `input[type=file]` de `.drop-zone` fuera del modal (`battery.py:3194-3195`).

### 4.3 A11y, i18n y temas

- **Un solo origen anunciado:** el diálogo describe «Importa una carpeta local del equipo con sus comprobantes.» y el límite incluye «hasta 5 niveles de subcarpetas»; no queda texto de archivos sueltos. El input oculto (`aria-hidden`, `tabIndex=-1`, `:238-249`) se acciona por el botón; no hay control inalcanzable ni segundo foco.
- **Ids ARIA:** `import-folder-title`, `import-folder-description`, `import-folder-hint`, `import-folder-recursive`, `import-folder-path` y `import-folder-path-hint` están definidos y referenciados; 0 ids huérfanos (`IMP11-T03-auditor-a11y-e2e.txt`).
- **i18n:** las 7 claves se retiran de ES y EN (`dictionaries.ts` diff); `en` sigue tipado como `Record<TranslationKey, string>`, por lo que el compilador garantiza paridad (evidencia del Designer: `typecheck=0`). La descripción ES/EN nueva tiene consumidor (`:214`) y prueba (`imp8-t01-home-ui.test.tsx:176-180`).
- **Temas/gradientes:** el diff de `styles.css` solo sustituye el comentario y retira `.import-origin-option`; 0 reglas `linear-gradient`/`radial-gradient`; tokens semánticos (`--color-muted-foreground`) sin cambios.
- **360 px:** `.import-origin .import-folder-picker` pasa a columna y el botón a ancho completo dentro de `@media (max-width: 640px)` (`styles.css:2898,2924-2931`), que cubre 360 px; sin overflow nuevo.

### 4.4 Pruebas y TDD

- **RED real:** `IMP11-T03-designer-red.txt` → `5 failed / 10 failed | 52 passed (62)`; los fallos son de comportamiento (botón/input/hint presentes, claves i18n aún existentes, descripción antigua), no de importación.
- **GREEN:** focalizado `62/62`; suite completa `60 archivos / 497/497` (`IMP11-T03-designer-green.txt`).
- **Cobertura positiva, no solo ausencia:**
  - `imp9-t01-import-origins` (8 tests): único botón/input, ausencia de archivos, nota asociada, 2 soportados + 1 ignorado, profundidad con recursivo, submit por `onImportBatch`, ruta manual por `onImport`, cancelar sin peticiones y paridad EN.
  - `imp8-t01-import-dialog` (5): input único `webkitdirectory`, nota, recursivo, límites con 5 niveles, ruta manual, rechazo sin jerarquía y EN.
  - `imp7-t02-ui`: origen único, límites, 2+1, claves retiradas ausentes y fuente sin `import-files-input`/`import-files-hint`; conserva sus pruebas de progreso/duplicados.
  - `imp6-t02-ui`: flujo real de Biblioteca con ausencia dentro del diálogo, input único, nota, límites, 2+1 y submit real.
  - `imp8-t01-home-ui`: el modal de Inicio abre con la nueva descripción y sin archivos.
- **Sin debilitar IMP6/7/8/9:** las modificaciones son de expectativa (presencia → ausencia) y de fixture; la profundidad sigue cubierta (test 7 de `imp6-t02` e `imp9-t01` test 5) y los flujos de progreso, duplicados y `/import-review` de IMP7/IMP8 no se tocan.
- **`S56`:** exige ausencia (`battery.py:3202-3208`), estructura de carpeta (`:3210-3232`), selección 2+1 (`:3234-3243`), recursivo (`:3245-3254`), ruta manual (`:3256-3263`), envío real de 2 POST y resumen 3/2/1/0 (`:3265-3303`), limpieza y segunda apertura cancelada sin peticiones (`:3305-3318`). Gate committed: **72/72**, 0 `pageerror`, 0 HTTP 5xx.

### 4.5 Seguridad, higiene y alcance

- **Alcance exacto:** 24 archivos; producto limitado a `ImportFolderDialog.tsx`, `importFolder.ts`, `dictionaries.ts` y `styles.css`; más `docs/architecture/04-api-and-component-contract.md`, 5 tests frontend, `tests/e2e/battery.py`, reportes y evidencias. **No** se tocaron `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `backend/`, `DropZone.tsx`, manifiestos, lockfiles ni `.github`.
- **Dependencias:** 0 nuevas; sin Docker ni LLM (`G-5`/`G-7` intactos).
- **Datos/secretos:** fixtures sintéticos; 0 datos reales, tokens, hashes o rutas del host en `HEAD` ni en los entregables del Auditor. `check-hygiene = 0` sobre el contenido versionado; ver la observación de evidencia transitoria del Tester en §5.
- **Git:** 2 commits locales en `main`, sin remoto ni `git push`; `temporary/` intacto.
- **Riesgo de seguridad:** ninguno nuevo; el cambio reduce superficie de UI y no toca autenticación, RBAC, ingesta ni almacenamiento.

---

## 5. Residuales, diferidos y notas de proceso

- **Diferidos propuestos sin `G-10`:** `A02` (clave i18n preexistente), `A03` (whitespace), `A04` (título de test). `A01` se propone **`REMEDIATE`** en documentación o **`DEFER`** explícito a `P-05b`; no bloquea.
- **Sin bloqueantes:** no hay `CRITICAL`/`HIGH`/`MEDIUM`; no se declara ningún riesgo como aceptado.
- **Proceso:** el Tester escribe evidencias vivas en `IMP11/evidence/` durante esta auditoría; no forman parte del diff auditado (`54f0834..2666887`) y no alteran el dictamen. En el instante del escaneo, `check-hygiene.py` marcó **1 hallazgo transitorio** (`IMP11-T03-tester-e2e-pytest-raw.txt: host path`) en una salida cruda de pytest sin versionar que el Tester aún estaba generando; el Auditor no la tocó. **Acción para el Tester/Architect:** normalizar esa salida a `<PROJECT_ROOT>` antes de versionarla; con el contenido de `HEAD` el escaneo es 0. El Auditor no re-ejecutó Gate ni suites completas, tal como pidió el encargo; la conformidad funcional final corresponde al Tester.

---

## 6. Dictamen

**`READY_WITH_CONCERNS`** — `0 CRITICAL` / `0 HIGH` / `0 MEDIUM`.

- `IMP11-T03` cumple el requisito de Lino: el diálogo queda con un único origen de carpeta, sin restos del origen `files` en producto, i18n ni lógica, y con la regresión funcional, a11y, temas y pruebas E2E cubiertas.
- La `LOW A01` es puramente documental (sección histórica sin nota de supersesión) y puede corregirse con una línea o diferirse; no afecta al producto.
- Las `INFO A02`–`A04` son limpieza/trazabilidad y no bloquean el cierre.
- La verificación funcional independiente (`PASSED`, Gate 72/72, suites completas y teardown) queda en manos del Tester; este dictamen no la sustituye.

- Auditor (OpenCode Harness, sesión hija) · `2026-12-04`

---

## Addendum (2026-12-05) — `S67` / `D-01` (HEAD `9f06ab3`)

- **HEAD:** `9f06ab3` (`test(IMP11-T03): accept capped reextract progress in e2e`) · **Base:** `2666887` · **Producto:** `a2ed6c7` sin cambios · **Remoto/push:** 0.
- **Alcance del commit:** `tests/e2e/battery.py` (8+/1-), `IMP11-T03-e2e.md` y 23 evidencias `IMP11-T03-e2e-s67fix-*`. **0 cambios** en `frontend/`, `backend/`, `STATE.md`, `docs/sdd/`, `docs/images/`, manifiestos ni lockfiles.
- **Dictamen del addendum:** **`READY_WITH_CONCERNS`** se mantiene, con **0 CRITICAL / 0 HIGH / 0 MEDIUM**.

### A.1 Causa raíz y legitimidad del cambio

El producto define el progreso de «Re-extraer datos» como `REEXTRACT_START = 10`, `REEXTRACT_STEP = 7`, `REEXTRACT_CAP = 92` y `Math.min(REEXTRACT_CAP, current + STEP)` (`frontend/src/features/viewer/ReceiptEditor.tsx:149-152,436-438`). La escalera natural es `10, 17, …, 87`; cuando el OCR tarda, el siguiente tick se recorta a `92` (`10 + 7·12 = 94 → min(94, 92)`). Como `(92 − 10) % 7 = 5`, la aserción histórica `all((value - 10) % 7 == 0)` rechazaba un valor **correcto** del producto. Era un defecto del arnés, no del producto.

El fix (`tests/e2e/battery.py:5348-5360`) acepta `92` **o** la escalera `10 + 7k`, y añade que, si se alcanza el cap, `92` sea el último intermedio antes del `100`. No relaja ninguna garantía existente:

| Valor intermedio | ¿En rango 10–92? | Aserción histórica | Aserción nueva | ¿Aceptado? |
|---|---|---|---|---|
| `9` | No | No | No | No |
| `10, 17, …, 87` | Sí | Sí | Sí | Sí |
| `88` | Sí | No | No | No |
| `91` | Sí | No | No | No |
| `92` | Sí | **No** | **Sí** | Sí (cap real) |
| `93` | No | No | No | No |
| `94` | No | Sí | Sí | No (fuera de rango) |
| `100` | No | No | No | No (se evalúa como final, no intermedio) |

Se conservan: inicio `10` (`:5340`), monotonía (`:5341-5343`), fin `100` (`:5344`), `max=100` (`:5339`), `aria-valuenow == value`, `aria-min=0`/`aria-max=100` (`:5345-5347`), una sola barra/etiqueta/ocurrencia y texto vivo (`:5361-5369`), confirmación final y limpieza (`:5371-5375`). El cap **no se oculta**: `reached_cap = 92 in values` sigue registrándose y la nueva rama lo exige como último intermedio. La aserción no exige adyacencia entre ticks (tampoco lo hacía antes: `10 → 31 → 100` ya pasaba), por lo que el fix no amplía esa laxitud más allá de admitir el valor real del cap. Evidencia independiente: `IMP11-T03-auditor-s67-fix.txt` (tabla de verdad + secuencias reales).

### A.2 RED/GREEN y dos Gates

- **RED real:** probe focalizado sobre `HEAD 2666887`: `[10,17,24,31,38,45,52,59,66,73,80,87,92,100]` → histórica `False`, únicos fallos `[92]`; monotonía/aria/una barra/una etiqueta correctas (`IMP11-T03-e2e-s67fix-red.txt`).
- **GREEN lógico:** la aserción cap-aware acepta las 4 secuencias reales (2 con cap, 2 sin cap) → `RESULT: GREEN` (`-s67fix-green-predicate.txt`).
- **GREEN en vivo:** 6 re-extracciones; la 6.ª alcanzó `92` y pasó (`-s67fix-green-live.txt`).
- **Gate 1:** `72 passed in 390.29s`; **Gate 2:** `72 passed in 376.11s`; `S67` PASSED en ambas (`[10,…,73,100]` y `[10,…,87,100]`, sin cap por tiempo de OCR); `0 pageerror`, `0 HTTP 5xx` en ambos (`-s67fix-run1-*`, `-s67fix-run2-*`). La ruta `92` queda cubierta por el probe RED/GREEN y el GREEN lógico, no por los dos Gates (que no alcanzaron el cap).

### A.3 Higiene, alcance y dependencias

- **Alcance del commit:** vacío para `frontend/ backend/ STATE.md docs/sdd docs/images package.json pnpm-lock.yaml backend/pyproject.toml backend/uv.lock` (`IMP11-T03-auditor-s67-static.txt`). `diff --check` sin hallazgos.
- **Hygiene sobre `HEAD`:** 2104 archivos tracked, **0 findings**; `ruff backend` 0, `mypy --strict` 0 (87 archivos), `export-contracts --check` 0 drift.
- **Hallazgo transitorio del árbol:** `check-hygiene.py` sobre el working tree marca **1** `host path` en `IMP11-T03-tester-final-pytest-raw.txt`, evidencia cruda **sin versionar** del Tester (no está en `9f06ab3`). Debe normalizarse a `<PROJECT_ROOT>` antes de versionarse; no afecta al commit auditado.
- **`pnpm audit` (`D-02`):** 1 vulnerabilidad **LOW** (`minimatch` `>=11.0.6 <=11.0.9`, parche `>=11.0.10`, `GHSA-3924-r96c-gp9w`), cadena **dev** `eslint`/`typescript-eslint`; no introducida por este bloque y sin cambios de lockfile. Se registra como **pendiente de `P-05b`**, no como riesgo aceptado ni `G-10`; `uv audit` = 0.
- **Nota de proceso (INFO):** el working tree conserva una edición **sin commit** de `docs/architecture/04-api-and-component-contract.md` que añade la nota de supersesión de §11 y ajusta la redacción de `CA-03` a hora local (resuelve `A01` del reporte original). No forma parte de `9f06ab3`; el Architect debe commitearla o descartarla de forma explícita.

### A.4 Hallazgos del addendum

| ID | Severidad | Ubicación | Hallazgo | Estado |
|---|---|---|---|---|
| `S67-D02` | **LOW** | `frontend/pnpm-lock.yaml` (sin cambios); evidencia `IMP11-T03-tester-static.txt` | `pnpm audit`: `minimatch` LOW en cadena dev (`eslint`/`typescript-eslint`), parche `>=11.0.10`; DoD literal `0` no cumplido | ABIERTO · `CORROBORATED` · **pendiente `P-05b`** |
| `S67-A02` | **LOW** | `IMP11-T03-tester-final-pytest-raw.txt` (sin versionar) | Evidencia en curso con rutas de host; único motivo de que el escaneo global no sea 0 | ABIERTO · `CORROBORATED` · **REMEDIATE antes de commit** |
| `S67-I01` | INFO | `docs/architecture/04-api-and-component-contract.md` (working tree) | Edición local sin commit que resuelve `A01`/`CA-03`; fuera del HEAD auditado | ABIERTO · `CORROBORATED` |

**Detalle (7 campos, resumido):**

1. **Problema:** `S67-D02` — advisory LOW en dependencia de desarrollo; `S67-A02` — salida cruda con rutas absolutas; `S67-I01` — cambio documental local sin versionar.
2. **Ubicación:** las rutas de la tabla; `pnpm-lock.yaml` no cambia en `2666887..9f06ab3`.
3. **Causa:** advisory externo del registry; captura literal de pytest; corrección de `A01` aún no commiteada.
4. **Impacto:** nulo en producto/runtime; `S67-D02` solo tooling dev; `S67-A02` bloquearía el commit por higiene si se versiona tal cual; `S67-I01` es trazabilidad documental.
5. **Evidencia:** `IMP11-T03-tester-static.txt:40-59`; `IMP11-T03-auditor-s67-static.txt`; diff local del contrato.
6. **Remediación:** `S67-D02` → `DEFER` a `P-05b` (actualizar `minimatch` ≥11.0.10) sin `G-10`; `S67-A02` → normalizar a `<PROJECT_ROOT>` antes de commit; `S67-I01` → commitear o descartar conscientemente.
7. **Estado:** ABIERTOS.

### A.5 Dictamen del addendum

**`READY_WITH_CONCERNS` se mantiene** — `0 CRITICAL` / `0 HIGH` / `0 MEDIUM`. El fix de `S67` es legítimo, acotado al arnés, preserva todas las garantías (incluido el cap `92`) y está respaldado por RED/GREEN focalizado y dos Gates `72/72`. Los dos `LOW` son de tooling/evidencia y no de producto; ninguno se declara aceptado.

- Auditor (OpenCode Harness, sesión hija) · `2026-12-05`
