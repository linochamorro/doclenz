# IMP5-T04 — Tester independiente: verificación final (CA-08 / CA-09 / CA-10)

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T04` · **Riesgo:** `2`
- **Rol:** `Tester` independiente (sesión hija separada, OpenCode Harness) — sin editar producto, `tests/`, contratos, `STATE.md`, `docs/sdd` ni `docs/images`.
- **HEAD verificado:** `019f3bb` (`019f3bbc55957bee0cef5e3a637f1235b474a27d`, rama `main`, 0 remotos)
- **Base del encargo:** `IMP5-T04-task.md` (base `52a477b`) · fix de producto previo `ce60b87` (`S04`)
- **Fecha:** `2026-12-01` · **P4 = 0** · 100 % datos sintéticos · 0 Docker · 0 LLM reales · 0 `%TEMP%` · 0 push
- **Evidencias:** `reports/implementation/IMP5/evidence/IMP5-T04-tester-*`

---

## 1. Dictamen (7 campos)

1. **Dictamen:** **CONFORME / PASSED**. `CA-08 = PASSED`, `CA-09 = PASSED`, `CA-10 = PASSED`. Sin fallos bloqueantes ni observaciones que impidan el cierre de la tarea.
2. **Cobertura:** `SUFFICIENT` — Gate E2E Human-Like real sobre Uvicorn + Vite y SQLite aislada, **56 escenarios + 1 verificación de capturas = 57 nodos**, `continue-on-failure`, 0 `page.route`/`context.route`, 0 mocks, 0 overrides, 0 credenciales demo. Cubre `A01..A07`, `M01..M05`, `D06`, `D07/D09`, `S04` y salud global.
3. **Pruebas:** Gate **57/57 PASSED / 0 FAILED** (`227.51 s`); backend canónico **626 passed / 3 skipped / 0 failed** e invertido **626 passed / 3 skipped / 0 failed**; frontend **38 archivos / 296 passed / 0 failed**; `typecheck`, `lint`, `build`, `ruff`, `mypy --strict`, contratos y guardia `4/4` en 0.
4. **Residuales declarados:** ninguno bloqueante. `AUD-IMP5-T04-01` (`cross-spawn`) remediado con `7.1.2` y `pnpm audit = 0` (informe del Auditor incluido). Se recomienda re-auditar dependencias en `P-05b`. No se declara `RIESGO ACEPTADO` (no existe `G-10`).
5. **Calidad:** `check-hygiene.py = 0 findings (P4 = 0)` tras cada evidencia; contratos sincronizados y guardia SHA-256 `4/4`; `uv audit` 0/72 y `pnpm audit` 0 (`--prod` 0); `cross-spawn@7.1.2` con una sola versión resuelta y 0 rastro en `dist/`.
6. **Seguridad/Higiene:** 0 cambios en `backend/` ni `frontend/src/` dentro de `019f3bb`; 0 escrituras y 0 cambios de hash en `IMP/`/`IMP2/`; 0 secretos ni datos reales; `temporary/` intacto (111 entradas base presentes); 0 remotos y 0 push.
7. **Cierre:** verificación independiente reproducida desde HEAD `019f3bb`; teardown `0` listeners en 8000/5173, `0` procesos propios, workdir E2E eliminado. Se puede cerrar `IMP5-T04` y pasar la validación de Lino antes de `P-05b`.

---

## 2. Alcance del commit `019f3bb`

| Comprobación | Resultado |
|---|---|
| `git show --stat HEAD` | 31 archivos: `tests/e2e/` (6), `docs/images/` (2 PNG), `frontend/pnpm-lock.yaml` (1), informes y evidencias de `reports/` (22) |
| Cambios en `backend/` o `frontend/src/` en `019f3bb` | **0** (el fix de `S04` es `ce60b87`, previo) |
| Cambios en `reports/implementation/IMP/` o `IMP2/` | **0** |
| Cambios en `STATE.md` / `docs/sdd/` | **0** en el commit |
| `docs/images` en el commit | Solo `imp-05-viewer-receipt-items-{light,dark}.png`; las otras 14 del set de 16 y las 14 heredadas `01-..07-` no se tocaron |
| Remoto / push | 0 remotos configurados; rama `main` en `019f3bb`; **0 push** (`G-12`) |
| `git status` final | Solo evidencias `IMP5-T04-tester-*` sin versionar (generadas por este rol); árbol de producto limpio |

Evidencia: `IMP5-T04-tester-scope.txt`.

---

## 3. `OBS-IMP4-02` — evidencias fuera de `IMP/` e `IMP2/`

| Comprobación | Resultado |
|---|---|
| `run_battery.py` | `DEFAULT_EVIDENCE = reports/implementation/IMP5/evidence`; sobreescribible con `--evidence-dir` y `DOCLENZ_E2E_EVIDENCE_DIR`; `E2E_STEM = IMP5-T04-e2e` |
| `test_e2e_battery.py` | Lee `EVIDENCE / "IMP5-T04-e2e-results.json"` del mismo módulo (`run_battery`), por lo que escritura y lectura coinciden |
| `support/results.py` | `Recorder(evidence_dir, stem)` configurable; normaliza rutas de host a `<PROJECT_ROOT>`/`<HOST_PATH>` |
| `support/bootstrap_probe.py` | Escribe `IMP5-T04-dev-bootstrap.{json,txt}` en `DOCLENZ_E2E_EVIDENCE_DIR` (default `IMP5/evidence`) |
| Escrituras en `IMP/evidence` e `IMP2/evidence` durante la corrida | **0** — 73 archivos con SHA-256 idéntico antes y después (47 en `IMP/`, 26 en `IMP2/`) |

Evidencia: `IMP5-T04-tester-scope.txt` (hashes base/final) y `IMP5-T04-tester-e2e-results.json` (`teardown` + conteos).

---

## 4. CA-08 — Gate E2E Human-Like real sin clics artificiales

### 4.1 Resultado de la corrida independiente

```text
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
57 collected · 57 passed · 0 failed · 227.51 s
```

- Aritmética verificada: **55 escenarios de `battery.py` (`S00`–`S29` + `S31`–`S55`) + `S30` (capturas) = 56 nodos** + `test_e2e_screenshots` = **57**.
- `continue-on-failure`: cada escenario se ejecuta aunque otro falle; la corrida no abortó ningún paso independiente.
- 0 muletas: sin `page.route`, `context.route`, mocks, overrides de rate-limit ni credenciales demo (cuentas reales del `seed` aislado).

### 4.2 Cero clics artificiales en «Imagen»

- `battery.py` conserva **0 clics** en `button:has-text('Imagen')` (solo una aserción de existencia `.count() >= 1` en `S43`, sin interacción).
- La única pulsación de pestaña es `#viewer-tab-image.click()` en **`S49` (M01)**, después de verificar el modo «Texto OCR», para comprobar que los paneles siguen separados. No se usa para revelar la imagen en `A01`, `S31..S34`, `S40`, `S42` ni en las capturas.
- Nuevo helper `_wait_for_viewer_image()`: espera `#viewer-panel-image img` visible, `complete === true`, `naturalWidth > 0` y `#viewer-tab-image[aria-selected=true]` **sin interacción**.

### 4.3 Cobertura por criterio (efecto real, no aserción de ausencia)

| Criterio | Escenario | Verificación observada en la corrida |
|---|---|---|
| `A01` auto-carga | `S43` | Borrador y confirmado con `naturalWidth = 1190`, **1** petición `preview?page=1` por documento y `clicks_on_image_tab = 0` |
| `A02` multipágina | `S44` | `page_count = 2`; `?page=1` 72506 bytes SHA `938efd18…` ≠ `?page=2` 26262 bytes SHA `862150a3…`; ambas 200; «Página 2» con `aria-current=page` |
| `A03` lote `as_draft` | `S42` | 2 ids del lote ocultos en Biblioteca e Inicio antes de «Guardar lote»; visibles después y `total + 2` |
| `A04` «Volver a cargar» | `S39` | POST **201** antes de DELETE **204**, anterior **404**, reemplazo `F009-00088888` confirmado con «Guardar lote» |
| `A05` cita verificable | `S45` | `?page=2&chunk=0`: abre «Texto OCR», «Página 2» y resalta el token único (`highlight_contains_token = true`) |
| `A06` híbrida con embeddings | `S46` | `asesoría empresarial`: léxica **0**, semántica **21**, híbrida **21**, objetivo presente en API y en la UI (20 resultados) |
| `A07` cuota real sin 403 | `S47` | `used_bytes = 645794` (0.6 MB) para `admin` y `user`; ambos 200, **0** 403; UI «1 MB de 2048 MB usados (0 %)»; `user` no llama a `settings/system` |
| `D07/D09` cookie única | `S48` | `doclenz_session` `httpOnly=true`, `path=/api/v1`, `SameSite=Lax`; `localStorage` solo `doclenz.theme`; **0** cabeceras `Authorization`; `auth/me` 200 sin Bearer; sesión sobrevive a F5 |
| `M01` pestañas | `S49` | «Imagen»: 1 panel, 0 `chunk-list`; «Texto OCR»: 0 panel de imagen, 1 selector único y **0** peticiones `preview` al cambiar de página |
| `M02` Cancelar | `S50` | Revertido a `SPAN` con valor persistido, 0 inputs, API sin cambios, estable tras F5 |
| `M03` respaldo | `S51` | «Respaldo `<id>` creado. Integridad verificada: Sí.» + `SHA-256:`; **0** `undefined` |
| `M04` equipo | `S52` | 3 activas + 1 inactiva (`Inactivas: 1`); reactivación → «4 de 4 activos», sección inactiva vacía y alta deshabilitada por límite real |
| `M05` móvil | `S53` | `390×844` en login, Inicio, Biblioteca, Búsqueda, Evals, Configuración, Equipo y Visor: `overflow = 0` y `scrollX = 0` en las 8 vistas |
| `D06` favicon | `S54` | `favicon.svg` 200 `image/svg+xml`; **0** 404 de favicon |
| Salud global | `S55` | **0** `console.error` de app, **0** `pageerror`, **0** HTTP `5xx` (59 eventos de red, todos 4xx esperados) |
| Contador del lote | `S16`, `S39`, `S42` | `Fallidos: 2` **y** `Omitidos: 1` en el resumen real |

Evidencia: `IMP5-T04-tester-e2e.txt`, `IMP5-T04-tester-e2e-results.{json,txt}`, `IMP5-T04-tester-e2e-console.{json,txt}`.

---

## 5. CA-09 — Capturas del Visor

| Archivo | Dimensiones | Bytes | Estado | Imagen |
|---|---|---|---|---|
| `imp-05-viewer-receipt-items-light.png` | `1440×900` | `95496` | `captured` | Auto-cargada, `naturalWidth = 1190`, pestaña «Imagen» activa |
| `imp-05-viewer-receipt-items-dark.png` | `1440×900` | `95732` | `captured` | Auto-cargada, `naturalWidth = 1190`, pestaña «Imagen» activa |

- Revisión visual directa (inspección de los PNG del commit): visor limpio lado a lado con la factura sintética `E001-1472 — Inversiones Ñandú S.A.C.`, cabecera, «Re-extraer datos», campos e ítems legibles; sin tarjeta heredada ni solapamientos.
- `git show --stat HEAD -- docs/images` confirma **solo 2** PNG modificados.
- Las otras **14** capturas del set de 16 se verificaron como `verified_existing` (1440×900, legibles, sin reescribir) y las 14 heredadas `01-..07-` no se tocaron.
- La corrida independiente reprodujo bytes **idénticos** a los del commit (`git status` de `docs/images` limpio tras el Gate).
- SHA-256 en HEAD: `light = D424E6C9…44A5`, `dark = 96309A6E…98A2`.

Evidencia: `IMP5-T04-tester-e2e-results.json` (`screenshots`), `IMP5-T04-tester-scope.txt`.

---

## 6. CA-10 — Definition of Done

| Control | Comando | Resultado | Evidencia |
|---|---|---|---|
| Gate E2E | `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **57/57 passed, 0 failed** | `IMP5-T04-tester-e2e.txt` |
| Backend canónico | `cd backend; uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q -rs` | **626 passed, 3 skipped, 0 failed** | `IMP5-T04-tester-suite-canonical.txt` |
| Backend invertido | `cd backend; uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q -rs` | **626 passed, 3 skipped, 0 failed** | `IMP5-T04-tester-suite-inverted.txt` |
| Frontend | `cd frontend; pnpm test -- --run` | **38 archivos / 296 passed / 0 failed** | `IMP5-T04-tester-suite-frontend.txt` |
| Typecheck | `pnpm run typecheck` | exit 0 | `IMP5-T04-tester-static.txt` |
| Lint | `pnpm run lint` | exit 0 | `IMP5-T04-tester-static.txt` |
| Build | `pnpm run build` | exit 0, 2243 módulos | `IMP5-T04-tester-static.txt` |
| Ruff | `cd backend; uv run ruff check .` | `All checks passed!` | `IMP5-T04-tester-static.txt` |
| Mypy | `cd backend; uv run mypy --strict app` | 84 archivos, 0 issues | `IMP5-T04-tester-static.txt` |
| Contratos | `export-contracts.py --check` | «Contratos sincronizados y hashes válidos» (0 drift) | `IMP5-T04-tester-contracts.txt` |
| Guardia SHA-256 | `pytest tests/unit/test_contract_guard.py -q` | **4/4 passed** | `IMP5-T04-tester-contracts.txt` |
| `uv audit` | `cd backend; uv audit` | 0 vulnerabilidades / 72 paquetes | `IMP5-T04-tester-audit.txt` |
| `pnpm audit` | `cd frontend; pnpm audit` | `No known vulnerabilities found` (exit 0) | `IMP5-T04-tester-audit.txt` |
| `pnpm audit --prod` | ídem | 0 vulnerabilidades | `IMP5-T04-tester-audit.txt` |
| `cross-spawn` | `pnpm why cross-spawn` | **1 versión: `7.1.2`**, raíz `eslint@10.15.0` (dev); 0 en `dist/` | `IMP5-T04-tester-audit.txt` |
| ESLint CJS | `pnpm exec eslint --version` | `v10.15.0` (require de `cross-spawn` operativo) | `IMP5-T04-tester-audit.txt` |
| Higiene | `check-hygiene.py` | **0 findings (P4 = 0)** tras cada evidencia | `IMP5-T04-tester-hygiene.txt`, `IMP5-T04-tester-teardown.txt` |
| Teardown | Arnés real | **0** listeners 8000/5173, **0** procesos `uvicorn`/`vite`, workdir eliminado | `IMP5-T04-tester-teardown.txt` |
| `temporary/` | `G-11` | Intacto: 111 entradas base presentes, 0 eliminadas | `IMP5-T04-tester-teardown.txt` |
| `IMP/` y `IMP2/` | Hashes | 73 archivos sin cambios | `IMP5-T04-tester-scope.txt` |
| Push | `G-12` | 0 remotos, **0 push** | `IMP5-T04-tester-scope.txt` |

---

## 7. `S04` y advisory de dependencias

| Punto | Comprobación independiente |
|---|---|
| `S04` login fallido | `api_status = 401` y mensaje visible `p.form-error[role=alert]` = «Usuario o contraseña incorrectos.»; el formulario permanece en `/login` sin vista fantasma |
| Advisory `AUD-IMP5-T04-01` | Informe del Auditor **incluido** en `019f3bb`; remediado con `cross-spawn@7.1.2` (afecta `<7.1.0`); `pnpm audit` y `--prod` en 0; 0 exposición en runtime/bundle |
| `critical/high` | **0** en `pnpm audit`; **0** en `uv audit` |
| `RIESGO ACEPTADO` sin `G-10` | **0** en el informe del Auditor y en el reporte del Developer |

---

## 8. Observaciones no bloqueantes

1. **`tests/.tmp/` con 790 directorios heredados** de corridas anteriores (no se incrementó con esta verificación: el workdir del Gate se elimina). No afecta a `CA-08..CA-10`; conviene limpiarlo en `P-05b`.
2. **Evidencias E2E por defecto:** la corrida independiente escribe en `reports/implementation/IMP5/evidence/` y sobreescribe `IMP5-T04-e2e-*` (comportamiento previsto). Para no alterar artefactos del commit, este rol conservó copias propias `IMP5-T04-tester-e2e-*` y restauró los archivos versionados; `docs/images` quedó byte a byte idéntico.
3. **Re-auditar dependencias en `P-05b`** (`pnpm audit`, `uv audit`) y regenerar capturas si cambia el layout del visor.

Sin `RIESGO ACEPTADO`, sin `CRITICAL`/`HIGH` pendientes y sin `G-10`.

---

## 9. Evidencias (`P4 = 0`)

- Gate/CA-08: `IMP5-T04-tester-e2e.txt` · `IMP5-T04-tester-e2e-results.json` · `IMP5-T04-tester-e2e-results.txt` · `IMP5-T04-tester-e2e-console.json` · `IMP5-T04-tester-e2e-console.txt`
- Suites: `IMP5-T04-tester-suite-canonical.txt` · `IMP5-T04-tester-suite-inverted.txt` · `IMP5-T04-tester-suite-frontend.txt`
- Estáticos/contratos: `IMP5-T04-tester-static.txt` · `IMP5-T04-tester-contracts.txt`
- Dependencias: `IMP5-T04-tester-audit.txt`
- Alcance/teardown/higiene: `IMP5-T04-tester-scope.txt` · `IMP5-T04-tester-teardown.txt` · `IMP5-T04-tester-hygiene.txt`

---

## 10. Firma

- **Tester:** `tester` (sesión hija independiente, OpenCode Harness)
- **Fecha:** `2026-12-01` · **HEAD:** `019f3bb`
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto · 0 push
- **P4 = 0**
