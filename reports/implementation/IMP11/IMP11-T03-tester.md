# IMP11-T03 — Tester (verificación independiente) — `CONFORME / PASSED`

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T03` · **Rol:** `tester` (sesión hija independiente) · **Fecha:** `2026-12-05`
- **HEAD verificado:** `9f06ab3` (producto `a2ed6c7`, sin cambios desde `2666887`) · **Base:** `54f0834` · `main` local, **sin remoto ni push**
- **Alcance:** diálogo «Importar carpeta» con origen único de carpeta (`/library` y acceso rápido de Inicio).
- **Dictamen:** **`CONFORME / PASSED`**. Los cuatro criterios de producto `CA-01`..`CA-04` pasan en vivo; `D-01` quedó **resuelto** en `9f06ab3` y el Gate final certifica **72/72** (0 pageerror, 0 HTTP 5xx, `S56/S64/S65/S67/S68/S69/S70` verdes). `D-02` (LOW de `minimatch` en tooling de desarrollo) queda como **pendiente explícito de `P-05b`** y no bloquea el bloque (sin `CRITICAL`/`HIGH`). Ver §10.

---

## 1. Método

| Elemento | Detalle |
|---|---|
| Navegador | `msedge` headless real vía Playwright |
| Servidores | Uvicorn `8000` + Vite `5173` reales (`start_environment` del arnés) |
| Persistencia | SQLite aislada en el workdir temporal del arnés (sin tocar `data/`) |
| Datos | fixtures 100 % sintéticas del arnés + carpeta sintética 2 soportados + 1 ignorado |
| Mocks | `0` (`0 page.route`, `0 context.route`, `0 force`, `0 overrides`) |
| Red | `0` pageerror · `0` HTTP 5xx (401/404/415/422 esperados) |
| Limpieza | borradores importados y subida individual eliminados por API; total vuelve a `0` |
| Script | `temporary/imp11-t03-tester/live_verify.py` (solo escribe en `temporary/` y en evidencias) |

Ejecución: **7/7 checks PASSED** en `30.05 s`, sin pageerror ni 5xx. Evidencia:
`IMP11-T03-tester-live.txt`, `IMP11-T03-tester-live-results.json` y capturas
`IMP11-T03-tester-{library-light,dialog-light,dialog-dark,dialog-en,dialog-360-light,dialog-360-dark,individual-upload}.png`.

---

## 2. Criterios verificados (en vivo)

### `CA-01` — Origen único de carpeta en `/library` y en Inicio

| Comprobación | Resultado real | Estado |
|---|---|---|
| Botones «Seleccionar carpeta» dentro del diálogo | **1** (visible) | PASSED |
| Botón «Seleccionar archivos» | **0** | PASSED |
| `[data-testid="import-files-input"]` / `#import-files-hint` | **0 / 0** (en el diálogo y en la vista) | PASSED |
| Textos «Seleccionar archivos», «Evita la confirmación del navegador», «comprobantes sueltos» | **0** apariciones | PASSED |
| Inputs `type=file` dentro del diálogo | **1**, `multiple`, `webkitdirectory`, sin `accept` | PASSED |
| Nota de confirmación local y `aria-describedby` | `#import-folder-hint` existe y dice «El navegador pedirá confirmación local para acceder a la carpeta.» | PASSED |
| Límites mostrados | 200 archivos · 50 MB · 512 MB · **5 niveles de subcarpetas** | PASSED |
| Descripción del modal | «Importa una carpeta local del equipo con sus comprobantes.» (sin archivos sueltos) | PASSED |
| Acceso rápido de Inicio | abre el mismo diálogo y **no navega** (`/`); Cancelar lo cierra | PASSED |
| DropZone de carga individual | sigue fuera del modal (`1` input propio) | PASSED |

Evidencia: `IMP11-T03-tester-library-light.png`, `IMP11-T03-tester-dialog-light.png` y el detalle en `IMP11-T03-tester-live-results.json` (`CA-01/*`).

### `CA-02` — Selección real de carpeta, recursivo, límites, ruta manual, envío y cancelación

| Comprobación | Resultado real | Estado |
|---|---|---|
| Carpeta sintética 2 soportados + 1 ignorado | `Carpeta: imp11-t03-tester-flat-…` · `Archivos soportados: 2` · `Archivos ignorados: 1` · `0` alertas | PASSED |
| Checkbox de subcarpetas | `type=checkbox`, toggle real **off → on → off** (2 soportados estable) | PASSED |
| Recursivo con jerarquía real | carpeta con `sub/factura-valida.pdf`: off = **1 soportado / 2 ignorados**, on = **2 / 1**, off de nuevo = **1 / 2** | PASSED |
| Ruta manual | `<details>` desplegable, `#import-folder-path` `type=text`, vacío, con hint asociado | PASSED |
| Envío real de la carpeta | **2 POST** `POST /api/v1/documents/import-batch` (ninguno a `import-folder`) | PASSED |
| `/import-review` | **3 encontrados / 2 importados / 1 omitido / 0 fallidos** | PASSED |
| Lote persistido | `total_found=3`, `imported=2`, `skipped=[UNSUPPORTED_EXTENSION]`, `failed=[]` | PASSED |
| Filas | `factura-valida.pdf` y `boleta-valida.png` «Cargado correctamente»; `nota.txt` «Omitido» | PASSED |
| Limpieza | 2 borradores eliminados; total vuelve al valor inicial (`0`) | PASSED |
| Segunda apertura + Cancelar | diálogo se cierra, **0 peticiones nuevas**, total sin cambios | PASSED |

Evidencia: `IMP11-T03-tester-live-results.json` (`CA-02/*`), `IMP11-T03-tester-dialog-360-light.png` / `-360-dark.png`.

### `CA-03` — Carga individual intacta (fuera del modal)

| Comprobación | Resultado real | Estado |
|---|---|---|
| Subida por la DropZone de `/library` | `POST /api/v1/documents` → `201` y navegación a `/documents/{id}` | PASSED |
| Documento real | `GET /api/v1/documents/{id}` → `200`; visor montado | PASSED |
| Limpieza | `DELETE` → `204`; total de documentos sin cambios | PASSED |

### `CA-04` — A11y, i18n, temas y responsive

| Comprobación | Resultado real | Estado |
|---|---|---|
| Foco inicial | `document.activeElement` = botón «Seleccionar carpeta» | PASSED |
| `aria-describedby` | `import-folder-hint` existe, es visible y describe la confirmación local | PASSED |
| Semántica del diálogo | `role=dialog`, `aria-modal=true`, `aria-labelledby`/`aria-describedby` resuelven a nodos existentes | PASSED |
| Español | copy nuevo completo; sin claves retiradas visibles | PASSED |
| English | `Select folder` único, `Select files` 0, nota «local confirmation», límites con `5 subfolder levels` | PASSED |
| 1440×900 Claro/Oscuro | `overflow = 0` en ambos temas | PASSED |
| 360×800 Claro/Oscuro | `overflow = 0` en documento y diálogo (`326/326`) | PASSED |
| Gradientes | 0 (tokens semánticos; diff de CSS solo retira `.import-origin-option`) | PASSED |

Evidencias: capturas `IMP11-T03-tester-dialog-en.png`, `-dialog-light.png`, `-dialog-dark.png`, `-360-light.png`, `-360-dark.png`; detalle de overflows en `IMP11-T03-tester-live-results.json`.

### Estáticos de producto

- `frontend/src` no contiene `import-files`, `selectFiles`, `filesHint`, `labelFiles`, `summarizeBatchSelection`, «Seleccionar archivos» ni «Evita la confirmación» (**0 coincidencias**).
- El commit de producto toca solo 4 archivos: `ImportFolderDialog.tsx`, `importFolder.ts`, `dictionaries.ts`, `styles.css`.
- TDD del Designer verificado: RED **10 failed / 52 passed (62)** en 5 archivos y GREEN **497/497** (`IMP11-T03-designer-red.txt` / `-green.txt`, preexistentes y revisados).

---

## 3. Gate E2E Human-Like (`72` nodos)

Comando reproducido tal cual:

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP11/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP11-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Corrida | Resultado pytest | Escenarios | pageerror | HTTP 5xx | Duración | Evidencia |
|---|---|---|---|---|---|---|
| 1 | **71 passed / 1 failed** | `S67` FAILED | 0 | 0 | `399.79 s` | `IMP11-T03-tester-e2e-run1-{results,console,pytest}.*` |
| 2 | **72 passed / 0 failed** | 71/71 + capturas | 0 | 0 | `377.41 s` | `IMP11-T03-tester-e2e-run2-{results,console,pytest,green}.*` |
| 3 | **71 passed / 1 failed** | `S67` FAILED | 0 | 0 | `373.64 s` | `IMP11-T03-tester-e2e-{results,console,pytest}.*` y `-run3-*` |
| **4 (final, `9f06ab3`)** | **72 passed / 0 failed** | 71/71 + capturas | 0 | 0 | `392.23 s` | `IMP11-T03-tester-final-{results,console,pytest,green,summary}.*` |

- `S56` (IMP11-T03: origen único de carpeta) **PASSED en las cuatro corridas**.
- `S64`, `S65`, `S68`, `S69`, `S70` y `S30` **PASSED en las cuatro corridas**; `S67` verde en la corrida final tras el fix `D-01`.
- Teardown de cada corrida: `port 8000: 0 listeners`, `port 5173: 0 listeners`, `workdir removed: yes`; solo se reescriben las 2 capturas del Visor y `docs/images/` se restauró con `git checkout -- docs/images`.
- Las corridas 1 y 3 fallaron `S67` por la aserción inválida `D-01` (arnés, no producto); el defecto y su resolución se detallan en §6 y §10.

---

## 4. Suites de regresión

| Suite | Comando | Resultado |
|---|---|---|
| Backend canónico | `tests/unit tests/integration tests/evals` | **726 passed, 3 skipped, 0 failed** (`351.32 s`) |
| Backend invertido | `tests/evals tests/integration tests/unit` | **726 passed, 3 skipped, 0 failed** (`346.93 s`) |
| Frontend completo | `pnpm test` | **60 archivos / 497/497 passed** (`60.25 s`) |
| Frontend enfocado | 5 archivos de `IMP11-T03` | **5 archivos / 62/62 passed** (`8.51 s`) |

Aritmética: frontend `497` (60 archivos) incluye las `62` pruebas enfocadas de `imp6-t02-ui`, `imp7-t02-ui`, `imp8-t01-import-dialog`, `imp8-t01-home-ui` e `imp9-t01-import-origins`; backend `726 + 3 skipped` (los 3 skipped son preexistentes). Evidencias: `IMP11-T03-tester-backend-{canonical,inverted}.txt`, `IMP11-T03-tester-frontend-suite.txt`.

---

## 5. Estáticos, contratos y auditorías

| Comprobación | Resultado |
|---|---|
| `pnpm typecheck` | **0 errores** |
| `pnpm lint` | **0 errores** |
| `pnpm build` | **0 errores** (solo aviso preexistente de chunk > 500 kB) |
| `uv run ruff check .` | **All checks passed** |
| `uv run mypy --strict app` | **0 issues en 87 archivos** |
| `export-contracts.py --check` | **0 drift** («Contratos sincronizados y hashes válidos») |
| `tests/unit/test_contract_guard.py` | **4/4 passed** |
| `operationId` del OpenAPI | **36 operaciones / 36 únicas** (0 duplicados) |
| `uv audit` | **0 vulnerabilidades** en 74 paquetes |
| `pnpm audit` | **1 vulnerabilidad LOW** (`minimatch` GHSA-3924-r96c-gp9w, cadena dev `eslint`/`typescript-eslint`; parche `>= 11.0.10`) |

Evidencia: `IMP11-T03-tester-static.txt`. La desviación de `pnpm audit` se detalla como `D-02`.

---

## 6. Defectos y desviaciones

### `D-01` — Aserción inválida de `S67` en el Gate E2E · **RESUELTO** en `9f06ab3` (era BLOQUEANTE)

| Campo | Detalle |
|---|---|
| **ID** | `D-01` (arnés E2E, no producto) |
| **Requisito afectado** | Gate E2E `72/72` del DoD de `IMP11-T03` |
| **Evidencia / reproducción** | Corridas 1 y 3: `tests/e2e/test_e2e_battery.py::test_e2e_scenario[S67]` FAILED con `values = [10, 17, 24, 31, 38, 45, 52, 59, 66, 73, 80, 87, 92, 100]`. Traceback en `battery.py:5352`. Reproducción aislada en `IMP11-T03-tester-reextract-probe.*`: 2 de 3 re-extracciones reales alcanzan `92` y la aserción módulo devuelve `False`; el producto mantiene secuencia monótona, `aria` coherente, una barra, una etiqueta y `100` final. |
| **Causa raíz** | `battery.py:5352` exigía `(value - 10) % 7 == 0` para los valores intermedios, pero el propio escenario declara `92` como tope (`reached_cap = 92 in values`, `10 + 7k` no incluye `92`). Cuando el OCR tardaba ≥ ~2,8 s la barra alcanzaba `92` y la aserción válida es `value == 92 or (value - 10) % 7 == 0`. |
| **Efecto** | El Gate quedaba rojo de forma dependiente del tiempo (2/3 corridas), aunque el producto funcionaba. Bloqueaba la certificación `72/72` del DoD. |
| **Origen** | Preexistente: la aserción se introdujo en `4b40c52` (`IMP10-T02`) y **no fue modificada** por `54f0834..2666887`; la corrida comprometida de `IMP11-T03` pasó porque no alcanzó el tope (`[10…87, 100]`, `reached_cap_92=false`). |
| **Fix / estado** | **Resuelto en `9f06ab3`** solo en `tests/e2e/battery.py`: el intermedio debe ser `92` **o** `(value - 10) % 7 == 0`; se añade `if reached_cap: assert values[-2] == 92`. Se conservan inicio `10`, fin `100`, `max=100`, monotonía, `aria`, una barra/etiqueta y confirmación final. Gate final **72/72**. Detalle en §10. |

### `D-02` — `pnpm audit` con 1 vulnerabilidad LOW · **PENDIENTE EXPLÍCITO DE `P-05b`** (no bloquea)

| Campo | Detalle |
|---|---|
| **ID** | `D-02` |
| **Requisito afectado** | `pnpm audit = 0` del DoD |
| **Evidencia / reproducción** | `pnpm audit` → `1 vulnerabilities found · Severity: 1 low`; paquete `minimatch`, versiones `>=11.0.6 <=11.0.9`, parche `>=11.0.10`, `GHSA-3924-r96c-gp9w`. Reconfirmado en la re-verificación final. |
| **Causa raíz** | Advisory externo en dependencia de desarrollo transitiva (`eslint > @eslint/config-array > minimatch` y `typescript-eslint`); `frontend/package.json` y `pnpm-lock.yaml` **no cambian** en `54f0834..9f06ab3`. |
| **Efecto** | El DoD literal (`0`) no se cumple; riesgo real **LOW** y limitado a tooling de desarrollo (no runtime ni producto). |
| **Origen** | Externo (datos del registry), no introducido por `IMP11-T03`. Sin autorización de dependencias para parchear. |
| **Fix / estado** | **Pendiente explícito de `P-05b`**, severidad **LOW**, alcance **dev**: actualizar `eslint`/`minimatch` a `>= 11.0.10` o registrar decisión formal (`G-10`). No hay `CRITICAL`/`HIGH`; el Tester no toca dependencias. |

### Observaciones no bloqueantes

- **`O-01`:** `run_battery.py` no elimina un `-green.txt` anterior cuando una corrida posterior falla; en esta sesión se renombró la evidencia a `IMP11-T03-tester-e2e-run2-green.txt` para no dejar un GREEN ambiguo junto a la corrida final fallida.
- **`O-02`:** quedan directorios `tests/.tmp/e2e-*` del `2026-12-02` (preexistentes, ajenos a esta tarea y ya anotados para limpieza en `P-05b`).
- **`O-03`:** el árbol de trabajo contiene un cambio sin commit en `docs/architecture/04-api-and-component-contract.md` (§11 marcada como superada) con `mtime` `23:30`, junto al reporte del Auditor; **no lo produjo el Tester** y no se revirtió para no pisar trabajo ajeno.

---

## 7. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| Higiene | **`check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)`** tras cada escritura de evidencia |
| Teardown | **0 listeners** en `8000` y `5173`; 0 procesos Uvicorn/Vite; workdir temporal eliminado |
| `docs/images/` | restaurado (`git checkout -- docs/images`); 0 modificaciones al cierre |
| `temporary/` | intacto (solo se escribió en `temporary/imp11-t03-tester/`) |
| `reports/implementation/IMP/` y `IMP2/` | 0 cambios (`git status` limpio) |
| Alcance `54f0834..2666887` | **24 archivos**: 4 de producto frontend, 6 de tests (`tests/frontend/*` + `tests/e2e/battery.py`), 1 de docs de arquitectura, 13 de reportes/evidencias/paquete |
| Delta `2666887..9f06ab3` | **25 archivos**: solo `tests/e2e/battery.py` (fix `D-01`) + reportes/evidencias; **0 cambios de producto** (`frontend`/`backend`) |
| Alcance acumulado `54f0834..9f06ab3` | **47 archivos**, 0 backend, 0 `STATE.md`, 0 `docs/sdd`, 0 `docs/images` |
| Backend / `STATE.md` / `docs/sdd` / `docs/images` en el commit | **0 archivos** |
| Dependencias | 0 cambios en `package.json`/`pnpm-lock.yaml`/`uv.lock` |
| Push | **0** (`main` sin remoto) |

Evidencias: `IMP11-T03-tester-scope.txt`, `IMP11-T03-tester-teardown.txt`, `IMP11-T03-tester-hygiene.txt` y, para la re-verificación, `IMP11-T03-tester-final-{scope,teardown,hygiene}.txt`.

---

## 8. Evidencias del Tester

Todas en `reports/implementation/IMP11/evidence/`:

- `IMP11-T03-tester-live.txt` / `-live-results.json` — 7/7 checks en vivo.
- `IMP11-T03-tester-reextract-probe.json` / `.txt` — reproducción aislada del cap `92`.
- `IMP11-T03-tester-e2e-results.json`, `-console.json`, `-pytest.txt` — corrida 3 (histórica, con `S67`).
- `IMP11-T03-tester-e2e-run1-*`, `-run2-*` (incluye `-green.txt`), `-run3-*` — las tres corridas iniciales.
- `IMP11-T03-tester-e2e-summary.txt` — tabla y causa raíz de `S67`.
- **Re-verificación final:** `IMP11-T03-tester-final-{results,console,pytest,green,summary,pytest,scope,teardown,hygiene}.*` y `IMP11-T03-tester-final-s67-predicate.txt`.
- `IMP11-T03-tester-backend-{canonical,inverted}.txt`, `-frontend-suite.txt`, `-static.txt`.
- `IMP11-T03-tester-scope.txt`, `-teardown.txt`, `-hygiene.txt`.
- Capturas: `IMP11-T03-tester-{library-light,dialog-light,dialog-dark,dialog-en,dialog-360-light,dialog-360-dark,individual-upload}.png`.

---

## 9. Dictamen

**`CONFORME / PASSED`** para `IMP11-T03` (HEAD `9f06ab3`, producto `a2ed6c7` sin cambios).

- **Producto y criterios:** `CA-01`, `CA-02`, `CA-03` y `CA-04` **PASSED** con evidencia en vivo; no se detecta defecto funcional, de a11y, de i18n, de temas ni de responsive en el diálogo de carpeta ni en la carga individual.
- **Gate E2E:** **72/72 PASSED**, 0 pageerror, 0 HTTP 5xx; `S56`, `S64`, `S65`, `S67`, `S68`, `S69` y `S70` verdes. `D-01` queda resuelto y verificado (§10).
- **`D-02`:** `pnpm audit` mantiene 1 LOW de `minimatch` en cadena dev de ESLint. Se registra como **pendiente explícito de `P-05b`** (LOW, dev, sin `CRITICAL`/`HIGH`, sin autorización para parchear). No impide el `CONFORME / PASSED` del bloque, pero **no se declara riesgo aceptado** ni se cierra como resuelto.
- **Sin bloques abiertos de producto.** El bloque puede cerrarse; `D-02` viaja a `P-05b`.

---

## 10. Re-verificación final (`9f06ab3`)

### 10.1 Diff `2666887..9f06ab3` (solo arnés, sin producto)

- **Archivos:** 25 → `tests/e2e/battery.py` + 24 de reportes/evidencias del cierre.
- **Producto:** `git diff 2666887..9f06ab3 -- frontend backend` → **0 archivos**.
- **Único cambio funcional en `S67`:**

```python
assert all(
    value == 92 or (value - 10) % 7 == 0 for value in intermediate
), values
reached_cap = 92 in values
if reached_cap:
    # El cap es el último intermedio antes del 100 final.
    assert values[-2] == 92, values
```

- Se conserva `assert all(10 <= value <= 92 ...)`, inicio `10`, fin `100`, `max=100`, monotonía, `aria-valuenow/min/max`, una barra, una etiqueta viva y confirmación final. **No se debilitó:** solo se acepta el cap `92` que el propio escenario declara.

### 10.2 Matriz del predicado (`IMP11-T03-tester-final-s67-predicate.txt`)

10/10 casos OK. Acepta `[10…87, 92]` y `[10…80, 100]`; rechaza `91`, `94`, paso `6`, inicio `11`, fin `97`, orden no monótono y cap fuera de la penúltima posición. La corrida antigua (`old=False`) con cap habría fallado; la nueva (`new=True`) pasa.

### 10.3 Gate final

| Aspecto | Resultado |
|---|---|
| Comando | `DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP11/evidence` · `STEM=IMP11-T03-tester-final` |
| pytest | **72 passed / 0 failed / 0 skipped** (`392.23 s`) |
| Escenarios | **71/71 PASSED** + `S30` + `test_e2e_screenshots` |
| Nodos exigidos | `S56=PASSED`, `S64=PASSED`, `S65=PASSED`, `S67=PASSED`, `S68=PASSED`, `S69=PASSED`, `S70=PASSED` |
| `S67` | `values=[10, 17, 24, 31, 38, 45, 52, 59, 66, 73, 80, 100]`, `reached_cap_92=false` (OCR rápido en esta corrida) |
| Consola/red | `0` pageerror · `0` HTTP 5xx |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |

La corrida final no alcanzó el cap `92`; el camino del cap queda cubierto por la matriz del predicado y por la reproducción aislada previa (`IMP11-T03-tester-reextract-probe.*`), con producto idéntico sin cambios.

### 10.4 Suites reutilizadas (producto idéntico)

`git diff 2666887..9f06ab3 -- frontend backend` es vacío, por lo que se reutilizan las corridas ya verificadas sobre el mismo producto `a2ed6c7`:

- Backend canónico **726 passed + 3 skipped**; invertido **726 + 3 skipped**.
- Frontend **60 archivos / 497/497**; enfocado `IMP11-T03` **62/62**.
- `ruff`, `mypy --strict` (87), `typecheck`, `lint`, `build` en **0**; contratos **0 drift**, guardia **4/4**, `operationId` **36/36**; `uv audit` **0**.
- Evidencias: `IMP11-T03-tester-backend-{canonical,inverted}.txt`, `-frontend-suite.txt`, `-static.txt`.

### 10.5 Higiene, teardown y alcance final

| Comprobación | Resultado |
|---|---|
| Higiene | **0 findings (P4 = 0)** (`IMP11-T03-tester-final-hygiene.txt`) |
| Teardown | **0 listeners** en 8000/5173; workdir eliminado; 0 procesos Uvicorn/Vite |
| `docs/images/` | restaurado; 0 modificaciones |
| `temporary/` | solo scratch propio `temporary/imp11-t03-tester/`; sin cambios ajenos |
| `IMP/` e `IMP2/` | 0 cambios |
| Delta `2666887..9f06ab3` | solo `tests/e2e/battery.py` + reportes/evidencias; **0 producto** |
| Acumulado `54f0834..9f06ab3` | 47 archivos; 0 backend, 0 `STATE.md`, 0 `docs/sdd`, 0 `docs/images` |
| Push | **0** |

Evidencias: `IMP11-T03-tester-final-{scope,teardown,hygiene,summary}.*`.

### 10.6 `D-02` en la decisión final

- **Estado:** **pendiente explícito de `P-05b`**; severidad **LOW**; alcance **dev** (`eslint`/`typescript-eslint` → `minimatch`), advisory `GHSA-3924-r96c-gp9w`, parche `>= 11.0.10`.
- **No es riesgo aceptado:** no hay `G-10`; se documenta para que `P-05b` lo resuelva o formalice.
- **¿Permite `CONFORME / PASSED` del bloque?** **Sí:** no hay `CRITICAL`/`HIGH`, no afecta runtime ni producto, no fue introducido por `IMP11-T03`, y los cambios de dependencias están fuera de la autorización de esta tarea. Queda como deuda trazada, no como bloqueo.

**Dictamen final del bloque: `CONFORME / PASSED`.**
