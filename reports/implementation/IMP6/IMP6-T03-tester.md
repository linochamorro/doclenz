# IMP6-T03 — Tester: verificación independiente final (visor, carpeta nativa, búsqueda, filtros y Excel)

- **Bloque:** `P-05-IMP6` · **Tarea:** `IMP6-T03` · **Riesgo:** `3`
- **Rol:** `Tester` independiente (sesión hija separada; no se editó producto, `tests/`, contratos, `STATE.md` ni `docs/sdd/`)
- **HEAD verificado (re-verificación final):** `9bf4c6a1b7282ac604f22100ceb3cb1af2d9bcb7` (`fix(IMP6-T03): disambiguate import folder selectors in e2e battery`)
- **Primera pasada:** `bc2d5e6` (verificación inicial, `NO-PASSED` por Gate 53/57) · **Loop del arnés:** `9bf4c6a`
- **Base del paquete:** `a9946a5` · **Fecha:** `2026-12-02`
- **Datos:** 100 % sintéticos (seed aislado + fixtures SUNAT) · Sin Docker · Sin LLM reales · Sin `%TEMP%` · `P4 = 0` · 0 `git push`

---

## 1. Dictamen (7 campos)

1. **Dictamen: `PASSED` (definitivo, re-verificación sobre `9bf4c6a`).** Los cinco criterios funcionales (`CA-01`..`CA-05`) se verificaron **en vivo y PASSED**; el DoD estático está en verde y el **Gate E2E Human-Like quedó en 57/57 PASSED** tras el loop del arnés, incluidos S16/S38/S39/S42 con sus aserciones de efecto real. Historial: la primera pasada sobre `bc2d5e6` fue `NO-PASSED` por 4 fallos de selector del arnés (53/57), resueltos en `9bf4c6a` sin tocar producto (§11).
2. **Cobertura:** `CA-01` visor (cabecera + barra inferior, ES/EN, diálogo de cambios sin guardar, 1440×900 y 360×800), `CA-02` selector nativo de carpeta (conteos, recursivo 0/5, vacío/cancelado, 200/50 MB/512 MB, `import-batch` borrador oculto + `Guardar lote`, compatibilidad `import-folder`), `CA-03` búsqueda estructurada con datos editados, `CA-04` filtros en 3 filas, rango de montos y validaciones, `CA-05` exportación `.xlsx` real en Biblioteca y Búsqueda con Formula Injection.
3. **Pruebas:** verificación en vivo **29/29 PASSED** (Playwright CLI 1.63 con Edge headless, Uvicorn + Vite reales, SQLite aislada, 0 `page.route`/mocks); backend **667 passed / 3 skipped / 0 failed** en orden canónico e invertido; frontend **337/337**; `typecheck`/`lint`/`build` en 0/OK; `ruff` 0; `mypy --strict` 86 archivos 0; contratos `--check = 0` y guardia **4/4**; `uv audit` 0 (74 paquetes) y `pnpm audit` 0. **Gate E2E: 57/57 PASSED** (56 escenarios + capturas; 218,86 s) en la re-verificación sobre `9bf4c6a`.
4. **Residuales declarados:** `A04` (diferido): en Búsqueda la «Frase exacta» no viaja al export y una búsqueda solo-texto no habilita el botón; `A07` (diferido): el extracto OCR puede empezar unos caracteres antes por normalización de tildes; `openpyxl` sin cota superior (`I01`, informativo). Ningún residual se declara «aceptado» (`G-10` no existe).
5. **Calidad:** `check-hygiene.py = 0 findings (P4 = 0)` tras escribir reporte y evidencias; sin secretos, sin rutas del host, sin `%TEMP%`; árbol de producto sin cambios (solo gobernanza previa del Architect en `STATE.md` y paquetes/tareas sin versionar).
6. **Seguridad/Higiene:** `import-batch` con cookie `HttpOnly` + CSRF, `as_draft` forzado, límites y nombres saneados; `.xlsx` con `JOIN receipts` + `confirmed`, `nosniff`, nombre de archivo generado por el servidor y **0 celdas con fórmula** tras probar `=SUM(1,1)` y `=1+1`; export anónimo `401` y rango de monto invertido `422 INVALID_AMOUNT_RANGE`.
7. **Cierre:** se entrega este reporte y las evidencias `IMP6-T03-tester-*` y `IMP6-T03-tester-loop1-*`. El loop del arnés (`9bf4c6a`) desambiguó los selectores por rol + nombre y desplegó la ruta manual del diálogo; el Tester reejecutó el Gate completo con **57/57 PASSED** y sin regresiones. Sin commit ni push; `temporary/` intacto (`G-11`).

---

## 2. Entorno y método

- **Arranque real:** `tests/e2e/support/runtime.py` levanta Uvicorn (`127.0.0.1:8000`) y Vite (`127.0.0.1:5173`) con la base SQLite aislada de `tests/.tmp`, seed `admin`/`user` y almacenamiento temporal del arnés.
- **Navegador:** Playwright CLI 1.63.0 con canal `msedge` headless; contextos 1440×900 y 360×800, idioma ES y EN, tema Claro (y capturas del visor en ambos temas ya cubiertas por el arnés).
- **Cero muletas:** sin `page.route`, `context.route`, `page.set_offline`, overrides de rate-limit ni credenciales demo. Los fallos de red/401 se provocaron con acciones reales (borrar cookies de sesión y detener el backend) y se documentan como tales.
- **Guion efímero:** `temporary/imp6-t03-tester/verify_imp6.py` (29 pasos, continue-on-failure) y normalizador de evidencias. La evidencia cruda permanece en `temporary/`.
- **Fixtures sintéticos:** factura/boleta del corpus E2E, carpeta `carpeta-sintetica` con subcarpetas hasta nivel 6, 201 archivos, archivo sparse > 50 MB y lote sparse > 512 MB (solo tamaño lógico, sin escritura real de 512 MB).

---

## 3. Criterios de aceptación (verificación en vivo)

| CA | Resultado | Evidencia determinista |
|---|---|---|
| `CA-01` | **PASSED** | 5/5 pasos |
| `CA-02` | **PASSED** | 6/6 pasos |
| `CA-03` | **PASSED** | 5/5 pasos (con nota `A07`) |
| `CA-04` | **PASSED** | 5/5 pasos |
| `CA-05` | **PASSED** | 8/8 pasos (con nota `A04`) |

### 3.1 `CA-01` — Volver a Biblioteca en el visor

| Paso | Verificación real | Resultado |
|---|---|---|
| `CA01-01` | Visor abierto en 1440×900: botón `← Volver a Biblioteca` en `.document-actions` y botón `Volver a Biblioteca` en la barra inferior del panel derecho; `overflow = 0`. Captura `IMP6-T03-tester-ca01-viewer-desktop-light.png`. | PASSED |
| `CA01-02` | Clic en la barra inferior navega a `/library`. | PASSED |
| `CA01-03` | Con `Editar` activo, la cabecera abre `alertdialog` «Cambios sin guardar»; «Seguir editando» mantiene el formulario (`#receipt-issuer_name` sigue presente y la URL no cambia); «Salir sin guardar» navega a `/library`. Captura `IMP6-T03-tester-ca01-unsaved-dialog.png`. | PASSED |
| `CA01-04` | ES/EN: `← Back to Library` (cabecera) y `Back to Library` (barra inferior). Captura `IMP6-T03-tester-ca01-viewer-english.png`. | PASSED |
| `CA01-05` | 360×800: ambos botones visibles, sin scroll horizontal (`overflow = 0`). Captura `IMP6-T03-tester-ca01-viewer-mobile-360.png`. | PASSED |

### 3.2 `CA-02` — Selector nativo de carpeta

| Paso | Verificación real | Resultado |
|---|---|---|
| `CA02-01` | El diálogo expone `input[type=file][webkitdirectory][multiple]` (atributos leídos del DOM) accionado por el botón `Seleccionar carpeta`. | PASSED |
| `CA02-02` | `page.set_input_files` con la carpeta sintética: sin recursivo «Carpeta: carpeta-sintetica · soportados 1 · ignorados 5»; con recursivo «soportados 4 · ignorados 2» (nivel 6 excluido, hasta 5 niveles). Captura `IMP6-T03-tester-ca02-folder-counts-recursive.png`. | PASSED |
| `CA02-03` | Selección vacía real (FileList vacía vía `DataTransfer`) y evento `cancel`: mensaje «No se seleccionó ninguna carpeta.» e «Importar» deshabilitado. Captura `IMP6-T03-tester-ca02-empty-selection.png`. | PASSED |
| `CA02-04` | 201 archivos → «El lote supera el máximo de 200 archivos.»; archivo de 51 MB → «Hay archivos de más de 50 MB…»; 11 × 48 MB (528 MB) → «El lote supera los 512 MB en total.»; en los tres casos «Importar» deshabilitado. Captura `IMP6-T03-tester-ca02-limit-512mb.png`. | PASSED |
| `CA02-05` | `import-batch` crea borradores: total API 2 antes y 2 después de importar (ocultos), `/import-review` abre con «Guardar lote»; al guardar, `/library` y total API pasan a 3. Capturas `IMP6-T03-tester-ca02-import-review-draft.png` y `...-library-after-save.png`. | PASSED |
| `CA02-06` | `POST /api/v1/documents/import-folder` responde `200` con carpeta vacía (`imported 0`, `total_found 0`): compatibilidad conservada. | PASSED |

### 3.3 `CA-03` — Búsqueda sobre datos estructurados

| Paso | Verificación real | Resultado |
|---|---|---|
| `CA03-01` | Edición en el visor de `issuer_name`, `issuer_ruc` e ítem 1; tras `Guardar`, la API devuelve `Comercial Aurora Andina S.A.C.`, `20481234567` y `Servicio de auditoría sintética`. | PASSED |
| `CA03-02` | Búsqueda del emisor editado: la tarjeta muestra badge `Factura`, `F001-00012345`, emisor y RUC editados, fecha `2026-05-14`, `PEN`, subtotal `1000.00`, IGV `180.00` y total `1180.00`; no aparece la dirección del OCR. Captura `IMP6-T03-tester-ca03-search-structured-card.png`. | PASSED |
| `CA03-03` | Búsqueda del ítem editado: 2 marcas `<mark>` con «auditoría» dentro de la descripción y sin bloque `result-match-context` (no vuelca OCR). Captura `IMP6-T03-tester-ca03-search-item-highlight.png`. | PASSED |
| `CA03-04` | Coincidencia solo-OCR (`Los Álamos`): la tarjeta muestra una línea `Texto coincidente` acotada (≤ 260 caracteres) con `<mark>`; no se vuelca el chunk completo. Captura `IMP6-T03-tester-ca03-search-ocr-context.png`. Nota `A07`: el extracto empieza en «rsiones» por el desplazamiento de la normalización de tildes (diferido). | PASSED |
| `CA03-05` | La cita enlaza con `page` y `chunk` y abre el visor del documento en la página/fragmento reales. Captura `IMP6-T03-tester-ca03-citation-viewer.png`. | PASSED |

### 3.4 `CA-04` — Filtros ordenados y rango de montos

| Paso | Verificación real | Resultado |
|---|---|---|
| `CA04-01` | `/search` recién abierta muestra el estado inicial, **0 tarjetas** y **0 peticiones** `POST /api/v1/search` (escucha de red real). Captura `IMP6-T03-tester-ca04-search-initial.png`. | PASSED |
| `CA04-02` | «Buscar» vacío muestra «Escribe un texto o activa al menos un filtro.», no emite petición y no pinta resultados. | PASSED |
| `CA04-03` | Fila 1: Tipo de comprobante · Frase exacta · Modo; Fila 2: Fecha desde · Fecha hasta; Fila 3: Monto mínimo · Monto máximo; ausencia de «Fecha exacta»; `step = 0.01`, `min = 0`. Captura `IMP6-T03-tester-ca04-filters-desktop.png`. | PASSED |
| `CA04-04` | Fechas invertidas, monto negativo y rango de montos invertido muestran su aviso `role=alert` y deshabilitan «Buscar». Capturas `...-ca04-validation-dates.png` y `...-ca04-validation-negative.png`. | PASSED |
| `CA04-05` | Solo con filtro `Tipo = Factura` y texto vacío: 1 resultado, contador «1-1 de 1», badge `Factura`. Captura `IMP6-T03-tester-ca04-search-filters-only.png`. | PASSED |

### 3.5 `CA-05` — Exportación a Excel

| Paso | Verificación real | Resultado |
|---|---|---|
| `CA05-01` | Botón `Exportar a Excel` en `/library`: descarga real `doclenz-comprobantes-2026-12-02.xlsx` (7 334 bytes); el botón pasa por `aria-busy=true`/«Exportando.» y vuelve a estar habilitado; aviso «Excel descargado: …». Captura `IMP6-T03-tester-ca05-library-export-success.png`. | PASSED |
| `CA05-02` | En `/search` con filtro `Boleta`: descarga real con el subconjunto (2 filas de comprobantes, 4 ítems). Captura `IMP6-T03-tester-ca05-search-export-success.png`. | PASSED |
| `CA05-03` | API: `Content-Type` XLSX, `Content-Disposition` con `doclenz-comprobantes-2026-12-02.xlsx`, `X-Content-Type-Options: nosniff`; anónimo `401`; `amount_min > amount_max` → `422 INVALID_AMOUNT_RANGE`. | PASSED |
| `CA05-04` | Comprobante sintético con `issuer_name = "=SUM(1,1)"` e ítem `=1+1` (PATCH real) y exportación posterior. | PASSED |
| `CA05-05` | `openpyxl`: hojas `Comprobantes` (21 columnas) e `Ítems` (11 columnas), orden `Boleta, Boleta, Factura`, `freeze_panes = A2` y autofiltro en ambas hojas, formatos `#,##0.00`, `#,##0.###` y fecha `DD/MM/YYYY`. | PASSED |
| `CA05-06` | **0 celdas con tipo fórmula** en todo el libro; las celdas quedan `'=SUM(1,1)` y `'=1+1` (texto saneado). | PASSED |
| `CA05-07` | Dos exportaciones consecutivas devuelven exactamente las mismas filas/valores (orden determinista). | PASSED |
| `CA05-08` | 401 real (cookies borradas) → la app cierra sesión y redirige a `/login`; con el backend detenido, «Exportar a Excel» muestra «No se pudo exportar el Excel…», la vista sigue en `/library` y el botón se rehabilita. Captura `IMP6-T03-tester-ca05-export-error-server-down.png`. | PASSED |

**Detalle del libro** (evidencia `IMP6-T03-tester-workbook.txt`): 3 comprobantes y 6 ítems en la exportación completa; el orden respeta `receipt_type`, `issue_date DESC`, `issuer_name`, `receipt_number`; los importes son numéricos con formato de moneda y las cantidades con `#,##0.###`.

---

## 4. Consola y red (verificación en vivo)

| Métrica | Resultado |
|---|---|
| `pageerror` | **0** |
| `console.error` de aplicación | **0** (los 5 eventos son avisos del navegador por respuestas HTTP esperadas) |
| HTTP 5xx en flujo normal | **0** |
| HTTP 5xx inducidos | **1** (backend detenido a propósito en `CA05-08` para probar el error de la UI) |
| HTTP 401 | **4** esperados (sesión expirada al borrar cookies y sondeo de sesión del arranque) |

Detalle en `IMP6-T03-tester-console-network.txt`.

---

## 5. Regresión Gate E2E Human-Like — primera pasada `NO GREEN (53/57)` · **resuelto: 57/57 en `9bf4c6a`**

> Esta sección conserva el hallazgo de la primera pasada sobre `bc2d5e6`. La re-verificación independiente sobre `9bf4c6a` tras el loop del arnés está en §11: **57/57 PASSED**.

- **Comando:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`
- **Resultado:** **53 PASSED / 4 FAILED** de **57 nodos** (56 escenarios + `test_e2e_screenshots`). Duración 245,77 s.
- **Evidencias del arnés:** `reports/implementation/IMP6/evidence/IMP5-T04-e2e-results.{json,txt}` y `IMP5-T04-e2e-console.{json,txt}` (el stem es el del arnés; el directorio se redirigió a IMP6 con `DOCLENZ_E2E_EVIDENCE_DIR` para no sobrescribir `IMP5/evidence`). Extracto normalizado en `IMP6-T03-tester-e2e-regression.txt`.
- **Consola/red del Gate:** 0 `pageerror`, **0 HTTP 5xx**; 61 eventos de consola, todos por 4xx esperados (55×401, 3×422, 2×415, 1×404).

### 5.1 Fallos exactos

`S16`, `S38`, `S39` y `S42` fallan en la **misma línea** y por la **misma causa**:

```
playwright._impl._errors.Error: Locator.click: Error: strict mode violation:
locator(".library-header button.button-secondary") resolved to 2 elements:
  1) <button type="button" class="button-secondary">Importar carpeta</button>
  2) <button type="button" aria-busy="false" class="button-secondary">Exportar a Excel</button>
```

- El arnés localiza el botón de importación por clase genérica; el nuevo botón de `CA-05` («Exportar a Excel») añade un segundo `.button-secondary` dentro de `.library-header`, por lo que Playwright entra en *strict mode* y aborta antes de ejercitar el flujo.
- **No es un defecto de producto:** el botón «Importar carpeta» existe, es visible y abre el diálogo (verificado en vivo en `CA02-01`); el flujo de lote completo (`import-batch` → `/import-review` → `Guardar lote` → Biblioteca) y los límites del diálogo se verificaron en `CA02-02`..`CA02-05`, y la compatibilidad `import-folder` en `CA02-06`.
- **No se editó `tests/e2e/battery.py`** en la primera pasada (prohibición del rol). El arreglo se delegó al Architect y lo ejecutó el Developer en `9bf4c6a` (helpers por rol + nombre accesible y expansión del `<details>` de ruta manual); el Tester reejecutó el Gate en §11.
- Escenarios afectados en su totalidad: S16 (lote mixto UI), S38 (avisos/límites en diálogo), S39 (`/import-review`), S42 (confirmación de lote). En `9bf4c6a` los cuatro pasan con sus aserciones de efecto real (§11).

---

## 6. DoD (ejecutado por el Tester)

| Check | Comando / alcance | Resultado |
|---|---|---|
| Backend canónico | `pytest tests/unit tests/integration tests/evals -q` | **667 passed / 3 skipped / 0 failed** (288,33 s) |
| Backend invertido | `pytest tests/evals tests/integration tests/unit -q` | **667 passed / 3 skipped / 0 failed** (303,77 s) |
| Frontend | `pnpm test -- --run` | **40 archivos / 337 tests / 0 failed** |
| TypeScript | `pnpm run typecheck` | 0 errores |
| ESLint | `pnpm run lint` | 0 errores |
| Build | `pnpm run build` | OK (2243 módulos) |
| Ruff | `uv run ruff check .` | All checks passed |
| Mypy strict | `uv run mypy --strict app` | 86 archivos, 0 issues |
| Contratos | `export-contracts.py --check` | 0 drift, hashes válidos |
| Guardia | `tests/unit/test_contract_guard.py` | 4/4 |
| Dependencias backend | `uv audit` | 0 vulnerabilidades (74 paquetes) |
| Dependencias frontend | `pnpm audit` | 0 vulnerabilidades |
| Higiene | `check-hygiene.py` | **0 findings (P4 = 0)** |
| Gate E2E | `pytest tests/e2e/test_e2e_battery.py` | **57/57 PASSED** (ver §11; primera pasada 53/57 en §5) |
| Teardown | puertos 8000/5173 | 0 listeners |
| Integridad | `temporary/`, `IMP/`, `IMP2/`, `docs/images/` | `temporary/` intacto; 105 hashes de `IMP/`+`IMP2/` sin cambios; 2 capturas regeneradas por el arnés restauradas a HEAD |
| Git | `git remote -v` / historial | Sin remoto · **0 push** |

---

## 7. Alcance del commit y del rango

- `bc2d5e6` (**16 archivos**) es el loop de UI del Designer: `ImportFolderDialog.tsx`, `SearchView.tsx`, `ResultCard.tsx`, `SearchFilters.tsx`, `dictionaries.ts`, `styles.css`, pruebas `imp6-t02-ui.test.tsx`/`t03-search.test.tsx` y reportes/evidencias del loop. **No incluye backend**: la corrección `A01` del backend está en `7a1e45f` (`backend/app/modules/search/service.py` + prueba de integración).
- Rango `a9946a5..bc2d5e6`: `ea1ffa2` (backend IMP6-T01), `b6bd47a` (API/tipos), `53e9907` (UI IMP6-T02), `7a1e45f` (A01 backend) y `bc2d5e6` (loop UI). Toca exclusivamente backend de `domain`/`modules` de ingesta, receipts y search, frontend de `features/{viewer,library,search}` + `shared/api`, `shared/i18n`, `styles.css`, contratos, pruebas y reportes.
- **Sin cambios** en `docs/images/`, `docs/sdd/`, `reports/implementation/IMP/`, `reports/implementation/IMP2/` ni `tests/e2e/` dentro del rango. `STATE.md` figura modificado en el árbol de trabajo por la gobernanza previa del Architect (fuera del commit y de la propiedad del Tester).

---

## 8. Teardown, higiene e integridad

- 0 listeners en 8000/5173 tras la verificación en vivo, el debug y el Gate E2E; 0 procesos propios.
- `temporary/` intacto (G-11): solo se añadió `temporary/imp6-t03-tester/` con el guion efímero, fixtures sintéticos y logs crudos.
- `docs/images/`: el arnés regenera las 2 capturas del visor; se restauraron a HEAD y los 30 hashes vuelven a coincidir con la línea base.
- `IMP/` e `IMP2/`: 105 hashes comparados, 0 modificados.
- `check-hygiene.py = 0 (P4 = 0)` tras escribir reporte y evidencias.
- 0 `git push`; no hay remoto configurado.

---

## 9. Observaciones y residuales (no bloqueantes salvo el Gate)

0. **Auditor y fixes del loop:** el informe `IMP6-T03-auditor.md` quedó en `READY_WITH_CONCERNS` con **0 `CRITICAL` / 0 `HIGH`**, 1 `MEDIUM` (`A01`) y 6 `LOW`, sin `RIESGO ACEPTADO`. En vivo se verificaron las correcciones: `A01` (consulta vacía sin filtros ya no lista la biblioteca y `/search` no consulta al abrir) en `CA04-01`/`CA04-02`, `A02` (aviso de selección vacía/cancelada) en `CA02-03` y `A03` (extracto OCR acotado en la tarjeta) en `CA03-04`. Permanecen diferidos `A04`–`A07` para `P-05b`.
1. **Gate E2E (resuelto):** la primera pasada falló en S16/S38/S39/S42 por un selector obsoleto; el loop `9bf4c6a` lo corrigió y la re-verificación da 57/57 (§11).
2. **`A04` (diferido):** en `/search`, el export ignora `phrase` y no se habilita con búsqueda solo-texto; el libro puede no coincidir con lo mostrado si se usó «Frase exacta» o impedir exportar un subconjunto textual.
3. **`A07` (diferido):** el extracto OCR puede empezar en mitad de una palabra por normalizar tildes antes de recortar (§3.3, «rsiones»).
4. **`I01`:** `openpyxl>=3.1.5` sin cota superior; `uv audit` en 0.
5. **Evidencias del arnés:** los archivos `IMP5-T04-*` viven ahora en `reports/implementation/IMP6/evidence/` por la redirección explícita del directorio; no se tocó `IMP5/evidence`.
6. **`bc2d5e6`:** el encargo lo describía como «backend A01 + UI A01-A03»; en realidad `bc2d5e6` es solo UI (backend `A01` = `7a1e45f`). Sin impacto en el producto.

---

## 10. Evidencias (`reports/implementation/IMP6/evidence/`)

- `IMP6-T03-tester-live-run.txt` — 29/29 pasos, detalles y teardown.
- `IMP6-T03-tester-console-network.txt` — pageerrors, consola y HTTP.
- `IMP6-T03-tester-e2e-regression.txt` - Gate E2E primera pasada, 53/57 y causa exacta.
- `IMP6-T03-tester-e2e-loop1.txt` - **re-verificación: 57/57 PASSED** con S16/S38/S39/S42 y consola/red.
- `IMP6-T03-tester-loop1-static.txt` - no regresión frontend/backend/contratos/audits tras el loop.
- `IMP6-T03-tester-loop1-scope.txt` - alcance de `9bf4c6a` (solo arnés + reporte) y restauración de `docs/images/`.
- `IMP6-T03-tester-loop1-teardown.txt` - teardown e integridad de la re-verificación.
- `IMP6-T03-tester-loop1-hygiene.txt` - `check-hygiene = 0` final.
- `IMP6-T03-tester-suite-backend.txt` — canónico e invertido.
- `IMP6-T03-tester-static-checks.txt` — DoD estático.
- `IMP6-T03-tester-workbook.txt` — inspección `openpyxl` de los 3 libros.
- `IMP6-T03-tester-scope.txt` — alcance del commit/rango y ausencia de cambios laterales.
- `IMP6-T03-tester-teardown.txt` — teardown e integridad.
- `IMP6-T03-tester-hygiene.txt` — `check-hygiene = 0`.
- `IMP6-T03-tester-ca0{1..5}-*.png` — 22 capturas reales (ES/EN, 1440×900, 360×800, estados, errores).
- `IMP6-T03-tester-export-library.xlsx`, `...-export-search-boleta.xlsx`, `...-export-formula-injection.xlsx` — libros generados e inspeccionados.

---

## 11. Re-verificación final tras el loop del arnés (`9bf4c6a`)

- **HEAD:** `9bf4c6a1b7282ac604f22100ceb3cb1af2d9bcb7` · **base del loop:** `bc2d5e6` · **fecha:** `2026-12-02` · `P4 = 0`.
- **Alcance verificado:** `git show --stat HEAD` toca **solo** `tests/e2e/battery.py` y el reporte/evidencias del Developer (`IMP6-T03-developer-fix.md`, `IMP6-T03-dev-e2e-fix*.txt`), 4 archivos y 165 inserciones. **0 cambios** en `backend/`, `frontend/src/`, `docs/images/`, `docs/sdd/` ni `STATE.md` dentro del commit (la modificación de `STATE.md` es gobernanza previa del Architect en el árbol de trabajo). `docs/images/` quedó restaurado: 30 hashes idénticos a la línea base.
- **Calidad del arreglo:** helpers por rol + nombre accesible (ES/EN) y expansión real del `<details>` de ruta manual; **sin `force=True`, sin `nth()` posicional, sin mocks y sin aserciones relajadas**. S38 ahora cancela por rol + nombre en lugar de por clase genérica.

### 11.1 Gate E2E — **57/57 PASSED**

- **Comando:** `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short`
- **Resultado:** **57 passed / 0 failed** en **218,86 s** (56 escenarios + `test_e2e_screenshots`), `continue-on-failure` real, Uvicorn + Vite reales, SQLite aislada, 0 `page.route`/mocks.
- **Evidencia:** `IMP6-T03-tester-e2e-loop1.txt` (salida completa normalizada) y `IMP5-T04-e2e-results.json` / `IMP5-T04-e2e-console.json` del arnés.
- **Escenarios antes fallidos, ahora con efecto real verificado:**

| Escenario | Resultado | Evidencia de efecto |
|---|---|---|
| `S16` | PASSED | 5 archivos → importados 2, omitidos 1, fallidos 2 (`NOT_A_RECEIPT`, `UNREADABLE_RECEIPT`), resumen UI correcto |
| `S38` | PASSED | aviso «Solo se cargará el primero» + límites `200/50/512/5` y cierre del diálogo por rol |
| `S39` | PASSED | `/import-review` con 6 encontrados, 3 importados, 1 omitido, 2 fallidos; reemplazo `POST 201` + `DELETE 204` y lote confirmado |
| `S42` | PASSED | 2 borradores ocultos antes de guardar, miniaturas (`naturalWidth 1500`), lote confirmado y visibles en Biblioteca |

- **Consola/red:** 60 eventos de consola, **0 `pageerror`**, **0 HTTP 5xx**; 4xx esperados (54×401, 3×422, 2×415, 1×404).

### 11.2 No regresión (HEAD `9bf4c6a`)

| Check | Resultado |
|---|---|
| Frontend `pnpm test -- --run` | **40 archivos / 337 tests / 0 failed** |
| `typecheck` / `lint` / `build` | 0 errores / 0 errores / OK (2243 módulos) |
| Backend canónico | **667 passed / 3 skipped / 0 failed** (292,58 s) |
| Backend invertido | **667 passed / 3 skipped / 0 failed** (304,03 s) |
| `ruff` / `mypy --strict` | All checks passed / 86 archivos, 0 issues |
| Contratos / guardia | `--check = 0` / **4/4** |
| `uv audit` / `pnpm audit` | 0 (74 paquetes) / 0 |

Evidencia: `IMP6-T03-tester-loop1-static.txt`.

### 11.3 Higiene, teardown e integridad

- `check-hygiene.py = 0 findings (P4 = 0)` tras reporte y evidencias.
- 0 listeners en 8000/5173; 0 procesos propios.
- `temporary/`: +17 archivos de trabajo bajo `temporary/imp6-t03-tester/loop1/`, **0 eliminados**; `temporary/` intacto.
- `IMP/` e `IMP2/`: 105 hashes comparados, **0 modificados**.
- `docs/images/`: 30 hashes idénticos a la línea base (2 capturas regeneradas por el arnés y restauradas a HEAD).
- 0 `git push`; sin remoto configurado.

### 11.4 Dictamen de la re-verificación

**`PASSED` (definitivo).** El loop resolvió el único bloqueo de la primera pasada sin tocar producto ni relajar aserciones; `CA-01`..`CA-05` siguen PASSED, el Gate E2E está en 57/57 y el DoD completo en verde.

---

## 12. Firma

- **Tester independiente** · `IMP6-T03` · HEAD final `9bf4c6a` (primera pasada `bc2d5e6`) · `2026-12-02`.
- **Dictamen definitivo: `PASSED`** — `CA-01`..`CA-05` PASSED en vivo, DoD en verde y Gate E2E **57/57 PASSED** tras el loop del arnés (§11).

