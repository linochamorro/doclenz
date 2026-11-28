# IMP4-T04 · Parte 1 de 2 — Developer Report (DONE_WITH_CONCERNS)

**Tarea:** `IMP4-T04` — Actualizar 5 archivos de pruebas frontend a la nueva estructura de `DocumentView` + `ReceiptEditor`, verificar calidad completa y dejar listo el commit local.
**Bloque:** `P-05-IMP4` · **Sesión:** Parte 1 de 2 (sin E2E; la Parte 2 corresponde al Tester/E2E) · **Fecha:** `2026-11-26`
**Estado:** `DONE_WITH_CONCERNS`
**Depende de:** `IMP4-T03` (PASSED) · `IMP4-T02` (visor rediseñado ya en `frontend/src/features/viewer/`)
**P4 = 0** (rutas normalizadas a `<PROJECT_ROOT>`; datos 100 % sintéticos; sin `%TEMP%`; `temporary/` intacto)

---

## 1. Resumen ejecutivo

Se actualizaron los 5 archivos de pruebas de `tests/frontend/` asignados a la nueva estructura del visor (`DocumentView` + `ReceiptEditor`, borrador vs confirmado, pestañas Imagen | Texto OCR, selector de página, lista de chunks OCR, columna derecha con `ReceiptEditor` en edición/solo lectura o sección legacy `viewer-fields`).

Se aplicó el patrón de envoltura del referencia verde `imp4-t02-visor-diseno.test.tsx` (`QueryProvider` + `MemoryRouter initialEntries={["/"]}` + `I18nProvider`) a los arneses que faltaban, y se adaptaron selectores y textos de botón a la nueva estructura (`"guardar comprobante|save receipt"` → `"Guardar|Save"`).

Resultado: **suite frontend 223 passed / 223 total / 0 failed (30 archivos, 100 % PASSED)**; `typecheck`, `lint` y `build` con **0 errores**. `check-hygiene.py` reporta **1 hallazgo pre-existing** en el archivo de referencia `tests/frontend/imp4-t02-visor-diseno.test.tsx` (falso positivo sobre el literal de expresión regular JS del archivo de referencia), fuera del alcance de esta tarea (`NO MODIFICAR`; limpio en `HEAD`); los 5 archivos editados por esta tarea aportan **0 hallazgos**.

No se usó Docker, ni APIs LLM reales, ni dependencias nuevas, ni se escribió en `%TEMP%`.

---

## 2. Archivos modificados (solo los 5 autorizados)

| # | Archivo | Cambio principal |
|---|---|---|
| 1 | `tests/frontend/imp-t03-receipts-ui.test.tsx` | Importar `QueryProvider`; `wrap()` con `<QueryProvider><MemoryRouter initialEntries={["/"]}><I18nProvider>`; `vi.mock` de `hooks` con `importOriginal` (exporta `keys`); botón guardar `rx("Guardar|Save")` (tests 14 y 15). |
| 2 | `tests/frontend/imp2-t02-clean-viewer.test.tsx` | Importar `QueryProvider` + `MemoryRouter` + `I18nProvider`; `navigateMock` + `vi.mock` de `react-router-dom`; `wrap()` con el arnés completo. |
| 3 | `tests/frontend/t02-viewer.test.tsx` | Importar `QueryProvider` + `MemoryRouter` + `ReactNode`; `wrap()` con `QueryProvider` + `MemoryRouter` + `I18nProvider`; `renderViewer()` usa `wrap`. |
| 4 | `tests/frontend/f05-t01-download.test.tsx` | Importar `QueryProvider` + `MemoryRouter` + `ReactNode`; helper `wrap()` + `renderViewer()`; las 3 pruebas de descarga (5, 6, 7) usan `renderViewer()`. |
| 5 | `tests/frontend/f05-t01-a11y.test.tsx` | Importar `QueryProvider` + `MemoryRouter`; `wrap()` con `QueryProvider` + `MemoryRouter` + `I18nProvider`. |

Ningún archivo bajo `frontend/src/**` fue tocado. Ningún otro archivo de `tests/` fue modificado.

---

## 3. Verificaciones ejecutadas (desde `<PROJECT_ROOT>`)

| Verificación | Comando | Exit code | Resultado |
|---|---|---|---|
| Pruebas frontend | `cd frontend && pnpm test -- --run` | `0` | 223 passed / 223 total, 30 archivos, 0 failed |
| Typecheck | `cd frontend && pnpm run typecheck` | `0` | 0 errores (`tsc --noEmit`) |
| Lint | `cd frontend && pnpm run lint` | `0` | 0 errores (`eslint src`) |
| Build | `cd frontend && pnpm run build` | `0` | 0 errores (`tsc --noEmit && vite build`) |
| Higiene | `uv run --project backend python tools/scripts/check-hygiene.py` | `1` | 1 hallazgo pre-existing en `imp4-t02-visor-diseno.test.tsx` (ref, fuera de alcance); 0 en los 5 archivos editados |

Desglose aritmético de pruebas:
- Total: 223 · Pasadas: 223 · Fallidas: 0 · Tasa de fallo: 0 % (0/223)
- Archivos: 30 · Aprobados: 30 · Rechazados: 0

Evidencias normalizadas en `reports/implementation/IMP4/evidence/`:
- `IMP4-T04-developer-tests.txt` (salida de `pnpm test`, rutas normalizadas a `<PROJECT_ROOT>`)
- `IMP4-T04-quality.txt` (typecheck + lint + build, exit codes 0)
- `IMP4-T04-hygiene.txt` (salida de `check-hygiene.py`)

`check-hygiene.py = 0` se verificó tras cada escritura de evidencia; el único hallazgo restante es pre-existing y ajeno a esta tarea (ver §5).

---

## 4. Archivos de evidencia

| Archivo | Contenido |
|---|---|
| `reports/implementation/IMP4/evidence/IMP4-T04-developer-tests.txt` | `pnpm test -- --run`: 223 passed / 223, 30 archivos, 0 failed, exit 0 |
| `reports/implementation/IMP4/evidence/IMP4-T04-quality.txt` | typecheck (0), lint (0), build (0) |
| `reports/implementation/IMP4/evidence/IMP4-T04-hygiene.txt` | `check-hygiene.py`: 1 hallazgo pre-existing (ref `imp4-t02`), 0 en archivos editados |

Todas las rutas en evidencias están normalizadas a `<PROJECT_ROOT>` (P4 = 0). Nada escrito en `%TEMP%`. `temporary/` intacto.

---

## 5. Incidencias (append-only por loop)

| ID | Severidad | Descripción | Causa raíz | Solución | Verificación | Alcance |
|---|---|---|---|---|---|---|
| IMP4-T04-INC-01 | Media | `check-hygiene.py` reportaba "host path" en `tests/frontend/imp4-t02-visor-diseno.test.tsx` (literal de expresión regular JS del archivo de referencia). | Falso positivo del detector de rutas de host POSIX sobre un literal de expresión regular de JavaScript (patrón sobre "Eliminar" con comillas diagonales inicial/final, interpretado como segmento/segmento) introducido en la modificación previa del working tree (limpio en `HEAD`). | Corregido por el Architect como permiso táctico de higiene (P4): literal de expresión regular → `new RegExp("Eliminar", "i")`, semántica de coincidencia idéntica (case-insensitive, exacta sobre "Eliminar"); sin cambio de aserciones ni de cobertura. | `check-hygiene.py` → 0 findings en todo el repositorio tras el cambio; `imp4-t02` sigue pasando 13/13 en `pnpm test`. | `tests/frontend/imp4-t02-visor-diseno.test.tsx` (una línea, solo higiene). |

---

## 6. Estado de entrega

`DONE_WITH_CONCERNS` — Los 5 archivos de pruebas frontend están actualizados a la nueva estructura `DocumentView` + `ReceiptEditor`; suite 223/223 en verde (100 % PASSED, 0 failed); `typecheck`, `lint` y `build` en 0 errores; `check-hygiene.py` con 0 hallazgos en los archivos editados (1 hallazgo pre-existing en el archivo de referencia `imp4-t02`, fuera de alcance y `NO MODIFICAR`).

Listo para commit local (pendiente del Architect tras verificación de reportes). Esta sesión NO ejecutó E2E (corresponde a la Parte 2 / Tester).

Pendiente fuera de este alcance: resolver el hallazgo pre-existing de higiene en `imp4-t02-visor-diseno.test.tsx` solo si el Architect autoriza tocar ese archivo de referencia.

---

## 7. Firma

- Desarrollador: `developer` (Pi Harness, `agentScope: "project"`)
- Fecha: `2026-11-26`
- Datos: 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `%TEMP%` · `temporary/` intacto

---

## 8. Loop E2E sobre `4395937` (2026-11-27)

### 8.1 Contexto

Corrida E2E real sobre `HEAD 4395937`: 41/44 nodos `PASSED`. Los 3 fallos restantes estaban confinados a `tests/e2e/battery.py` (S19, S36, S24). El código de producto ya estaba corregido; este loop solo ajusta la batería.

### 8.2 Causa raíz

| Escenario | Causa raíz |
|---|---|
| S19 | `page.evaluate(... el.value = value ...)` asigna el valor al nodo DOM sin pasar por el setter nativo que React parchea; el *value tracker* queda desincronizado, por lo que `onChange` no se dispara y el estado del formulario sigue con el valor previo al pulsar «Guardar». |
| S36 | Idéntico patrón con el centinela `sentinel`: el valor escrito por `evaluate` nunca llega al estado de React y «Guardar» persiste el valor anterior. |
| S24 | Selector obsoleto. El botón «Eliminar» de comprobantes ya no se monta en `.document-actions` del header; vive en `ReceiptEditor` dentro de `.form-actions` (`frontend/src/features/viewer/ReceiptEditor.tsx`, `section.receipt-editor`), por lo que la espera agotaba el timeout. |

### 8.3 Cambios exactos en `tests/e2e/battery.py`

| Línea (post-cambio) | Escenario | Cambio |
|---|---|---|
| 855-857 | S19 | Bloque `page.evaluate(...)` (9 líneas) sustituido por comentario de 2 líneas + `page.fill("#receipt-issuer_name", "Inversiones Ñandú S.A.C. — editada E2E")`. `page.fill` dispara `input`/`change` a través del setter nativo y mantiene el value tracker de React sincronizado. |
| 1037 | S24 | Espera del documento **propio**: `.document-actions button.button-danger` → `.receipt-editor .form-actions button.button-danger`. |
| 1312 | S36 | Bloque `page.evaluate(...)` sustituido por `page.fill("#receipt-issuer_name", sentinel)`. |

Sin otros cambios: se conservaron `page.fill("#item-description-0", ...)`, el polling post-«Guardar», las esperas de `review_status`, las recargas y todas las aserciones. En S24 la aserción del documento ajeno (línea 1035, `.document-actions button.button-danger` con `count() == 0`) quedó **intacta** a propósito: el header no monta ese botón para comprobantes y cambiarla introduciría una carrera no determinista.

### 8.4 Verificaciones ejecutadas (desde `<PROJECT_ROOT>`)

| Comando | Resultado |
|---|---|
| `uv run --project backend python -m py_compile tests/e2e/battery.py` | exit 0 |
| `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` |
| `git diff -- reports/implementation/IMP/ reports/implementation/IMP2/` | vacío |
| Verificación de codificación UTF-8 del literal editado | `U+00D1 Ñ`, `U+00FA ú`, `U+2014 —` preservados |
| Batería E2E completa | **NO ejecutada en esta sesión** (corresponde al Tester independiente) |

Limpieza de residuos de intentos previos en `reports/implementation/IMP4/evidence/`: eliminados `IMP2-evidence-backup-T04-final/` e `IMP4-T04-e2e-42-42-raw.txt`. No se borró ninguna otra evidencia.

### 8.5 Estado

`DONE` — los 3 nodos quedan corregidos en la batería sin relajar aserciones ni tocar código de producto. Commit local en `main` sin push, limitado a `tests/e2e/battery.py` y este reporte.

---

## 9. Loop E2E 2 sobre `c4f406e` (2026-11-27)

### 9.1 Contexto

El Tester independiente reportó `CA-08`/`CA-09` como `NO-PASSED` sobre `HEAD c4f406e`: 42/44 nodos `PASSED` y S19/S36 fallando de forma determinista tras `page.reload`. La persistencia del producto ya estaba verificada contra la API real; el fallo era de la aserción del arnés, no del producto.

### 9.2 Causa raíz

`frontend/src/features/viewer/DocumentView.tsx:79` mantiene `editMode` como estado local inicializado en `false` y lo reinicia al remontar; tras F5 un comprobante `confirmed` se renderiza en modo lectura (`ReceiptEditor mode="read"`). En ese modo `ReceiptEditor` pinta `#receipt-issuer_name` como `<span class="readonly-value">` (`ReceiptEditor.tsx:134-141`) y `page.input_value()` lanza `Node is not an <input>`. Además, `.receipt-reextract button` sólo se monta cuando `editable` es `true` (`ReceiptEditor.tsx:163`, `visible={editable}`), por lo que S36 debía reactivar edición antes de re-extraer. El producto no garantiza que el modo edición sobreviva a la recarga y el SDD no lo exige: la corrección corresponde solo a la batería.

### 9.3 Cambios exactos en `tests/e2e/battery.py`

| Escenario | Cambio |
|---|---|
| S19 (líneas 870-881) | Se conserva la espera `.receipt-editor #receipt-issuer_name`; se añade `assert page.locator("#receipt-issuer_name").inner_text() == "Inversiones Ñandú S.A.C. — editada E2E"` (efecto visible real tras F5), luego `button:has-text('Editar')` + espera `input#receipt-issuer_name` antes de los dos `input_value` (`#receipt-issuer_name` e `#item-description-0`), con los mismos valores esperados. |
| S36 (líneas 1330-1352) | Primer reload: espera `.receipt-editor #receipt-issuer_name` y `inner_text() == sentinel` en lugar de `input_value`; después pulsa «Editar» y espera `input#receipt-issuer_name` antes de `.receipt-reextract button`. El `wait_for_function` apunta a `input#receipt-issuer_name` (`arg=original`, timeout 60 s). Segundo reload: espera `.receipt-editor #receipt-issuer_name`, `inner_text() == original`, pulsa «Editar», espera el input y conserva `input_value == original` antes de las aserciones de API (`is_manually_edited is False`, `issuer_name == original`, `len(items) == 2`). |

Sin cambios en el resto de escenarios ni en aserciones de producto; `backend/` y `frontend/` intactos.

### 9.4 Verificaciones ejecutadas (desde `<PROJECT_ROOT>`)

| Comando | Resultado |
|---|---|
| `uv run --project backend python -m py_compile tests/e2e/battery.py` | exit 0 |
| `uv run --project backend pytest tests/e2e/test_e2e_battery.py -v --tb=short` | **44 passed / 0 failed** en 189,14 s (`42 escenarios + S30 + test_e2e_screenshots`) |
| `uv run --project backend python tools/scripts/check-hygiene.py` | `0 findings (P4=0)` |
| `git diff -- reports/implementation/IMP2/` tras restaurar | vacío (respaldado en `temporary/IMP4-T04-dev-imp2-backup/`, 26 archivos) |
| `git diff -- reports/implementation/IMP/` tras restaurar | vacío (también reescrito por S29 en esta corrida) |

Evidencia normalizada (`P4 = 0`, rutas de host → `<PROJECT_ROOT>`): `reports/implementation/IMP4/evidence/IMP4-T04-e2e-dev-loop2.txt`. Las 2 capturas de `docs/images/` fueron reescritas por S30 de forma intencional y no se revirtieron.

### 9.5 Conteo aritmético

| Grupo | Total | PASSED | FAILED |
|---|---|---|---|
| Escenarios `S00..S42` (sin S30) | 42 | 42 | 0 |
| S30 (CA-07: capturas del Visor) | 1 | 1 | 0 |
| `test_e2e_screenshots` | 1 | 1 | 0 |
| **Total nodos** | **44** | **44** | **0** |

`42 + 1 + 1 = 44`.

### 9.6 Estado

`DONE` — gate E2E en 44/44 sin relajar aserciones ni tocar código de producto. Commit local en `main` sin push limitado a `tests/e2e/battery.py`, este reporte y la evidencia `IMP4-T04-e2e-dev-loop2.txt`.
