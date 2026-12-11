# IMP17-T03 — Verificación independiente del Tester (P-05-IMP17)

- **Bloque:** `P-05-IMP17` · **Tarea:** `IMP17-T03` · **Riesgo:** 3
- **Rol:** `Tester` independiente en sesión hija separada (sin suplantación).
- **Base verificada:** `HEAD ee7409c` (`test(IMP17-T03)`) · producto `08579df` (`feat(IMP17-T02)`, backend `d2ca0a5`) · base `05abd03` (`P-05-IMP16` cerrado). Sin remoto configurado y **0 `git push`**. **Re-verificado en `HEAD 3d3b2f6` (producto `0a698dc`) — ver §15.**
- **Paquete:** `docs/sdd/packages/P-05-IMP17-ux-polish-sticky-viewer-view-all-date-filter.md` · **Criterios:** `CA-01`..`CA-07`.
- **Fecha:** `2026-12-10` (inicial) / `2026-12-11` (re-verificación) · **Datos:** 100 % sintéticos · `P4 = 0` · sin Docker · sin LLM reales · sin dependencias nuevas.
- **G-11 ESTRICTO:** `temporary/` no fue leído, modificado ni eliminado; no se ejecutó `Remove-Item`. Material efímero solo en `tests/.tmp/tester-imp17/`.
- **Dictamen final (re-verificación §15):** **`CONFORME / PASSED`** sobre `HEAD 3d3b2f6`: `CA-01`..`CA-07` `PASSED`; `M01` y `M01-R` cerrados (topes a 1000 y export por `POST`); Gate E2E **99/99**; backend **945+945**; frontend **670/670**; `0 pageerror` / `0 HTTP 5xx`.
- **Dictamen inicial (histórico, superado por §15):** **`NO-PASSED`** sobre `HEAD ee7409c` por `M01` (con «Todos» y > 200 seleccionados, export/bulk respondían `422`).

> La conformidad se emite contra el paquete aprobado y la evidencia reproducida en vivo, no contra la interpretación del implementador. No se editó producto, pruebas permanentes, contratos, `STATE.md`, `docs/sdd/`, `docs/images/` ni `temporary/`.

---

## 1. Entorno y método

| Elemento | Verificación |
|---|---|
| Servidores | `Uvicorn` (`127.0.0.1:8000`) + `Vite` (`127.0.0.1:5173`) reales, arrancados con el runtime del arnés (`tests/e2e/support/runtime.py`). |
| Persistencia | SQLite aislada por corrida en `tests/.tmp/e2e-<uuid>/` (fuera de `data/` y de `temporary/`). |
| Navegador | `msedge` real, headless, `1440x900`, `1366x768` y `360x800`, locale `es-ES`, Claro/Oscuro. |
| Sin muletas | `0` respuestas simuladas de API, `0` `page.route`, `0` overrides; todo pasa por los procesos reales. |
| Sonda propia | `tests/.tmp/tester-imp17/tester_probe.py` — mediciones independientes por criterio; solo lectura de producto. |
| Gate oficial | `tests/e2e/test_e2e_battery.py` con el comando literal del DoD y evidencia `IMP17-T03-tester-e2e-*`. |

### Línea base y árbol

| Comprobación | Resultado |
|---|---|
| `git log` | `ee7409c` → `08579df` → `d2ca0a5` → `05abd03`; 3 commits locales, 0 push. |
| `git status` | Solo `.pi/` local no versionado. |
| Alcance `05abd03..ee7409c` | Backend (`search/`, `ingestion/`) + tests `tests/integration` y `tests/unit`; frontend (`App`, `auth`, `library`, `search`, `shared/ui`, `styles`) + tests; contratos generados; e2e; docs de arquitectura y paquete; reportes. |
| Prohibidos | Sin cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, `temporary/`, dependencias (`pyproject`, `package.json`, lockfiles) ni Docker. |

---

## 2. Resultado por criterio

| Criterio | Resultado | Evidencia principal |
|---|---|---|
| **`CA-01`** — Login en 1 pantalla, 2 columnas centradas, hero acotado, 360 en 1 columna sin overflow X, Claro/Oscuro | **`PASSED`** | `IMP17-T03-tester-probe.json` (`CA-01-02`), `IMP17-T03-tester-login-*.png`, Gate `S92` |
| **`CA-02`** — Copy ES/EN exacto, sin «buscables» ni viñetas | **`PASSED`** | `IMP17-T03-tester-probe.json` (`CA-01-02.1440x900-en`), `IMP17-T03-tester-login-en-1440x900.png`, Gate `S92` |
| **`CA-03`** — Modal «Importar carpeta» ~680 px sin scroll interno y responsive a 360 | **`PASSED`** | `IMP17-T03-tester-probe.json` (`CA-03`), `IMP17-T03-tester-modal-*.png`, Gate `S93` |
| **`CA-04`** — Visor sticky en escritorio con scroll de la derecha; zoom/pan; estático en 360 | **`PASSED`** | `IMP17-T03-tester-probe.json` (`CA-04`), `IMP17-T03-tester-sticky-*.png`, Gate `S94` |
| **`CA-05`** — Tras éxito de «Editar en lote» no existe `Aplicar`; solo resumen + `Cerrar`, sin error simultáneo | **`PASSED`** | `IMP17-T03-tester-probe.json` (`CA-05`), `IMP17-T03-tester-bulk-edit-success.png`, Gate `S95` |
| **`CA-06`** — «Ver todos» (Biblioteca `10/25/50/Todos`, Búsqueda `20/50/Todos`), `page_size=1000`, scroll, paginación oculta, selección/export/edición | **`NO-PASSED` (parcial; superado por §15 → `PASSED`)** — carga y selección OK en volúmenes normales (45/46); con **> 200** seleccionados (211/256) `export.xlsx` y `bulk-update` respondían **422** (`M01`) | `IMP17-T03-tester-probe.json` (`CA-06`), `IMP17-T03-tester-view-all-*.png`, `IMP17-T03-tester-over-200-*.png`, Gate `S96` |
| **`CA-07`** — Fecha efectiva `COALESCE(issue_date, document_date)` en léxico/semántico/híbrido y sincronización al editar | **`PASSED`** | `IMP17-T03-tester-probe.json` (`CA-07`), `IMP17-T03-tester-date-filter-august.png`, Gate `S97` |

---

## 3. `CA-01`/`CA-02` — Login compacto y copy (en vivo) — `PASSED`

Medición real en navegador, Claro y Oscuro (JS propio, sin depender de la sonda del implementador):

| Medición | 1440×900 Claro | 1440×900 Oscuro | 1366×768 Claro | 1366×768 Oscuro | 360×800 Claro/Oscuro |
|---|---|---|---|---|---|
| Columnas CSS | **496 px / 496 px** | 496 / 496 | **496 / 496** | 496 / 496 | **1 columna** |
| Scroll vertical | **900 / 900** | 900 / 900 | **768 / 768** | 768 / 768 | 862 / 800 (apilado; ver `O03`) |
| Overflow horizontal | **0** | 0 | **0** | 0 | **0** |
| `justify-content` del `main` | `center` | `center` | `center` | `center` | `flex-start` |
| Diferencia de centrado vertical | **0 px** | 0 px | **−0,02 px** | −0,02 px | — |
| Hero (`max-height`) | 290 px (`290px`) | 290 px | 261,11 px (`261.12px`) | 261,11 px | 185 px |
| Viñetas (`login-hero-point`) | **0** | 0 | **0** | 0 | **0** |
| Imágenes rotas / gradientes | **0 / 0** | 0 / 0 | **0 / 0** | 0 / 0 | 0 / 0 |

- **Copy ES exacto:** eyebrow `COMPROBANTES SUNAT · BOLETAS Y FACTURAS`; titular `Organiza tus boletas y facturas en segundos.`; subtítulo `Extrae datos con OCR local, revisa lotes, encuentra comprobantes al instante y exporta a Excel — todo sin salir de tu equipo.` Sin la palabra «buscables».
- **Copy EN exacto:** `SUNAT RECEIPTS · INVOICES & SALES RECEIPTS` / `Organize your receipts and invoices in seconds.` / `Extract data with local OCR, review batches, find records instantly, and export to Excel — 100% on your machine.` Sin «searchable».
- Tarjeta «Iniciar sesión» intacta, hero real (`data-hero-state="image"`, `naturalWidth > 0`) y 0 imágenes rotas.
- A 360×800 el apilado conserva scroll vertical (862 px), pero el CA solo exige 1 columna y **cero overflow horizontal**; ambos cumplen en Claro y Oscuro (`O03`).

Capturas: `IMP17-T03-tester-login-1440x900-{light,dark}.png`, `IMP17-T03-tester-login-1366x768-{light,dark}.png`, `IMP17-T03-tester-login-en-1440x900.png`, `IMP17-T03-tester-login-360-{light,dark}.png`.

---

## 4. `CA-03` — Modal «Importar carpeta» — `PASSED`

| Viewport | Ancho | Estado vacío (`scrollHeight/clientHeight`) | Con carpeta real | Botones visibles |
|---|---|---|---|---|
| 1440×900 | **680 px** | 399 / 399 (**sin scroll**) | 505 / 505 (**sin scroll**) | `Importar`, `Cancelar` |
| 1366×768 | **680 px** | 399 / 399 (**sin scroll**) | 505 / 505 (**sin scroll**) | `Importar`, `Cancelar` |
| 360×800 | 331,2 px (92 vw) | 474 / 474 | 580 / 580 | `Importar`, `Cancelar` |

- Se seleccionó una **carpeta real** del arnés (`review_folder`) con `webkitdirectory`; el grupo «Carpeta seleccionada» apareció, los límites/acciones quedaron dentro del diálogo y del viewport, y no hubo overflow X. El flujo completo de importación (resumen + progreso + éxito) ya está cubierto por el Gate (`S93` y escenarios de lote).

Capturas: `IMP17-T03-tester-modal-{1440x900,1366x768,360x800}.png`.

---

## 5. `CA-04` — Visor sticky con zoom/pan — `PASSED`

| Medición (1440×900) | Antes | Tras `scrollTo(0, 700)` |
|---|---|---|
| `position` de `.viewer-pages` | **`sticky`** | **`sticky`** |
| `top` | `80px` (`calc(64px + 1rem)`) | `80px` |
| `leftTop` de la columna izquierda | 225 px | **80 px** (fija) |
| `rightTop` de `.receipt-editor` | 225 px | **−475 px** (la derecha scrollea) |
| `max-height` | 804 px | 804 px |

- **Zoom real** 100 % → 200 % con `viewer-zoom-in` y vuelta a 100 % con `Restablecer` (texto `200 %` / `100 %` leído del DOM).
- **Pan real** con puntero tras zoom: `data-can-pan="true"`, `scrollWidth > clientWidth` y el arrastre movió el contenedor de `(0,0)` a `(120,90)`.
- A 360×800: `position: static`, una columna y **0 overflow horizontal**.
- El paquete pide literal `top: 1rem`; la implementación usa `calc(64px + 1rem)` para no ocultar pestañas/zoom bajo el topbar sticky de 64 px (desviación declarada como `IMP17-T02-I01`). Verificado en vivo: pestañas y zoom visibles bajo el topbar (`O02`, INFO).

Capturas: `IMP17-T03-tester-sticky-1440-after.png`, `IMP17-T03-tester-sticky-360.png`.

---

## 6. `CA-05` — «Aplicar» ausente tras el éxito — `PASSED`

- 2 resultados reales seleccionados en Búsqueda (léxico), «Editar en lote», campo `issuer_name` aplicado: **1 único POST** a `/api/v1/receipts/bulk-update` con los 2 `document_ids`.
- Tras el éxito: `bulk-apply` **no existe** (ni deshabilitado), `bulk-result` visible con **«2 comprobantes actualizados.»**, `bulk-error` = **0** y `Cerrar` con clase `button-primary`.
- Al cerrar, desaparecen resultado y error y no se reenvía nada.

Captura: `IMP17-T03-tester-bulk-edit-success.png`.

---

## 7. `CA-06` — «Ver todos» — `NO-PASSED` (parcial; `M01`)

### 7.1 Lo que funciona (verificado en vivo)

**Biblioteca (`/library`, 46 comprobantes):**

| Comprobación | Resultado |
|---|---|
| Selector por defecto | `10`; opciones `10/25/50/Todos` |
| `25` y `50` | Envían su `page_size`; la paginación aparece solo si `total > tamaño` |
| `Todos` | `GET /api/v1/documents?...page_size=1000` → **200**, **46/46 filas** |
| Paginación en «Todos» | **0** controles (oculta) |
| Scroll | `table-scroll table-scroll-all`, `overflow-y: auto`, `max-height: 576px` (scrollHeight 3195 / clientHeight 574) |
| Selección + export | «Seleccionar todos» → **«46 seleccionados»** → `export.xlsx` con `document_ids` → **200** |
| 360×800 Oscuro | **0 overflow horizontal**, contenedor con scroll operativo |

**Búsqueda (`/search`, token sintético, 45 coincidencias):**

| Comprobación | Resultado |
|---|---|
| Selector por defecto | `20`; opciones `20/50/Todos` |
| `50` | `POST /api/v1/search` con `page_size=50` → 200; paginación oculta (45 ≤ 50) |
| `Todos` | `POST /api/v1/search` con **`page_size=1000`** → 200, **45/45 tarjetas** |
| Paginación en «Todos» | **0** controles |
| Scroll | `result-list result-list-scroll`, `overflow-y: auto`, `max-height: 558px` |
| Selección + export | **«45 seleccionados»** → `export.xlsx` con `document_ids` → **200** |
| 360×800 Oscuro | **0 overflow horizontal** |

### 7.2 El defecto `M01` (> 200 seleccionados)

Se elevó el dataset sintético a **256 comprobantes** en Biblioteca y **211** resultados de Búsqueda (facturas) y se repitió el flujo real:

| Acción | Petición real | Respuesta | UI |
|---|---|---|---|
| Biblioteca «Todos» → «Seleccionar todos» | `page_size=1000` → 200 | **«256 seleccionados»** | 256 filas cargadas, paginación oculta |
| «Exportar seleccionados» (256 ids) | `GET /api/v1/receipts/export.xlsx?document_ids=…` | **422** (`TOO_MANY_DOCUMENT_IDS`) | `No se pudo exportar el Excel. Inténtalo de nuevo.`; la selección se conserva |
| «Exportar a Excel» global (sin selección) | `GET /api/v1/receipts/export.xlsx` | **200** | descarga correcta (mitigación) |
| Búsqueda (facturas, 211 tarjetas) → «Seleccionar todos» → «Editar en lote» → `Aplicar` | `POST /api/v1/receipts/bulk-update` (211 ids) | **422** | error visible, sin resultado; `Aplicar` sigue visible |

- **Causa:** los topes preexistentes del backend siguen en **200** (`MAX_EXPORT_DOCUMENT_IDS = 200` en `receipts/export.py`; `BulkUpdateRequest.document_ids` con `max_length=200` en `receipts/schemas.py`). El paquete solo elevó `page_size` a 1000 y el CA-06 promete «exportar o editar en lote **todos** los comprobantes filtrados sin quedar cortado por página», por lo que la promesa se rompe a partir de 201 seleccionados.
- **Por qué el Gate no lo detectó:** `S96` ejercita 45 documentos en Biblioteca y 22 resultados en Búsqueda, por debajo del tope de 200. La verificación con 211/256 es la que expone `M01`.
- **Impacto:** MEDIUM. No hay pérdida de datos, el error es visible y el export global funciona; pero dos acciones centrales de «Ver todos» fallan con un error genérico que no explica el límite, en un volumen (256) habitual para un equipo pequeño.
- **Opciones de corrección (decisión de Architect/CTO/Lino):** (a) elevar ambos topes a 1000 y cubrirlo con TDD; (b) acotar la selección a 200 con mensaje explícito y deshabilitar el resto; (c) aceptar el límite como residual documentado con `G-10`.

Capturas: `IMP17-T03-tester-view-all-library-1440.png`, `IMP17-T03-tester-view-all-search-1440.png`, `IMP17-T03-tester-view-all-{library,search}-360-dark.png`, `IMP17-T03-tester-over-200-library-export.png`, `IMP17-T03-tester-over-200-search-bulk.png`.

---

## 8. `CA-07` — Filtro de fechas y sincronización — `PASSED`

- PDF 100 % sintético con `issue_date=2026-06-16` y token único `ZZIMP17TESTER2026UNICO`; en la **SQLite aislada** se forzó `documents.document_date = 2026-01-05` (desfase real sin tocar datos reales).
- Búsqueda texto + rango `2026-01-01..2026-07-31`: aparece en **léxico**, **semántico** e **híbrido** (`true/true/true`); el resultado expone `receipt.issue_date = 2026-06-16`.
- **Edición real desde el visor**: `Editar` → `#receipt-issue_date = 2026-08-20` → `Guardar` → `GET /api/v1/documents/{id}` devuelve `receipt.issue_date = 2026-08-20` **y `document_date = 2026-08-20`** (sincronizado).
- Búsqueda híbrida en `2026-08-01..2026-08-31` lo encuentra; el rango antiguo de junio/julio ya **no** lo devuelve. UI real en híbrido con texto + rango de agosto muestra la tarjeta.

Captura: `IMP17-T03-tester-date-filter-august.png`.

---

## 9. Gate E2E Human-Like (regresión completa)

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP17/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP17-T03-tester-e2e
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Comprobación | Resultado |
|---|---|
| Nodos | **99** (98 escenarios + `test_e2e_screenshots`) |
| Resultado | **99 passed, 0 failed** en **610,32 s** (0:10:10) |
| `CA-01`..`CA-07` en el Gate | `S92` login (8,00 s), `S93` modal (9,06 s), `S94` sticky (8,20 s), `S95` bulk (6,58 s), `S96` ver todos (12,31 s) y `S97` fechas (3,66 s): **PASSED** |
| `pageerror` | **0** |
| HTTP 5xx | **0** (147 eventos: `401`×137, `404`×5, `422`×3, `415`×2; todas esperadas por autenticación/rechazos) |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |
| `docs/images/` | El Gate reescribió las 2 capturas del visor (`imp-05-*`); **restauradas a HEAD** con `git checkout --` al terminar (árbol limpio). |

Evidencias: `IMP17-T03-tester-e2e-{pytest,results,console,green}.{txt,json}`. Las capturas del Gate usan nombres fijos `IMP17-T03-e2e-*` (no el `STEM`): se generaron durante la corrida y se **restauraron a HEAD** al terminar para no alterar la evidencia del implementador; las capturas propias del Tester llevan el prefijo `IMP17-T03-tester-*` y cubren Claro/Oscuro en login, modal, sticky y «ver todos».

---

## 10. Suites y estáticos (reejecutados por el Tester)

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico (`unit`, `integration`, `evals`) | **933 passed, 3 skipped** (600,64 s) | `IMP17-T03-tester-backend.txt` |
| Backend invertido (`evals`, `integration`, `unit`) | **933 passed, 3 skipped** (528,54 s) | `IMP17-T03-tester-backend.txt` |
| Frontend (`vitest run`) | **659 passed / 659** en **82 suites** (72,85 s) | `IMP17-T03-tester-suite.txt` |
| `tsc --noEmit` / `eslint src` / `pnpm build` | 0 / 0 / 0 (aviso preexistente de chunk > 500 kB) | `IMP17-T03-tester-static.txt` |
| `ruff check` | 0 | `IMP17-T03-tester-static.txt` |
| `mypy --strict` | 0 en **92** archivos | `IMP17-T03-tester-static.txt` |
| Contratos `--check` | **0 drift** | `IMP17-T03-tester-static.txt` |
| Guardia + consistencia de rutas | **8 passed** (guardia 4/4) | `IMP17-T03-tester-static.txt` |
| `operationId` | **42 / 42 únicos** | `IMP17-T03-tester-static.txt` |
| `uv audit` | 0 vulnerabilidades (74 paquetes) | `IMP17-T03-tester-audits.txt` |
| `pnpm audit` | 1 **LOW** dev (`minimatch`, preexistente; no se parcheó) | `IMP17-T03-tester-audits.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP17-T03-tester-static.txt` |

---

## 11. Higiene, teardown y alcance

| Comprobación | Resultado |
|---|---|
| `temporary/` (G-11) | **Intacto**: no se leyó, escribió ni borró; última modificación previa a la sesión (`2026-12-06`). Sin `Remove-Item`. |
| `IMP/`, `IMP2/`, `docs/images/` | Sin cambios versionados (`git status` limpio en esas rutas; capturas del Gate restauradas). |
| Puertos 8000/5173 | **0 listeners** al cerrar sonda y Gate. |
| Procesos/workdir | `workdir removed: yes`; sin procesos propios residuales. |
| `git push` | **0** (sin remoto configurado). |
| Dependencias / Docker / LLM | Sin dependencias nuevas, sin Docker, `LLM_ENABLED=false` en la sonda. |

---

## 12. Problemas (append-only, 7 campos)

| ID | Severidad | Síntoma | Causa raíz | Corrección propuesta | Regresión / verificación | Evidencia |
|---|---|---|---|---|---|---|
| `M01` | **MEDIUM** | Con «Todos» en Biblioteca/Búsqueda y **> 200** seleccionados, «exportar seleccionados» y «editar en lote» responden **422**; la UI muestra un error genérico. | Topes preexistentes de 200 en `MAX_EXPORT_DOCUMENT_IDS` y `BulkUpdateRequest.document_ids`; IMP17 solo elevó `page_size` a 1000. | Elevar ambos topes a 1000 con TDD, o acotar la selección a 200 con mensaje explícito (decisión Architect/CTO/Lino). | Reproducido en vivo con 256 (Biblioteca) y 211 (Búsqueda) sobre SQLite aislada; export global 200 como mitigación. | `IMP17-T03-tester-probe.json` (`CA-06.over_200`), `IMP17-T03-tester-over-200-*.png` |
| `O01` | LOW | `docs/architecture/04-api-and-component-contract.md §19` describe `.main-content-login` con `align-items: center; min-height: calc(100vh - 112px)` y `CA-04` con `top: 1rem`, pero el CSS real usa `flex-direction: column`, centrado por media query (sin `min-height`) y `top: calc(64px + 1rem)`. | Documentación redactada antes del ajuste final de CSS. | Alinear §19 con el CSS vigente en `P-05b` (solo docs). | Medición real del CSS en vivo. | `IMP17-T03-tester-probe.json` (`CA-01-02`, `CA-04`) |
| `O02` | INFO | `CA-04` pide literal `top: 1rem`; la implementación usa `calc(64px + 1rem)`. | El topbar es sticky de 64 px; con `1rem` las pestañas y el zoom quedaban ocultos. | Mantener la desviación declarada (`IMP17-T02-I01`); verificada visualmente. | Medición `leftTop = 80` con topbar de 64. | `IMP17-T03-tester-sticky-1440-after.png` |
| `O03` | INFO | A 360×800 el Login scrollea en vertical (862/800). | Apilado móvil (hero + copy + tarjeta). El CA-01 solo exige 1 columna y 0 overflow X en móvil. | Ninguna para este CA; si Lino quiere móvil en 1 pantalla, recortar copy/tarjeta. | `scrollWidth = clientWidth = 360` en Claro y Oscuro. | `IMP17-T03-tester-probe.json` (`CA-01-02.360-*`) |
| `O04` | INFO | La suite frontend falló 1 vez (`imp-t02-auth-ux` #14) al ejecutarse en paralelo con la batería backend por CPU; el mismo archivo pasó 20/20 en aislamiento y la suite completa **659/659**. | `findByRole` con timeout por defecto (1 s) bajo contención de CPU (entorno 316 s). No es regresión de producto. | Reejecutar la suite completa en aislamiento (ver §10). | 20/20 en aislamiento y **659/659** en la corrida final. | `IMP17-T03-tester-suite.txt` |

---

## 13. Dictamen

**`NO-PASSED`** para `P-05-IMP17` sobre `HEAD ee7409c`:

- **`CA-01`, `CA-02`, `CA-03`, `CA-04`, `CA-05` y `CA-07`: `PASSED`** con evidencia real, Claro/Oscuro y 360/1366/1440.
- **`CA-06`: `NO-PASSED` (parcial)** por `M01`: «Ver todos» carga hasta 1000 y permite seleccionar/exportar/editar correctamente en volúmenes normales (verificado con 45/46); a partir de **201** seleccionados (probado con 211 y 256) el export de seleccionados y el bulk-update fallan con 422 y error genérico, incumpliendo «exportar o editar en lote **todos** los comprobantes filtrados». El export global sigue funcionando (200), por lo que el impacto es MEDIUM y no hay pérdida de datos.
- El resto del DoD está en verde: Gate E2E **99/99**, backend **933+933** (3 skipped), frontend **659/659**, `tsc`/`eslint`/`build`/`ruff`/`mypy --strict` (92) en 0, contratos 0 drift con guardia 4/4 y 42 `operationId`, `uv audit` 0, `pnpm audit` 1 LOW dev preexistente, higiene 0, teardown 0, `temporary/` intacto y 0 push.
- **Recomendación:** un loop corto para `M01` (elevar topes a 1000 o acotar la selección con mensaje claro) antes del cierre; `O01` puede diferirse a `P-05b` (solo documentación). No se acepta riesgo sin `G-10`.

---

## 14. Evidencias (`reports/implementation/IMP17/evidence/`)

- `IMP17-T03-tester-probe.json` — mediciones independientes `CA-01`..`CA-07`, `over_200`, consola/red y teardown.
- `IMP17-T03-tester-backend.txt` — canónica e invertida (`933 + 3 skipped`).
- `IMP17-T03-tester-static.txt` — `ruff`, `mypy`, `tsc`, `eslint`, `build`, contratos, guardia, `operationId` e higiene.
- `IMP17-T03-tester-suite.txt` — suite frontend.
- `IMP17-T03-tester-audits.txt` — `uv audit` / `pnpm audit`.
- `IMP17-T03-tester-e2e-results.{json,txt}`, `-console.{json,txt}`, `-pytest.txt`, `-green.txt` — Gate E2E completo.
- Capturas propias: `IMP17-T03-tester-login-*` (7), `IMP17-T03-tester-modal-*` (3), `IMP17-T03-tester-sticky-*` (2), `IMP17-T03-tester-view-all-*` (4), `IMP17-T03-tester-over-200-*` (2), `IMP17-T03-tester-bulk-edit-success.png`, `IMP17-T03-tester-date-filter-august.png`.
- Capturas del Gate: nombres fijos `IMP17-T03-e2e-*` (login/modal/sticky/view-all); se restauraron a HEAD tras la corrida para preservar la evidencia del implementador. Las capturas del Tester con `IMP17-T03-tester-*` cubren los mismos estados en Claro/Oscuro.

Sin rutas absolutas del host, sin secretos y con datos 100 % sintéticos (**P4 = 0**).

---

## 15. Re-verificación final tras el loop `M01`/`M01-R` (2026-12-11)

- **Base verificada:** `HEAD 3d3b2f6` (`test(IMP17-T03): verify POST export for large selections`) · producto `0a698dc` (`fix IMP17-T02`) · base `05abd03` · commits del loop `9eeb637`, `ecd8521`, `0a698dc`, `3d3b2f6`. Sin remoto, **0 push**, árbol limpio salvo `.pi/` y estos reportes/evidencias.
- **Alcance del loop (revisado):** `MAX_EXPORT_DOCUMENT_IDS = 1000`; `BulkUpdateRequest`/`BulkDeleteRequest` con `max_length=1000`; nuevo `ExportSelectionRequest` y **`POST /api/v1/receipts/export.xlsx`** (auth + CSRF + `normalize_document_ids` + misma respuesta binaria); cliente con `requestBlob({ method, body })`, `document_ids` fuera del GET y POST solo para selección; `S96` ampliado; docs `L02` y pruebas nuevas. Sin cambios en `STATE.md`, `docs/sdd/tasks.md`, `docs/images/`, dependencias ni Docker.
- **Dictamen de la re-verificación:** **`CONFORME / PASSED`**.

### 15.1 `M01` / `M01-R` — cerrados en vivo

| ID | Estado | Evidencia en vivo (sonda propia, Uvicorn+Vite+SQLite aislada) |
|---|---|---|
| `M01` (topes de 200) | **CERRADO** | Biblioteca con **260** comprobantes: «Todos» → 260 filas, paginación oculta y scroll; «Seleccionar todos» → **260 seleccionados**; «Exportar seleccionados» → **POST 200** con XLSX de **260 filas**. Búsqueda con **215** facturas: «Editar en lote» → 1 POST con 215 ids → **«215 comprobantes actualizados.»**, `bulk-error=0`, `bulk-apply` ausente y emisor persistido en la API. |
| `M01-R` (URL gigante) | **CERRADO** | Export seleccionado viaja por **`POST /api/v1/receipts/export.xlsx`**: URL de **49 caracteres** sin `document_ids`; cuerpo JSON de **10.158** caracteres con 260 ids y **39.018** caracteres con 1000 ids. Descarga XLSX correcta en ambos casos. El **GET global** sigue funcionando sin selección (260 filas, sin ids en la URL). |
| `CA-06` (resultado) | **`PASSED`** | «Ver todos» con **1000** filas reales: paginación visible solo porque el total (1020) supera 1000; selección de **1000**; export **POST** con 1000 ids → **200** y XLSX de **1000 filas**. Por API real: export 1000 → 200/1000 filas; **1001 → 422**; `bulk-update` 1000 → 200/1000 y emisor persistido; `bulk-delete` 1000 → 200/1000 (quedan 20 documentos del dataset). |
| `L02` (doc) | **CERRADO** | `docs/architecture/04-api-and-component-contract.md §19` ya describe el CSS real (`flex-direction: column`, `justify-content: center` por media query, `top: calc(64px + 1rem)`, paginación cuando `total > pageSize`) y documenta el POST de selección. |
| `L04` (URL de export) | **CERRADO** | Verificado en el navegador: con 260 y 1000 seleccionados la URL del export no contiene ids y el cuerpo JSON los transporta completos; sin 422 ni recorte de cabecera. |

**Consola/red de la sonda:** `pageerror` **0** · HTTP 5xx **0** · 4 `401` de `auth/me` antes del login (esperados). Teardown: `port 8000/5173: 0 listeners`, `workdir removed: yes`.

Capturas nuevas (Claro/Oscuro): `IMP17-T03-tester-final-library-260-light.png`, `-library-260-selected-light.png`, `-library-260-selected-dark.png`, `-library-1000-light.png`, `-library-1000-dark.png`, `-search-bulk-260.png`. Datos completos en `IMP17-T03-tester-final-probe.json`.

### 15.2 Gate E2E final

```text
DOCLENZ_E2E_EVIDENCE_DIR=<PROJECT_ROOT>/reports/implementation/IMP17/evidence
DOCLENZ_E2E_EVIDENCE_STEM=IMP17-T03-tester-final
uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short
```

| Comprobación | Resultado |
|---|---|
| Nodos | **99** (98 escenarios + `test_e2e_screenshots`) |
| Resultado | **99 passed, 0 failed** en **728,31 s** (0:12:08) |
| `S96` ampliado | **PASSED**: Biblioteca **279** filas (279 exportadas por **POST**, GET global 265), Búsqueda **256** resultados (256 exportados por **POST**), `bulk-update` 256 y `bulk-delete` 256, `page_size=1000`, scroll y paginación oculta |
| `pageerror` | **0** |
| HTTP 5xx | **0** (146 eventos: `401`×137, `404`×4, `422`×3, `415`×2; esperados) |
| Teardown | `port 8000: 0 listeners` · `port 5173: 0 listeners` · `workdir removed: yes` |
| `docs/images/`, `IMP12`, `IMP13` | Capturas del Gate restauradas a HEAD con `git checkout --`; árbol sin cambios versionados |

Evidencias: `IMP17-T03-tester-final-e2e-pytest.txt` (normalizado) y `IMP17-T03-tester-final-{results,console}.{json,txt}` + `-green.txt`. Las capturas del Gate usan nombres fijos `IMP17-T03-e2e-*` y se restauraron a HEAD; las capturas propias llevan `IMP17-T03-tester-final-*`.

### 15.3 Suites, estáticos, contratos y audits (re-ejecutados)

| Comprobación | Resultado | Evidencia |
|---|---|---|
| Backend canónico | **945 passed, 3 skipped** (533,03 s) | `IMP17-T03-tester-final-backend.txt` |
| Backend invertido | **945 passed, 3 skipped** (579,81 s) | `IMP17-T03-tester-final-backend.txt` |
| Frontend | **670 passed / 670** en **83 suites** (107,23 s) | `IMP17-T03-tester-final-suite.txt` |
| `tsc` / `eslint` / `pnpm build` | 0 / 0 / 0 (aviso preexistente de chunk > 500 kB) | `IMP17-T03-tester-final-static.txt` |
| `ruff` / `mypy --strict` | 0 / 0 en **92** archivos | `IMP17-T03-tester-final-static.txt` |
| Contratos | **0 drift**; guardia **4/4** (+ rutas 4/4 = 8 passed); **43/43** `operationId` | `IMP17-T03-tester-final-static.txt` |
| `uv audit` / `pnpm audit` | 0 / 1 **LOW** dev (`minimatch`, preexistente; no se parcheó) | `IMP17-T03-tester-final-audits.txt` |
| `check-hygiene.py` | **0 findings (P4 = 0)** | `IMP17-T03-tester-final-static.txt` |
| `temporary/` (G-11) | **Intacto** (sin leer/escribir/borrar; mtime previo a la sesión) | `git status` |
| Puertos/procesos | **0 listeners** en 8000/5173; sin procesos residuales | sonda + Gate |
| `git push` | **0** (sin remoto) | `git remote -v` |

### 15.4 Dictamen final del bloque

**`CONFORME / PASSED`** para `P-05-IMP17` sobre `HEAD 3d3b2f6`:

- `CA-01`..`CA-07` **`PASSED`**, incluido `CA-06` con «Ver todos» hasta 1000 y export/edición/borrado por encima de 200.
- `M01` y `M01-R` **cerrados** con evidencia real en navegador y API (260, 279, 1000 ids) y con regresiones backend/frontend.
- Gate E2E **99/99**, backend **945+945**, frontend **670/670**, estáticos/contratos en 0, `uv audit` 0, higiene 0, teardown 0 y `temporary/` intacto.
- Residuales que no bloquean: `pnpm audit` 1 LOW dev (`minimatch`) y las observaciones informativas `O02`/`O03` ya declaradas, diferidas a `P-05b` sin `G-10`.

