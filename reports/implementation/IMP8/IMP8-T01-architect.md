# IMP8-T01 — Cierre del Architect — Accesos rápidos, progreso vivo, campos completos y modal de carpeta

- **Bloque:** `P-05-IMP8` · **Tarea:** `IMP8-T01` · **Riesgo:** 2
- **HEAD:** `6a9ce3f` (+ loop LOW `7cd333a`) · **Base:** `b2b566c` · **Fecha:** `2026-12-02` · **P4 = 0**
- **Dictamen:** **`PASSED`** (`CA-01`..`CA-04`, 100 % frontend)

## Resultado
- **Workflows compartidos:** `useReceiptUpload` (validación, fases 0–35 / 35–92 / 100, `flushSync` + frame, visor/`unreadable-review`) y `useFolderImportWorkflow` (modal, manual, secuencial, `sessionStorage`, `/import-review`); `LibraryView` e `HomeView` los reutilizan sin duplicar lógica.
- **CA-01:** `Subir comprobante` abre el selector nativo en el mismo clic y sube con progreso; `Importar carpeta` abre el modal desde Inicio; `Buscar` navega a `/search?focus=query` y enfoca `#search-query`. Acciones serializadas (una deshabilita la otra mientras hay carga).
- **CA-02:** medidor único (`UploadProgressMeter`) sin texto duplicado, `<progress aria-label aria-valuenow/min/max>`, fases con nombre saneado y porcentaje, pulso plano en OCR y 100 % antes de navegar; temporizador protegido ante desmontaje.
- **CA-03:** emisor (RUC compacto, razón `twoThirds`, dirección full multilínea), cliente (tipo/número en fila, nombre/dirección full) y descripción de ítem amplia; edición con `textarea rows=2` y lectura `pre-wrap`.
- **CA-04:** modal exclusivo de carpeta; retirados «Seleccionar archivos», su input y textos; conservados nota, recursivo, resumen, progreso y ruta manual.
- **Pruebas:** 404/404 frontend (50 archivos), `typecheck`/`lint`/`build` 0; E2E **64/64** (S56–S62) con 0 `pageerror` y 0 HTTP 5xx; higiene 0.

## Correcciones del loop LOW
- Nombre saneado también en la fase OCR (`A01`), ticker sin arranque tras desmontaje (`A02`), acciones de Inicio serializadas (`A03`) y nombre accesible de la barra (`I01`).

## Residuales (diferidos a `P-05b`, sin `G-10`)
- `A04` fast path si el OCR responde antes del primer tick de 220 ms (nunca marca 100 antes de la respuesta).
- `A05` flake preexistente de `imp-t02-auth-ux`; `A06` instrumentación del arnés; `I02`–`I07` de deuda/documentación.
- Rama pura `"files"` de `summarizeBatchSelection` sin camino de UI (limpieza en `P-05b`).

- Architect: `architect` (OpenCode Harness) · `2026-12-02`
