# IMP15-T03 — Verificación independiente del Tester (P-05-IMP15)

- **Bloque:** `P-05-IMP15` · **Tarea:** `IMP15-T03` · **Riesgo:** 3
- **Rol:** `Tester` independiente en sesión hija separada (sin suplantación).
- **Base verificada:** `HEAD d9429bac2545ddfb44697dd0cad778a99fe227ee` (`test(IMP15-T03)`), producto `627decf7df08622d3f03edb4d621495a273b870f` (`IMP15-T02`) + `3b74d98` (`IMP15-T01`) sobre `77d88a7b6381edcb8380dbdb21aa62bc539e4d8c` (`P-05-IMP14`). 3 commits locales, sin remoto ni `push`.
- **Paquete:** `docs/sdd/packages/P-05-IMP15-ocr-sunat-formats-date-dupes-ux.md` · **Criterios:** `CA-01`..`CA-03`.
- **Fecha:** `2026-12-07` · **Datos:** 100 % sintéticos · **P4 = 0** · sin Docker, sin LLM reales.
- **G-11 ESTRICTO:** `temporary/` no fue leído, modificado ni eliminado; no se ejecutó ningún `Remove-Item`. Material efímero solo en `tests/.tmp/tester-imp15/`.
- **Dictamen:** **`CONFORME / PASSED`** — `CA-01`, `CA-02` y `CA-03` `PASSED`; Gate E2E **89/89**; `0 pageerror`; `0 HTTP 5xx`; 0 hallazgos bloqueantes.

> La conformidad se emite contra el paquete aprobado y la evidencia reproducida en vivo, no contra la interpretación del implementador. No se editó producto, pruebas permanentes, contratos, `STATE.md`, `docs/sdd/` ni `docs/images/`.

---

## 1. Entorno y método

| Elemento | Verificación |
|---|---|
| Servidores | `Uvicorn` (`127.0.0.1:8000`) + `Vite` (`127.0.0.1:5173`) reales, arrancados con el runtime del arnés (`tests/e2e/support/runtime.py`). |
| Persistencia | SQLite aislada por corrida en `tests/.tmp/e2e-<uuid>/` (fuera de `data/` y de `temporary/`). |
| Navegador | `msedge` real, headless, viewport `1440x900`, locale `es-ES`. |
| Sin muletas | `0` `page.route`/`context.route`, `0` respuestas simuladas, `0` clics `force`, `0` overrides de rate-limit ni credenciales demo. |
| Fixtures | 6 arquetipos SUNAT generados con `PyMuPDF` (texto 100 % sintético) y 1 imagen sintética con rotación EXIF = 6, generados en el workdir efímero. |
| Método | Gate E2E oficial (`tests/e2e/test_e2e_battery.py`) + script propio de verificación independiente `tests/.tmp/tester-imp15/live_verify.py` (solo lectura de producto; 0 ediciones). |

---

## 2. Resultado por criterio

| Criterio | Resultado | Evidencia principal |
|---|---|---|
| **`CA-01`** — Alerta de duplicado solo con `Conservar ambos` / `Reemplazar anterior`; fila con `Volver a cargar` / `Eliminar`; lote bloqueado hasta decidir/eliminar y desbloqueado después | **`PASSED`** | `evidence/IMP15-T03-tester-live.json` (`ca01`), `IMP15-T03-tester-ca01-1440-{light,dark}.png`, Gate `S85` |
| **`CA-02`** — Fechas de emisión/vencimiento como texto `AAAA-MM-DD` sin `type=date` ni icono, valor completo visible, inválida rechazada sin `PATCH`, válida persistida | **`PASSED`** | `evidence/IMP15-T03-tester-live.json` (`ca02`), `IMP15-T03-tester-ca02-1440-{light,dark}.png`, Gate `S86` |
| **`CA-03`** — OCR EXIF + parser SUNAT multi-formato: 6 arquetipos (ticket 80 mm, A4 2 columnas, Nubefact, Efact/OSE, SUNAT SOL, crédito con vencimiento) con emisión, moneda, pago, emisor, cliente, subtotal, IGV, total e ítems; imagen rotada con EXIF | **`PASSED`** | `evidence/IMP15-T03-tester-live.json` (`ca03`), Gate `S87`, `IMP15-T03-tester-e2e-sunat-focused.txt` (suite `IMP15-T01`) |

---

## 3. `CA-01` — Duplicados sin acciones redundantes (en vivo)

Flujo humano real: login, `Biblioteca` → `Importar carpeta` con **2 copias** de un ticket sintético (`duplicado-a.pdf` / `duplicado-b.pdf`, número `B049-00000123` ya confirmado por la importación de `CA-03`) → `/import-review`.

- **Alerta:** `data-testid="import-duplicate-actions"` contiene **exactamente 2 botones** con textos exactos `Conservar ambos` y `Reemplazar anterior`.
- **Acciones retiradas:** `Cargar nuevamente` y `Eliminar del lote` **no aparecen** en el texto del listado.
- **Acciones de fila:** cada fila conserva `Revisar`, `Volver a cargar <archivo>` y `Eliminar <archivo>`.
- **Bloqueo inicial (2 pendientes):** `import-save-blocked` visible («Quedan 2 duplicados sin resolver»); `Aceptar y guardar todo el lote` (superior e inferior) deshabilitado.
- **Bloqueo con 1 pendiente:** tras `Conservar ambos` en la primera fila (`aria-pressed="true"`), el lote **sigue bloqueado**.
- **Desbloqueo:** tras `Eliminar` la segunda fila, el borrador desaparece (`GET /api/v1/documents/{id}` → **404**) y ambos botones quedan habilitados.
- **Cierre:** «Aceptar y guardar todo el lote» navega a `/library` y el documento restante queda `review_status=confirmed` (verificado por API).

Conclusión: la alerta ya no duplica acciones y el bloqueo/desbloqueo del lote es real y observable.

## 4. `CA-02` — Fechas ISO como texto, validación y persistencia (en vivo)

En el visor editable de un comprobante real:

- `#receipt-issue_date` / `#receipt-due_date` son `INPUT` con `type="text"`, `inputmode="numeric"` y `placeholder="AAAA-MM-DD"`; `.receipt-editor input[type=date]` = **0**.
- `2026-05-22` se muestra **completo**, sin recorte (`scrollWidth <= clientWidth + 1`); capturas Claro y Oscuro 1440 lo evidencian sin icono de calendario.
- `2026-02-30` (fecha inexistente): aparece `#receipt-issue_date-error` con «La fecha debe ser una fecha real con formato AAAA-MM-DD», `aria-invalid="true"` y `aria-describedby` correcto; **0 `PATCH`** enviados.
- Fechas válidas `2026-05-22` / `2026-06-30`: **1 `PATCH` 200**, persistencia comprobada por API (`issue_date`, `due_date`) y tras `F5` en el visor.

## 5. `CA-03` — Parser SUNAT multi-formato y EXIF (en vivo)

Importación real por `POST /api/v1/documents` (ingesta + parser reales, `review_status=confirmed`) de 6 PDF sintéticos; todos los campos esperados coinciden con los del paquete:

| Arquetipo | Número | Emisión | Vencimiento | Moneda | Pago | Emisor / Cliente | Subtotal · IGV · Total | Ítems |
|---|---|---|---|---|---|---|---|---|
| Ticket 80 mm | `B049-00000123` | `2026-05-15` | — | `PEN` | `Contado` | Bodega Sintetica E.I.R.L. / Ana García (DNI 87654321) | `11.44` · `2.06` · `13.50` | 2 (`10.00`, `3.50`; `UNI`) |
| A4 2 columnas | `E001-00000042` | `2026-06-03` | `2026-07-03` | `PEN` | `Crédito` | Clinica Sintetica S.A.C. / Constructora Andina S.A.C. (RUC) | `200.00` · `36.00` · `236.00` | 2 (`100.00`, `100.00`) |
| A4 Nubefact | `F001-00001234` | `2026-12-07` | — | `PEN` | `Contado` | NUBEFACT SOLUCIONES S.A.C. / Constructora Andina S.A.C. | `200.00` · `36.00` · `236.00` | 2 (`NIU`/`ZZ`; `1.000`/`2.500`; `118.00`, `118.00`; descripción multilínea unida) |
| A4 Efact/OSE | `E001-00000042` | `2026-06-03` | `2026-07-03` | `USD` | `Crédito` | Efact Servicios S.A.C. / Constructora Lima S.A.C. | `175.00` · `31.50` · `206.50` | 2 (`UND`; `100.00`, `75.00`) |
| A4 SUNAT SOL | `E001-1472` | `2026-08-14` | `2026-09-14` | `PEN` | `Crédito` | Servicios SUNAT S.A.C. / Juan Pérez (RUC) | `1100.00` · `198.00` · `1298.00` | 2 (`1.000`/`2.000`; `100.00`, `1000.00`) |
| Crédito con vencimiento | `F001-00009999` | `2026-04-30` | `2026-05-30` | `PEN` | `Crédito` | Distribuidora Andina S.A.C. / Cliente Crédito S.A.C. | `1380.00` · `248.40` · `1628.40` | 2 (`1180.00`, `590.00`; 6 columnas) |

- Emisión diferenciada de vencimiento en los 3 arquetipos que traen ambas fechas (SUNAT SOL: `2026-08-14` ≠ `2026-09-14`).
- **Imagen rotada con EXIF = 6:** el OCR endereza la imagen (`ImageOps.exif_transpose`) y extrae con `RapidOCR ONNX CPU`: `B017-00000777`, emisión `2026-09-09`, moneda `PEN`, emisor `Bodega Rotada E.I.R.L.`, cliente `Rosa Quispe`, subtotal `60.00`, IGV `10.80`, total `70.80` y 2 ítems. `payment = null` **correcto**: el fixture no imprime forma de pago (no se inventa un valor).

Nota de honestidad del arnés propio: la API serializa cantidades `1.0000` como `1.000`; la comparación se hizo por igualdad decimal (`Decimal("1.0000") == Decimal("1.000")`), no por cadena. No es un defecto de producto.

---

## 6. Gate E2E Human-Like (oficial)

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP15/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP15-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado |
|---|---|
| Nodos | **89/89 `PASSED`** (87 escenarios + `S30` + `test_e2e_screenshots`; `counts.total=88`, `failed=0`) |
| Duración | `594.05 s` (0:09:54) |
| `S85` / `S86` / `S87` | `PASSED` (10.703 s / 5.500 s / 7.641 s) |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| HTTP 4xx | 120, todas por flujos esperados de autenticación/rechazo (fuera del Gate también `401` de `auth/me` previo al login) |
| Capturas | 16 verificadas; 2 del visor regeneradas (Claro/Oscuro, 1440x900) |

Evidencias: `IMP15-T03-tester-e2e-{green.txt,results.json,results.txt,console.json,console.txt}`.
`docs/images/` y las evidencias ajenas de `IMP13` que el arnés reescribe se **restauraron a `HEAD` con `git checkout`**, sin diff residual.

---

## 7. Suites permanentes y estáticos

| Suite / check | Resultado |
|---|---|
| Backend canónico (`tests/unit tests/integration tests/evals -q`) | **905 passed, 3 skipped** (`536.04 s`) |
| Backend invertido (`tests/evals tests/integration tests/unit -q`) | **905 passed, 3 skipped** (`430.00 s`) |
| Aritmética backend | `815 + 90 = 905`; `90 = 83 parser + 7 OCR` (`IMP15-T01`) |
| Frontend `pnpm test` | **75 archivos / 600 pruebas PASSED** (`120.17 s`) |
| Aritmética frontend | `590 + 10 = 600` (`imp15-t02-designer.test.tsx`) |
| `pnpm typecheck` (`tsc --noEmit`) | 0 errores |
| `pnpm lint` (`eslint src`) | 0 errores |
| `pnpm build` | OK (aviso preexistente de chunk > 500 kB; sin cambiar el límite) |
| `ruff check backend` | `All checks passed!` |
| `mypy --strict backend/app tools/scripts` | **0 issues en 96 archivos** |
| `export-contracts.py --check` | Contratos sincronizados y hashes válidos (**0 drift**) |
| `tests/unit/test_contract_guard.py` | **4/4 PASSED** |
| `openapi-v1.json` | **42 operaciones / 42 `operationId` únicos** |
| `uv audit --project backend` | **0 vulnerabilidades** (74 paquetes; 75 resueltos) |
| `pnpm audit` (frontend) | **1 LOW `minimatch`** (`>=11.0.6 <=11.0.9`, vía `eslint`, **dev**). Deuda preexistente de `P-05b`; **no se parcheó** y no se declara riesgo aceptado (no hay `G-10`). |

---

## 8. TDD observado

| Bloque | RED | GREEN |
|---|---|---|
| Backend `IMP15-T01` | **44 failed / 46 passed** con código productivo en stash (`IMP15-T01-red.txt`) | **90/90** nuevas + 905 backend canónico/invertido |
| Frontend `IMP15-T02` | **8 fallidas / 2 pasadas** de 10 en `imp15-t02-designer.test.tsx` | **42/42** focalizado + **600/600** total |
| Gate `IMP15-T03` | — | `S85`..`S87` nuevas + 89/89 |

---

## 9. Alcance, higiene y teardown

- **Rango `77d88a7..d9429ba` (3 commits):** producto `backend/app/adapters/ocr/local_ocr.py`, `backend/app/domain/receipts.py`, `frontend/src/features/library/ImportReviewView.tsx`, `frontend/src/features/viewer/ReceiptEditor.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`; pruebas `tests/unit/ingestion/test_imp15_*`, `tests/frontend/imp15-t02-designer.test.tsx`, ajustes `imp7-*`/`imp12-*`, `tests/e2e/battery.py`; paquete SDD y reportes/evidencias.
- **Fuera de alcance (sin cambios):** `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias (`backend/pyproject.toml`, `uv.lock`, `frontend/package.json`), Docker y LLM.
- **Árbol de trabajo al cierre de esta verificación:** solo `.pi/` local no versionado, `reports/audits/IMP15/` (Auditor), mis evidencias `IMP15-T03-tester-*` y `docs/architecture/04-api-and-component-contract.md` en edición **concurrente por la sesión de cierre** (sincroniza `L03` del Auditor); ningún cambio de producto respecto de `d9429ba`.
- **Higiene:** `check-hygiene.py` → **0 findings (P4 = 0)** antes y después de escribir evidencias; salidas normalizadas, sin rutas absolutas del host ni secretos.
- **Teardown:** `port 8000: 0 listeners` · `port 5173: 0 listeners` · workdir efímero eliminado; 0 procesos propios activos.
- **G-11:** `temporary/` intacto; 0 `Remove-Item`; 0 acceso a su contenido.
- **Git:** 0 `commit` y 0 `push` por parte del Tester.

---

## 10. Observaciones no bloqueantes

1. **`L03` del Auditor (documentación):** en `HEAD d9429ba`, `docs/architecture/04-api-and-component-contract.md:121` aún describía las tres acciones antiguas. La sesión de cierre ya está aplicando la corrección en el árbol de trabajo; debe quedar incluida en el commit de cierre. No afecta `CA-01..CA-03` (código/pruebas ya coherentes).
2. **Reservas `LOW`/`INFO` del Auditor** (`READY_WITH_CONCERNS`, **0 `CRITICAL` / 0 `HIGH` / 0 `MEDIUM` / 4 `LOW` / 7 `INFO`): `L01` tolerancia de filas OCR con caja alta, `L02` fecha impresa tras los ítems no usada, `L04` posible doble conteo de cargos anidados; `I01` teclado numérico móvil sin guion, `I06` matriz de navegadores limitada a `msedge`. Ninguna bloquea el paquete; quedan para `P-05b` sin `G-10`.
3. **`pnpm audit` LOW (`minimatch`, dev):** deuda preexistente; se reporta con alcance (solo tooling de `eslint`) y no se parchea en esta tarea.
4. **Capturas:** la evidencia del Gate reescribe capturas canónicas de `docs/images` y de `IMP13`; se restauraron a `HEAD`. Las capturas propias de este informe viven solo en `reports/implementation/IMP15/evidence/`.

---

## 11. Dictamen

**`CONFORME / PASSED`**

- `CA-01` `PASSED`: alerta con solo `Conservar ambos`/`Reemplazar anterior`, fila con `Volver a cargar`/`Eliminar`, lote bloqueado hasta decidir/eliminar y desbloqueado después.
- `CA-02` `PASSED`: fechas ISO de texto sin icono, valor completo visible, inválida rechazada sin `PATCH`, válida persistida y visible tras `F5`.
- `CA-03` `PASSED`: 6 arquetipos SUNAT importados en vivo con campos e ítems correctos y EXIF enderezado por el OCR.
- Gate E2E **89/89**, backend **905+905** (+3 skipped), frontend **600/600**, estáticos/contratos/audits con el alcance declarado, higiene 0, teardown 0, `temporary/` intacto y 0 `push`.

- Tester: `tester` (OpenCode Harness) · `2026-12-07`
