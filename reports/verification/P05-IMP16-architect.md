# P-05-IMP16 — Cierre del bloque (Architect) y guía de validación para Lino

**Bloque:** `P-05-IMP16` — Login en 2 columnas, duplicados en carga individual, ruta de almacenamiento con «Cambiar» y fix de «Editar en lote».
**Paquete:** `docs/sdd/packages/P-05-IMP16-login-split-single-dupes-storage-picker-bulk-fix.md` · **Tareas:** `IMP16-T01`..`IMP16-T02`.
**Harness:** OpenCode · **Fecha:** `2026-12-09` · **HEAD:** `c85a414` (producto `049a763`) · **P4 = 0**.
**Dictamen:** **`CONFORME / PASSED`** (`CA-01`..`CA-04`).

---

## 1. Resultado por criterio

| CA | Criterio | Veredicto |
|---|---|---|
| `CA-01` | Login dividido en 2 columnas con hero y fallback | **PASSED** |
| `CA-02` | Duplicados también en carga individual (incluida tupla editada) | **PASSED** |
| `CA-03` | Ruta de almacenamiento solo con «Cambiar» + confirmación | **PASSED** (picker nativo real para validación manual) |
| `CA-04` | Fix de «Editar en lote» (sin ids vacíos ni error+éxito) | **PASSED** |

**Gate E2E:** **93/93 PASSED**, 0 `pageerror`, 0 HTTP 5xx.
**Auditor:** final **`READY`**, 0 CRITICAL/HIGH/MEDIUM; `R02` LOW + INFO a `P-05b`.
**Tester independiente:** CA-01..CA-04 PASSED sobre `c85a414`, incluida la re-evaluación con tupla editada.

---

## 2. Cambios entregados

1. **Login profesional:** en escritorio, dos columnas equilibradas con una ilustración hero (y fallback SVG sobrio si falta o falla) y un titular/resumen de valor; a la derecha, la tarjeta «Iniciar sesión» de siempre. En móvil se apila en una columna.
2. **Duplicados al subir un solo archivo:** si el borrador coincide por tipo+serie+correlativo con uno confirmado, el visor muestra «Posible duplicado» con los datos del existente y solo dos decisiones: **Conservar ambos** o **Reemplazar anterior** (según permisos). Guardar queda bloqueado hasta decidir. La detección usa la tupla **que estás editando**, no solo la guardada.
3. **Ruta de almacenamiento segura:** el campo ya no se escribe a mano; se cambia con **Cambiar**, que abre el selector del sistema y pide confirmación mostrando la ruta actual y la nueva (o avisa si el entorno no tiene selector gráfico).
4. **Editar en lote corregido:** el modal conserva los comprobantes seleccionados al aplicar, nunca envía una lista vacía, no muestra error y éxito a la vez y refresca la búsqueda.

---

## 3. Calidad y DoD

- Backend **914+914** (+3 skipped); frontend **634/634**; Gate **93/93**.
- `ruff`, `mypy --strict` (96), `tsc`, `eslint`, `build`, `uv audit`: **0**; contratos 0 drift/guardia 4/4 (42 `operationId`).
- `pnpm audit`: **1 LOW** (`minimatch`, dev) → `P-05b`.
- Higiene **0 (P4 = 0)**; teardown 0 listeners; `temporary/` **intacto**; `IMP/`, `IMP2/` y `docs/images/` intactos; **0 push**.

---

## 4. Guía corta de validación

1. **Login:** cierra sesión y abre `/login`: en escritorio verás dos columnas con la ilustración y el mensaje; reduce a 360 px y debe apilarse sin scroll horizontal. Prueba Claro/Oscuro.
2. **Duplicado individual:** sube un solo comprobante que ya exista. En el visor debe aparecer «Posible duplicado» con solo `Conservar ambos` y `Reemplazar anterior`; `Guardar` está bloqueado hasta elegir. Cambia el correlativo a otro ya existente **sin guardar**: la alerta debe aparecer igualmente. Prueba `Reemplazar anterior` (admin) y verifica que el anterior desaparece y el nuevo queda confirmado.
3. **Ruta de almacenamiento:** en Configuración, intenta escribir en la ruta: no debe permitirlo. Pulsa `Cambiar` en tu equipo local, elige otra carpeta y confirma el diálogo (actual/nueva). En un entorno sin escritorio debe avisar sin habilitar la escritura.
4. **Editar en lote:** en Búsqueda marca 2 resultados, abre `Editar en lote`, marca un campo, aplica y comprueba que solo hay una petición, que no aparece error junto al éxito y que los resultados se refrescan; cierra y reabre limpio.

---

## 5. Pendientes no bloqueantes para `P-05b`

- `R02` LOW: durante el debounce/vuelo de la consulta de duplicados (~200 ms + RTT) `Guardar` sigue habilitado.
- INFO: `DuplicateCheckRequest` sin `extra="forbid"` de nivel superior, `Reintentar` sin estado «comprobando», peso del hero (~616 KB).
- `pnpm audit` LOW `minimatch` (dev); residuales heredados de IMP7–IMP15 y `F05-T05/T06` (`G-11`/`G-12`).

---

## 6. Firma

- Architect: `architect` (OpenCode Harness) · `2026-12-09`
- Datos sintéticos · Sin Docker · Sin LLM reales · `temporary/` intacto · Sin `git push`
