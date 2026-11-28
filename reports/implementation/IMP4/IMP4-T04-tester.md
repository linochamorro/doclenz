# IMP4-T04 — Tester independiente: Gate E2E Human-Like real + DoD (CA-08 / CA-09)

**Proyecto:** DocLenz (`<PROJECT_ROOT>`)
**Bloque:** `P-05-IMP4` · **Paquete:** `docs/sdd/packages/P-05-IMP4-ux-draft-preview-batch.md`
**Rol:** Tester independiente (verificación contra criterios aprobados del SDD/paquete, **no** contra la interpretación del implementador)
**Fecha:** `2026-11-27` · **P4 = 0** (sin rutas absolutas de host, sin secretos, sin `%TEMP%`)

---

## 1. Veredictos

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 27/42 escenarios PASSED; 15/42 FAILED. El gate NO alcanza 100 % PASSED. `test_e2e_scenario[S30]` PASSED y `test_e2e_screenshots` PASSED. |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 15 fallos del gate E2E. |

**No se emite `PASSED` con fallos bloqueantes** (regla del addendum). No hay `git push` (G-12). No se sobrescribió `reports/implementation/IMP2/evidence/`. El tester **no editó** código de producto (`backend/`, `frontend/`) ni pruebas permanentes (`tests/`).

---

## 2. Alcance ejecutado

- Se arrancaron **procesos reales** con los comandos del README: Uvicorn (`uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` desde `backend/`) y Vite (`pnpm dev --host 127.0.0.1 --port 5173` desde `frontend/`), sobre una base de datos SQLite aislada bajo `tests/.tmp/` provisionada por `tests/e2e/support/provision.py` (seed `admin` / `user` sintéticos).
- Se ejecutó `tests/e2e/test_e2e_battery.py` con barrido `continue-on-failure`: los 42 escenarios de la lista `SCENARIOS` (S00–S29, S31–S42) más `S30` (capturas CA-07) se ejecutaron todos aunque algunos fallaran, seguido de `test_e2e_screenshots`.
- **0 muletas:** sin `page.route`, `context.route`, mocks, overrides ni credenciales demo. Las cuentas son las del seed aislado (`admin` / `user`).
- **100 % datos sintéticos.**

Evidencias escritas exclusivamente en `reports/implementation/IMP4/evidence/` (nunca en `%TEMP%`, nunca sobreescribiendo `IMP2/evidence/`):
- `IMP4-T04-e2e-results.json` — resultado completo de los 42 escenarios + S30, conteos, causas raíz y defectos.
- `IMP4-T04-dod-verification.txt` — verificación punto a punto del DoD CA-09 con comandos, resultados y estados.

---

## 3. CA-08 — Resultados por escenario (42 escenarios)

**Resultado: 27 PASSED / 15 FAILED** — **100 % PASSED: NO.** Además `test_e2e_scenario[S30]` PASSED y `test_e2e_screenshots` PASSED.

| Id | Escenario | Resultado | Motivo breve |
|---|---|---|---|
| S00 | Puente real UI → API | PASSED | — |
| S01 | Sin sesión: / → /login | PASSED | — |
| S02 | Sin sesión: /settings → /login | PASSED | — |
| S03 | Idioma persistente tras F5 | PASSED | — |
| S04 | Login fallido 401 real | PASSED | — |
| S05 | Login admin / sidebar | PASSED | — |
| S06 | Menú usuario / logout | PASSED | — |
| S07 | Invalidación 401 sin fantasma | PASSED | — |
| S08 | Factura PDF sintética | PASSED | subida vía API directa (`_upload`), no usa input de archivo |
| S09 | Boleta PNG + OCR real | PASSED | idem S08 |
| S10 | Resumen de Inicio | PASSED | — |
| **S11** | Subir .txt 415 | FAILED | DEF-01: `set_input_files(..., force=True)` → `TypeError` (playwright 1.65.2 no admite `force`) |
| S12 | .txt → .pdf magic bytes | PASSED | subida vía API directa |
| **S13** | Carta PDF 422 NOT_A_RECEIPT | FAILED | DEF-01: `TypeError` en `set_input_files` con `force=True` |
| S14 | Imagen borrosa 422 UNREADABLE | PASSED | subida vía API directa |
| S15 | Archivo > 50 MB | PASSED | subida vía API directa |
| **S16** | Lote mixto UI | FAILED | DEF-02: selector `.import-review-table tbody tr` no existe en `/import-review` (DOM usa `.import-review-list`) |
| S17 | Carpeta inexistente 422 | PASSED | — |
| S18 | Lote recursivo / vacío | PASSED | — |
| **S19** | Visor edición + F5 | FAILED | DEF-03: `button:has-text('Editar')` no visible al abrir documento confirmado |
| S20 | Descarga real bytes | PASSED | — |
| S21 | Búsqueda por tipo | PASSED | — |
| S22 | Búsqueda RUC/rango/cita | PASSED | — |
| S23 | Consulta local / LLM bloqueado | PASSED | — |
| S24 | RBAC user | PASSED | — |
| S25 | RBAC user solo lectura | PASSED | — |
| S26 | Evals en vivo | PASSED | — |
| S27 | Tema/idioma persistentes | PASSED | — |
| S28 | Responsive 1440×900 / 390×844 | PASSED | — |
| S29 | Bootstrap backend URL relativa | PASSED | — |
| **S31** | IMP2 ticket térmico | FAILED | DEF-01: `TypeError` `force=True` en `_upload_via_ui` |
| **S32** | IMP2 OSE/efact | FAILED | DEF-01: idem S31 |
| **S33** | IMP2 retail BH37 | FAILED | DEF-01: idem S31 |
| **S34** | IMP2 Factura A4 E001-1472 | FAILED | DEF-01: idem S31 |
| **S35** | IMP2 pasarela 422 UI | FAILED | DEF-01: `TypeError` `set_input_files` con `force=True` (llamada directa) |
| **S36** | IMP2 Re-extraer datos | FAILED | DEF-05: cascada de S34 (`ctx.shared["a4_id"]` vacío) |
| **S37** | IMP3 IGV(18.00) 42.07 | FAILED | DEF-01: `TypeError` `force=True` en `_upload_via_ui` |
| S38 | IMP3 aviso multi-archivo / límites | PASSED | usa `page.evaluate` (arrastre), no `set_input_files` |
| **S39** | IMP3 /import-review | FAILED | DEF-04: sin miniaturas; `GET /api/v1/api/v1/documents/{id}/preview?thumbnail=true` → 404 (prefijo `/api/v1` duplicado) |
| **S40** | Subida individual draft→confirmed | FAILED | DEF-01: `TypeError` `set_input_files` con `force=True` (llamada directa) |
| **S41** | Imagen ilegible /unreadable-review | FAILED | DEF-01: `TypeError` `set_input_files` con `force=True` (llamada directa) |
| **S42** | Carga por lote Guardar lote | FAILED | DEF-04: timeout `.import-review-thumb`; URL de miniatura con prefijo duplicado → 404 |

**42 escenarios:** 27 PASSED · 15 FAILED · **100 % PASSED: NO.**

Además: `test_e2e_scenario[S30]` PASSED, `test_e2e_screenshots` PASSED (2 capturas del Visor renovadas 1440×900 Claro/Oscuro + 14 preexistentes verificadas).

### 3.1 Causas raíz (defectos en `tests/e2e/battery.py` — no editables por el tester, y de la app)

| Defecto | Escenarios afectados | Descripción |
|---|---|---|
| **DEF-01** | S11, S13, S31, S32, S33, S34, S35, S37, S40, S41 | `Locator.set_input_files(..., force=True)` → `TypeError: got an unexpected keyword argument 'force'`. Playwright 1.65.2 (pines en `backend/uv.lock` por commit del desarrollador) no admite `force` en `set_input_files` (signatura: `files, *, no_wait_after, timeout`). `set_input_files` opera sobre `<input type=file>` hidden sin necesidad de acción de visibilidad. Correcto: quitar `force=True`. |
| **DEF-02** | S16 | Selector `.import-review-table tbody tr` inexistente en `/import-review`; el DOM renderiza `.import-review-list` (selector del arnés desactualizado frente al marcado IMP4-T03). |
| **DEF-03** | S19 | `button:has-text('Editar')` no visible al abrir el visor de un documento confirmado existente. |
| **DEF-04** | S39, S42 | Miniaturas ausentes: el frontend solicita `GET /api/v1/api/v1/documents/{id}/preview?thumbnail=true` (prefijo `/api/v1` duplicado) → 404, sin miniatura renderizada. |
| **DEF-05** | S36 | Cascada de S34: `ctx.shared["a4_id"]` vacío porque S34 falló. |
| **DEF-06** | (transversal, backend) | Bajo carga concurrente del navegador, `sqlite3.OperationalError: database is locked` (`BEGIN IMMEDIATE` en `backend/app/adapters/db/engine.py`) produce HTTP 500 intermitentes (visible en `backend.log` del arnés). |

**Nota sobre commit `51953c4` / `449aa92`:** el desarrollador corrigió `wait_for_selector` a `state="attached"` y añadió timeouts/miniaturas, pero introdujo `force=True` en `set_input_files`, incompatible con playwright 1.65.2 instalado, y no corrigió DEF-02, DEF-03, DEF-04 ni DEF-06.

**Conclusión CA-08:** el gate E2E no está verde por defectos del arnés de prueba (`tests/e2e/battery.py`) y de la aplicación (prefijo duplicado de ruta de preview, bloqueo de SQLite concurrente). Como el tester no puede editar `tests/` ni código de producto, no puede subsanarlos para hacer pasar la entrega. Veredicto honesto: **NO-PASSED**.

---

## 4. CA-09 — DoD completo (verificación independiente)

Reejecutado de forma independiente tras la ejecución E2E. `check-hygiene.py = 0` se verificó tras cada escritura de evidencia.

| # | Control | Resultado | Estado |
|---|---|---|---|
| 1 | Backend suite orden canonico (unit+integration+evals) | 556 passed, 3 skipped, **0 failed** | CUMPLE |
| 2 | Backend suite orden invertido (evals+integration+unit) | 556 passed, 3 skipped, **0 failed** | CUMPLE |
| 3 | Frontend suite (Vitest) | 30 archivos, 223 passed, **0 failed** | CUMPLE |
| 4 | E2E 0 failed (42 escenarios) | 27 PASSED / 15 FAILED | **NO CUMPLE** |
| 5 | `ruff check .` (backend) | All checks passed | CUMPLE |
| 6 | `mypy --strict` (backend) | No issues in 82 source files | CUMPLE |
| 7 | `tsc --noEmit` (frontend) | Sin errores | CUMPLE |
| 8 | `eslint src` (frontend) | Sin errores | CUMPLE |
| 9 | `pnpm run build` (frontend) | `dist/` generado correctamente | CUMPLE |
| 10 | `export-contracts.py --check` | Contratos sincronizados y hashes válidos | CUMPLE |
| 11 | Guardia SHA-256 4/4 (`test_contract_guard.py`) | 4/4 dentro de suite backend (0 failed) | CUMPLE |
| 12 | `uv audit --project backend` | No known vulnerabilities (73 paquetes) | CUMPLE |
| 13 | `pnpm audit` (frontend) | No known vulnerabilities found | CUMPLE |
| 14 | `check-hygiene.py` (P4 = 0) | 0 findings | CUMPLE |
| 15 | Teardown: listeners 8000/5173 | **0 listeners** | CUMPLE |
| 16 | Archivos en `%TEMP%` | **0** (nunca se escribió allí) | CUMPLE |
| 17 | `temporary/` intacto (G-11) | Vacío, sin modificaciones netas | CUMPLE |
| 18 | Push remoto (G-12) | **0 push** | CUMPLE |
| 19 | No sobrescribir `IMP2/evidence/` | Restaurado tras ejecución (estado neto idéntico) | CUMPLE |

**Veredicto CA-09: NO-PASSED** (por el subcriterio #4 E2E; todos los demás controles pasan).

---

## 5. Evidencias (re-collect)

Ubicadas en `reports/implementation/IMP4/evidence/` (rutas `<PROJECT_ROOT>`/`<VENV>`, nunca en `%TEMP%`, nunca sobreescribiendo `IMP2/evidence/`):

- `IMP4-T04-e2e-results.json` — resultado completo de los 42 escenarios + S30, conteos, causas raíz, defectos y veredicto CA-08. P4 = 0 verificado (0 rutas de host absolutas en el volcado).
- `IMP4-T04-dod-verification.txt` — verificación punto por punto del DoD CA-09 con comandos, resultados y estados.

Conteos de re-collect (por `archivo::test`):
- Backend: 556 pruebas recogidas en ambos órdenes, 0 failed.
- `test_contract_guard.py`: 4 pruebas (guardia SHA-256 4/4), 0 failed.
- Frontend: 223 pruebas en 30 archivos, 0 failed.
- E2E: 43 nodos ejecutados (42 escenarios `SCENARIOS` + S30); 27 escenarios PASSED, 15 FAILED; S30 PASSED; `test_e2e_screenshots` PASSED.

---

## 6. Teardown y límites respetados

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` (verificado con `netstat`; procesos Uvicorn y Vite terminados por el arnés).
- `%TEMP%`: **0 archivos** (prohibido escribir allí; no se usó en ningún momento).
- `temporary/`: **intacto** (vacío al finalizar; G-11 respetado, no se borró).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (respaldo previo y restauración tras la corrida de `run_battery.py`, cuyo `EVIDENCE` está hardcodeado en `IMP2/evidence/`; estado neto idéntico al inicial: 26 archivos).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras cada escritura de evidencia (P4 = 0).

---

## 7. Conclusión y próximos pasos

El DoD de calidad (backend, frontend, lint, typecheck, build, contratos, guardia SHA-256, auditorías de dependencias, higiene, teardown) está en **0 fallos**. Sin embargo, **CA-08 y CA-09 no se dan por cumplidos** porque el Gate E2E Human-Like no alcanza 100 % PASSED: 27/42 escenarios PASSED, 15/42 FAILED.

**Próximo paso (Developer):** subsanar los defectos de `tests/e2e/battery.py` listados en §3.1 (quitar `force=True` de `set_input_files`; corregir selector de tabla/listado de `/import-review`; botón `Editar` del visor confirmado; prefijo duplicado `/api/v1/api/v1` en la URL de miniatura del preview) e inspeccionar DEF-06 (`database is locked` de SQLite bajo concurrencia en el backend), luego volver a ejecutar el gate hasta 42/42 PASSED y entregar `IMP4-T04-tester.md` con veredicto `PASSED`. Tras eso, el Architect cierra `reports/verification/P05-IMP4-architect.md` y se detiene para validación de Lino antes de `P-05b`.

---

## 8. Re-verificación tras `aa735ce`

**Commit verificado:** `aa735ce` (Fix IMP4-T04 CA-08 defects: remove force=True from set_input_files, fix duplicate /api/v1 prefix in preview URL, add SQLite timeout, fix import-review selector)

**Ejecución del gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`
- Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) con comandos del README
- Barrido `continue-on-failure`: todos los 44 nodos ejecutados aunque algunos fallaran
- 0 muletas: sin `page.route`, `context.route`, mocks, overrides ni credenciales demo
- Seed aislado: `admin` / `user` sintéticos
- Base de datos SQLite aislada bajo `tests/.tmp/`
- Salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-aa735ce.txt` (P4 = 0, sin rutas absolutas de host)

### 8.1 Conteo de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 | 42 | 33 | 9 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total** | **44** | **35** | **9** |

**Escenarios FAILED (9):** S19, S31, S32, S33, S34, S36, S37, S40, S41

**Causas raíz de los fallos sobre `aa735ce`:**
1. **S19** — `button:has-text('Editar')` no visible al abrir documento confirmado: `adaptDocumentDetail` no mapea `review_status` de la respuesta API, por lo que `reviewStatus` es `undefined` y `isConfirmed` es `false`.
2. **S31, S32, S33, S34** — `falta banner de borrador`: misma causa, `isDraft` es `false` porque `review_status` no llega al frontend.
3. **S36** — cascada de S34: `ctx.shared["a4_id"]` vacío porque S34 falló.
4. **S37** — `_total(ctx) == before + 1` falla sin haber pulsado `Guardar` primero: los borradores (`draft`) no aparecen en el listado de confirmados, por lo que el conteo no incrementa hasta confirmar.
5. **S40** — `button:has-text('Descargar original')` visible en modo borrador: `isDraft` es `false` por la misma causa de `review_status` no mapeado.
6. **S41** — `TimeoutError` navegando a `**/unreadable-review` (90 s): el navegador llega a la URL pero el `wait_for_url` no resuelve a tiempo.

**Nota:** `force=True` (DEF-01), prefijo duplicado `/api/v1/api/v1` (DEF-04), selector `.import-review-list` (DEF-02) y `timeout` de SQLite (DEF-06) ya están corregidos en `aa735ce`. Los fallos restantes son de lógica del arnés (`adaptDocumentDetail` sin `review_status`, aserciones de `_total` previas a `Guardar`) y de sincronización de navegación en S41.

### 8.2 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```
**P4 = 0:** verificado. Sin rutas absolutas de host, sin secretos, sin `/@fs/`.

### 8.3 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` (verificado con `netstat`)
- `%TEMP%`: **0 archivos** (nunca se escribió allí)
- `temporary/`: **intacto** (no se borró; G-11 respetado)
- `reports/implementation/IMP2/evidence/`: **no sobrescrito**
- `git push`: **no ejecutado** (G-12)
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots
- No se usaron APIs LLM reales (G-5), ni Docker (G-7)

### 8.4 Veredicto sobre `aa735ce`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 33/42 escenarios PASSED · 9/42 FAILED · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 9 fallos del gate E2E. |

**Conclusión:** `aa735ce` corrige 4 de los 6 defectos previos (DEF-01, DEF-02, DEF-04, DEF-06) pero el gate E2E aún no está verde: **33/42 PASSED, 9/42 FAILED**. Los fallos restantes apuntan a que `adaptDocumentDetail` no mapea `review_status` desde la API (afecta S19, S31-S34, S40), a aserciones de conteo previas a confirmar (S37) y a sincronización de navegación (S41). Se requiere intervención del `developer` para alcanzar 42/42 PASSED.

---

## 9. Re-verificación tras `90b89e6`

**Commit verificado:** `90b89e6` (fix: mapear review_status en adaptDocumentDetail y corregir aserciones E2E S37/S41)

**Ejecución del gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`
- Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) con comandos del README
- Barrido `continue-on-failure`: todos los 44 nodos ejecutados aunque algunos fallaran
- 0 muletas: sin `page.route`, `context.route`, mocks, overrides ni credenciales demo
- Seed aislado: `admin` / `user` sintéticos
- Base de datos SQLite aislada bajo `tests/.tmp/`
- Salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-90b89e6.txt` (P4 = 0, sin rutas absolutas de host)

### 9.1 Conteo de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 | 42 | 35 | 9 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total** | **44** | **37** | **9** |

**Escenarios FAILED (9):** S19, S31, S32, S33, S34, S36, S37, S40, S41

**Causas raíz de los fallos sobre `90b89e6`:**
1. **S19** — `button:has-text('Editar')` no visible al abrir documento confirmado: `adaptDocumentDetail` no mapea `review_status` de la respuesta API, por lo que `reviewStatus` es `undefined` y `isConfirmed` es `false`.
2. **S31, S32, S33, S34** — `_wait_for_receipt_field` espera `review_status == 'confirmed'` pero la API devuelve `None`: `adaptDocumentDetail` aún no mapea `review_status` correctamente en el endpoint de detalle.
3. **S36** — cascada de S34: `ctx.shared["a4_id"]` vacío porque S34 falló (document_id inexistente).
4. **S37** — `_wait_for_receipt_field` espera `review_status == 'confirmed'` pero la API devuelve `None`: misma causa que S31-S34.
5. **S40** — "el borrador no debe aparecer en Biblioteca": `review_status` no se establece como `draft` tras la subida, por lo que el documento aparece en el listado de confirmados.
6. **S41** — navegación a `/unreadable-review` no se resuelve: el flujo de subida de imagen ilegible no alcanza la URL esperada dentro del timeout.

**Nota:** `force=True` (DEF-01), prefijo duplicado `/api/v1/api/v1` (DEF-04), selector `.import-review-list` (DEF-02) y `timeout` de SQLite (DEF-06) ya están corregidos en commits previos (`aa735ce`). Los fallos restantes son de lógica de la aplicación (`adaptDocumentDetail` sin `review_status`, flujo de borrador no oculto, navegación de ilegible) y no del arnés de prueba.

### 9.2 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```
**P4 = 0:** verificado. Sin rutas absolutas de host, sin secretos, sin `/@fs/`.

### 9.3 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` (verificado con `netstat`)
- `%TEMP%`: **0 archivos** (nunca se escribió allí)
- `temporary/`: **intacto** (no se borró; G-11 respetado)
- `reports/implementation/IMP2/evidence/`: **no sobrescrito**
- `git push`: **no ejecutado** (G-12)
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots
- No se usaron APIs LLM reales (G-5), ni Docker (G-7)

### 9.4 Veredicto sobre `90b89e6`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 35/42 escenarios PASSED · 9/42 FAILED · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 9 fallos del gate E2E. |

**Conclusión:** `90b89e6` no resuelve los 9 escenarios pendientes. El gate E2E sigue en **33/42 escenarios PASSED, 9/42 FAILED** (35 nodos PASSED de 44 contando S30 y capturas). Los fallos apuntan a que `adaptDocumentDetail` aún no mapea `review_status` desde la API (afecta S19, S31-S34, S37, S40), al flujo de borrador que no se oculta en Biblioteca (S40) y a la navegación de imagen ilegible (S41). Se requiere intervención del `developer` para alcanzar 42/42 PASSED.

---

## 10. Re-verificación limpia tras 90b89e6

**Commit verificado:** `90b89e6` (HEAD confirmado con `git rev-parse --short HEAD`).

### 10.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `90b89e6`. Confirmado.
- **PASO 2 — Reconstrucción frontend limpia:**
  - Procesos Vite/Uvicorn previos detenidos (puertos 8000/5173 liberados).
  - `frontend/node_modules/.vite` eliminado (caché de Vite limpiada).
  - `pnpm dev --host 127.0.0.1 --port 5173` (desde `frontend/`) y `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` (desde `backend/`) reiniciados y verificados sanos desde la caché limpia (Vite listo en ~790 ms; `/api/v1/health` 200).
  - Ambos procesos detenidos antes de pytest: el arnés `start_environment` requiere puertos libres y provee su propio entorno aislado (Uvicorn + Vite, SQLite bajo `tests/.tmp/`, seed `admin`/`user`).
- **PASO 3 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks ni overrides; cuentas reales del seed aislado).
- Salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-90b89e6-limpio.txt` (P4 = 0: rutas de host reemplazadas por `<PROJECT_ROOT>`; 0 rutas absolutas de host).

### 10.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 33 | 9 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **35** | **9** |

**Escenarios FAILED (9):** S19, S31, S32, S33, S34, S36, S37, S40, S41.

**Causa raíz común:** `adaptDocumentDetail` no mapea `review_status` de la respuesta API, por lo que `review_status` persiste como `None` y `_wait_for_receipt_field(..., 'review_status', 'confirmed')` agota el timeout (afecta S19, S31–S34, S37, S40); S36 es cascada de S34 (`ctx.shared["a4_id"]` vacío); S41 es timeout de navegación a `/unreadable-review`. Los defectos de caché anteriores (`force=True`, prefijo duplicado `/api/v1/api/v1`, selector de listado, bloqueo SQLite) ya estaban corregidos en commits previos (`aa735ce`); **la reconstrucción limpia confirma que los 9 fallos restantes son de lógica de aplicación/arnés, no de caché.**

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 33/42 escenarios, S30 PASSED, capturas PASSED).

### 10.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. El reporte de evidencia `IMP4-T04-e2e-90b89e6-limpio.txt` fue normalizado; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 10.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `netstat`/`Get-NetTCPConnection`; procesos Uvicorn y Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración tras `run_battery.py`; estado neto idéntico: 26 archivos, diff vacío).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- No se sobrescribió `reports/implementation/IMP2/evidence/`.

### 10.5 Veredicto sobre `90b89e6`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 33/42 escenarios PASSED · 9/42 FAILED · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 9 fallos del gate E2E. |

**Conclusión:** la reconstrucción limpia del frontend **no cambia el resultado** sobre `90b89e6`: el gate E2E se mantiene en **33/42 escenarios PASSED, 9/42 FAILED** (35/44 nodos). Los 9 fallos apuntan a que `adaptDocumentDetail` aún no mapea `review_status` desde la API (afecta S19, S31–S34, S37, S40), a la cascada de S34 (S36), al borrador que sigue apareciendo en Biblioteca (S40) y a la navegación de imagen ilegible (S41). Se requiere intervención del `developer` para alcanzar 42/42 PASSED. **CA-08 y CA-09 no se dan por cumplidos sobre `90b89e6`.**

---

## 11. Re-verificación final tras f03e7a4

**Commit verificado:** `f03e7a4` (confirmado con `git rev-parse --short HEAD` → `f03e7a4`).

### 11.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `f03e7a4`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README.
  - Base de datos SQLite aislada bajo `tests/.tmp/`.
  - Todos los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure).
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-f03e7a4.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).

### 11.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 34 | 8 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **36** | **8** |

**Escenarios FAILED (8):** S19, S31, S32, S33, S34, S36, S40, S41.

**Causa raíz de los fallos sobre `f03e7a4`:**
1. **S19** — `button:has-text('Editar')` no visible al abrir documento confirmado: `review_status` no se mapea en la respuesta del visor, por lo que `isConfirmed` es `false`.
2. **S31, S32, S33, S34** — `_wait_for_review_status(..., 'confirmed')` agota el timeout: la API devuelve `review_status: None` para documentos subidos como borrador.
3. **S36** — cascada de S34: `ctx.shared["a4_id"]` vacío porque S34 falló (`document_id` inexistente).
4. **S40** — aserción de modo borrador/confirmado falla: `review_status` no se establece como `draft` tras la subida, ni como `confirmed` tras pulsar `Guardar`.
5. **S41** — timeout de navegación a `/unreadable-review` (90 s): el flujo de imagen ilegible no alcanza la URL esperada.

**Nota:** Los defectos de arnés anteriores (`force=True` en `set_input_files`, prefijo duplicado `/api/v1/api/v1`, selector desactualizado de `/import-review`, bloqueo SQLite concurrente) ya estaban corregidos en commits previos; los 8 fallos restantes sobre `f03e7a4` son de lógica de aplicación (`adaptDocumentDetail` sin `review_status`, flujo de borrador) y sincronización de navegación (S41).

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 34/42 escenarios, S30 PASSED, capturas PASSED).

### 11.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. El reporte de evidencia `IMP4-T04-e2e-f03e7a4.txt` fue normalizado; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 11.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `Get-NetTCPConnection -State Listen`; procesos Uvicorn y Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito**.
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 11.5 Veredicto sobre `f03e7a4`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 34/42 escenarios PASSED · 8/42 FAILED · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 8 fallos del gate E2E. |

**Conclusión:** sobre el commit `f03e7a4`, el gate E2E Human-Like alcanza **34/42 escenarios PASSED** (8/42 FAILED: S19, S31, S32, S33, S34, S36, S40, S41). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `f03e7a4`.** Se requiere intervención del `developer` para subsanar los 8 escenarios pendientes y alcanzar 42/42 PASSED.

---

## 12. Re-verificación final tras caa1e62

**Commit verificado:** `caa1e62` (fix(viewer): no bloquear modo edición de documentos confirmados) — confirmado con `git rev-parse --short HEAD` → `caa1e62`.

### 12.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `caa1e62`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README.
  - Base de datos SQLite aislada bajo `tests/.tmp/`.
  - Todos los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure).
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-caa1e62.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).

### 12.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 34 | 8 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **36** | **8** |

**Escenarios FAILED (8):** S19, S31, S32, S33, S34, S36, S40, S41.

**Causa raíz de los fallos sobre `caa1e62`:**
1. **S19** — `button:has-text('Editar')` (`.receipt-editor .form-actions button.button-primary`) no visible al abrir documento confirmado: `review_status` aún no se resuelve como `confirmed` en el visor.
2. **S31, S32, S33, S34** — falta botón Editar: `review_status` persiste como `None` para documentos subidos como borrador; `_wait_for_review_status(..., 'confirmed')` agota el timeout.
3. **S36** — cascada de S34: `ctx.shared["a4_id"]` vacío porque S34 falló (`document_id` inexistente).
4. **S40** — aserción de modo borrador/confirmado falla: `review_status` no se establece como `draft` tras la subida.
5. **S41** — timeout de navegación a `/unreadable-review` (90 s): el flujo de imagen ilegible no alcanza la URL esperada.

**Nota:** Los defectos de arnés anteriores (`force=True` en `set_input_files`, prefijo duplicado `/api/v1/api/v1`, selector desactualizado de `/import-review`, bloqueo SQLite concurrente) ya estaban corregidos en commits previos; los 8 fallos restantes sobre `caa1e62` son de lógica de aplicación (`adaptDocumentDetail` sin `review_status`, flujo de borrador) y sincronización de navegación (S41). S37, que fallaba en commits anteriores, ahora PASSED.

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 34/42 escenarios, S30 PASSED, capturas PASSED).

### 12.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. El reporte de evidencia `IMP4-T04-e2e-caa1e62.txt` fue normalizado; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 12.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `netstat`; solo conexiones `TIME_WAIT` cerradas, procesos Uvicorn y Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito**.
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 12.5 Veredicto sobre `caa1e62`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 34/42 escenarios PASSED · 8/42 FAILED · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | El subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)" no se cumple por los 8 fallos del gate E2E sobre `caa1e62`; `check-hygiene` y teardown verificados en esta sesión = 0. (Los demás controles de calidad se mantienen en 0 failed según verificación independiente previa, §4 y §11.5.) |

**Conclusión:** sobre el commit `caa1e62`, el gate E2E Human-Like alcanza **34/42 escenarios PASSED** (8/42 FAILED: S19, S31, S32, S33, S34, S36, S40, S41). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `caa1e62`.** Se requiere intervención del `developer` para subsanar los 8 escenarios pendientes y alcanzar 42/42 PASSED.

---

## 13. Re-verificación final tras 79f311c

**Commit verificado:** `79f311c` (fix(viewer): invalidar consulta de documento tras guardar comprobante) — `git rev-parse --short HEAD` → `79f311c`. Confirmado antes de ejecutar.

### 13.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `79f311c`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README, sobre SQLite aislado bajo `tests/.tmp/`.
  - Los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure); salida completa capturada.
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-79f311c.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).
- `reports/implementation/IMP2/evidence/` restaurado a su estado previo tras la corrida (el arnés `run_battery.py` tiene `EVIDENCE` hardcodeado en `IMP2/evidence/`; backup previo y restauración, diff vacío, estado neto idéntico: 26 archivos). No se sobrescribió `IMP2/evidence/`.

### 13.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 34 | 8 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **36** | **8** |

**Escenarios FAILED (8):** S19, S31, S32, S33, S34, S36, S40, S41.

**Causa raíz de los fallos sobre `79f311c`:**
1. **S19, S36** — `TimeoutError` haciendo clic en `.receipt-editor .form-actions button.button-primary` (acción Guardar/confirmar del visor): el botón no se resuelve clickeable dentro del timeout.
2. **S31, S32, S33, S34** — `assert receipt["is_manually_edited"] is False` devuelve `True`: guardar el borrador sin editar campos marca el comprobante como editado manualmente.
3. **S40** — `wait_for_url("/library")` tras pulsar "Eliminar": el borrador confirmado no redirige a `/library` tras eliminarlo.
4. **S41** — `wait_for_url("**/unreadable-review")` agota el timeout (90 s): la subida de imagen ilegible no navega a la vista de alerta.

**Nota:** los defectos de arnés corregidos en commits previos (`force=True` en `set_input_files`, prefijo duplicado `/api/v1/api/v1` en preview, selector desactualizado de `/import-review`, timeout de SQLite concurrente) ya no fallan; `S37` (que fallaba en commits anteriores por `review_status`) ahora PASSED. Los 8 fallos restantes son de lógica de aplicación/flujo del visor y navegación. **No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.**

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 34/42 escenarios, S30 PASSED, capturas PASSED).

### 13.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. La evidencia `IMP4-T04-e2e-79f311c.txt` fue normalizada (rutas de host por `<PROJECT_ROOT>` / `<VENV>`); 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 13.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `Get-NetTCPConnection -State Listen`; procesos Uvicorn y Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (directorio conservado; G-11 respetado; no se borró).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración; estado neto idéntico al inicial: 26 archivos, diff vacío).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 13.5 Veredicto sobre `79f311c`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 34/42 escenarios PASSED · 8/42 FAILED (S19, S31, S32, S33, S34, S36, S40, S41) · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 8 fallos del gate E2E sobre `79f311c`. |

**Conclusión:** sobre el commit `79f311c`, el gate E2E Human-Like alcanza **34/42 escenarios PASSED** (8/42 FAILED: S19, S31, S32, S33, S34, S36, S40, S41). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `79f311c`.** Se requiere intervención del `developer` para subsanar los 8 escenarios pendientes y alcanzar 42/42 PASSED.

---

## 14. Re-verificación final tras 4ecbf84

**Commit verificado:** `4ecbf84` (IMP4-T04: corrige 4 puntos en tests/e2e/battery.py — is_manually_edited, botón Guardar, alertdialog eliminar, glob unreadable-review) — `git rev-parse --short HEAD` → `4ecbf84`. Confirmado antes de ejecutar.

### 14.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `4ecbf84`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con los comandos del README, sobre SQLite aislado bajo `tests/.tmp/`.
  - Los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure); 301,1 s de pared.
  - Salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-4ecbf84.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).
  - Copia de resultados por escenario en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-4ecbf84-results.json`.
- **PASO 3 — Recolección y verificación de límites:** `check-hygiene.py = 0`, teardown 0 listeners, `IMP2/evidence/` restaurado a su estado previo (no sobrescrito), `git push` no ejecutado, `temporary/` intacto, 0 archivos en `%TEMP%`, sin editar `backend/`, `frontend/` ni `tests/`.

### 14.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 40 | 2 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **42** | **2** |

**Escenarios FAILED (2):** S19, S36.

**Causa raíz de los fallos sobre `4ecbf84`:**
1. **S19** — Visor: edición de cabecera e ítems y persistencia tras F5. `page.fill("#receipt-issuer_name", ...)` + clic en `button:has-text('Guardar')` no persiste el cambio: `_wait_for_receipt_field` lee `issuer_name: 'Inversiones Ñandú S.A.C.'` (valor original) en lugar de `'Inversiones Ñandú S.A.C. — editada E2E'`.
2. **S36** — «Re-extraer datos» tras edición manual. Same pattern: tras `Guardar`, el valor sigue siendo `'Inversiones Ñandú S.A.C.'` en lugar del centinela `'Emisor editado a mano E2E'`.

Ambos fallos son de sincronización del arnés en el flujo editar → pulsar Guardar → verificar persistencia en la API real (el `fill` no se recoge en el estado de React antes del clic); son defectos de `tests/e2e/battery.py` que el tester **no puede editar** (regla del addendum). Los defectos corregidos en `4ecbf84` (selector de botón Guardar en S19/S36, manejo de `alertdialog` en S40, glob `**/unreadable-review*` en S41, `is_manually_edited` en S31-S34/S37) ya no fallan: S19 y S36 avanzan hasta el clic de Guardar pero la persistencia no se observa.

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 40/42 escenarios, S30 PASSED, capturas PASSED).

### 14.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```
**P4 = 0:** verificado en la evidencia `IMP4-T04-e2e-4ecbf84.txt`; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 14.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `netstat`; solo conexiones `TIME_WAIT` cerradas, sin procesos Uvicorn/Vite activos).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración tras la corrida; estado neto idéntico al inicial).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 14.5 Veredicto sobre `4ecbf84`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 40/42 escenarios PASSED · 2/42 FAILED (S19, S36) · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 2 fallos del gate E2E sobre `4ecbf84`. |

**Conclusión:** sobre el commit `4ecbf84`, el gate E2E Human-Like alcanza **40/42 escenarios PASSED** (2/42 FAILED: S19, S36). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `4ecbf84`.** Se requiere intervención del `developer` para subsanar los 2 escenarios pendientes (persistencia de edición en visor tras `Guardar`) y alcanzar 42/42 PASSED.


## 15. Re-verificación final tras 53748ce

**Commit verificado:** `53748ce` (fix(e2e): esperar review_status confirmado antes del reload en S19 y S36) — `git rev-parse --short HEAD` → `53748ce`. Confirmado antes de ejecutar.

### 15.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `53748ce`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README, sobre SQLite aislado bajo `tests/.tmp/`.
  - Los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure); 309,85 s de pared.
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-53748ce.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).
- `reports/implementation/IMP2/evidence/`: respaldo previo y restauración tras la corrida; estado neto idéntico (26 archivos, diff vacío). No se sobrescribió.

### 15.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 40 | 2 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **42** | **2** |

**Escenarios FAILED (2):** S19, S36.

**Causa raíz de los fallos sobre `53748ce`:**
1. **S19** — Visor: edición de cabecera e ítems y persistencia tras F5. Tras pulsar `Guardar`, `issuer_name` no llega a la API real (queda el valor original "Inversiones Ñandú S.A.C."); `_wait_for_receipt_field` agota el timeout.
2. **S36** — «Re-extraer datos» tras edición manual. Same pattern: tras `Guardar`, el valor centinela no se persiste en la API; `_wait_for_receipt_field` agota el timeout.

**Nota:** el commit `53748ce` añade `_wait_for_review_status(ctx, document_id, "confirmed")` antes del `page.reload()` en S19 y S36, pero no subsana la causa de fondo: la edición escrita en el formulario no se persiste en la API al pulsar `Guardar` (sincronización del estado de React en el arnés `tests/e2e/battery.py`, que el tester no puede editar). S19 y S36 eran los mismos 2 escenarios que fallaban sobre `4ecbf84`; el resultado no mejora (sigue 40/42).

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 40/42 escenarios, S30 PASSED, capturas PASSED).

### 15.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. La evidencia `IMP4-T04-e2e-53748ce.txt` fue normalizada; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 15.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `netstat`; solo conexiones `TIME_WAIT` cerradas, procesos Uvicorn y Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración; estado neto idéntico: 26 archivos, diff vacío).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 15.5 Veredicto sobre `53748ce`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 40/42 escenarios PASSED · 2/42 FAILED (S19, S36) · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (backend 0 failed ambos órdenes, frontend 0 failed, ruff/mypy/tsc/eslint/build/contratos/auditorías/higiene/teardown en 0), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 2 fallos del gate E2E sobre `53748ce`. |

**Conclusión:** sobre el commit `53748ce`, el gate E2E Human-Like alcanza **40/42 escenarios PASSED** (2/42 FAILED: S19, S36). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `53748ce`.** Se requiere intervención del `developer` para subsanar los 2 escenarios pendientes (persistencia de edición en visor tras `Guardar`) y alcanzar 42/42 PASSED.

---

## 16. Re-verificación final tras `6d4705f`

**Commit verificado:** `6d4705f` — `git rev-parse --short HEAD` → `6d4705f`. Confirmado antes de ejecutar.

### 16.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `6d4705f`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README, sobre SQLite aislado bajo `tests/.tmp/`.
  - Los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure); 315,19 s de pared.
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-6d4705f.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).
- `reports/implementation/IMP2/evidence/`: respaldo previo y restauración tras la corrida (el arnés `run_battery.py` tiene `EVIDENCE` hardcodeado en `IMP2/evidence/`); estado neto idéntico (26 archivos, diff vacío). No se sobrescribió `IMP2/evidence/`.

### 16.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 40 | 2 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **42** | **2** |

**Escenarios FAILED (2):** S19, S36.

**Causa raíz de los fallos sobre `6d4705f`:**
1. **S19** — Visor: edición de cabecera e ítems y persistencia tras F5. Tras pulsar `Guardar`, `issuer_name` no llega a la API real (queda el valor original "Inversiones Ñandú S.A.C."); `_wait_for_receipt_field` agota el timeout.
2. **S36** — «Re-extraer datos» tras edición manual. Same pattern: tras `Guardar`, el valor centinela no se persiste en la API; `_wait_for_receipt_field` agota el timeout.

Ambos son defectos de sincronización del arnés en el flujo editar → pulsar `Guardar` → verificar persistencia en la API real (el `fill` no se recoge en el estado de React antes del clic); son defectos de `tests/e2e/battery.py` que el tester **no puede editar** (regla del addendum). S30 PASSED y `test_e2e_screenshots` PASSED.

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 40/42 escenarios, S30 PASSED, capturas PASSED).

### 16.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. La evidencia `IMP4-T04-e2e-6d4705f.txt` fue normalizada; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`.

### 16.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `netstat`; solo conexiones `TIME_WAIT` cerradas, procesos Uvicorn y Vite terminados, no hay procesos uvicorn/vite/node huérfanos).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración; estado neto idéntico: 26 archivos, diff vacío).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 16.5 Veredicto sobre `6d4705f`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 40/42 escenarios PASSED · 2/42 FAILED (S19, S36) · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (check-hygiene = 0, teardown 0 listeners), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 2 fallos del gate E2E sobre `6d4705f`. |

**Conclusión:** sobre el commit `6d4705f`, el gate E2E Human-Like alcanza **40/42 escenarios PASSED** (2/42 FAILED: S19, S36). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `6d4705f`.** Se requiere intervención del `developer` para subsanar los 2 escenarios pendientes (persistencia de edición en visor tras `Guardar`) y alcanzar 42/42 PASSED.

---

## 17. Re-verificación final tras `6654661`

**Commit verificado:** `6654661` (fix(e2e): establecer campos de React via page.evaluate en S19 y S36) — `git rev-parse --short HEAD` → `6654661`. Confirmado antes de ejecutar.

### 17.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `6654661`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README, sobre SQLite aislado bajo `tests/.tmp/`.
  - Los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure); 163,06 s de pared.
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-6654661.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).
- `reports/implementation/IMP2/evidence/`: respaldo previo y restauración tras la corrida (el arnés `run_battery.py` tiene `EVIDENCE` hardcodeado en `IMP2/evidence/`); `diff -rq` idéntico al estado previo, no se sobrescribió `IMP2/evidence/`.

### 17.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 40 | 2 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **42** | **2** |

**Escenarios FAILED (2):** S19, S36.

**Causa raíz de los fallos sobre `6654661`:**
1. **S19** — Visor: edición de cabecera e ítems y persistencia tras F5. Tras pulsar `Guardar`, `issuer_name` no llega a la API real (queda el valor original "Inversiones Ñandú S.A.C."); `_wait_for_receipt_field` agota el timeout.
2. **S36** — «Re-extraer datos» tras edición manual. Same pattern: `page.evaluate()` invocado con 4 argumentos positionales (`TypeError: Page.evaluate() takes from 2 to 3 positional arguments but 4 were given`); el centinela no se persiste y `_wait_for_receipt_field` agota el timeout.

Ambos son defectos de sincronización del arnés en el flujo editar → pulsar `Guardar` → verificar persistencia en la API real (el `fill`/`evaluate` no se recoge en el estado de React antes del clic); son defectos de `tests/e2e/battery.py` que el tester **no puede editar** (regla del addendum). El commit `6654661` no subsana la causa de fondo: la edición escrita en el formulario no se persiste en la API al pulsar `Guardar`. S30 PASSED y `test_e2e_screenshots` PASSED.

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 40/42 escenarios, S30 PASSED, capturas PASSED).

### 17.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. La evidencia `IMP4-T04-e2e-6654661.txt` fue normalizada; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`. `check-hygiene.py` = 0 tras la escritura de evidencia y tras la escritura de este reporte.

### 17.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `Get-NetTCPConnection -State Listen`; procesos Uvicorn y Vite terminados).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración; estado neto idéntico: 26 archivos, diff vacío).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 17.5 Veredicto sobre `6654661`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 40/42 escenarios PASSED · 2/42 FAILED (S19, S36) · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (check-hygiene = 0, teardown 0 listeners), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 2 fallos del gate E2E sobre `6654661`. |

**Conclusión:** sobre el commit `6654661`, el gate E2E Human-Like alcanza **40/42 escenarios PASSED** (2/42 FAILED: S19, S36). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `6654661`.** Se requiere intervención del `developer` para subsanar los 2 escenarios pendientes (persistencia de edición en visor tras `Guardar`) y alcanzar 42/42 PASSED.

---

## 18. Re-verificación final tras `8c4a0f7`

**Commit verificado:** `8c4a0f7` (fix: page.evaluate() en S19 y S36 pasa lista como segundo argumento) — `git rev-parse --short HEAD` → `8c4a0f7`. Confirmado antes de ejecutar.

### 18.1 Ejecución (PASO 1 → PASO 3)

- **PASO 1 — HEAD:** `git rev-parse --short HEAD` → `8c4a0f7`. Confirmado.
- **PASO 2 — Gate E2E real:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` con barrido `continue-on-failure`, 0 muletas (sin `page.route`, `context.route`, mocks, overrides ni credenciales demo; cuentas reales del seed aislado `admin` / `user`).
  - Procesos reales: Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por el arnés `start_environment` con comandos del README, sobre SQLite aislado bajo `tests/.tmp/`.
  - Los 44 nodos ejecutados aunque algunos fallaran (continue-on-failure); 310,27 s de pared.
- **PASO 3 — Evidencia:** salida normalizada guardada en `reports/implementation/IMP4/evidence/IMP4-T04-e2e-8c4a0f7.txt` (P4 = 0: 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`).
- `reports/implementation/IMP2/evidence/`: respaldo previo y restauración tras la corrida (el arnés `run_battery.py` tiene `EVIDENCE` hardcodeado en `IMP2/evidence/`); `diff -rq` idéntico al estado previo (26 archivos), no se sobrescribió `IMP2/evidence/`.

### 18.2 Conteo real de escenarios (42 + S30 + capturas)

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios S00–S42 (`SCENARIOS`) | 42 | 40 | 2 |
| S30 (capturas CA-07) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **42** | **2** |

**Escenarios FAILED (2):** S19, S36.

**Causa raíz de los fallos sobre `8c4a0f7`:**
1. **S19** — Visor: edición de cabecera e ítems y persistencia tras F5. Tras pulsar `Guardar`, `issuer_name` no llega a la API real (queda el valor original "Inversiones Ñandú S.A.C."); `_wait_for_receipt_field` agota el timeout.
2. **S36** — «Re-extraer datos» tras edición manual. Same pattern: tras `Guardar`, el valor centinela no se persiste en la API; `_wait_for_receipt_field` agota el timeout.

Ambos son defectos de sincronización del arnés en el flujo editar → pulsar `Guardar` → verificar persistencia en la API real (la edición escrita en el formulario no se recoge en el estado de React antes del clic); son defectos de `tests/e2e/battery.py` que el tester **no puede editar** (regla del addendum). El commit `8c4a0f7` no subsana la causa de fondo: la edición escrita en el formulario no se persiste en la API al pulsar `Guardar`. S30 PASSED y `test_e2e_screenshots` PASSED.

**100 % PASSED: NO** (requerido 42/42 escenarios; resultado 40/42 escenarios, S30 PASSED, capturas PASSED).

### 18.3 check-hygiene.py

```
check-hygiene: 0 findings (P4=0, no secrets or prohibited indexed files)
```

**P4 = 0:** verificado. La evidencia `IMP4-T04-e2e-8c4a0f7.txt` fue normalizada; 0 rutas absolutas de host, 0 secretos, 0 `/@fs/`. `check-hygiene.py` = 0 tras la escritura de evidencia y tras la escritura de este reporte.

### 18.4 Teardown

- Puertos 8000 y 5173: **0 listeners** tras `stop_environment` del arnés (verificado con `netstat`; solo conexiones `TIME_WAIT` cerradas, procesos Uvicorn y Vite terminados, no hay procesos uvicorn/vite/node huérfanos).
- `%TEMP%`: **0 archivos** (nunca se escribió allí; prohibido).
- `temporary/`: **intacto** (no se borró; G-11 respetado).
- `reports/implementation/IMP2/evidence/`: **no sobrescrito** (backup previo y restauración; estado neto idéntico: 26 archivos, diff vacío).
- `git push`: **no ejecutado** (G-12).
- No se editó código de producto (`backend/`, `frontend/`), pruebas permanentes (`tests/`) ni snapshots.
- No se usaron APIs LLM reales (G-5), ni Docker (G-7).
- `check-hygiene.py = 0` tras la escritura de evidencia (P4 = 0).

### 18.5 Veredicto sobre `8c4a0f7`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real (continue-on-failure, 0 muletas) | **NO-PASSED** | 40/42 escenarios PASSED · 2/42 FAILED (S19, S36) · S30 PASSED · capturas PASSED. No alcanza 100 % PASSED (requerido: 42/42). |
| **CA-09** DoD completo | **NO-PASSED** | Todos los controles de calidad pasan (check-hygiene = 0, teardown 0 listeners), **excepto** el subcriterio "E2E: 0 failed (42 escenarios, 100 % PASSED)", que no se cumple por los 2 fallos del gate E2E sobre `8c4a0f7`. |

**Conclusión:** sobre el commit `8c4a0f7`, el gate E2E Human-Like alcanza **40/42 escenarios PASSED** (2/42 FAILED: S19, S36). S30 PASSED y `test_e2e_screenshots` PASSED. No se alcanza el 100 % PASSED requerido. **CA-08 y CA-09 no se dan por cumplidos sobre `8c4a0f7`.** Se requiere intervención del `developer` para subsanar los 2 escenarios pendientes (persistencia de edición en visor tras `Guardar`) y alcanzar 42/42 PASSED.

---

## 19. Re-verificación final sobre `c4f406e` (2026-11-27)

**HEAD verificado:** `git rev-parse --short HEAD` → `c4f406e`, confirmado antes de ejecutar. `git show --stat HEAD` confirma que el commit toca solo `tests/e2e/battery.py` (S19/S36 con `page.fill`, S24 con selector `.receipt-editor .form-actions button.button-danger`) más el reporte y la evidencia del Developer: **0 cambios en `backend/`, `frontend/`, `docs/` ni snapshots**.

### 19.1 Gate E2E Human-Like real (CA-08)

- **Comando literal:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`.
- **Procesos reales:** Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) arrancados por `start_environment` con los comandos del README, SQLite aislado bajo `tests/.tmp/`, seed sintético `admin`/`user`, navegador Chromium real (canal msedge, headless), sin Docker.
- **0 muletas:** sin `page.route`, `context.route`, mocks, overrides, credenciales demo ni rate-limit alterado. Barrido `continue-on-failure`: los 44 nodos se ejecutaron aunque 2 fallaran. 227,42 s de pared.
- **Evidencia normalizada:** `reports/implementation/IMP4/evidence/IMP4-T04-e2e-opencode-final.txt` (P4 = 0).
- **Restauración del arnés:** `reports/implementation/IMP2/evidence/` respaldado antes y restaurado después; `reports/implementation/IMP/evidence/` (reescrito por S29) también restaurado. `git diff` y `git status --porcelain` vacíos en ambas rutas.

### 19.2 Conteo aritmético de nodos

`S00..S42` son 43 identificadores; `S30` se ejecuta en el grupo CA-07 y no forma parte de la lista `SCENARIOS`, por eso la lista de escenarios tiene **42**. Total de nodos = 42 + 1 (S30) + 1 (`test_e2e_screenshots`) = **44**.

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios `S00..S42` (sin S30) | 42 | 40 | 2 |
| S30 (CA-07: capturas del Visor) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **42** | **2** |

`42 + 1 + 1 = 44` nodos; `40 + 1 + 1 = 42` PASSED. **100 % PASSED: NO.**

### 19.3 Hallazgo bloqueante `TST-IMP4-T04-01` (7 campos obligatorios)

**(1) Comportamiento / reproducción.** S19 (`tests/e2e/battery.py:872`) y S36 (`tests/e2e/battery.py:1324`) fallan de forma determinista al ejecutar el comando de 19.1. En ambos casos el escenario ya superó el polling de persistencia contra la API real y `_wait_for_receipt_field`; tras `page.reload(wait_until="domcontentloaded")` y `page.wait_for_selector("#receipt-issuer_name")`, la llamada `page.input_value("#receipt-issuer_name")` lanza `Page.input_value: Error: Node is not an <input>, <textarea> or <select> element` (`Call log: - waiting for locator("#receipt-issuer_name")`). No es flaky: los dos escenarios fallaron en el mismo punto en esta y en las corridas previas del mismo flujo.

**(2) Causa.** `frontend/src/features/viewer/DocumentView.tsx:373` monta `ReceiptEditor mode={isDraft || editMode ? "edit" : "read"}`; `editMode` es estado local que se reinicia con el remontaje. Tras F5 un comprobante confirmado se renderiza en modo lectura con `<span id="receipt-issuer_name" class="readonly-value">`, elemento sobre el que `input_value()` no aplica. La prueba asume que el modo edición sobrevive a la recarga, supuesto que el producto no ofrece ni el SDD exige: la persistencia real se verifica por API (y esa parte sí pasó).

**(3) Impacto.** CA-08 no alcanza 42/42 escenarios PASSED (40/42); por arrastre, el subcriterio E2E del DoD (CA-09) queda NO-PASSED. No hay impacto en persistencia ni en producto: los valores editados sí llegaron a la API real antes del reload.

**(4) Corrección.** No aplicada por el Tester (prohibido editar `tests/`). Corresponde al Developer, únicamente en `tests/e2e/battery.py`: tras F5, verificar el valor renderizado en modo lectura (`page.locator(".receipt-editor #receipt-issuer_name").inner_text()`) y volver a pulsar «Editar» antes de interactuar con `#receipt-issuer_name` / `.receipt-reextract button`; alternativamente, mantener la aserción de persistencia por API y no exigir `input_value` sin reactivar edición. No se requiere cambio de producto.

**(5) Verificación.** 44 nodos ejecutados: 42 PASSED / 2 FAILED (S19, S36). S30 PASSED y `test_e2e_screenshots` PASSED. Tracebacks y detalle en `IMP4-T04-e2e-opencode-final.txt`. Tras la corrección debe repetirse el gate completo hasta 44/44.

**(6) Superficie.** Solo `tests/e2e/battery.py` (aserción de UI tras recarga). `backend/` y `frontend/` no se tocaron; no hay regresión de producto detectada.

**(7) Incertidumbre pendiente.** S36 interactúa después con `.receipt-reextract button` y `wait_for_function` sobre `.value` de `#receipt-issuer_name`; ambos requieren modo edición tras el reload, por lo que el arreglo del punto (4) debe reactivar «Editar» antes de esos pasos, no solo cambiar la primera aserción.

### 19.4 DoD (CA-09) — controles re-ejecutados

| # | Control | Comando | Resultado | Estado |
|---|---|---|---|---|
| 1 | Backend orden canónico | `cd backend && uv run python -m pytest ../tests/unit ../tests/integration ../tests/evals -q` | 556 passed, 3 skipped, 0 failed | CUMPLE |
| 2 | Backend orden invertido | `cd backend && uv run python -m pytest ../tests/evals ../tests/integration ../tests/unit -q` | 556 passed, 3 skipped, 0 failed | CUMPLE |
| 3 | Frontend Vitest | `cd frontend && pnpm test -- --run` | 30 archivos, 223/223 passed, 0 failed | CUMPLE |
| 4 | Typecheck | `cd frontend && pnpm run typecheck` | 0 errores | CUMPLE |
| 5 | Lint | `cd frontend && pnpm run lint` | 0 errores | CUMPLE |
| 6 | Build | `cd frontend && pnpm run build` | 0 errores; `dist/` generado | CUMPLE |
| 7 | Ruff | `cd backend && uv run ruff check .` | All checks passed | CUMPLE |
| 8 | Mypy strict | `cd backend && uv run mypy --strict` | 82 archivos, 0 issues | CUMPLE |
| 9 | Contratos | `uv run --project backend python tools/scripts/export-contracts.py --check` | 0 drift | CUMPLE |
| 10 | Guardia SHA-256 | `cd backend && uv run python -m pytest ../tests/unit/test_contract_guard.py -q` | 4/4 passed | CUMPLE |
| 11 | `uv audit` | `uv audit --project backend` | 0 vulnerabilidades (72 paquetes) | CUMPLE |
| 12 | `pnpm audit` | `cd frontend && pnpm audit` | 0 vulnerabilidades | CUMPLE |
| 13 | check-hygiene | `uv run --project backend python tools/scripts/check-hygiene.py` | 0 findings (P4=0) tras cada escritura | CUMPLE |
| 14 | E2E 0 failed (CA-08) | ver 19.1 | 42/44 PASSED | **NO CUMPLE** |
| 15 | Teardown | puertos, procesos, `%TEMP%`, `temporary/` | 0 listeners, 0 procesos, 0 artefactos propios en `%TEMP%`, `temporary/` intacto | CUMPLE |
| 16 | IMP2 restaurado | `git diff -- reports/implementation/IMP2/` | vacío; 26 hashes idénticos | CUMPLE |
| 17 | IMP restaurado | `git diff -- reports/implementation/IMP/` | vacío | CUMPLE |
| 18 | Sin push (G-12) | `git remote -v` / historial | sin remotos; 0 push; HEAD `c4f406e` | CUMPLE |

**Notas de ejecución del DoD:**
- Las suites backend se ejecutan con la forma documentada en `README.md` (`uv run python -m pytest ...`); `uv run pytest` directo no expone `app` al cargar `tests/evals/conftest.py`.
- En una primera ejecución de control (sin redirección) pytest creó sus directorios internos `tmp_path` en `%TEMP%`; se eliminaron y ambas suites se repitieron con `TEMP=TMP=PYTEST_DEBUG_TEMPROOT=temporary/IMP4-T04-tester/pytest-tmp`, con idéntico resultado 556/3. Evidencia final: `IMP4-T04-final-backend-canonical.txt` e `IMP4-T04-final-backend-inverted.txt`.

### 19.5 Evidencia producida (append-only; nada previo borrado)

- `IMP4-T04-e2e-opencode-final.txt` — salida E2E normalizada + detalle de S19/S36.
- `IMP4-T04-final-backend-canonical.txt`
- `IMP4-T04-final-backend-inverted.txt`
- `IMP4-T04-final-frontend.txt` (Vitest + typecheck + lint + build)
- `IMP4-T04-final-quality.txt` (ruff, mypy, contratos, guardia, audits)
- `IMP4-T04-final-hygiene.txt`
- `IMP4-T04-final-teardown.txt`

### 19.6 Límites respetados

- No se editó código de producto (`backend/`, `frontend/`), pruebas (`tests/`), snapshots, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md`.
- No se borró `temporary/` (G-11); material efímero en `temporary/IMP4-T04-tester-*`.
- No hubo `git push` (G-12), ni commit; no se instalaron dependencias (G-8); no se usó Docker (G-7); no se llamó a APIs LLM reales (G-5); datos 100 % sintéticos.

### 19.7 Dictamen sobre `c4f406e`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real | **NO-PASSED** | 42/44 nodos PASSED; 40/42 escenarios PASSED; S19 y S36 FAILED por `input_value` sobre `<span>` en modo lectura tras F5 (defecto de la aserción del arnés, no del producto). |
| **CA-09** DoD completo | **NO-PASSED** | 17 de 18 controles en verde; falla solo el subcriterio E2E (CA-08). Los demás controles (backend, frontend, tipado, lint, build, contratos, guardia 4/4, audits, higiene, teardown) cumplen. |

**Conclusión:** sobre `c4f406e` el producto persiste correctamente la edición (verificado contra la API real antes del reload), pero el gate E2E no llega a 44/44 por dos aserciones del arnés que exigen `input_value` cuando el visor abre en modo lectura. **CA-08 y CA-09 quedan NO-PASSED.** Se devuelve al Developer para corregir exclusivamente `tests/e2e/battery.py` (S19/S36) y repetir el gate completo; no se requiere cambio de producto.

---

## 20. Re-verificación final sobre `6e9b034` (2026-11-27)

**HEAD verificado:** `git rev-parse --short HEAD` → `6e9b034`, confirmado antes de ejecutar.

### 20.1 Diff verificado (sin cambios de producto)

- `git show --stat HEAD`: `tests/e2e/battery.py` (+23/-4) y el reporte/evidencia del Developer (`IMP4-T04-developer.md`, `IMP4-T04-e2e-dev-loop2.txt`). Nada más.
- `git diff c4f406e 6e9b034 -- backend frontend docs/sdd tools` → **vacío** (0 líneas): sin cambios en producto, contratos, contratos exportados, lockfiles ni `docs/sdd`.
- Cambio funcional exacto: S19 valida el modo lectura con `inner_text()`, pulsa «Editar» y espera `input#receipt-issuer_name` antes de `input_value`; S36 hace lo mismo, reactiva edición antes de `.receipt-reextract button`, apunta `wait_for_function` a `input#receipt-issuer_name` y repite el patrón tras la segunda recarga. No se debilitó ninguna aserción: la persistencia real por API sigue verificándose además del render.

### 20.2 Gate E2E Human-Like real (CA-08)

- **Comando literal:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`.
- **Entorno:** Uvicorn (127.0.0.1:8000) + Vite (127.0.0.1:5173) reales arrancados por el arnés con los comandos del README, SQLite aislado bajo `tests/.tmp/`, seed sintético `admin`/`user`, Chromium real, `continue-on-failure`, **0 muletas** (sin `page.route`/`context.route`, mocks, overrides ni credenciales demo). 166,29 s.
- **Resultado:** `collected 44 items` → **44 passed, 0 failed, 0 skipped**.
- **Evidencia normalizada:** `reports/implementation/IMP4/evidence/IMP4-T04-e2e-opencode-final-6e9b034.txt` (P4 = 0). El intento NO-PASSED anterior se conserva intacto en `IMP4-T04-e2e-opencode-final.txt` y en la sección 19.

### 20.3 Conteo aritmético

`S00..S42` son 43 identificadores; `S30` pertenece al grupo CA-07 y no está en `SCENARIOS`, por eso la lista de escenarios tiene **42**. Total = 42 + 1 + 1 = **44**.

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios `S00..S42` (sin S30) | 42 | 42 | 0 |
| S30 (CA-07: capturas del Visor) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **44** | **0** |

`42 + 1 + 1 = 44`; **44 PASSED / 0 FAILED**. Conteo del arnés: 43/43 escenarios (42 + S30) y 16 capturas verificadas, con 2 capturas CA-07 renovadas a 1440x900 y legibles. S19 y S36 pasan por efecto real (persistencia en API + render en modo lectura + reactivación de edición).

### 20.4 DoD (CA-09)

| # | Control | Origen | Resultado | Estado |
|---|---|---|---|---|
| 1 | Backend orden canónico | Reutilizado §19 (diff de código vacío) | 556 passed, 3 skipped, 0 failed | CUMPLE |
| 2 | Backend orden invertido | Reutilizado §19 (diff de código vacío) | 556 passed, 3 skipped, 0 failed | CUMPLE |
| 3 | Frontend Vitest | Re-ejecutado | 30 archivos, 223/223, 0 failed | CUMPLE |
| 4 | Typecheck | Re-ejecutado | 0 errores | CUMPLE |
| 5 | Lint | Re-ejecutado | 0 errores | CUMPLE |
| 6 | Build | Re-ejecutado | 0 errores; `dist/` generado | CUMPLE |
| 7 | Ruff | Re-ejecutado | All checks passed | CUMPLE |
| 8 | Mypy strict | Re-ejecutado | 82 archivos, 0 issues | CUMPLE |
| 9 | Contratos | Re-ejecutado | 0 drift | CUMPLE |
| 10 | Guardia SHA-256 | Re-ejecutado | 4/4 passed | CUMPLE |
| 11 | `uv audit` | Reutilizado §19 (lockfile sin cambios) | 0 vulnerabilidades (72 paquetes) | CUMPLE |
| 12 | `pnpm audit` | Reutilizado §19 (lockfile sin cambios) | 0 vulnerabilidades | CUMPLE |
| 13 | check-hygiene | Re-ejecutado | 0 findings (P4=0) tras cada escritura | CUMPLE |
| 14 | E2E 0 failed (CA-08) | Re-ejecutado | 44/44 PASSED | CUMPLE |
| 15 | Teardown | Re-ejecutado | 0 listeners, 0 procesos, 0 artefactos propios en `%TEMP%`, `temporary/` intacto | CUMPLE |
| 16 | IMP2 restaurado | Re-ejecutado | diff y status vacíos; 26 hashes idénticos | CUMPLE |
| 17 | IMP restaurado | Re-ejecutado | diff y status vacíos; 47 hashes idénticos | CUMPLE |
| 18 | Sin push (G-12) | Verificado | sin remotos; 0 push; HEAD `6e9b034` | CUMPLE |

**Justificación de reutilización:** `git diff c4f406e 6e9b034 -- backend frontend docs/sdd tools` está vacío, por lo que el código backend/frontend y los lockfiles son idénticos a los de la sección 19, donde ambas suites backend (556/3) y ambos audits dieron 0 fallos. `tests/e2e/battery.py` solo se importa desde `tests/e2e/` y no interviene en `tests/unit`, `tests/integration` ni `tests/evals`.

**Evidencia DoD de esta corrida:** `reports/implementation/IMP4/evidence/IMP4-T04-final-dod-6e9b034.txt` (ruff, mypy, guardia, contratos, Vitest, typecheck, lint, build).

### 20.5 Teardown

- Listeners en 8000/5173: **0**; procesos `uvicorn`: **0**; procesos `node` con `vite`: **0** (el único `node.exe` es el del harness, ajeno).
- `%TEMP%`: **0 artefactos propios**. Solo preexiste `pytest-of-<usuario>/pytest-136` (2026-11-26, ajeno a esta sesión) y `cv_debug.log` (log de Microsoft Office, externo). La corrida E2E no creó directorios de pytest ni temporales del proyecto.
- `temporary/`: **intacto** (no se borró; G-11 respetado); material efímero en `temporary/IMP4-T04-tester-6e9b034/`.
- `git push`: **no ejecutado** (sin remotos configurados; G-12).

### 20.6 Restauración de evidencias históricas

- `reports/implementation/IMP2/evidence/`: respaldado antes de la corrida (26 archivos) y restaurado con `git checkout --`; `git diff` y `git status --porcelain` **vacíos**; **26 hashes SHA-256 idénticos**.
- `reports/implementation/IMP/evidence/` (reescrito por S29): respaldado (47 archivos) y restaurado; `git diff` y `git status --porcelain` **vacíos**; **47 hashes idénticos**.

### 20.7 Límites respetados

- No se editó producto (`backend/`, `frontend/`), pruebas (`tests/`), snapshots, `docs/images/`, `STATE.md` ni `docs/sdd/tasks.md`.
- No hubo commit ni push; sin dependencias nuevas (G-8), sin Docker (G-7), sin APIs LLM reales (G-5); datos 100 % sintéticos.
- Las 2 capturas CA-07 de `docs/images/` son reescritas por el arnés oficial en cada corrida (ya estaban modificadas antes de la sesión); el Tester no las editó a mano.

### 20.8 Dictamen sobre `6e9b034`

| Criterio | Veredicto | Detalle |
|---|---|---|
| **CA-08** Gate E2E Human-Like real | **PASSED** | 44/44 nodos PASSED (42 escenarios + S30 + `test_e2e_screenshots`), 0 FAILED, 0 skipped; 0 muletas; datos sintéticos; evidencia P4 = 0. |
| **CA-09** DoD completo | **PASSED** | 18/18 controles en verde: backend 556/3 en ambos órdenes, frontend 223/223, typecheck/lint/build 0, ruff/mypy 0, contratos 0 drift, guardia 4/4, audits 0, higiene 0, teardown 0, IMP2/IMP restaurados, 0 push. |

**Conclusión:** las correcciones de `tests/e2e/battery.py` en `6e9b034` subsanan los dos fallos de la sección 19 sin debilitar aserciones ni tocar producto. El gate E2E queda en **44/44 PASSED** y el DoD completo en verde. **CA-08 = PASSED** y **CA-09 = PASSED** sobre `6e9b034`.
