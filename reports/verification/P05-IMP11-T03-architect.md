# P-05-IMP11-T03 — Ajuste de Lino (Architect): importar carpeta solo con «Seleccionar carpeta»

**Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T03` · **Harness:** OpenCode · **Fecha:** `2026-12-05`.
**HEAD:** `9f06ab3` (producto `a2ed6c7`) · **Base:** `54f0834` · **P4 = 0** · **Dictamen:** **`CONFORME / PASSED`**.

---

## 1. Qué cambió

En el diálogo **«Importar carpeta»** (Biblioteca y acceso rápido de Inicio) ahora existe **solo «Seleccionar carpeta»**. Se eliminó «Seleccionar archivos», su input oculto, la nota «Evita la confirmación del navegador» y todos sus textos. Los archivos sueltos se siguen cargando desde su **carga individual (DropZone)**, que no cambió.

Se mantienen: nota de confirmación local de la carpeta, «Incluir subcarpetas (recursivo)» hasta 5 niveles, límites del lote, ruta manual, progreso real y estados normal/carga/éxito/error.

## 2. Verificación

- Tester independiente en vivo: **CA-01..CA-04 PASSED** (diálogo en `/library` e Inicio, carpeta real 3 encontrados/2 importados/1 omitido, cancelación sin peticiones, DropZone intacta, ES/EN, 360 px y Claro/Oscuro sin overflow).
- Gate E2E: **72/72 PASSED**, 0 `pageerror`, 0 HTTP 5xx (dos corridas consecutivas + re-verificación independiente).
- Backend **726+726** (+3 skipped); frontend **497/497**; `ruff`/`mypy --strict`/`tsc`/`eslint`/`build` 0; contratos 0 drift/guardia 4/4; `uv audit` 0; higiene 0; teardown 0; 0 push.
- Auditor: `READY_WITH_CONCERNS`, **0 CRITICAL/HIGH/MEDIUM**.

## 3. Guía corta de revalidación

1. Entra a **Biblioteca** y pulsa **Importar carpeta** (o usa el acceso rápido de Inicio): el diálogo debe mostrar **solo** «Seleccionar carpeta» (sin «Seleccionar archivos»).
2. Selecciona una carpeta con comprobantes: verás «Carpeta: …», el conteo de soportados/ignorados, «Incluir subcarpetas» y los límites. Pulsa **Importar**: debe llevar a Revisión de lote y luego permitir **Guardar lote**.
3. Cancela una segunda apertura del diálogo: no debe enviar nada.
4. Sube archivos sueltos por la **carga individual** de Biblioteca/Inicio: debe seguir funcionando igual.

## 4. Deuda trazada (`P-05b`)

- `pnpm audit` LOW `minimatch` (cadena dev de ESLint; parche ≥11.0.10) — **pendiente**, no riesgo aceptado, sin `G-10`.
- `A02`/`A03` LOW y `A04`–`A08` INFO de `IMP11-T02`, flake de contención SQLite y PostgreSQL en CI.

- Architect: `architect` (OpenCode Harness) · `2026-12-05`
