# P-05-IMP17 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP17` — Login en una pantalla, modal ancho, visor sticky, «Aplicar» oculto tras éxito, «Ver todos» y fix del filtro de fechas.
**Paquete:** `docs/sdd/packages/P-05-IMP17-ux-polish-sticky-viewer-view-all-date-filter.md` · **Tareas:** `IMP17-T01`..`IMP17-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-11` · **HEAD:** `3d3b2f6` (producto `0a698dc`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-07`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Login completo en una pantalla, centrado | **PASSED** |
| `CA-02` | Copy breve y natural del Login | **PASSED** |
| `CA-03` | Modal «Importar carpeta» más ancho | **PASSED** |
| `CA-04` | Imagen del Visor fija (sticky) en escritorio | **PASSED** |
| `CA-05` | «Aplicar» oculto tras éxito en lote | **PASSED** |
| `CA-06` | «Ver todos» (hasta 1000) con scroll y acciones | **PASSED** |
| `CA-07` | Filtro de fechas con `COALESCE` y sync `document_date` | **PASSED** |

**Gate E2E:** **99/99 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** **0 CRITICAL/HIGH/MEDIUM**; `M01`/`M01-R` y `L02`/`L04` cerrados; `L01`/`L03` a `P-05b`.
**Tester independiente:** CA-01..CA-07 PASSED sobre `3d3b2f6`, incluidos 1000 ids reales.

---

## 2. Cambios entregados

1. **Login en una pantalla:** las dos columnas quedan centradas y todo cabe sin scroll vertical en 1440×900 y 1366×768; el hero se acota y en móvil se apila en una columna. El mensaje es más breve: «Organiza tus boletas y facturas en segundos.» con un subtítulo natural (sin «buscables»).
2. **Modal de carpeta más ancho:** aprovecha el espacio (680 px) y muestra límites, resumen y botones sin scroll innecesario; sigue funcionando a 360 px.
3. **Imagen fija en el Visor:** en escritorio, la imagen (con zoom y arrastre) permanece visible mientras haces scroll por los datos de la derecha; en móvil no se fija.
4. **Editar en lote:** tras guardar con éxito desaparece «Aplicar a seleccionados» y solo queda el resumen con **Cerrar**.
5. **«Ver todos»:** en Biblioteca (`10/25/50/Todos`) y Búsqueda (`20/50/Todos`) puedes cargar hasta 1000 registros con scroll, seleccionarlos y exportarlos/editarlos/borrarlos en lote. El export seleccionado usa **POST** para soportar selecciones grandes.
6. **Fechas correctas:** la búsqueda usa siempre la fecha de emisión del comprobante (o la del documento si falta) y al editar/re-extraer se sincroniza la fecha del documento.

---

## 3. Calidad y DoD

- Backend **945+945** (+3 skipped); frontend **670/670**; Gate **99/99**.
- `ruff`, `mypy --strict` (92), `tsc`, `eslint`, `build`, `uv audit`: **0**; contratos 0 drift/guardia 4/4 (43 `operationId`).
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto**; `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Login:** abre `/login` en 1440×900 y 1366×768: todo debe verse sin scroll vertical, con el mensaje nuevo; prueba 360 px y Oscuro.
2. **Modal carpeta:** pulsa «Importar carpeta»: debe verse amplio, con límites, resumen y botones sin scroll.
3. **Visor:** abre un comprobante y baja por los datos de la derecha; la imagen debe quedarse fija y seguir permitiendo zoom y arrastre. En móvil no debe quedar fija.
4. **Ver todos:** en Biblioteca elige «Todos» y en Búsqueda «Todos»; verás hasta 1000 con scroll. Marca muchos, exporta (un solo archivo), edita o elimina en lote; comprueba que ya no falla por encima de 200.
5. **Fechas:** busca con texto + rango de fechas un comprobante cuya fecha de emisión esté en el rango (aunque su fecha de documento estuviera vacía/desfasada); debe aparecer. Edita la fecha y vuelve a buscar.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `L01` LOW: `/query` aún usa `documents.document_date` (sin UI desde IMP14; Evals usan `run_search`).
- `L03` LOW: posible N+1 en `/documents` a 1000; benchmark y `selectinload` pendientes.
- INFO: sticky con offset `calc(64px + 1rem)` justificado por el topbar; Login 360 conserva scroll vertical de apilado (permitido).
- `pnpm audit` LOW `minimatch` (dev); residuales heredados de IMP7–IMP16 y `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-11`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
