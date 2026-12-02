# IMP8-T02 — Verificación independiente del Tester (`P-05-IMP8`: accesos reales, progreso vivo, campos completos y modal de carpeta)

- **Rol:** `Tester` independiente (sesión hija separada; sin suplantación ni edición de producto).
- **Tarea:** `IMP8-T02` · **Bloque:** `P-05-IMP8` · **Riesgo:** `2`.
- **HEAD verificado:** `7cd333a` — `fix(IMP8-T02): name OCR phase, guard upload timers and serialize home actions`.
- **Fecha:** `2026-12-02` · **Idioma:** español (tú) · **Datos:** 100 % sintéticos · **P4 = 0**.
- **Dictamen:** **`CONFORME / PASSED`** (CA-01..CA-04 en vivo, 0 bloqueantes, 0 regresiones).

---

## 1. Independencia, alcance y método

Verificación contra los criterios aprobados de
`docs/sdd/packages/P-05-IMP8-ux-polish-shortcuts-editor.md`, no contra la interpretación de los
implementadores. Se leyeron `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, el paquete,
`reports/implementation/IMP8/IMP8-T01-{developer,designer}.md`, `IMP8-T02-developer.md`,
`IMP8-T01-task.md`, `IMP8-T02-task.md` y `reports/audits/IMP8/IMP8-T02-auditor.md`.

**No se editó** producto (`backend/`, `frontend/`), `tests/` permanentes, contratos, `STATE.md`,
`docs/sdd`, `docs/images` ni reportes de otros roles. Los scripts y salidas crudas viven solo en
`temporary/imp8-t02-tester/`; este reporte y los extractos normalizados son los únicos artefactos
permanentes añadidos por el Tester.

**Método de la verificación en vivo (propio, no el arnés del Developer):**

- Script propio `temporary/imp8-t02-tester/live_ca.py` sobre **Uvicorn + Vite reales** y
  **SQLite aislada** en `tests/.tmp` creada por `tests/e2e/support/runtime.py`; se reutilizan
  únicamente el arranque real, las fixtures sintéticas y `ApiClient`, **no** las funciones de
  escenario del arnés.
- Navegador real `msedge` headless vía Playwright CLI; **0 `page.route`/`context.route`, 0 mocks,
  0 overrides de red, 0 credenciales demo**.
- Instrumentación de solo lectura: `MutationObserver`/`setInterval` de 20 ms para el progreso y un
  wrapper de `history.pushState` que fotografía el DOM antes de delegar en la navegación SPA.
  La secuencialidad del lote se mide con eventos `request`/`response` reales y concurrencia en vuelo.
- La corrida final terminó **4/4 PASSED**. Las iteraciones previas corrigieron solo mi arnés y mi
  fixture (una imagen escaneada de prueba que el backend rechazó con `422`; una clave de medición y
  una expectativa sobre el botón con 0 filas), **no** defectos de producto.

---

## 2. Criterios de aceptación (evidencia real)

### 2.1 `CA-01` — Accesos rápidos reales en Inicio · **PASSED**

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| `Subir comprobante` abre el **file chooser nativo** desde el gesto de clic | PASSED | `IMP8-T02-tester-live-ca.txt` (`CA-01`) |
| `accept=".pdf,.png,.jpg,.jpeg,.webp"` y un solo archivo (sin `multiple`) | PASSED | `IMP8-T02-tester-live-results.json` |
| Al elegir una imagen se muestra progreso vivo en Inicio y se navega a `/documents/<id>` | PASSED | `CA-01`, `upload.navigated_to` |
| La API real confirma `review_status=draft` y OCR `B002-00000077`; banner de borrador visible | PASSED | `CA-01` |
| **Exclusión mutua:** durante la subida, «Subir comprobante» e «Importar carpeta» quedan `disabled` | PASSED | `upload_parallel_guard` |
| `Importar carpeta` abre el **mismo modal sin navegar** desde Inicio | PASSED | `import.opened_without_navigation=true` |
| Resumen previo real: carpeta + `Archivos soportados: 1` + `Archivos ignorados: 1` | PASSED | `import.summary` |
| El lote llega a `/import-review` con 1 borrador importado y progreso `0 → 1/1` antes de navegar | PASSED | `import.reached_import_review=true`, `import.progress` |
| **Duplicados desde Inicio:** badge, 3 decisiones y «Eliminar del lote» funcionan; el confirmado se conserva | PASSED | `import.duplicate_from_home` |
| Con el modal abierto, «Subir comprobante» está deshabilitado; al cerrar se rehabilita | PASSED | `mutual_exclusion` |
| `Buscar` navega a `/search?focus=query` y `document.activeElement.id === "search-query"` | PASSED | `search` |

**Evidencia visual:** `IMP8-T02-tester-live-ca.txt` (extracto normalizado) y
`IMP8-T02-tester-live-results.json` (detalle completo). No se usó ninguna aserción de ausencia como
sustituto de efecto real: cada acceso produjo subida, importación, duplicado o foco verificables.

### 2.2 `CA-02` — Progreso individual vivo, una sola etiqueta · **PASSED**

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| `<progress>` con `value`, `max=100`, `aria-valuenow==value`, `aria-valuemin=0`, `aria-valuemax=100` | PASSED | `IMP8-T02-tester-live-ca.txt` (`CA-02`) |
| `aria-label="Progreso de subida"` en el `progressbar` | PASSED | `CA-02` |
| 17 muestras monótonas desde `0` hasta `100`; fases `uploading`, `processing` y `completed` observadas | PASSED | `progress.values` |
| `uploading` dentro de `0..35` (`0`); `processing` dentro de `35..92` (`35,38,40,43,45,48,50,53,55,58,60,63,65,68,70`) | PASSED | `uploading_values`, `processing_values` |
| La fase `processing` muestra **nombre saneado + porcentaje** y ninguna ruta (`/` o `\`) | PASSED | `CA-02` |
| **Una sola etiqueta viva:** `statusCount=1`, `progressCount=1`, `textOccurrences=1` en cada muestra | PASSED | `nav` + muestras |
| `100/completed` pintado antes de navegar (`Completado: … (100 %)`) | PASSED | `progress.nav` |
| La respuesta real `POST /api/v1/documents` es `201` y la foto `100/completed` ocurre en la navegación posterior | PASSED | `post_status=201`, `completed_after_response=true` |
| Animación/pulso CSS de `processing` presente (regla `upload-progress-processing` + `@keyframes`) | PASSED | `pulse_rule=true` |
| Nombre de archivo mostrado sin rutas del host | PASSED | muestras de `processing` |
| **«Fast path»**: no se activó en esta corrida (hubo avance real `38..70`); el caso rápido no marca 100 antes del servidor | PASSED (residual `A04`) | `IMP8-T02-tester-ca02-processing.png` |

**Nota de fidelidad:** la captura `IMP8-T02-tester-ca02-processing.png` se tomó mientras el medidor
tenía la clase `upload-progress-processing`. La consulta de animación sobre el pseudo-elemento
`::-webkit-progress-value` devolvió `none` en Chromium (no expone ese pseudo-elemento por
`getComputedStyle`), por lo que la evidencia del pulso es la regla CSS real + la clase aplicada,
sin fingir una animación que el navegador no reporta.

**Evaluación del «fast path»:** si el OCR termina antes del primer tick de 220 ms, el usuario ve
`0 → 35 → 100` y la fase `processing` queda solo en su valor inicial. Es **correcto**: el 100 se
pinta únicamente con la respuesta del servidor (`POST 201`), no hay progreso engañoso y la etiqueta
sigue siendo única. La limitación es de observabilidad del avance intermedio, no de comportamiento;
queda registrada como residual `A04` para `P-05b`.

### 2.3 `CA-03` — Campos largos completos en edición y lectura · **PASSED**

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| `textarea#receipt-issuer_address` y `#receipt-customer_address` con `rows=2` en edición | PASSED | `IMP8-T02-tester-live-ca.txt` (`CA-03`) |
| `#item-description-0` es `textarea` con `rows=2` | PASSED | `CA-03` |
| `customer_name` en `.field-full`; `issuer_name` en `.field-two-thirds` (ancho amplio) | PASSED | `edit_widths` |
| `.field-full` ocupa la fila: `ratio=1`, huecos laterales `0` en edición | PASSED | `edit_widths` |
| Textos > 150 caracteres persistidos por la UI (`Guardar`) y confirmados por la API real | PASSED | `read_metrics` |
| Tras F5, lectura íntegra: `232`, `185` y `158` caracteres; `5`, `3` y `3` líneas | PASSED | `read_metrics` |
| Direcciones con `white-space: pre-wrap` y `overflow-wrap: anywhere`; `scrollWidth <= clientWidth` | PASSED | `read_metrics` |
| Descripción de ítem íntegra en lectura (`readonly-value-multiline`) | PASSED | `CA-03` |
| **0 overflow horizontal** en `1440×900` Claro ES, `1440×900` Oscuro EN, `360×800` Claro EN y `360×800` Oscuro ES | PASSED | `overflow` |
| Etiquetas ES/EN reales (`Dirección del emisor` / `Issuer address`) | PASSED | `CA-03` |

Capturas: `IMP8-T02-tester-ca03-1440-light-es.png` y `IMP8-T02-tester-ca03-360-dark-es.png`.

### 2.4 `CA-04` — Modal «Importar carpeta» exclusivo para carpetas · **PASSED**

| Comprobación real | Resultado | Evidencia |
|---|---|---|
| Sin botón «Seleccionar archivos» ni `[data-testid=import-files-input]` en el modal | PASSED | `IMP8-T02-tester-live-ca.txt` (`CA-04`) |
| Solo `Seleccionar carpeta` con `<input webkitdirectory multiple>` | PASSED | `modal` |
| Nota de confirmación local del navegador | PASSED | `modal.permission_note=true` |
| Checkbox «Incluir subcarpetas (recursivo)» | PASSED | `modal.recursive_checkbox=true` |
| Resumen de carpeta + soportados/ignorados | PASSED | `modal` + `CA-01` |
| Límites visibles `200` / `50 MB` / `512 MB` | PASSED | `modal.limits` |
| Ruta manual plegable desplegable y escribible | PASSED | `modal.manual_path=true` |
| Progreso real por archivo `0 → 1 → 2/2` (`Lote procesado al 100 % (2 archivos).`) antes de navegar | PASSED | `import_flow.values`, `nav` |
| 2 `POST /api/v1/documents/import-batch` secuenciales (`max_in_flight=1`) | PASSED | `import_flow.posts`, `max_in_flight` |
| `/import-review` con 2 filas; «Ver completo» y «Volver a Revisión de lote» conservan el lote | PASSED | `import_flow.returned_to_import_review=true` |
| Duplicado: badge «Posible duplicado», 3 decisiones y «Guardar lote» bloqueado | PASSED | `duplicates` |
| «Eliminar del lote» borra el borrador (404) y deja el aviso de lote vacío, sin tocar el confirmado | PASSED | `duplicates.removed_from_batch=true` |
| `replace_pairs`: «Reemplazar anterior» + «Guardar lote» deja el confirmado previo en 404 y el nuevo `confirmed` `F009-00088888` visible en Biblioteca | PASSED | `duplicates.replace_pairs=true` |

---

## 3. Consola, red y errores

**Script en vivo:** `console.error` de aplicación **0**, `pageerror` **0**, HTTP **5xx 0**. 4xx:
`401` del sondeo `GET /api/v1/auth/me` antes del login y `404` de miniaturas
(`preview?thumbnail=true`) de borradores no disponibles; esperados y documentados.

**Gate E2E:** 74 eventos de red, todos 4xx esperados — `401` (65, sondeos de sesión/login
negativo), `404` (4, previsualizaciones/recursos ausentes controlados), `415` (2, extensiones no
admitidas) y `422` (3, comprobantes rechazados por el dominio). **0 HTTP 5xx, 0 `pageerror`**; los
74 eventos de consola son `Failed to load resource` de esas 4xx, ninguno de código de aplicación.
Evidencia: `IMP8-T02-tester-e2e-console.{txt,json}`.

No se usaron aserciones de ausencia como PASSED: todos los CA se validaron por efecto real
(documento creado, draft/confirmado, textos persistidos, foco, filas, reemplazo y borrado).

---

## 4. Gate E2E Human-Like (regresión completa)

Comando ejecutado:

```
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP8/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP8-T02-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Comprobación | Resultado real |
|---|---|
| Nodos | **64 passed / 0 failed** en `4:43` (`283.45 s`) |
| Escenarios del grabador | **63/63** (62 escenarios + `S30`) + 16 capturas |
| `S56`–`S59` (modal solo-carpeta, progreso, duplicados, regreso) | **4/4 PASSED** |
| `S60` (accesos de Inicio) | **PASSED** |
| `S61` (progreso individual) | **PASSED**; muestras `0, 35, 38, 40, 43, 100`; `fast_processing_without_tick=false` |
| `S62` (campos largos y overflow) | **PASSED**; `overflow=0` en las 4 combinaciones |
| `pageerror` / HTTP 5xx | **0 / 0** |
| `docs/images/` | Restaurado a `HEAD`; `git status --porcelain docs/images` vacío |

Evidencias: `IMP8-T02-tester-e2e-{results.json,results.txt,console.txt,console.json,green.txt}` y
`IMP8-T02-tester-gate-run.txt`.

---

## 5. Regresión, estáticos, contratos y auditorías

| Comprobación | Comando | Resultado real |
|---|---|---|
| Backend canónico | `uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` (desde `backend/`) | **693 passed, 3 skipped, 0 failed** (`5:11`) |
| Backend invertido | `uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` | **693 passed, 3 skipped, 0 failed** (`5:06`) |
| Frontend | `pnpm --dir frontend test -- --run` | **50 archivos / 404 tests passed / 0 failed** |
| Typecheck | `pnpm --dir frontend typecheck` | **0 errores** |
| Lint | `pnpm --dir frontend lint` | **0 errores** |
| Build | `pnpm --dir frontend build` | **OK** (2247 módulos; aviso preexistente de chunk > 500 kB) |
| Ruff | `uv run ruff check .` (desde `backend/`) | **All checks passed** |
| Mypy | `uv run mypy --strict app` | **0 issues, 87 archivos** |
| Contratos | `export-contracts.py --check` | **0 drift** (`Contratos sincronizados y hashes válidos`) |
| Guardia de contrato | `pytest tests/unit/test_contract_guard.py -q` | **4 passed** |
| `operationId` | inspección del OpenAPI | **35 operaciones, 35 únicas, 0 duplicados** |
| `uv audit` | desde `backend/` | **0 vulnerabilidades** (74 paquetes) |
| `pnpm audit` | `pnpm --dir frontend audit --audit-level=low` | **No known vulnerabilities found** |

Evidencia consolidada: `IMP8-T02-tester-suites.txt`.

---

## 6. Higiene, teardown, alcance y separación de activos

- **`check-hygiene.py`:** **0 findings (P4 = 0)** antes de escribir evidencias y **0** después.
  Extractos normalizados a `<PROJECT_ROOT>`; sin rutas de host, `/@fs/` ni secretos.
- **Teardown:** `port 8000: 0 listeners`, `port 5173: 0 listeners`; workdir aislado eliminado;
  sin procesos propios residuales.
- **`temporary/`:** intacto salvo `temporary/imp8-t02-tester/` (scripts efímeros y salidas).
  Hashes de 2704 archivos de `reports/implementation/{IMP,IMP2..IMP7}` y del resto de `temporary/`
  **idénticos** antes y después (`HASHES_IDENTICAL`).
- **`IMP/` + `IMP2/`:** intactos (incluidos en la comparación de hashes).
- **`docs/images/`:** restaurado a `HEAD`; sin cambios en el índice de trabajo.
- **Git:** HEAD `7cd333a`; **sin remoto y sin `git push`** (`git remote -v` vacío, `## main`).
- **`STATE.md`:** aparece modificado en el árbol por el trabajo del Architect, **no por el Tester**;
  `docs/sdd/tasks.md` sin cambios.

**Alcance de los cuatro commits del bloque (`git show --stat`):**

| Commit | Archivos |
|---|---|
| `562f2d1` | `frontend/src/features/*`, `frontend/src/shared/ui/paint.ts`, `tests/frontend`, `reports/implementation/IMP8` |
| `7990908` | `frontend/src/features/*`, `frontend/src/shared/*`, `frontend/src/styles.css`, `tests/frontend`, `docs/architecture/04-api-and-component-contract.md`, `reports/implementation/IMP8` |
| `6a9ce3f` | `tests/e2e/*`, `tests/frontend`, `reports/implementation/IMP8` |
| `7cd333a` | `frontend/src/features/*`, `frontend/src/shared/*`, `tests/e2e`, `tests/frontend`, `reports/implementation/IMP8` |

- Sin `backend/`, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md` en ninguno de los cuatro commits.
- **Nota de alcance:** `frontend/src/styles.css` no está en la lista resumida
  `frontend/src/{features,shared}`, pero **`CA-03` del paquete lo autoriza expresamente**
  («`ReceiptEditor.tsx` y `styles.css`»). No es un cambio lateral.
- **Nota de evidencia:** `6a9ce3f` añade `IMP5-T04-dev-bootstrap.{json,txt}` dentro de
  `reports/implementation/IMP8/evidence/` por reutilización del nombre del escenario; no toca
  `reports/implementation/IMP5/` (verificado por hashes).

---

## 7. Hallazgos, residuales y observaciones

**Fallas registradas: 0.** No hay ningún defecto bloqueante ni no bloqueante atribuible a
`IMP8-T02`; por tanto no se aplica la matriz de 7 campos de falla. Observaciones no bloqueantes:

| ID | Severidad | Observación | Tratamiento |
|---|---|---|---|
| `OBS-IMP8-T02-01` | INFO | «Fast path» del OCR (< 220 ms): el avance `35→92` puede no ser observable; en mi corrida sí lo fue (`38..70`) y en el Gate también (`38,40,43`). El 100 solo se pinta con la respuesta del servidor. | Residual `A04` del Auditor; diferido a `P-05b`, sin `G-10`. |
| `OBS-IMP8-T02-02` | INFO | El flake preexistente `A05` de `imp-t02-auth-ux` test 14 no se reprodujo: la suite completa dio **404/404** en esta corrida. | Diferido a `P-05b`; se registra el resultado real. |
| `OBS-IMP8-T02-03` | INFO | La sección de ruta manual se verificó como presente, desplegable y escribible; no se ejecutó una importación por ruta manual porque el origen único de `CA-04` es la carpeta y ese camino ya está cubierto por la regresión del Gate. | Sin acción en `IMP8-T02`. |
| `OBS-IMP8-T02-04` | INFO | La guía de validación de Lino de `P-05-IMP7` sigue mencionando «Seleccionar archivos» (retirado por `CA-04`). | Se resuelve al publicar la guía de `P-05-IMP8` en el cierre documental (`I05`); no se edita el reporte histórico. |

No se declara `RIESGO ACEPTADO` ni se requiere `G-10`.

---

## 8. Dictamen

**`CONFORME / PASSED`.**

- **CA-01:** PASSED — subida real desde Inicio con selector nativo, `as_draft`, progreso y visor;
  importación de carpeta sin navegar con resumen, progreso, duplicados y `/import-review`; búsqueda
  con foco real; acciones mutuamente excluyentes.
- **CA-02:** PASSED — una sola etiqueta viva, fases `0–35 / 35–92 / 100`, nombre saneado y
  porcentaje en `processing`, accesibilidad completa, pulso CSS y 100 solo tras la respuesta real.
- **CA-03:** PASSED — edición multilínea, campos de fila completa, textos > 150 caracteres
  persistidos y releídos íntegros, 0 overflow en 1440×900 y 360×800, Claro/Oscuro, ES/EN.
- **CA-04:** PASSED — modal exclusivo de carpeta con nota, recursivo, resumen, límites, progreso
  real secuencial, ruta manual, duplicados, `replace_pairs`, «Eliminar del lote» y regreso a
  `/import-review`.
- **Regresión:** Gate E2E **64/64**; backend **693+693**; frontend **404/404**; estáticos,
  contratos, guardia, `operationId`, auditorías e higiene en verde; teardown 0 listeners; sin push.

**Evidencias permanentes:** `IMP8-T02-tester-live-ca.txt`, `IMP8-T02-tester-live-results.json`,
`IMP8-T02-tester-ca02-processing.png`, `IMP8-T02-tester-ca03-1440-light-es.png`,
`IMP8-T02-tester-ca03-360-dark-es.png`, `IMP8-T02-tester-gate-run.txt`,
`IMP8-T02-tester-e2e-*`, `IMP8-T02-tester-suites.txt` y
`IMP8-T02-tester-hygiene-teardown.txt`.

- Tester (OpenCode Harness, sesión hija independiente) · `2026-12-02`
