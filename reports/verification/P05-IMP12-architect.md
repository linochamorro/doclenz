# P-05-IMP12 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP12` — Pulido profesional con `impeccable`, selector nativo de carpeta, «Revisar» + aceptar todo el lote, exportación/edición masiva y limpieza de puntuación.
**Paquete:** `docs/sdd/packages/P-05-IMP12-impeccable-ui-bulk-edit-native-picker.md` · **Tareas:** `IMP12-T01`..`IMP12-T03`.
**Harness:** OpenCode · **Fecha:** `2026-12-05` · **HEAD:** `0501fb5` (producto `6e709b9`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-06`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Pulido visual profesional Claro/Oscuro (bordes, contraste, inputs, límites) | **PASSED** |
| `CA-02` | Selector nativo de carpeta sin popup + fallback seguro | **PASSED** |
| `CA-03` | «Revisar», aceptar todo el lote arriba/abajo y regreso visible | **PASSED** |
| `CA-04` | Exportar seleccionados a Excel desde Búsqueda y Biblioteca | **PASSED** |
| `CA-05` | Edición masiva en lote desde Búsqueda | **PASSED** |
| `CA-06` | Quitar «Puntuación» de Búsqueda (score intacto en API/Evals) | **PASSED** |

**Gate E2E:** **77/77 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** `READY_WITH_CONCERNS`, 0 CRITICAL/HIGH/MEDIUM; 3 LOW + 9 INFO diferidos a `P-05b`.
**Tester independiente:** CA-01..CA-06 PASSED con Playwright real y capturas Claro/Oscuro.

---

## 2. Cambios entregados

1. **Pulido visual con `impeccable`:** botones secundarios e inputs con borde nítido y contraste ≥3:1 en Claro y Oscuro (medido: 4.76:1 / 3.59:1 mínimo), foco visible, bloque «Límites del lote» tintado con borde y acento, mejor jerarquía en tablas/tarjetas de todas las vistas. Sin rediseño: se conserva Navy, tipografías y cero gradientes.
2. **Selector nativo de carpeta:** en local con escritorio, «Seleccionar carpeta» abre el diálogo del sistema (sin el aviso de Chrome) y muestra el resumen de DocLenz antes de importar. En headless/CI cae automáticamente al selector del navegador. La ruta completa nunca se muestra en la UI.
3. **Revisión de lote:** «Ver completo» pasa a **«Revisar»**; **«Aceptar y guardar todo el lote»** aparece arriba y abajo (un clic, bloqueado solo por duplicados sin decisión); **«← Volver a Biblioteca»** visible en lote y visor.
4. **Acciones en lote desde Búsqueda:** **Exportar seleccionados a Excel** (solo los marcados) y **Editar en lote** (modal con checkboxes por campo, RBAC, confirmación y refresco).
5. **Sin puntuación visible:** las tarjetas de Búsqueda ya no muestran «Puntuación»; el `score` sigue disponible en la API y en Evals.

---

## 3. Calidad y DoD

- Backend **766+766** (+3 skipped); frontend **539/539**; Gate **77/77**.
- `ruff`, `mypy --strict` (91), `tsc`, `eslint`, `build`: **0**; contratos 0 drift/guardia 4/4 (39 `operationId`); `uv audit` 0.
- `pnpm audit`: **1 LOW** (`minimatch`, solo cadena dev de ESLint) → pendiente de `P-05b`, no aceptado.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/`, `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Visual Claro:** entra a Biblioteca y revisa que «Importar carpeta», «Exportar a Excel», «Cancelar» y la paginación tengan borde visible; en Búsqueda/Configuración/Login, los campos deben verse delimitados. Abre «Importar carpeta» y comprueba el bloque «Límites del lote» con fondo suave y acento lateral.
2. **Selector nativo:** en tu Windows local, pulsa «Seleccionar carpeta»: debe abrirse el diálogo del sistema sin el aviso de Chrome; elige una carpeta y verás «Carpeta: …» con soportados/ignorados antes de importar. (En un entorno sin escritorio, cae al selector del navegador.)
3. **Revisión de lote:** importa una carpeta, entra a Revisión de lote y verifica «Revisar» por fila y «Aceptar y guardar todo el lote» arriba y abajo; confirma todo en un clic. Comprueba «← Volver a Biblioteca» arriba/abajo.
4. **Búsqueda en lote:** busca, marca 2 resultados y usa «Exportar seleccionados a Excel» (el archivo tendrá solo esas 2 filas). Luego «Editar en lote»: marca «Razón social del emisor», escribe un valor y aplica; confirma el conteo y que las tarjetas se actualizan sin perder la búsqueda.
5. **Sin puntuación:** las tarjetas no deben mostrar «Puntuación». Repite 2–4 en modo Oscuro y a 360 px.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `L01` aplicar un campo marcado vacío puede limpiar datos sin confirmación.
- `L02` `currency: null` en bulk-update puede responder 500 (tipar no nulo).
- `L03` segundo «Aplicar» tras éxito puede enviar ids vacíos (422).
- `pnpm audit` LOW `minimatch` (dev); `I01` borde decorativo de paneles <3:1; `I04` variables nuevas fuera de `.env.example`; `I06` claves i18n sin uso.
- Heredados de IMP7–IMP11, `F05-T05`, limpieza de `tests/.tmp` y capturas viejas, `LICENSE` MIT, badge CI y `README.md`, `playwright` a `dev`, `G-11` y `G-12`.

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-05`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
