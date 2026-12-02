# IMP5-T04 — Developer: Gate E2E sin clics artificiales, `OBS-IMP4-02`, capturas y DoD

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T04` · **Riesgo:** `2`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base de la tarea:** `52a477b` · **HEAD de producto:** `ce60b87` (fix `S04`)
- **Fecha:** `2026-12-01` · **P4 = 0** · **Estado:** **DONE**
- **Datos:** 100 % sintéticos · 0 mocks / 0 `page.route` · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `temporary/` intacto · 0 `git push`.

---

## 1. Dictamen (7 campos)

1. **Dictamen:** **DONE** para `IMP5-T04`. Gate E2E **57/57 PASSED** (56 escenarios + capturas), incluidos `S04` y los 15 escenarios nuevos `S43..S55`; `OBS-IMP4-02` parametrizado; capturas renovadas; DoD completo en verde.
2. **Cobertura:** `SUFFICIENT` — 56 escenarios reales en Uvicorn + Vite, SQLite aislada, seed sintético, navegador `msedge`, **0 mocks / 0 `page.route`**, y **0 clics artificiales** en la pestaña «Imagen».
3. **Pruebas:** Gate **57/57**; backend canónico **626 passed / 3 skipped / 0 failed** e invertido **626 passed / 3 skipped / 0 failed**; frontend **38 archivos / 296 passed / 0 failed**; `tsc`, `eslint`, `pnpm build`, `ruff`, `mypy --strict`, contratos y guardia `4/4` en **0**.
4. **Residuales declarados:** ninguno bloqueante. `DEV-IMP5-T04-01` (login fallido sin mensaje) quedó **resuelto** en `ce60b87`; `AUD-IMP5-T04-01` (`cross-spawn`) quedó **remediado** con `frontend/pnpm-lock.yaml` a `7.1.2` y `pnpm audit = 0` (informe del Auditor adjunto). Re-auditar dependencias en `P-05b`.
5. **Calidad:** `check-hygiene.py = 0 findings (P4 = 0)`; contratos sincronizados y guardia SHA-256 `4/4`; `uv audit` 0/72; `pnpm audit` 0; teardown `0` listeners 8000/5173.
6. **Seguridad/Higiene:** 0 cambios en `backend/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`; 0 secretos/datos reales; `temporary/` intacto (109 entradas); 0 remotos / 0 `git push`.
7. **Cierre:** commit local en `main` con `tests/e2e/`, `docs/images/`, `frontend/pnpm-lock.yaml`, reporte/evidencias e informe del Auditor; **sin push** (`G-12`). Se detiene para validación de Lino antes de `P-05b`.

---

## 2. Resolución de `DEV-IMP5-T04-01` (`S04`)

| Campo | Contenido |
|---|---|
| **Síntoma original** | Login con credenciales incorrectas: la URL permanecía en `login`, campos vacíos y **0** mensajes `p.form-error[role=alert]`. |
| **Causa raíz** | `LoginRoute` (`frontend/src/App.tsx`) mostraba el estado de carga cuando `isLoading` era true y `AuthProvider.login()` lo activaba durante el submit; al fallar el 401, `LoginView` se remontaba vacío y perdía el `errorKey`. Regresión de `550bc3c` (`IMP5-T02`). |
| **Corrección** | `ce60b87` — `AuthProvider.login` ya no activa `isLoading` durante el submit; el gate de carga queda reservado a la resolución inicial de `auth/me`. |
| **Prueba de regresión** | `tests/frontend/imp5-t04-login-error.test.tsx` (**2/2**), enfocada en `LoginRoute` (el hueco que no cubría `LoginView` aislado). Evidencias: `IMP5-T04-dev-login-fix-{red,focused,static,suite}.txt`. |
| **Verificación E2E** | `S04` **PASSED**: `ui_error = "Usuario o contraseña incorrectos."`, `api_status = 401`; el formulario conserva el mensaje y no deja vista fantasma. |
| **Impacto** | Cerrado; sin cambios en el resto de la batería (4 corridas previas del Gate reproducían el fallo; la corrida final pasa 57/57). |

---

## 3. Resolución de `AUD-IMP5-T04-01` (`cross-spawn`)

| Verificación | Resultado |
|---|---|
| Catálogo | `GHSA-ghv9-86vm-4v8m` / `CVE-2026-137199`: afecta `>=7.0.0 <7.1.0`; parche `>=7.1.0` |
| Lockfile | `frontend/pnpm-lock.yaml`: `cross-spawn@7.1.2` en `packages` y `snapshots`; **0** apariciones de `7.0.6`; diff de **4 líneas** (`3 versiones + 1 integrity`), sin nodos nuevos |
| `pnpm why cross-spawn` | Una sola versión `7.1.2`, misma raíz `eslint@10.15.0` (dev) |
| `pnpm audit` | **No known vulnerabilities found** (exit 0) |
| `pnpm audit --prod` | **No known vulnerabilities found** |
| `pnpm install --frozen-lockfile` | **Lockfile up to date**, exit 0 |
| `pnpm exec eslint --version` | `v10.15.0` (el `require` CJS de `cross-spawn` sigue funcionando) |
| `pnpm lint` / `build` | 0 / 0; `dist/` sigue sin `cross-spawn` |
| Producto | Sin cambios en `frontend/package.json`; el paquete no está en runtime ni en el bundle |
| Dictamen del Auditor | `reports/audits/IMP5/IMP5-T04-dependency-auditor.md` (`REMEDIATE` → remediado; severidad contextual `LOW`, 0 exposición en runtime) |

Evidencia: `IMP5-T04-dev-audit.txt` y `IMP5-T04-dev-dependency-closure.txt`.

---

## 4. Cambios realizados (solo `tests/e2e/` y `docs/images/`)

### 4.1 `OBS-IMP4-02` — evidencias fuera de `IMP/` e `IMP2/`

- `tests/e2e/run_battery.py`: salida por defecto `reports/implementation/IMP5/evidence/`; `--evidence-dir` y `DOCLENZ_E2E_EVIDENCE_DIR`; `E2E_STEM = IMP5-T04-e2e`; artefactos `IMP5-T04-e2e-{results.json,results.txt,console.txt,console.json}` y `IMP5-T04-green.txt`.
- `tests/e2e/support/results.py`: `Recorder(evidence_dir, stem)` configurable y canal `page_errors` (incluido en JSON y volcado de consola).
- `tests/e2e/test_e2e_battery.py`: lee `EVIDENCE / f"{E2E_STEM}-results.json"` (mismo directorio que escribe el arnés).
- `tests/e2e/support/bootstrap_probe.py`: escribe `IMP5-T04-dev-bootstrap.{json,txt}` en `DOCLENZ_E2E_EVIDENCE_DIR` (por defecto `IMP5/evidence`), **nunca** en `IMP/evidence`.
- `git status`: **0** escrituras en `reports/implementation/IMP/` y `IMP2/`.

### 4.2 Gate E2E sin clics artificiales (`CA-08`)

- Eliminados los 4 `page.locator("button:has-text('Imagen')").first.click()` de `battery.py`.
- Nuevo helper `_wait_for_viewer_image(page)`: espera `#viewer-panel-image img` visible, `complete === true` y `naturalWidth > 0`, con `#viewer-tab-image[aria-selected=true]`, **sin interacción**.
- `S31..S34` (draft + confirmed), `S40`, `S42` y las capturas usan la auto-carga.

### 4.3 Escenarios nuevos y refuerzos

| Escenario | Criterio | Verificación real (corrida final) |
|---|---|---|
| `S43` | `A01` | Draft y confirmado: `naturalWidth = 1190`, **1** petición `preview?page=1` por documento, **0 clics** en «Imagen». |
| `S44` | `A02` | PDF 2 páginas: `?page=1` `72506` bytes SHA `938efd18…` ≠ `?page=2` `26262` bytes SHA `862150a3…`; ambas HTTP 200; «Página 2» `aria-current=page`. |
| `S45` | `A05` | Cita `page=2&chunk=0` desde búsqueda híbrida: abre «Texto OCR», «Página 2» y resalta el fragmento con token único. |
| `S46` | `A06` | `asesoría empresarial`: léxica **0**, semántica **21**, híbrida **21**, objetivo presente también en la UI (20 resultados). |
| `S47` | `A07` | Cuota real `used_bytes = 645794` (`0.6 MB`); `admin` y `user` 200, **0** 403; UI «1 MB de 2048 MB usados (0 %)»; `user` no llama a `settings/system`. |
| `S48` | `D07/D09` | Cookie `doclenz_session` `httpOnly=true`, `path=/api/v1`, `SameSite=Lax`; `localStorage` solo `doclenz.theme`; **0** cabeceras `Authorization`; `auth/me` 200 sin Bearer; F5 mantiene sesión. |
| `S49` | `M01` | «Imagen»: 1 panel, 0 `chunk-list`; «Texto OCR»: 0 panel de imagen, 1 selector único y **0** peticiones `preview` al cambiar de página. |
| `S50` | `M02` | Editar → cambiar emisor → «Cancelar»: vuelve a `SPAN` con valor persistido, 0 inputs, API sin cambios, F5 estable. |
| `S51` | `M03` | Respaldo 200: «Respaldo `<id>` creado. Integridad verificada: Sí.» + `SHA-256:`; **0** `undefined`. |
| `S52` | `M04` | 3 activas + 1 inactiva (`Inactivas: 1`); reactivar → «4 de 4 activos», sección inactiva vacía y alta deshabilitada por límite real. |
| `S53` | `M05` | `390×844`: login + Inicio + Biblioteca + Búsqueda + Evals + Configuración + Equipo + Visor → `overflow = 0`, `scrollX = 0` en las 8 vistas. |
| `S54` | `D06` | `favicon.svg` 200 `image/svg+xml`; **0** 404 de favicon. |
| `S55` | Salud | **0** `console.error` de app, **0** `pageerror`, **0** HTTP `5xx` (59 eventos de red, todos 4xx esperados). |
| `S39` | `A04` | «Volver a cargar» en fila `ok`: **POST 201 antes de DELETE 204**, anterior 404, reemplazo en `draft`, `F009-00088888` confirmado con «Guardar lote». |
| `S42` | `A03` | Lote `as_draft`: 2 ids reales ocultos en Biblioteca e Inicio antes de «Guardar lote» y visibles después (`total + 2`). |

### 4.4 Contador del lote (`B01`)

- `S16`, `S39` y `S42` aseveran `Fallidos: 2` **y** `Omitidos: 1`.
- Resumen real: `Archivos encontrados: 5 · Importados: 2 · Omitidos: 1 · Fallidos: 2`.

### 4.5 Ajustes de arnés justificados (no producto)

- `S07` se alinea con `D07/D09`: invalida la **cookie** real y comprueba que un token legado en `localStorage` no concede acceso (`auth/me` 401, sin vista fantasma).
- `S28` excluye del delta solo los `console.error` de recurso del navegador (401 esperados de `auth/me`) y mantiene **0** errores propios.
- `S36` acepta el efecto real de la re-extracción (refetch en modo lectura o edición) verificando el valor restaurado en `SPAN` o `INPUT` y la persistencia.
- `_login` y `S04` esperan el footer del shell (React montado) antes de escribir, eliminando un flake de hidratación.

---

## 5. Ejecución del Gate

```text
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
57 collected · 57 passed · 0 failed en 234.63 s
```

- **56/56 escenarios PASSED** + `test_e2e_screenshots` PASSED.
- `S04`: `api_status = 401`, `ui_error = "Usuario o contraseña incorrectos."`.
- `S55`: `console_errors = 0`, `page_errors = 0`, `http_5xx = 0`, `network_events = 59`.
- Teardown: `0` listeners en 8000/5173, workdir eliminado.
- Evidencias: `IMP5-T04-dev-e2e.txt`, `IMP5-T04-e2e-results.{json,txt}`, `IMP5-T04-e2e-console.{json,txt}`, `IMP5-T04-green.txt`.

---

## 6. Capturas (`CA-09`)

| Archivo | Dimensiones | Bytes | Imagen |
|---|---|---|---|
| `imp-05-viewer-receipt-items-light.png` | `1440×900` | `95496` | auto-cargada, `naturalWidth = 1190` |
| `imp-05-viewer-receipt-items-dark.png` | `1440×900` | `95732` | auto-cargada, `naturalWidth = 1190` |

- Solo se renovaron esas 2 capturas; las otras 14 se verificaron por existencia/legibilidad sin reescribirlas.
- Muestran la cabecera del visor, la pestaña «Imagen» activa con el PDF real y el editor limpio; la captura se toma con `window.scrollTo(0, 0)` para no heredar el desplazamiento del clic en «Editar».

---

## 7. DoD

| Control | Comando | Resultado | Evidencia |
|---|---|---|---|
| Gate E2E | `pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **57/57 passed** | `IMP5-T04-dev-e2e.txt` |
| Backend canónico | `cd backend; uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q -rs` | **626 passed, 3 skipped, 0 failed** | `IMP5-T04-dev-suite-canonical.txt` |
| Backend invertido | `cd backend; uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q -rs` | **626 passed, 3 skipped, 0 failed** | `IMP5-T04-dev-suite-inverted.txt` |
| Frontend | `cd frontend; pnpm test -- --run` | **38 archivos / 296 passed / 0 failed** | `IMP5-T04-dev-suite-frontend.txt` |
| Typecheck / lint / build | `pnpm run typecheck` / `lint` / `build` | **0 / 0 / 0** (2243 módulos) | `IMP5-T04-dev-static.txt` |
| Ruff | `cd backend; uv run ruff check .` | **All checks passed** | `IMP5-T04-dev-static-backend.txt` |
| Mypy | `cd backend; uv run mypy --strict app` | **84 archivos, 0 issues** | `IMP5-T04-dev-static-backend.txt` |
| Contratos | `export-contracts.py --check` | **0 drift** | `IMP5-T04-dev-contracts.txt` |
| Guardia SHA-256 | `pytest tests/unit/test_contract_guard.py -q` | **4/4 passed** | `IMP5-T04-dev-contracts.txt` |
| `uv audit` | `cd backend; uv audit` | **0 vulnerabilidades / 72 paquetes** | `IMP5-T04-dev-audit.txt` |
| `pnpm audit` | `cd frontend; pnpm audit` | **0 vulnerabilidades** (y `--prod` 0) | `IMP5-T04-dev-audit.txt`, `IMP5-T04-dev-dependency-closure.txt` |
| Higiene | `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP5-T04-dev-hygiene.txt` |
| Teardown | Arnés real | **0 listeners 8000/5173**, workdir eliminado | `IMP5-T04-e2e-results.txt` |
| Alcance | `git status` | `tests/e2e/`, `docs/images/`, `frontend/pnpm-lock.yaml`, reporte/evidencias/auditoría; **0** en `backend/`, `IMP/`, `IMP2/` | sesión |
| `temporary/` | `G-11` | Intacto (109 entradas) | sesión |
| Push | `G-12` | **0** | sesión |

---

## 8. Riesgos y pendientes

1. **Re-auditar dependencias en `P-05b`:** repetir `pnpm audit` y `uv audit`; el advisory queda cerrado con `cross-spawn@7.1.2`.
2. **Capturas:** las 2 del Visor quedan renovadas; si cambia el layout del visor, deben regenerarse en la fase siguiente.
3. **Sin riesgos aceptados:** no se declara `RIESGO ACEPTADO` (no existe `G-10`).
4. **Detención:** se cierra `IMP5-T04` y se detiene para validación de Lino antes de `P-05b`.

---

## 9. Evidencias

- Gate: `IMP5-T04-dev-e2e.txt` · `IMP5-T04-e2e-results.json` · `IMP5-T04-e2e-results.txt` · `IMP5-T04-e2e-console.json` · `IMP5-T04-e2e-console.txt` · `IMP5-T04-green.txt`
- S04: `IMP5-T04-dev-login-fix-{red,focused,static,suite}.txt` (commit `ce60b87`) · `IMP5-T04-dev-s04-product-defect.txt` (histórico) · `IMP5-T04-dev-s04-no-error.png` (histórico)
- Suites: `IMP5-T04-dev-suite-canonical.txt` · `IMP5-T04-dev-suite-inverted.txt` · `IMP5-T04-dev-suite-frontend.txt`
- Estáticos/contratos: `IMP5-T04-dev-static.txt` · `IMP5-T04-dev-static-backend.txt` · `IMP5-T04-dev-contracts.txt`
- Dependencias: `IMP5-T04-dev-audit.txt` · `IMP5-T04-dev-dependency-closure.txt` · `reports/audits/IMP5/IMP5-T04-dependency-auditor.md`
- Higiene/bootstrap: `IMP5-T04-dev-hygiene.txt` · `IMP5-T04-dev-bootstrap.{json,txt}`
