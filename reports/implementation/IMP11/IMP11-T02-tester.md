# IMP11-T02 — Tester independiente — verificación final de `P-05-IMP11`

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T02` (verificación independiente) · **Rol:** `tester` · **Fecha:** `2026-12-04`
- **HEAD verificado:** `33eef84` (`test(IMP11-T02): expect upload date in local time`); producto `bcd85f8` (`fix(IMP11-T01): show upload date in local time`); base `e611c05`; sin `git push`.
- **HEAD asignado al inicio:** `8c5dcc5`. Durante la verificación el Architect aplicó el **Loop 2** del Auditor `A01` (`bcd85f8`) y actualizó el arnés a hora local (`33eef84`). Este reporte certifica el árbol final `33eef84`; la evidencia pre-Loop 2 de `8c5dcc5` se conserva y se identifica como tal.
- **Método:** Playwright real sobre Uvicorn + Vite reales con SQLite aislada del arnés, 0 mocks, 0 `page.route`, 0 `context.route`, 0 clics forzados; suites, estáticos, contratos y auditorías reejecutados de forma independiente.
- **P4 = 0** · 100 % datos sintéticos · Sin dependencias nuevas · Sin Docker · Sin APIs LLM reales · Sin `G-10` · **Sin editar producto, tests, contratos, `STATE.md`, `docs/sdd` ni `docs/images`**.
- **Dictamen:** **`CONFORME / PASSED`**.

---

## 1. Entrada, independencia y límites

**Leído:** `AGENTS.md`, `STATE.md`, `.agents/roles/tester.md`, `docs/sdd/packages/P-05-IMP11-pan-zoom-single-save-upload-date.md`, `IMP11-T01-task.md`, `IMP11-T01-developer.md`, `IMP11-T01-designer.md` (incluye Loop 1 y Loop 2), `IMP11-T01-architect.md`, `IMP11-T02-task.md`, `IMP11-T02-e2e.md`, `reports/audits/IMP11/IMP11-T02-auditor.md` y el diff `e611c05..33eef84`.

**Independencia:** no se reutilizaron los escenarios del Gate para el veredicto en vivo. Se ejecutó un script propio (`temporary/imp11-t02-tester/live_imp11.py`) que solo reutiliza la infraestructura de arranque y los fixtures sintéticos del arnés (`start_environment`/`stop_environment`, cuentas sintéticas y provisionamiento), y añade comprobaciones propias de pan, botón único, duplicados, fecha local y Excel con la cookie de sesión del navegador.

**Transparencia de harness:** el primer intento del Gate sobre el árbol del Loop 2 chocó con otro harness del mismo bloque ejecutándose en paralelo sobre los puertos 8000/5173 (backend terminado externamente, cascada de `ConnectionReset`/`ConnectionRefused`). Esa corrida se invalidó, se retiró de `reports/` y se conserva en `temporary/imp11-t02-tester/invalidated/`; no se usó para el dictamen. La corrida final se ejecutó en solitario con puertos libres y 0 procesos concurrentes.

**Límite declarado:** la UI no puede fabricar un `created_at` nulo por API porque `documents.created_at` es `NOT NULL`; el fallback `—` de Biblioteca se valida con las pruebas de componente/integración y con el patrón aplicado a todas las celdas reales, no con una fila inexistente.

---

## 2. Verificación en vivo (Playwright real, 0 mocks)

**Resultado final: PASSED en `33eef84`.** Evidencias: `IMP11-T02-tester-live.json` y `IMP11-T02-tester-live.txt`.

### `CA-01` — Arrastrar para mover la imagen ampliada

| Comprobación | Resultado real |
|---|---|
| A 100 %: estado | `data-can-pan="false"`, cursor `auto`, `draggable="false"`, sin overflow interno |
| A 100 %: arrastre real `mouse.down → move → up` | `scrollLeft/scrollTop` **0 → 0** (no mueve) |
| A 200 % (4 pasos de `+`) | `data-can-pan="true"`, cursor `grab`, `scrollWidth 1076 > clientWidth 550`, `scrollHeight 2444 > clientHeight 638` |
| Durante el arrastre a la izquierda/arriba (140 px) | `data-dragging="true"`, cursor `grabbing`, `scrollLeft=140`, `scrollTop=140`, `getSelection()=""` |
| Arrastre de vuelta (100 px y luego 40 px) | `40/40` → **`0/0`** (el contenido vuelve al origen) |
| `pointerup` | `data-dragging="false"`, cursor `grab`, scroll conservado |
| `pointercancel` | Cierra el arrastre: `dragging true → false` |
| Límites y reset | 50 % con `-` deshabilitado; 300 % con `+` deshabilitado; `Restablecer` vuelve a 100 % y `data-can-pan="false"` |
| Overflow global 1440×900 | Claro 200 %: `1440 ≤ 1440`; Oscuro 200 %: `1440 ≤ 1440` |
| Overflow global 360×800 | Claro 100 % y 200 %: `360 ≤ 360`; Oscuro 200 %: `360 ≤ 360` |
| Pan móvil 360×800 Oscuro | cursor `grab`, arrastre real `scrollLeft=70`, `scrollTop=70`, sin selección |
| Imagen | `draggable="false"`; el contenedor conserva `role="tabpanel"` sin `tabIndex` nuevo |

### `CA-02` — Botón único «Guardar» en «Ver completo» del lote

| Comprobación | Resultado real |
|---|---|
| Botones ES en `?from=import-review` | **1** `Guardar` · **0** `Guardar en el lote` · **0** `Guardar y confirmar` |
| Botones EN | **1** `Save` · **0** `Save to batch` · **0** `Save & confirm` |
| Acciones conservadas | 1 `Añadir ítem`, 1 `Eliminar`, 2 `← Volver a Revisión de lote` (cabecera y pie) |
| «Cambios sin guardar» | Al volver al lote aparece el `alertdialog`; `Seguir editando` conserva el emisor escrito |
| `Guardar` del lote | API real: `review_status="draft"`, `is_manually_edited=true`, emisor persistido; vuelve a `/import-review` |
| Fila del resumen | badge **`Editado`** y contador **`Editados: 1`** |
| `Guardar lote` | API real: `review_status="confirmed"`, emisor persistido; navega a **`/library`** y el comprobante aparece en la tabla |
| `doclenz.importReviewBatch` | `imported=0`, `total_found=0`, `imported_documents=[]`, `imported_items=[]`; el id confirmado no está en `imported_documents` |
| Regreso a `/import-review` | 0 filas del lote y estado vacío «Importa una carpeta» |
| Carga individual (sin `?from=import-review`) | `Guardar` confirma (`review_status="confirmed"`) y permanece en el visor |
| Duplicados intactos | Boleta B002-77 reimportada: badge **`Posible duplicado`**, botones `Cargar nuevamente` / `Reemplazar anterior` / `Eliminar del lote`, y `Guardar lote` **deshabilitado** hasta decidir; `Eliminar del lote` retira la fila |

### `CA-03` — Fecha de carga en Visor, Biblioteca y Excel

| Comprobación | Resultado real |
|---|---|
| API | `created_at=2026-12-04T06:52:43` (UTC); hora local del entorno `2026-12-04 01:52` (`UTC-5`) |
| Visor ES | `<time datetime="2026-12-04T06:52:43">` con texto **`Cargado el 2026-12-04 01:52`** |
| Visor EN | **`Uploaded on 2026-12-04 01:52`** |
| Biblioteca ES | Cabeceras `Fecha de emisión` **y** `Fecha de carga` separadas; emisión `2026-06-15`; carga `2026-12-04 01:52` |
| Biblioteca EN | `Issue date` y `Uploaded`; celda `Uploaded` = `2026-12-04 01:52` |
| 360×800 Oscuro/EN | `Uploaded` = valor local correcto; visor `Uploaded on 2026-12-04 01:52`; overflow global **0** en ambas vistas |
| Celdas de carga | Todas cumplen `YYYY-MM-DD HH:MM` o el marcador `—` |
| Excel real | `GET /api/v1/receipts/export.xlsx?q=B013-00099013` con cookie del navegador: HTTP 200, `6712` bytes |
| Hoja `Comprobantes` | 22 cabeceras; `Fecha de carga` en índice 21 (última); 1 fila del comprobante con **`2026-12-04 01:52`** (hora local, coherente con UI) |

**Consola y red de la verificación en vivo:** 0 `pageerror`, 0 HTTP 5xx; único `401` esperado de `GET /api/v1/auth/me` antes del login (aviso de recurso del navegador, no `console.error` propio). Teardown: 0 listeners en 8000/5173 y workdir eliminado.

---

## 3. Gate E2E Human-Like completo

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP11/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP11-T02-tester-e2e-final
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Métrica | Resultado final (`33eef84`) |
|---|---|
| Nodos pytest | **72 passed / 0 failed / 0 skipped** (`361.90 s`) |
| Batería | `counts = {total: 71, passed: 71, failed: 0, screenshots: 16}` + `test_e2e_screenshots` |
| `S64` (CA-01) | **PASSED** — pan real con ratón, 50–300, reset, overflow 0 en 1440/360, Claro/Oscuro y ES/EN |
| `S65` (CA-02) | **PASSED** — botón único, `draft` + `is_manually_edited`, badge `Editado`, `Editados: 1`, `Guardar lote`, `/library` |
| `S70` (CA-03) | **PASSED** — `created_at=06:39` UTC, UI/Excel `01:39` local (`offset=-5 h`), ES/EN, 360 px y Excel real |
| `pageerror` | **0** |
| HTTP 5xx | **0** |
| HTTP 4xx | 91 esperados: `401` × 81 (sondeos sin sesión/login fallido/sesión invalidada), `404` × 5 (comprobantes ya borrados por el escenario), `422` × 3 y `415` × 2 |
| Teardown | 0 listeners en 8000/5173; workdir eliminado; solo se reescribieron las 2 capturas del visor (restauradas con `git checkout -- docs/images`) |

En `8c5dcc5` (pre-Loop 2) el mismo Gate también dio **72/72** en `366.27 s`; aquella corrida mostró la fecha UTC sin convertir (`05:13` para una subida local de `00:13`), que es el defecto `A01` corregido en `bcd85f8`. Evidencias históricas: `IMP11-T02-tester-e2e-{results,console,green}.*`.

---

## 4. Suites de regresión

| Suite | Comando | Resultado |
|---|---|---|
| Backend canónico | `tests/unit tests/integration tests/evals` | **726 passed, 3 skipped, 0 failed** (`328.81 s`) |
| Backend invertido | `tests/evals tests/integration tests/unit` | **726 passed, 3 skipped, 0 failed** (`345.22 s`) |
| Frontend | `pnpm test` | **60 archivos / 495 tests passed / 0 failed** (`48.21 s`) |
| `typecheck` | `tsc --noEmit` | **0 errores** |
| `lint` | `eslint src` | **0 errores** |
| `build` | `tsc --noEmit && vite build` | **0 errores** (solo aviso preexistente de chunk > 500 kB) |

Aritmética: backend `718` base + `5` de `IMP11-T01` + `3` del Loop 2 = **726**; frontend `489` + `6` del Loop 2 = **495**. Los `3 skipped` son preexistentes. Evidencias: `IMP11-T02-tester-backend-{canonical,inverted}.txt`, `IMP11-T02-tester-suites.txt`.

---

## 5. Estáticos, contratos y auditorías

| Comprobación | Resultado |
|---|---|
| `uv run ruff check .` (backend) | **All checks passed** |
| `uv run mypy --strict app` (backend) | **0 issues en 87 archivos** |
| `export-contracts.py --check` | **0 drift** («Contratos sincronizados y hashes válidos») |
| `tests/unit/test_contract_guard.py` | **4 passed / 4** |
| `operationId` del OpenAPI | **36 operaciones / 36 únicas** |
| `uv audit` | **0 vulnerabilidades / 0 estados adversos** en 74 paquetes |
| `pnpm audit` | **0 vulnerabilidades** |

Evidencia: `IMP11-T02-tester-static.txt`.

---

## 6. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| `check-hygiene.py` | **0 findings (P4 = 0)** tras cada escritura de evidencia |
| Teardown de la verificación en vivo | 0 listeners en 8000/5173; workdir del arnés eliminado |
| Teardown del Gate final | 0 listeners en 8000/5173; workdir eliminado |
| Listeners al cierre | **0** en 8000 y 5173 |
| `docs/images/` | Restaurado con `git checkout -- docs/images`; **sin cambios en Git** |
| `temporary/`, `IMP/`, `IMP2/` | Intactos (solo se añadió `temporary/imp11-t02-tester/`); sin entradas en Git para `IMP/`/`IMP2/` |
| Push | **0** (`git remote -v` vacío; sin remoto configurado) |
| Alcance `e611c05..33eef84` | Backend `receipts/export.py`; frontend `viewer`/`library`/`i18n`/`styles`/`timestamp`; tests backend/frontend/e2e; `docs/architecture/04-*`; paquete `P-05-IMP11-*`; reportes/evidencias |
| Prohibidos | **0** cambios en `docs/images`, `STATE.md` y `docs/sdd/tasks.md` dentro del rango |

Evidencias: `IMP11-T02-tester-hygiene.txt`, `IMP11-T02-tester-scope.txt`.

---

## 7. Contraste con el Auditor e incidencias

**Auditor (`IMP11-T02-auditor.md`):** `0 CRITICAL` · `0 HIGH` · `1 MEDIUM` · `2 LOW` · `5 INFO`; dictamen `READY_WITH_CONCERNS`, sin `RIESGO ACEPTADO` ni `G-10`.

| Hallazgo | Estado tras esta verificación |
|---|---|
| `A01` MEDIUM — fecha de carga en UTC mostrada como local | **REMEDIADO** en `bcd85f8`: backend convierte naive/UTC con `astimezone`, frontend interpreta UTC y formatea con `Intl`, y el arnés calcula la hora local. En vivo: API `06:52` UTC → visor/Biblioteca/Excel `01:52` local (`-5 h`), coherentes. `S70` lo verifica con `utc_text=06:39` y `local_text=01:39`. |
| `A02` LOW — limpieza del lote por ids solicitados, no por respuesta | Sigue abierto; el backend es autoritativo y no hay escalada. Se observa además que `document_ids` permanece en el resumen local tras confirmar. Sin efecto funcional (ver OBS-01). |
| `A03` INFO — decisión de duplicados se pierde al volver del visor | Comportamiento preexistente confirmado; `Guardar lote` sigue bloqueado hasta decidir. Diferido a `P-05b`. |
| `A04`–`A09` LOW/INFO | Sin cambios de producto; diferidos a `P-05b`/cierre documental. |

### Incidencias del harness (no producto)

| ID | Severidad | Evidencia | Reproducción | Esperado / real | Causa | Tratamiento |
|---|---|---|---|---|---|---|
| `F-01` | MEDIUM (pre-Loop 2) | `IMP11-T02-tester-live.txt` (histórico `8c5dcc5`), Auditor `A01` | Subir un comprobante a las 00:13 locales y abrir el visor | Esperado `00:13`; real `05:13` (UTC) | `created_at` UTC impreso sin conversión | **Corregido** en `bcd85f8`; verificado en vivo y en Gate final |
| `H-01` | Arnés | `temporary/imp11-t02-tester/invalidated/` | Ejecutar dos baterías E2E en paralelo sobre 8000/5173 | Una sola batería estable | Otro harness del bloque ejecutándose a la vez; uvicorn terminado externamente y cascada de conexiones | Corrida invalidada y descartada; Gate final ejecutado en solitario |
| `H-02` | Arnés | `IMP11-T02-e2e-loop2-attempt1-*` (evidencia del Architect) | Primera corrida del Loop 2 antes del ajuste de zona | Gate 72/72 | Arnés aún esperaba UTC | **Corregido** en `33eef84`; Gate final 72/72 |

### Observaciones

1. **OBS-01 (`document_ids` residual):** tras `Guardar lote`, `doclenz.importReviewBatch` queda con `imported=0`, `total_found=0`, `imported_documents=[]` e `imported_items=[]`, pero conserva el id en el campo heredado `document_ids`. `/import-review` queda vacío y no reenvía nada porque construye sus filas desde `imported_items`; no afecta a `CA-02`. Se registra como LOW de limpieza para `P-05b` (relacionado con `A02`).
2. **OBS-02 (`—` sin dato):** no se creó una fila con `created_at` nulo porque la columna es `NOT NULL`; el fallback está cubierto por las pruebas de componente y por el patrón aplicado a todas las celdas reales (`YYYY-MM-DD HH:MM` o `—`).
3. **Zona horaria:** la UI usa la zona del navegador y el Excel la zona local del servidor; en esta máquina ambas coinciden (`America/Lima`, `-5 h`). Si el navegador y el servidor estuvieran en zonas distintas, el Excel y la UI podrían diferir; queda como decisión de contrato para `P-05b`, no como defecto de `CA-03`.

---

## 8. Declaración final

- `CA-01` **PASSED** · `CA-02` **PASSED** · `CA-03` **PASSED**.
- Gate E2E Human-Like **72/72** en `33eef84` (y **72/72** en `8c5dcc5` pre-Loop 2) · backend **726 + 726** (+3 skipped en ambos órdenes) · frontend **495/495**.
- Estáticos, contratos (0 drift, guardia 4/4, 36 `operationId`), auditorías de dependencias e higiene en **0**; teardown **0 listeners**; **0 push**.
- **Dictamen del Tester: `CONFORME / PASSED`.** `P-05-IMP11` queda listo para la revisión del CTO y la validación manual de Lino, con `A02`/`OBS-01` y los LOW/INFO del Auditor diferidos a `P-05b` sin `G-10`.

*Fin del reporte — `IMP11-T02-tester.md` (append-only).*
