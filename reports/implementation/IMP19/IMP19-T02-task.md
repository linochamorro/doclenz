# IMP19-T02 — Frontend + UX (`P-05-IMP19`)

- **Paquete:** `docs/sdd/packages/P-05-IMP19-login-copy-progress-dates-sort-backups.md`
- **Riesgo:** 2 · **Base:** `fb4eb68` · **Fecha:** `2026-12-12`
- **Actor:** Designer · **Ámbito exclusivo:** `frontend/`, `tests/frontend/`, `docs/architecture/04-api-and-component-contract.md`.

## Criterios a cargo

### `CA-01` — Login sin «SUNAT»
- `dictionaries.ts`: ES `auth.hero.eyebrow = "COMPROBANTES · BOLETAS Y FACTURAS"`; EN `"RECEIPTS · INVOICES & SALES RECEIPTS"`. `/login` en 1 pantalla (1366×768, 1440×900, 0 scroll) y 360 px sin overflow; ES/EN.

### `CA-02` — Progreso real al importar carpeta
- `endpoints.ts`: `importFolderStream()` → `/api/v1/documents/import-folder/stream`.
- Helper de streaming en `shared/api/client.ts` (fetch + `ReadableStream` + `TextDecoder`, `credentials:"include"`, 401 → `notifyUnauthorized`, NDJSON por líneas) que exponga progreso y `complete`; devuelve señal de “no soportado” si no hay `body.getReader()` o el `Content-Type` no es NDJSON.
- `importWorkflow.ts` → `importManual` consume el stream y actualiza `setImportState({kind:"loading", progress})` archivo por archivo (`0 % → … → 100 %`), fija el 100 % con `flushSync` + `nextPaintFrame()` antes de guardar en `sessionStorage` y navegar a `/import-review`; invalida vistas (`documents`, `receiptsSummary`, `searchAll`, `quota`) como `useImportFolder`. Fallback limpio a `import-folder` si el entorno no devuelve stream.
- Modal sin scroll vertical en 1366×768/1440×900 con barra determinada y texto `Importando archivo X de N (P %) — nombre`.

### `CA-03` — Fechas `DD-MM-AAAA`
- Nuevo `shared/ui/dates.ts`: `formatDateDMY`, `parseDateDMYToISO` (calendario estricto; rechaza `30-02-2026`, `32-01-2026`, ISO y texto), y `formatUploadedAt` pasa a `DD-MM-AAAA HH:MM`.
- Visor (`ReceiptEditor.tsx`): lectura y edición de `Fecha de emisión`/`Vencimiento` en `DD-MM-AAAA`, placeholder completo sin corte, validación con mensaje ES/EN (`Usa el formato DD-MM-AAAA` / `Use DD-MM-YYYY format`) y conversión a ISO antes de `PATCH` (vacío → `null`). `DocumentView.tsx` «Cargado el …» hereda `DD-MM-AAAA HH:MM`.
- Biblioteca, Inicio, Revisión de lote, Búsqueda (`ResultCard`, `SelectionQueue`), Evals y Respaldos muestran el nuevo formato. `SearchFilters` mantiene `<input type="date">` ISO.
- BD/API/query params siguen en ISO (no tocar contratos).

### `CA-05` — Selector de respaldo con fecha/hora
- `SystemTab.tsx`: cada `<option>` de `settings-restore-backup` muestra `{filename} · {DD-MM-AAAA HH:MM} · {tamaño}` para respaldos diarios y UUID.

## Verificación exigida
- TDD RED→GREEN en `tests/frontend/`; actualizar aserciones existentes que esperaban ISO visible (p. ej. `imp15-t02-designer`, `imp2-t02-clean-viewer`, `imp11-t01-upload-date`, `imp3-receipts-ui`).
- `pnpm typecheck`, `pnpm lint`, `pnpm build`, `pnpm test` en verde; higiene 0; capturas Claro/Oscuro 1366×768/1440×900/360 px con `impeccable`; `temporary/` intacto; sin push.
- Reporte `reports/implementation/IMP19/IMP19-T02-designer.md` + evidencias.
