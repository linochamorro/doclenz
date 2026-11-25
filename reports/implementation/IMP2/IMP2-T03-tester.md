# IMP2-T03 — Dictamen del Tester independiente

- **Tarea:** `IMP2-T03` — Gate E2E Human-Like final + capturas del Visor + cierre del bloque `P-05-IMP2`.
- **Criterios:** `CA-06` (≥ 36 escenarios o 31 + ≥ 6 nuevos, 100 % PASSED, 0 muletas), `CA-07` (2 capturas renovadas), `CA-08` (calidad en 0), `CA-09` (teardown y límites).
- **Rol:** Tester independiente · **Fecha:** `2026-11-24` · **Riesgo:** 2.
- **Evidencias propias:** `reports/implementation/IMP2/evidence/IMP2-T03-tester-{e2e-rerun,quality,verification}.txt`.
- **Higiene:** `check-hygiene.py = 0 findings (P4 = 0)` tras cada escritura de evidencia y del reporte · **Datos:** 100 % sintéticos (0 reales).
- **Independencia:** no se editaron código, pruebas ni reportes ajenos. La evidencia canónica del Developer fue respaldada antes de la reejecución y restaurada byte a byte (hash verificado) al terminar. Solo se escribieron este reporte y las tres evidencias `IMP2-T03-tester-*.txt`.

---

## DICTAMEN FINAL: **PASSED**

`CA-06 PASSED` · `CA-07 PASSED` · `CA-08 PASSED` · `CA-09 PASSED`. 0 fallos bloqueantes, 0 regresiones, 0 muletas, 0 aserciones de ausencia usadas como base del veredicto. Aritmética verificada por re-collect y reejecución independiente.

---

## 1. `CA-06` — Gate E2E Human-Like real (verificado por reejecución)

| # | Verificación reejecutada por el Tester | Resultado |
|---:|---|:---:|
| 1 | Re-collect `battery.py::SCENARIOS` | 36 entradas (`S00`–`S29` = 30, `S31`–`S36` = 6) + `S30` (capturas, registrado en `run_battery.py`) → **37** |
| 2 | Aritmética del umbral | 31 previos (`S00`–`S30`) + 6 nuevos (`S31`–`S36`) = **37 ≥ 36** y **6 ≥ 6** nuevos |
| 3 | Reejecución completa `python tests/e2e/run_battery.py` | **37/37 PASSED · 0 FAILED · 16 capturas · EXIT_CODE = 0** |
| 4 | Arranque literal | `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` desde `backend/` y `pnpm dev --host 127.0.0.1 --port 5173` desde `frontend/` (ídem README §4–5), contra SQLite aislado en `tests/.tmp/`, cuentas sintéticas del seed (`admin`/`user`), sin Docker |
| 5 | `continue-on-failure` | `run_battery.py` captura la excepción por escenario y sigue; los 37 se registran en la primera corrida |
| 6 | Cero muletas | Búsqueda en `tests/e2e/**`: ÚNICAS coincidencias de `page.route`/`context.route`/`mocks`/`overrides`/`demo` son docstrings, comentarios y el texto de `IMP2-T03-green.txt`; 0 uso real. Sin credenciales demo (las del seed son sintéticas), sin overrides de rate-limit, sin `MockTransport` en el arnés |
| 7 | Estado LLM | `/api/v1/health` en vivo: `{"status":"ok","db_backend":"sqlite","llm_enabled":false}` → 0 llamadas LLM (`G-5`) |

**Efecto real (cláusula anti-aserción de ausencia):** el dictamen no se apoya en «falta X». `_verify_synthetic_layout()` exige primero campos y ítems poblados en pantalla (`_assert_viewer_fields`, `_assert_viewer_items`), el panel «Datos del comprobante» como hijo de `.viewer-grid` con el botón «Re-extraer datos» y, como refuerzo explícito del encargo, la ausencia de la tarjeta `viewer-fields`. También verifica en la API real: `validation_warnings_json == []`, `receipt_number`, `issuer_ruc`, `is_manually_edited is False`, `len(items)`, y `+1` fila. Resultados observados en la reejecución:

| Escenario | Layout sintético | Efecto verificado |
|---|---|---|
| `S31` | Ticket térmico PNG `B049-00000123` | Emisor `Comercial La Esquina S.A.C.`, RUC `20123456786`, dirección multilínea, DNI `87654321`, 11.44/2.06/13.50, **2 ítems** (uno multilínea), `warnings=0`, `legacy_card=0` |
| `S32` | Boleta PDF OSE/efact `E001-00000042` | Emisor, segundo RUC `20987654326`, dirección de cliente, 175.00/31.50/206.50, **2 ítems** columnares, `warnings=0`, `legacy_card=0` |
| `S33` | Boleta PDF retail `BH37-12345` | Serie alfanumérica corta, segundo RUC, 39.00/7.02/46.02, **2 ítems** con código inicial, `warnings=0`, `legacy_card=0` |
| `S34` | Factura A4 SUNAT SOL `E001-1472` | **2 RUCs** (`20123456786` / `20987654326`), direcciones, crédito + vencimiento `2026-09-14`, 1100.00/198.00/1298.00, **2 ítems** con acentos, `warnings=0`, `legacy_card=0` |
| `S35` | Constancia de pasarela sintética | `422 NOT_A_RECEIPT` en API y mensaje traducido en UI; filas **15 → 15**, archivos **15 → 15** |
| `S36` | «Re-extraer datos» tras edición manual | Emisor editado persiste (sondeo a la API real), F5 conserva el valor, re-extracción restaura `Inversiones Ñandú S.A.C.`, `is_manually_edited` **true → false**, valor restaurado persiste tras F5, 2 ítems intactos |

**RUCs sintéticos válidos módulo 11** (pesos `5,4,3,2,7,6,5,4,3,2`, regla `10→0 / 11→1`): `20123456786` → suma 148, `148 mod 11 = 5`, `diff 6` = dígito 6; `20987654326` → suma 192, `192 mod 11 = 5`, `diff 6` = dígito 6. **0 falsas alertas** (`warnings=0` en UI y `[]` en BD en los seis escenarios). Consola/red de la reejecución: solo `404`, `401`, `401`, `415`, `422`, `422` — todos de escenarios negativos intencionados; **0 errores inesperados**.

**Datos:** los cuatro layouts y el negativo de pasarela provienen del corpus canónico sintético `backend/app/modules/evals/dataset.py` (materializado por `provision.py`); 0 archivos, nombres o RUCs reales en repo, pruebas ni reportes; `check-hygiene.py = 0`.

## 2. `CA-07` — Capturas del Visor (verificado)

| Archivo | Estado | Dimensiones | Bytes | Verificación |
|---|---|---:|---:|---|
| `docs/images/imp-05-viewer-receipt-items-light.png` | renovada por la batería | 1440×900 | 101 705 | PNG válido (firma + IHDR), legible, inspeccionada visualmente |
| `docs/images/imp-05-viewer-receipt-items-dark.png` | renovada por la batería | 1440×900 | 101 980 | PNG válido (firma + IHDR), legible, inspeccionada visualmente |

Ambas muestran la factura sintética `E001-1472`, «Datos del comprobante» directamente en la columna derecha junto a «Páginas/Fragmentos», campos auto-completados (serie `E001`, correlativo `1472`, RUC `20123456786`, razón social, dirección, crédito, vencimiento, moneda PEN), botón «Re-extraer datos» y **sin** la tarjeta vacía «Campos extraídos». La tabla de ítems queda bajo el pliegue en el viewport de 900 px, pero los 2 ítems por comprobante quedan demostrados en vivo por `S31`–`S34` y `S36`. `git status -- docs/images` muestra **solo esas 2 imágenes** modificadas: las otras 14 capturas canónicas y las 14 imágenes históricas `01-..07-*.png` quedaron sin reescritura.

## 3. `CA-08` — Calidad (todo en 0)

| Comando (reejecutado) | Resultado |
|---|---|
| `uv run ruff check .` (backend) | `All checks passed!` · `EXIT_CODE=0` |
| `uv run mypy --strict` (backend) | `Success: no issues found in 82 source files` · `EXIT_CODE=0` |
| `pnpm run typecheck` (frontend) | `EXIT_CODE=0` |
| `pnpm run lint` (frontend) | `EXIT_CODE=0` |
| `pnpm run build` (frontend) | `EXIT_CODE=0` |
| `export-contracts.py --check` | `EXIT_CODE=0`, 0 drift |
| `pytest tests/unit/test_contract_guard.py -q` | **4 passed** · `EXIT_CODE=0` (guardia SHA-256 4/4) |
| `uv audit --project backend` | 0 vulnerabilidades en 72 paquetes · `EXIT_CODE=0` |
| `pnpm audit` | `No known vulnerabilities found` · `EXIT_CODE=0` |
| `check-hygiene.py` | `0 findings (P4=0)` · `EXIT_CODE=0` (tras cada escritura) |

## 4. `CA-09` — Teardown y límites

- **Puertos (estado exacto al cierre):** `8000 → 0 listeners` · `5173 → 0 listeners`.
- **Procesos propios activos:** 0. Workdir aislado `tests/.tmp/e2e-*` eliminado (`0 residuales`).
- **`%TEMP%`:** 0 archivos nuevos creados por `IMP2-T03` ni por esta reejecución (el arnés usa `tests/.tmp/`). Existen 21 ficheros `e2e-*.txt` **preexistentes** de octubre/13 de noviembre, ajenos a esta tarea y a este alcance de escritura.
- **`temporary/` intacto (`G-11`):** presente, no borrado. **0 `git push` y 0 remoto (`G-12`):** rama `main`, `git remote -v` vacío. **Sin commits del Tester** (`HEAD` sigue en `979f6d1`).
- **`F05-T05` no ejecutado** (sin auditoría final nueva). **0 dependencias nuevas:** ningún cambio en `pyproject.toml`, lockfiles ni `package.json`. **0 Docker (`G-7`)**, **0 LLM reales (`G-5`)**, **0 `RIESGO ACEPTADO` sin `G-10`**.

## 5. Incidencia del Developer: espera del cartel efímero (`INC-01`)

**Evaluación: seguimiento no bloqueante; NO afecta a `CA-06`.** El Developer sustituyó en `tests/e2e/battery.py` la espera del cartel transitorio `.receipt-editor .inline-confirm` (que se desmonta al remontar el visor por `receiptSyncKey`) por `_wait_for_receipt_field()`, que sondea la API real hasta que el campo queda persistido, aplicado a `S19` y `S36`. Es un arreglo de robustez **del arnés**, no un defecto de producto: no se tocó `frontend/src/**`, no se introdujeron mocks ni se debilitó la aserción. Al contrario, refuerza `CA-06`, cuyo criterio exige persistencia tras F5 (efecto duradero), no un cartel efímero. En la reejecución independiente `S19` y `S36` pasaron por efecto real (flag `true → false`, valor restaurado y persistido tras F5, 2 ítems). Se registra como observación, no como fallo con los 7 campos.

## 6. Observaciones (0 bloqueantes)

- **OBS-T03-01 (INFO):** la evidencia canónica del Developer (`IMP2-T03-e2e-console.*`) contenía un `HTTP 500` transitorio en `/api/v1/profiles`, documentado como `INC-04` (contención SQLite «database is locked») y mitigado con reintentos reales del arnés. En la reejecución limpia del Tester **no se reprodujo** (0 eventos 5xx). Sin efecto en `CA-06`; se mantiene como seguimiento no bloqueante ya registrado. Nota documental menor: el relato del Developer hablaba de «5 eventos de red», pero su JSON tenía 6 (incluido el 500); el JSON es la fuente authoritative y la reejecución vuelve a 5, todos esperados.
- **OBS-T03-02 (INFO):** 21 ficheros `e2e-*.txt` preexistentes en `%TEMP%` de fechas anteriores; 0 nuevos de esta tarea. Fuera del alcance de escritura de `IMP2-T03`.

---

**Dictamen: `PASSED`** — `CA-06` (37 ≥ 36, 6 ≥ 6 nuevos, 37/37, 0 muletas), `CA-07` (2/2 capturas 1440×900), `CA-08` (todo en 0) y `CA-09` (teardown 0 y límites respetados) conformes. Entregable listo para el cierre del bloque por el Architect y la validación de Lino antes de `P-05b`.
