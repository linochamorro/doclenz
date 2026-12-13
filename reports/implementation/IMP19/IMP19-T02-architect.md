# IMP19-T02 — Cierre del Architect — Frontend: Login, progreso, fechas y respaldo

- **Bloque:** `P-05-IMP19` · **Tarea:** `IMP19-T02` · **Riesgo:** 2
- **Base:** `fb4eb68` · **Commit:** `a612f86` · **Fecha:** `2026-12-12` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **`CA-01`:** `auth.hero.eyebrow` ES `COMPROBANTES · BOLETAS Y FACTURAS` y EN `RECEIPTS · INVOICES & SALES RECEIPTS`; `/login` sin «SUNAT», una pantalla en 1366×768/1440×900 y sin overflow en 360.
- **`CA-02`:** `requestNdjsonStream` consume `import-folder/stream` con `fetch` + `ReadableStream` + `TextDecoder`; `useImportFolder` traduce `progress`/`complete`/`error`, invalida vistas y `importManual` avanza archivo por archivo hasta fijar el 100 % con `flushSync` + `nextPaintFrame()` antes de `/import-review`. Fallback limpio al endpoint legado cuando el entorno no expone stream; un fallo a mitad de lectura no reintenta.
- **`CA-03`:** `dates.ts` centraliza `formatDateDMY`/`parseDateDMYToISO` (calendario estricto) y `formatUploadedAt` pasa a `DD-MM-AAAA HH:MM`. Visor lectura/edición en DMY con placeholder completo y PATCH en ISO; Biblioteca, Inicio, Revisión de lote, Búsqueda, Evals y Respaldos alineados; filtros de fecha y API siguen ISO.
- **`CA-05`:** cada opción de `settings-restore-backup` muestra `filename · DD-MM-AAAA HH:MM · tamaño` para respaldos diarios y UUID.
- **TDD:** RED real → GREEN; 25 pruebas nuevas y actualización de 13 suites al formato real.
- **Calidad:** frontend **709/709** (87 archivos); `tsc`/`eslint`/`build` 0; capturas Claro/Oscuro 1366×768/1440×900/360; higiene 0.

## Residuales (`P-05b`, sin `G-10`)
- `L01` LOW: si un proxy reescribe como no-NDJSON un `200` ya procesado, el fallback podría reimportar borradores; documentado en §21 y diferido.
- `R02` BAJA: en 360 el `<select>` nativo recorta el texto visible, pero la opción y el valor completo conservan fecha/hora/tamaño.
- `R03` INFO: el modal con «Ruta manual» desplegada hace scroll interno a 360×800 (no exigido; escritorio sin scroll).

- Architect: `architect` (OpenCode Harness) · `2026-12-12`
