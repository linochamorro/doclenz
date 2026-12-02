# IMP7-T03 — Developer: Gate E2E Human-Like `S56`..`S59` y adaptación de `S39`/`S42`

- **Estado:** `DONE` (harness entregado + Loop 1: defecto de producto `CA-02` corregido + Loop 2: hallazgos `A01`/`A02`/`A05`/`A06`/`A11` del Auditor; Gate 61/61)
- **Rol:** `Developer` · **Fase:** `P-05-IMP7` · **Tarea:** `IMP7-T03` · **Riesgo:** 2
- **Base Git:** `HEAD 8240d30` (`fix(IMP7-T02): keep batch drafts unconfirmed on save and paint completed progress`) · **Fecha:** `2026-12-02`
- **Ámbito ejecutado:** solo `tests/e2e/battery.py` + reporte/evidencias. **No** se tocó `backend/`, `frontend/src/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/` ni `%TEMP%`.
- **Dependencias nuevas:** ninguna. **`git push`:** 0. **Docker:** 0. **Datos reales:** 0 (fixtures 100 % sintéticos).

---

## 1. Diseño de escenarios nuevos

### `S56` — `CA-01` modal Opción A

- Abre el diálogo desde Biblioteca con el trigger real (`Importar carpeta`) y comprueba por rol/nombre accesible los dos botones: `Seleccionar archivos` y `Seleccionar carpeta`.
- Verifica los atributos reales de los inputs: `[data-testid=import-files-input]` con `multiple` y `accept=".pdf,.png,.jpg,.jpeg,.webp"`; `[data-testid=import-folder-input]` con `multiple` + `webkitdirectory`; nota de permiso de carpeta visible.
- Asigna con `set_input_files` `[factura_pdf, boleta_png, text_txt]` y comprueba el resumen en el grupo accesible `Archivos seleccionados`: soportados **2**, ignorados **1**, sin checkbox de subcarpetas (`#import-folder-recursive`), sin error de carpeta y con límites `200 archivos · 50 MB · 512 MB`.
- Despliega `details.import-folder-manual`, confirma `#import-folder-path` y cancela sin subir: `_total` sin cambios y **0** peticiones `import-batch`/`import-folder`.

### `S57` — `CA-02` progreso real y tolerancia a fallos

- Selecciona `[factura_pdf, boleta_png, borrosa_png]` por el input múltiple y envía.
- Antes del submit instala un `MutationObserver` + muestreo de DOM + foto en `requestAnimationFrame` y `history.pushState` (solo medición; no altera la app). Registra `value`, `max`, `aria-valuenow` y el texto vivo de `[data-testid=import-progress-text]`.
- Exige secuencia monótona desde `0`, `max = 3`, muestras `Procesando X de 3 (P %)` con nombre saneado (sin rutas) y un estado final `100 %`.
- Cuenta peticiones reales `POST /api/v1/documents/import-batch`: debe haber **3**, con **máximo 1 en vuelo** (secuencial) y respuestas 200.
- Verifica el resumen agregado: `Archivos encontrados: 3`, `Importados: 2`, `Fallidos: 1` (`UNREADABLE_RECEIPT`) y limpieza con `DELETE` real de los 2 borradores para no alterar conteos.

### `S58` — `CA-03` duplicados y resolución explícita

- Prepara un confirmado con `POST /api/v1/documents` (`factura_reemplazo_pdf`, `F009-00088888`) y guarda su id.
- **Admin (contra BD):** importa el mismo archivo como borrador; verifica `Posible duplicado`, detalle (`F009-00088888`, emisor, fecha, total), 3 acciones, `Guardar lote` deshabilitado y aviso `Quedan 1 duplicados sin resolver`. Elige `Reemplazar anterior`, guarda y comprueba por API que el anterior responde 404, el nuevo queda `confirmed` y aparece en Biblioteca.
- **Intra-lote:** importa el mismo archivo dos veces en una selección; ambas filas muestran badge y referencia mutua (`También aparece en este lote`). Elige `Cargar nuevamente` en ambas, guarda y confirma 2 documentos nuevos sin borrar los anteriores.
- **RBAC UI:** login `user`; importa `factura_reemplazo_pdf` cuyo confirmado existente es de admin. `Reemplazar anterior` está deshabilitado con el motivo `Sin permiso para reemplazar…`; usa `Eliminar del lote`, comprueba que el borrador responde 404 y que el confirmado existente sigue 200.

### `S59` — `CA-04` regreso a Revisión de lote

- Importa `[a4_pdf, boleta_png]` como borradores → `/import-review`.
- `Ver completo` abre `/documents/<id>?from=import-review`; cabecera + pie muestran `Volver a Revisión de lote` (2 botones).
- Edita `#receipt-issuer_name`, pulsa `Guardar`: vuelve a `/import-review`, la API mantiene `review_status="draft"` con el emisor nuevo y la fila se reconcilia.
- Vuelve a `Ver completo`, pulsa `Eliminar` y confirma: vuelve al lote, la fila desaparece, la API responde 404 y el otro borrador sigue 200 (resto del lote intacto).
- Con el otro borrador modifica un campo y pulsa volver: aparece `alertdialog` «Cambios sin guardar»; `Seguir editando` conserva el valor y `Salir sin guardar` navega a `/import-review` sin persistir el cambio.
- Limpieza final con `DELETE` real del borrador restante y `_total` restaurado.

## 2. Adaptación de escenarios existentes (sin relajar aserciones)

- **`S39`:** las acciones de fila se localizan por contenedor semántico (`.import-review-actions`) + rol/nombre accesible (`Ver completo`, `Volver a cargar`, `Eliminar`), eliminando la ambigüedad con `Eliminar del lote`. Antes de `Guardar lote` (y después de volver de `Ver completo`) se ejecuta el helper `_resolve_duplicates_keep_both`, que recorre las filas con `[data-testid=import-duplicate-badge]`, pulsa `Cargar nuevamente` en las que no tienen decisión y espera a que desaparezca `[data-testid=import-save-blocked]` y `Guardar lote` esté habilitado. Se conservan los conteos `6/3/2/1`, el POST→DELETE de «Volver a cargar» y la verificación 404/`draft` del reemplazo.
- **`S42`:** mismas acciones exactas por contenedor y `_resolve_duplicates_keep_both` tras volver del visor, antes de `Guardar lote`. Se mantienen `Importados: 2`, `Fallidos: 2`, `Omitidos: 1`, la invisibilidad de borradores antes de guardar y la comprobación por id en Biblioteca.
- No se usa `page.route`, mocks, `force`, `nth()` posicional, clics artificiales ni aserciones de ausencia como base del veredicto.

## 3. Corridas reales

Todas contra Uvicorn (8000) + Vite (5173) reales, SQLite aislada en `tests/.tmp`, Chromium del sistema, `continue-on-failure`, 0 mocks. Evidencias en `reports/implementation/IMP7/evidence/`.

| # | Alcance | Resultado real | Evidencia |
|---|---|---|---|
| 1 | Focal `S56..S59` | 2/4 (S56 y S57 fallan por selector del arnés: base recién provisionada sin `table.receipt-table`) | — |
| 2 | Focal `S56..S59` | 4/5 nodos (S56/58/59 + S30 PASSED; S57 recoge `[0,1,2]` sin 100 %) | — |
| 3 | Focal `S56..S59` | 3/5 (S58 falla por carrera del enlace en Biblioteca; corregido con espera acotada) | — |
| 4 | Focal `S56..S59` | 4/5 (S57 sin estado final; S58/59 estables) | — |
| 5 | Focal `S56..S59` final | **4/5** (S56, S58, S59, S30 PASSED; **S57 FAILED**) | `IMP7-T03-dev-e2e-focal.txt` |
| 6 | **Gate completo** `pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **61 nodos: 60 PASSED / 1 FAILED** (S57) en 253 s | `IMP7-T03-dev-e2e-gate.txt`, `IMP7-T03-dev-e2e-results.txt` |

Conteo: `59` escenarios (`S00`..`S29`, `S31`..`S59`) + `S30` (capturas) + `test_e2e_screenshots` = **61 nodos**; `S57` es el único fallo. Los 57 nodos históricos de `P-05-IMP6` siguen pasando.

Consola/red del Gate completo (`IMP7-T03-dev-e2e-console.txt`): **0 `pageerror`**, **0 HTTP 5xx**, **0 `console.error` propios**; 67 eventos 4xx esperados (59 × 401 de sondeo sin cookie, 3 × 422 de rechazos sintéticos, 3 × 404 de reemplazo/borrado, 2 × 415). Teardown: **0 listeners** en 8000/5173, workdir eliminado y solo las 2 capturas del Visor reescritas (restauradas a `HEAD`).

## 4. Fallo de producto detectado (`CA-02`)

**`S57` no alcanza el estado final 100 % antes de navegar.** La medición real demuestra que, en el instante exacto de `history.pushState` hacia `/import-review`, el DOM todavía muestra el penúltimo tick:

```text
muestras: value 0 "Procesando 1 de 3 (0 %): factura-sunat.pdf"
          value 1 "Procesando 2 de 3 (33 %): boleta-sunat.png"
          value 2 "Procesando 3 de 3 (67 %): imagen-borrosa.png"
en navegación: { value: "2", max: "3", text: "Procesando 3 de 3 (67 %): imagen-borrosa.png" }
```

- **Causa raíz:** `frontend/src/features/library/LibraryView.tsx` (`handleImportBatch`) hace `setImportState({kind:"loading", progress:{…processed: total, currentName:""}})` y espera **un** `requestAnimationFrame`, pero React 18 agenda el commit del estado fuera de ese frame; en la misma continuación del `await` ejecuta `setImportState(success)` y `navigate("/import-review")`. Ambos estados se agrupan y el modal se desmonta, por lo que el render del 100 % nunca llega a pintarse. La prueba unitaria de `IMP7-T02` pasa porque `act()` fuerza el flush síncrono, pero no cubre el scheduling real del navegador.
- **Efecto:** el usuario nunca ve `100 %` ni `Lote procesado al 100 %`; la barra desaparece en 67 % (3 de 3 procesados) al abrir `/import-review`.
- **Evidencia:** tres corridas focalizadas consecutivas y el Gate completo reproducen el mismo resultado; la foto en `pushState` es independiente del throttling del navegador.
- **Fix sugerido (fuera del ámbito del Developer E2E):** garantizar el commit/pintado del estado final antes de navegar (p. ej. `flushSync` del progreso final + doble `rAF`, o navegar desde un `useEffect` que se dispare cuando `progress.processed === progress.total` y el texto 100 % ya esté en el DOM) y añadir una prueba de regresión real que observe el DOM en `pushState`.

**No se maquilló el escenario**: `S57` mantiene la aserción estricta y el Gate queda en 60/61 para el loop del Architect.

## 5. Problemas (7 campos obligatorios)

| ID | Problema | Impacto | Causa raíz | Evidencia | Estado | Acción / responsable |
|---|---|---|---|---|---|---|
| `DEV-IMP7-T03-01` | `S56` fallaba en base recién provisionada esperando `table.receipt-table` inexistente | Solo arnés; ningún defecto de producto | La tabla solo se renderiza con documentos confirmados; la corrida focal no ejecuta `S08/S09` | Corrida focal #1 | RESUELTO | Esperar `.drop-zone input[type=file]` (montaje real de Biblioteca) — `Developer` |
| `DEV-IMP7-T03-02` | `S58` podía leer el enlace en Biblioteca antes del refetch de React Query | Solo arnés/flakiness | Invalidate/refetch asíncrono tras `confirm-batch` | Corrida focal #3 | RESUELTO | Espera acotada del `a[href='/documents/<id>']` real — `Developer` |
| `DEV-IMP7-T03-03` | `S57`: el 100 % del progreso no se pinta antes de navegar | `CA-02` no verificable en vivo; Gate 60/61 | Commit de React posterior al `rAF` y agrupado con `success`+`navigate` | `IMP7-T03-dev-e2e-focal.txt`, `IMP7-T03-dev-e2e-gate.txt` (`value: "2"` en `pushState`) | **BLOQUEADO / PRODUCTO** | Corregir `LibraryView.handleImportBatch` y añadir regresión — `Architect` → `Designer` |
| `DEV-IMP7-T03-04` | El stem del arnés sigue siendo `IMP5-T04-e2e` | Ninguno | `E2E_STEM` histórico; el encargo permite conservarlo | Evidencias `IMP5-T04-e2e-*` + extractos `IMP7-T03-*` | INFORMATIVO | Sin cambios para no romper referencias — `Developer` |
| `DEV-IMP7-T03-05` | El observer necesita muestrear además de observar mutaciones | Ninguno | El último tick y la navegación ocurren en el mismo frame | Helper `_install_progress_observer` | CONFORME (medición) | Solo lectura del DOM; no altera la app — `Developer` |

Sin `RIESGO ACEPTADO` con ID `G-10`; no se aceptaron riesgos ni se relajaron criterios.

## 6. Archivos y evidencias

**Tocados:**
- `tests/e2e/battery.py` (helpers `S56..S59`, `_resolve_duplicates_keep_both`, observer de progreso y adaptación de `S39`/`S42`).
- `reports/implementation/IMP7/IMP7-T03-developer.md`.
- `reports/implementation/IMP7/evidence/IMP7-T03-dev-e2e-{focal,gate,results,console}.txt` (extractos normalizados, P4 = 0) + artefactos crudos del arnés `IMP5-T04-e2e-*` e `IMP5-T04-dev-bootstrap-*` de la misma corrida.

**Prohibiciones respetadas:** 0 cambios en `backend/`, `frontend/src/`, `docs/images/` (restaurado a `HEAD`), `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `%TEMP%`, `IMP/`, `IMP2/`; 0 dependencias; 0 Docker; 0 `git push`.

## 7. Checks de cierre

| Check | Comando | Resultado |
|---|---|---|
| Gate E2E completo | `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **61 nodos / 60 PASSED / 1 FAILED (S57, producto)** |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |
| Teardown | puertos 8000/5173 | **0 listeners**, 0 procesos, workdir eliminado |
| Consola / red | `IMP7-T03-dev-e2e-console.txt` | **0 pageerror · 0 HTTP 5xx · 0 console.error propios** |
| `temporary/` · `IMP/` · `IMP2/` · `docs/images/` | inspección/`git status` | intactos (`docs/images` restaurado a `HEAD`) |

**Detención:** el arnés queda entregado y reproducible; el bloqueo es de producto (`CA-02`) y requiere el loop del Architect → Designer antes de reabrir el Gate.

---

## 8. §Loop 1 — Corrección de `CA-02` (`2026-12-02`)

- **Estado:** `DONE` · **HEAD base:** `720db1d` · **Ámbito:** `frontend/src/` + prueba de regresión + evidencias. Sin cambios en `tests/e2e/`, `backend/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `%TEMP%`; 0 dependencias, 0 Docker, 0 `git push`.
- **Defecto:** `DEV-IMP7-T03-03` (`S57`: el 100 % del progreso no se commiteaba antes de navegar a `/import-review`).

### 8.1 Causa raíz confirmada

`useImportBatchSequential` emite el último tick (`processed: total`, `currentName: ""`) y resuelve `mutateAsync` en la misma cadena de microtareas. `LibraryView.handleImportBatch` fijaba el 100 % y esperaba **un** `requestAnimationFrame`, pero React 19 agrupa ese `setImportState` con `setImportState(success)` + `navigate` cuando el frame se resuelve antes de su tarea de commit (`MessageChannel`). Resultado: el modal se desmonta desde el penúltimo tick y el 100 % nunca se pinta. `S57` lo midió con `value="2" max="3"` en `history.pushState`.

### 8.2 Fix aplicado

En `frontend/src/features/library/LibraryView.tsx` (`handleImportBatch`):

1. `flushSync(() => setImportState({ kind: "loading", progress: { ...last, processed: last.total, currentName: "" } }))` para commitear el 100 % de forma síncrona.
2. Esperar **un** `requestAnimationFrame` real (con fallback si no existe) para que el frame pinte ese estado.
3. Recién entonces `sessionStorage`, `setImportState(success)` y `navigate("/import-review")`.

`flushSync` se llama únicamente en la continuación async del handler de submit (nunca en render, efecto o lifecycle); la prueba de regresión verifica que no aparece ningún `console.error` de React distinto del aviso esperado de `act`. El ref `lastBatchProgressRef`, la ruta manual (`handleImport`) y el resto del flujo quedan intactos.

### 8.3 TDD RED → GREEN

Prueba nueva: `tests/frontend/imp7-t03-progress.test.tsx`. No fuerza el commit con `act()`: simula la importación secuencial con una macrotarea real por archivo, modela el límite de frame con `requestAnimationFrame` en microtarea (el orden medido en el navegador: el frame gana a la tarea de commit) y registra con `MutationObserver` cada muestra de `[data-testid=import-progress]`. Exige que la **última** muestra anterior a `/import-review` tenga `value === max` y el texto `Lote procesado al 100 % (3 archivos).`

| Etapa | Evidencia | Resultado real |
|---|---|---|
| RED | `IMP7-T03-loop1-red.txt` | **1 failed / 1 test**: `expected '2' to be '3'` — última muestra antes de navegar `value="2"`, `max="3"` (mismo síntoma que `S57`). |
| GREEN focalizado | `IMP7-T03-loop1-green.txt` | **4 passed / 0 failed** (nueva + 3 de `imp7-t02-loop1.test.tsx`). |
| Suite frontend | `IMP7-T03-loop1-suite.txt` | **367 passed / 0 failed en 44 archivos**. |
| Typecheck · lint · build | `IMP7-T03-loop1-static.txt` | `tsc --noEmit` 0 · `eslint src` 0 · `vite build` 0. |

### 8.4 Gate E2E completo

`DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP7/evidence uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`

| Métrica | Resultado |
|---|---|
| Nodos | **61** (59 escenarios `S00..S29`/`S31..S59` + `S30` + `test_e2e_screenshots`) |
| PASSED | **61** |
| FAILED / ERROR | **0** |
| Duración | 256,73 s |
| `S57` | **PASSED** — «progreso real 0→100 % por archivo, 3 POST secuenciales y fallo intermedio sin abortar» |
| `S56` / `S58` / `S59` | **PASSED** |
| `S39` / `S42` | **PASSED** (sin regresión) |

**Consola / red:** **0 `pageerror`**, **0 HTTP 5xx** y **0 `console.error` propios**. Solo 4xx esperados (401 de sondeo sin cookie, 415/422 de rechazos sintéticos y 404 de reemplazo/borrado). Evidencia: `IMP7-T03-loop1-e2e.txt` + artefactos del arnés.

### 8.5 Teardown e higiene

- **0 listeners** en 8000/5173 tras el Gate; workdir temporal eliminado por el arnés.
- `docs/images/imp-05-viewer-receipt-items-{light,dark}.png` y los 4 archivos rastreados `IMP5-T04-e2e-*` reescritos por el arnés fueron **restaurados a `HEAD`**; el extracto propio queda en `IMP7-T03-loop1-e2e.txt`.
- `temporary/`, `IMP/`, `IMP2/` intactos; `STATE.md` sin tocar por este loop.
- `check-hygiene.py` → **0 findings (P4 = 0)** (`IMP7-T03-loop1-hygiene.txt`).

### 8.6 Problemas del loop

| ID | Problema | Impacto | Causa raíz | Evidencia | Estado | Acción / responsable |
|---|---|---|---|---|---|---|
| `DEV-IMP7-T03-03` | `S57`: el 100 % no se pintaba antes de navegar | `CA-02` no verificable en vivo; Gate 60/61 | Commit de React posterior al `rAF` y agrupado con `success` + `navigate` | RED `expected '2' to be '3'`; GREEN 4/4; Gate 61/61 | **RESUELTO** | `flushSync` + frame real en `LibraryView` — `Developer` |
| `DEV-IMP7-T03-06` | La prueba de `IMP7-T02` no cubría el scheduling real | El E2E falló con la suite en verde | `act()` forzaba el flush síncrono | `imp7-t03-progress.test.tsx` (MutationObserver, sin `act` de flush) | **RESUELTO** | Regresión permanente — `Developer` |

Sin `RIESGO ACEPTADO` con ID `G-10`; no se relajó ninguna aserción de `tests/e2e/`.

### 8.7 Archivos y evidencias del Loop 1

- **Producto:** `frontend/src/features/library/LibraryView.tsx`.
- **Prueba:** `tests/frontend/imp7-t03-progress.test.tsx` (nueva).
- **Reporte:** `reports/implementation/IMP7/IMP7-T03-developer.md` (§8).
- **Evidencias:** `IMP7-T03-loop1-{red,green,suite,static,e2e,hygiene}.txt` (rutas normalizadas a `<PROJECT_ROOT>`, sin secretos ni datos reales).
- **Commit local:** `fix(IMP7-T03): flush completed batch progress before navigating` (sin push).

---

## 9. §Loop 2 — Hallazgos MEDIUM/LOW del Auditor independiente (`2026-12-02`)

- **Estado:** `DONE` · **HEAD base:** `4faa4b8` · **Ámbito:** `backend/app/modules/ingestion/routes.py`, `frontend/src/features/library/ImportReviewView.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, pruebas backend/frontend y el ajuste justificado de `tests/e2e/battery.py` (S58).
- **Sin tocar:** `docs/images/` (restaurado a `HEAD`), `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `%TEMP%`, `IMP/`, `IMP2/`; 0 dependencias, 0 Docker, 0 `git push`, 0 datos reales. No se modificó el reporte del Auditor.

### 9.1 `A01` (MEDIUM) — `replace_pairs` revalida que sea un duplicado real

`_validated_replace_targets` calcula `normalize_receipt_key(...)` del borrador nuevo y del confirmado a borrar y exige **ambas no nulas e iguales**. La comprobación ocurre antes de cualquier mutación: si difieren se responde `422 INVALID_REPLACE_PAIR` y ni se confirma ni se borra nada. El orden conserva el `403 FORBIDDEN` de RBAC para un confirmado ajeno.

Pruebas nuevas (`tests/integration/ingestion/test_confirm_batch_replace.py`):

- par con tupla distinta → `422`, ambos documentos conservan estado y `Receipt`;
- TOCTOU (la tupla del confirmado cambia entre la consulta y el guardado) → `422` sin efectos.

### 9.2 `A11` (LOW) — target incluido en `document_ids`

El mismo validador rechaza con `422 INVALID_REPLACE_PAIR` si `replace_document_id` figura también en `document_ids`, en vez de reportarlo en `ignored_ids` y borrarlo después. Prueba de integración nueva.

### 9.3 `A02` (MEDIUM) — dos filas contra el mismo confirmado

`ImportReviewView` deriva `reservedReplaceTargets` a partir de las decisiones `replace` vigentes. Al elegir «Reemplazar anterior» en una fila, cualquier otra fila que apunte al mismo `replace_document_id` queda deshabilitada con el motivo `taken`; si ya tenía decisión, se limpia. `DuplicateResolution` recibe `replaceReason: "permission" | "taken" | "batchOnly" | null`, y `handleSaveBatch` deduplica objetivos como defensa final: nunca se envían dos pares al mismo confirmado.

Si el guardado devuelve `ApiError.code === "INVALID_REPLACE_PAIR"`, se muestra la clave nueva `view.importReview.error.invalidReplacePair` con instrucción accionable, no el mensaje genérico.

### 9.4 `A05` (LOW) — motivo correcto para duplicados solo intra-lote

«Reemplazar anterior» deshabilitado distingue tres causas: `permission` (hay confirmado sin `can_replace`, conserva «Sin permiso…»), `batchOnly` («Reemplazar anterior solo aplica a comprobantes ya existentes en la biblioteca») y `taken` (otra fila ya reserva ese confirmado). Claves ES/EN completas.

### 9.5 `A06` (LOW) — pluralización ES

`saveBlocked` se sustituye por `saveBlockedOne` («Queda 1 duplicado sin resolver») y `saveBlockedOther` («Quedan {count} duplicados sin resolver»); la vista elige según `count === 1`. EN mantiene singular/plural correctos.

### 9.6 TDD RED → GREEN

| Etapa | Evidencia | Resultado real |
|---|---|---|
| RED backend | `IMP7-T03-loop2-red.txt` | **3 failed / 7 passed**: par cruzado y target en `document_ids` devolvían `200` |
| RED frontend | `IMP7-T03-loop2-red.txt` | **5 failed / 1 passed** en `imp7-t03-replace-guard.test.tsx` (sin motivos, sin reserva, sin singular, error genérico, claves ausentes) |
| GREEN backend | `IMP7-T03-loop2-green.txt` | **10 passed / 0 failed** |
| GREEN frontend | `IMP7-T03-loop2-green.txt` | **20 passed / 0 failed** (6 nuevas + 14 de `imp7-t02-ui`) |

### 9.7 Suites, estáticos y contratos

| Check | Evidencia | Resultado |
|---|---|---|
| Backend canónico (`unit/integration/evals`) | `IMP7-T03-loop2-suite.txt` | **693 passed / 3 skipped / 0 failed** |
| Backend invertido (`evals/integration/unit`) | `IMP7-T03-loop2-suite.txt` | **693 passed / 3 skipped / 0 failed** |
| Frontend completo | `IMP7-T03-loop2-suite.txt` | **373 passed / 45 archivos / 0 failed** |
| `ruff` · `mypy --strict app` | `IMP7-T03-loop2-static.txt` | 0 · 0 (87 archivos) |
| Contratos `--check` · guardia | `IMP7-T03-loop2-static.txt` | 0 drift · 4/4 |
| `typecheck` · `lint` · `build` | `IMP7-T03-loop2-static.txt` | 0 · 0 · 0 |

No cambió el contrato OpenAPI: `INVALID_REPLACE_PAIR` ya existía y los cambios son de validación, mensajes e i18n.

### 9.8 Gate E2E completo

`DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP7/evidence uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`

| Métrica | Resultado |
|---|---|
| Nodos | **61** |
| PASSED | **61** |
| FAILED / ERROR | **0** |
| `pageerror` | **0** |
| HTTP 5xx | **0** (68 eventos de red, todos 4xx esperados) |
| `S58` | **PASSED** con la guarda nueva |
| Teardown | **0 listeners** en 8000/5173; workdir eliminado |

**Ajuste justificado en `tests/e2e/battery.py` (`S58`):** con `A06` el aviso de un único duplicado pasa a singular; la aserción ahora exige exactamente `1 duplicado sin resolver` en vez de la subcadena plural. No se relajó ninguna aserción ni se ocultó comportamiento.

### 9.9 Archivos del Loop 2

- **Producto:** `backend/app/modules/ingestion/routes.py`, `frontend/src/features/library/ImportReviewView.tsx`, `frontend/src/shared/i18n/dictionaries.ts`.
- **Pruebas:** `tests/integration/ingestion/test_confirm_batch_replace.py` (3 nuevas), `tests/frontend/imp7-t03-replace-guard.test.tsx` (nuevo, 6 casos), `tests/frontend/imp7-t02-ui.test.tsx` (singular + claves), `tests/e2e/battery.py` (aserción S58).
- **Evidencias:** `IMP7-T03-loop2-{red,green,suite,static,e2e,hygiene}.txt`.
- **Commit local:** `fix(IMP7-T03): validate replace targets as real duplicates and prevent conflicting replacements` (sin push).

---

## 10. Residuales diferidos a `P-05b` (sin `G-10`)

Los siguientes hallazgos **no se corrigen en este loop** y quedan **diferidos a `P-05b`**; no se declaran aceptados ni cubiertos por `G-10`:

| ID | Residual | Estado |
|---|---|---|
| `IMP7-T03-A03` | `GET`/`PATCH` de `/documents/{id}` no verifican propiedad del borrador (preexistente, fuera del diff de IMP7). Requiere decisión de producto: borradores privados (`403`) o compartidos documentados. | **Diferido a `P-05b`** |
| `IMP7-T03-A04` | `check-duplicates` fail-open en el primer montaje: si la consulta falla, «Guardar lote» se habilita sin foto válida. Requiere estado de error explícito con reintento. | **Diferido a `P-05b`** |
| `IMP7-T03-A07` | Borrado físico del reemplazado *best-effort* silencioso: un fallo deja un archivo huérfano sin registro. Se mantiene el diseño de no revertir la confirmación; falta barrido/registro. | **Diferido a `P-05b`** (rótulo corregido en `IMP7-T01-developer.md` §7) |
| `IMP7-T03-A08` | Borrador huérfano si se pierde la respuesta de red tras persistir; falta reconciliación/barrido por antigüedad o idempotencia por hash. | **Diferido a `P-05b`** |
| `IMP7-T03-A09` | Instrumentación del arnés E2E (`rAF`/`pushState`, `setInterval`): es medición, no ocultamiento; limpiar intervalo/restaurar wrappers si se reutiliza. | **Diferido (documentado)** |
| `IMP7-T03-A10` | `trim()` SQL (solo espacios) vs `.strip()` Python: falso negativo exótico con tabuladores/saltos editados; normalizar al escribir o validar sin `trim` SQL. | **Diferido a `P-05b`** |
| `IMP7-T03-A11` | Target incluido en `document_ids`: **corregido en este loop** (§9.2); sin residual funcional. | **Resuelto** |

Sin `RIESGO ACEPTADO` con ID `G-10`; sin `git push`.
