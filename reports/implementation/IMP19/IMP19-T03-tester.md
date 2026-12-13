# IMP19-T03 · Tester independiente — verificación en vivo de `CA-01`..`CA-05`

| Campo | Valor |
|---|---|
| **Proyecto** | DocLenz |
| **Paquete** | `P-05-IMP19` (Login sin «SUNAT», progreso real de carpeta, fechas `DD-MM-AAAA`, orden por emisión, fecha en selector de respaldo) |
| **Tarea** | `IMP19-T03` (Auditor + Tester independientes + Gate E2E) — parte Tester |
| **HEAD verificado** | `a612f86` (`feat(IMP19-T02): live folder progress, DMY dates and restore option detail`) |
| **Base del paquete** | `fb4eb68` (`P-05-IMP18`) |
| **Fecha** | `2026-12-12` |
| **Alcance de escritura** | `tests/e2e/` + este reporte y `reports/implementation/IMP19/evidence/` |
| **Dictamen** | **`CONFORME`** (`CA-01`..`CA-05` PASSED, Gate E2E 100 % PASSED) |

> Datos 100 % sintéticos. Sin `page.route`/`context.route`, sin mocks, sin overrides de rate-limit y sin credenciales demo: Uvicorn (8000) + Vite (5173) reales, SQLite aislada bajo `tests/.tmp/`, cuentas del `seed` aislado y fixtures generados por el arnés. Las rutas del host se normalizan a `<PROJECT_ROOT>`; no se usó `%TEMP%` ni `temporary/`.

---

## 1. Cómo se ejecutó

```powershell
# desde <PROJECT_ROOT>
$env:DOCLENZ_E2E_EVIDENCE_DIR='reports/implementation/IMP19/evidence'
$env:DOCLENZ_E2E_EVIDENCE_STEM='IMP19-T03-e2e'
uv run --project backend python -m pytest -c backend/pyproject.toml tests/e2e/test_e2e_battery.py -q
```

- Navegador real: Chromium `msedge` (canal local), headless.
- La batería arranca y detiene los dos procesos reales por sí misma (`tests/e2e/support/runtime.py`) y garantiza el teardown de 8000/5173.
- Evidencia: `IMP19-T03-e2e-results.{json,txt}`, `IMP19-T03-e2e-console.{json,txt}`, `IMP19-T03-e2e-green.txt` y las capturas `IMP19-T03-tester-*`.

## 2. Adaptación del Gate existente (solo `tests/e2e/`)

El nuevo flujo manual de carpeta usa el endpoint `documents/import-folder/stream` (NDJSON) y las fechas visibles pasaron a `DD-MM-AAAA`. Se actualizaron las esperas y aserciones **sin debilitar garantías**:

| Archivo/lugar | Cambio de arnés | Motivo |
|---|---|---|
| `_format_uploaded_at` / `_UPLOADED_CELL_PATTERN` | `DD-MM-AAAA HH:MM` | Formato real de la UI y Excel |
| `S09` | Espera la respuesta `profile_id=boleta` + enlace real del documento (antes `wait_for_timeout(400)`) | Elimina carrera del filtro con el nuevo orden |
| `S16`/`S39`/`S42` | Ruta manual continúa esperando `/import-review`; se registran ambos endpoints (`import-folder` y `import-folder/stream`) | El endpoint legado sigue existiendo; el nuevo se mide en `S102` |
| `S39`/`S42`/`S58` | Tras aceptar el lote: `Todos` (`page_size=1000`) + espera del enlace real del documento | El orden por emisión puede dejar filas fuera de la página 10; no se relaja la comprobación de persistencia |
| `S57` | Texto vivo `Importando archivo X de N (P %) — nombre` | Copy real de `library.importFolder.progress.live` |
| `S70` | Emisión visible `DD-MM-AAAA`, carga `DD-MM-AAAA HH:MM`, `number_format` `DD-MM-YYYY` y carga como texto | `CA-03` + Excel |
| `S78` | Espera a que la lista de respaldos resuelva antes de contar filas | Elimina carrera de hidratación (no cambia el resultado esperado) |
| `S83` | Historial de Evals en `DD-MM-AAAA HH:MM` (dos bloques) | `CA-03` |
| `S86` | Reescrito: placeholder `DD-MM-AAAA`, valor `22-05-2026`, inválida `30-02-2026` sin PATCH, PATCH ISO y lectura DMY | `CA-03` |
| `S87`/`S34` | Fechas esperadas en el visor (`DD-MM-AAAA`) | `CA-03` |
| `S88`/`S92` | Eyebrow nuevo sin «SUNAT» (ES/EN) + aserción explícita de ausencia | `CA-01` |
| `S56`/`S72` | Los observadores de red reconocen además `import-folder/stream` | Cobertura del endpoint nuevo |

Escenarios nuevos: `S101`..`S105` (105 escenarios + `S30` + `test_e2e_screenshots` = **107 nodos pytest**).

No se tocó código de producto, `tests/frontend`, `tests/integration`, `tests/unit`, `STATE.md`, `docs/sdd/tasks.md`, `temporary/`, `IMP/`, `IMP2/` ni `docs/images/`.

## 3. Resultado por criterio

| CA | Escenario | Resultado | Evidencia verificable |
|---|---|---|---|
| **CA-01** Login sin «SUNAT» | `S101` (+ `S88`, `S92`) | **PASSED** | Eyebrow ES `COMPROBANTES · BOLETAS Y FACTURAS` y EN `RECEIPTS · INVOICES & SALES RECEIPTS`; `SUNAT` ausente del `body`; `scrollHeight == innerHeight` en 1366×768 y 1440×900; `overflow = 0` en 360×800; 6 capturas Claro/Oscuro |
| **CA-02** Progreso real de carpeta | `S102` | **PASSED** | 1 POST `documents/import-folder/stream` `200` `application/x-ndjson`; 0 llamadas al endpoint legado; muestras `0/3 → 1/3 → 2/3 → 3/3`; 2 muestras intermedias con `Importando archivo X de 3 (P %) — nombre`; `100 %` (`Lote procesado al 100 % (3 archivos).`) pintado en `atNavigation` antes de `/import-review`; modal 758×596 con `scrollHeight == clientHeight` en 1440×900 y 1366×768; carpeta vacía → 0/0 sin error |
| **CA-03** Fechas `DD-MM-AAAA` | `S103` (+ `S70`, `S86`, `S87`, `S58`, `S83`) | **PASSED** | Visor lectura/edición `22-05-2026`/`30-06-2026` con placeholder `DD-MM-AAAA`; PATCH viaja `2026-05-22`/`2026-06-30` y API persiste ISO; Biblioteca emisión `22-05-2026` y carga `12-12-2026 21:20`; Búsqueda `22-05-2026`; Revisión de lote `15-05-2026`; Evals `DD-MM-AAAA HH:MM`; opción de respaldo con fecha/hora; Excel `number_format` `DD-MM-YYYY` en emisión/vencimiento y carga como texto `DD-MM-AAAA HH:MM`; `date_from`/`date_to` ISO siguen incluyendo/excluyendo correctamente |
| **CA-04** Orden por emisión | `S104` (+ `S09`, `S39`, `S42`, `S58`) | **PASSED** | `2026-09-01` > `2026-07-10` (desempate `created_at DESC, id DESC`) > `2026-03-15` > nulo final; API y filas reales de Biblioteca con el mismo orden; editar `issue_date` a `2027-01-05` reubica la fila al primer puesto y muestra `05-01-2027` |
| **CA-05** Fecha en selector de respaldo | `S105` (+ `S103`) | **PASSED** | `doclenz-backup-20261212-01.zip · 12-12-2026 21:20 · 895,4 KB` y legado `doclenz-backup-1f9822…zip · 12-12-2026 21:20 · 126 B`, con `value = filename`; ES/EN, Claro/Oscuro, 360 px con `overflow = 0` |

## 4. Gate E2E Human-Like

| Métrica | Valor |
|---|---|
| Escenarios | **106 / 106 PASSED** (105 `Sxx` + `S30`) |
| Nodos pytest | **107 / 107 PASSED** (`106` parametrizados + `test_e2e_screenshots`) |
| Duración | `749.17 s` |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| Capturas `docs/images` | 2 renovadas (`imp-05-viewer-receipt-items-{light,dark}.png`) + 14 preexistentes verificadas; **restauradas a HEAD tras el Gate** |
| Teardown | `port 8000: 0 listeners`, `port 5173: 0 listeners`, workdir aislado eliminado |
| Muletas | 0 (`page.route`, `context.route`, mocks y overrides: 0) |

Resultado: `IMP19-T03-e2e-green.txt` (GREEN 106/106) y `IMP19-T03-tester-pytest.txt` (`107 passed`).

## 5. Suites, estáticos, contratos y auditorías

| Verificación | Resultado |
|---|---|
| Backend canónico (`tests/unit`, `integration`, `evals`) | **988 passed, 3 skipped** |
| Backend invertido (`evals`, `integration`, `unit`) | **988 passed, 3 skipped** |
| Frontend (`pnpm test`) | **709 / 709** |
| `ruff check .` | 0 |
| `mypy --strict` | 0 (92 archivos) |
| `tsc --noEmit` | 0 |
| `eslint src` | 0 |
| `pnpm build` | OK (warning de chunk > 500 kB preexistente) |
| Contratos (`export-contracts.py --check`) | 0 drift, hashes válidos |
| Guardia de contratos | **4 / 4** |
| `operationId` | **44** operaciones, **44** únicas (incluye `import_folder_stream`) |
| `uv audit` | 0 (74 paquetes) |
| `pnpm audit` | **1 LOW** (`minimatch`, dev) heredado; deuda de `P-05b`, **sin** `G-10` |
| `check-hygiene.py` | **0 findings (P4 = 0)** |

## 6. Higiene, teardown y separación de activos

- `check-hygiene.py = 0` tras escribir este reporte y la evidencia.
- 0 listeners en 8000/5173 y 0 procesos propios al finalizar.
- `temporary/` **intacto** (sin `Remove-Item`); `IMP/`, `IMP2/` y `docs/images/` sin cambios netos.
- Evidencias normalizadas: sin rutas absolutas del host ni secretos; IDs/UUID sintéticos.
- Solo se modificó `tests/e2e/battery.py`; el producto no cambió.

## 7. Observaciones

1. **`pnpm audit` LOW (`minimatch`, dev)**: preexistente y ya diferido a `P-05b`; no es regresión de `IMP19`. No se declara aceptación de riesgo (`G-10` no existe para este ítem).
2. **Escenarios que escriben capturas con nombres de fases previas** (`IMP16-…`, `IMP17-…`, `IMP18-…`, `IMP5-…`): comportamiento histórico del arnés; en esta corrida quedaron dentro de `reports/implementation/IMP19/evidence/` (no se reescribieron evidencias de `IMP12`/`IMP13`, restauradas a HEAD).
3. **Ajustes de espera** (`S09`, `S39`, `S42`, `S58`, `S78`): corrigen carreras/orden de página con el nuevo orden por emisión; las aserciones de persistencia y de contenido se mantuvieron o se hicieron más específicas.
4. Los tres subset-runs (`IMP19-T03-tester-subset*`) se conservaron como evidencia de la adaptación del arnés antes del Gate final; no forman parte del veredicto.

## 8. Dictamen

**`CONFORME`** — `CA-01`, `CA-02`, `CA-03`, `CA-04` y `CA-05` **PASSED** en vivo con Playwright real (0 muletas), Gate E2E **106/106** (107 nodos), 0 `pageerror`, 0 HTTP 5xx, suites/estáticos/contratos/auditorías en verde (salvo el LOW dev heredado), higiene **0** y teardown completo. Sin commit ni push.
