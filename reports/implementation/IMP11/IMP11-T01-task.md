# IMP11-T01 — Contrato de tarea — Fecha de carga, drag-to-pan y botón único «Guardar»

- **Bloque:** `P-05-IMP11` · **Tarea:** `IMP11-T01` · **Riesgo:** 2
- **Paquete:** `docs/sdd/packages/P-05-IMP11-pan-zoom-single-save-upload-date.md`
- **Base:** `e611c05` · **Fecha:** `2026-12-03` · **Harness:** OpenCode
- **Metodología:** SDD + TDD estricto (RED → GREEN → REFACTOR) en `tests/` permanentes.

## 1. Paso 0 — Acceso operativo real

- Cinco contratos de rol legibles en `.agents/roles/`: `architect.md`, `developer.md`, `designer.md`, `tester.md`, `auditor.md`.
- Seis skills presentes en `.agents/skills/`: `browser-qa`, `impeccable`, `performance-review`, `root-cause-diagnosis`, `security-audit`, `ui-ux-pro-max`.
- Subagentes independientes en sesiones hijas: `Developer` (backend/Excel), `Designer` (frontend UI/UX/a11y/i18n), `Auditor` y `Tester` (T02). Ruta del proyecto solo en el prompt en memoria; en disco siempre `<PROJECT_ROOT>` o rutas relativas.
- Sin `NEEDS_CONTEXT`.

## 2. Alcance

### 2.1 Developer — backend (`backend/`, `tests/` backend)
1. **CA-03 Excel:** añadir la columna **`Fecha de carga`** a `COMPROBANTES_HEADERS` en `backend/app/modules/receipts/export.py`, con valor `document.created_at` formateado `YYYY-MM-DD HH:MM` y ancho adecuado. Cargar `receipt.document` sin N+1 (`selectinload`) y tolerar `created_at` nulo (`—` o celda vacía).
2. **Contratos:** verificar que `DocumentSummaryResponse.created_at` ya está expuesto (está) y que `schema.ts` no requiere regeneración; ejecutar `export-contracts.py --check` (0 drift) y guardia 4/4. Si el valor no estuviera, añadirlo y regenerar.
3. **TDD backend:** pruebas en `tests/unit` o `tests/integration` que fallen antes del cambio (RED real): cabecera y celda de «Fecha de carga» con formato y orden esperado, valor correcto por fila y nulo tolerado.
4. `ruff check .` y `mypy --strict app` en 0; suite backend canónica e invertida.

### 2.2 Designer — frontend (`frontend/`, `tests/frontend/`)
1. **CA-01 drag-to-pan** en `DocumentView.tsx`, pestaña Imagen:
   - Si `zoom > 100`: cursor `grab`, y `grabbing` mientras se arrastra; `pointerdown`/`pointermove`/`pointerup`/`pointercancel` sobre el contenedor actualizan `scrollLeft`/`scrollTop` en sentido del movimiento; `setPointerCapture` y `preventDefault`.
   - `draggable={false}` en la imagen y `user-select: none` mientras se arrastra (sin selección accidental).
   - Si `zoom <= 100`: cursor normal y no se interceptan clics ni se rompe el scroll normal.
   - Mantener intactos `−`/`100 %`/`+`/`Restablecer`, límites 50–300 y reset al cambiar documento/página; 0 overflow global a 1440×900 y 360×800; Claro/Oscuro.
   - A11y: el contenedor no debe convertirse en foco trampa; documentar si se añade `aria-label`/`role` sin romper la semántica actual.
2. **CA-02 botón único «Guardar»** cuando `?from=import-review`:
   - En `ReceiptEditor.tsx` retirar el par «Guardar en el lote» + «Guardar y confirmar» y dejar un único botón primario `Guardar` (ES) / `Save` (EN) que llama `save("draft")` (`keep_draft=true`).
   - En `DocumentView.tsx` el `onSaved` del lote marca `Editado` (`markBatchItemEdited`) y navega a `/import-review`; eliminar la rama de confirmación/`removeBatchDocument` para el flujo de lote (la confirmación pasa a «Guardar lote» en `/import-review`).
   - Sin `?from=import-review`, `Guardar` sigue confirmando como hoy y va a Biblioteca.
   - Conservar badge `Editado`, contador `Editados: N` y botón `Guardar lote` en `ImportReviewView.tsx` (no romper `Guardar lote`).
   - Actualizar `tests/frontend/imp10-t02-*.test.tsx` afectados y añadir pruebas nuevas del botón único.
3. **CA-03 fecha de carga en UI**:
   - Visor: en la cabecera de `DocumentView.tsx`, mostrar `Cargado el YYYY-MM-DD HH:MM` (ES) / `Uploaded on YYYY-MM-DD HH:MM` (EN) usando `detail.created_at`, con `<time dateTime>`; si falta, no renderizar o `—`.
   - Biblioteca: nueva columna **`Fecha de carga`** / `Uploaded` en `LibraryView.tsx`, distinta de la fecha de emisión; valor `document.created_at` formateado; sin overflow a 360 px (usa el patrón responsive existente de `table-scroll`).
   - i18n ES/EN en `frontend/src/shared/i18n/dictionaries.ts` (claves nuevas, sin claves huérfanas).
   - Estilos en el CSS correspondiente; sin gradientes, contraste AA, Claro/Oscuro.
4. **TDD frontend:** pruebas RED→GREEN en `tests/frontend/`: drag actualiza scroll y expone cursor/estado; zoom<=100 no arrastra; botón único guarda con `keep_draft=true`, marca editado y navega a `/import-review`; fecha de carga en visor y columna en Biblioteca (ES/EN).
5. `pnpm typecheck`, `pnpm lint`, `pnpm test` y `pnpm build` en 0.

## 3. Prohibiciones

- No tocar `tests/e2e/` (se actualiza después del handoff), `STATE.md`, `docs/sdd/tasks.md` ni `docs/images/`.
- No borrar `temporary/` (`G-11`), no `git push` (`G-12`), no Docker, no LLM reales, no datos reales, no rutas de host (`P4 = 0`).
- No parchear pruebas para maquillar fallos; causa raíz demostrada antes de cualquier loop 2.

## 4. Entregables

- `reports/implementation/IMP11/IMP11-T01-developer.md` y `reports/implementation/IMP11/IMP11-T01-designer.md`.
- Evidencias `IMP11-T01-*` en `reports/implementation/IMP11/evidence/` con `check-hygiene.py = 0`.

- Architect: `architect` (OpenCode Harness) · `2026-12-03`
