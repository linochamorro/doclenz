# IMP19-T02 — Designer: Login sin «SUNAT», progreso real y fechas `DD-MM-AAAA`

- **Bloque:** `P-05-IMP19` · **Tarea:** `IMP19-T02` · **Riesgo:** 2
- **Base:** `fb4eb68` · **Fecha:** `2026-12-12` · **Rol:** Designer
- **Skill:** `.agents/skills/impeccable/` · **P4 = 0** · **Sin commit ni push**
- **G-11:** `temporary/` no fue leído, tocado ni borrado. Sin datos reales: todas las capturas usan una BD y PDF sintéticos en `tests/.tmp/IMP19-T02` (retirada al terminar).

## 1. Estado

**CONFORME (implementación y verificación de tarea)** para `CA-01`, `CA-02`, `CA-03` y `CA-05` en el ámbito `frontend/`, `tests/frontend/` y `docs/architecture/04-api-and-component-contract.md`. Pendiente la verificación independiente de `IMP19-T03` (Tester/Auditor), incluida la actualización del arnés E2E (§10).

## 2. Archivos modificados

| Archivo | Cambio |
|---|---|
| `frontend/src/shared/ui/dates.ts` (nuevo) | `formatDateDMY`, `parseDateDMYToISO` con calendario estricto. |
| `frontend/src/shared/ui/timestamp.ts` | `formatUploadedAt` pasa a `DD-MM-AAAA HH:MM`. |
| `frontend/src/shared/i18n/dictionaries.ts` | Eyebrow sin «SUNAT», placeholder `DD-MM-AAAA`, mensaje de fecha y texto vivo del progreso (ES/EN). |
| `frontend/src/shared/api/client.ts` | `requestNdjsonStream` (fetch + `getReader` + `TextDecoder`, 401, NDJSON por líneas, señal `unsupported`). |
| `frontend/src/shared/api/endpoints.ts` | `importFolderStream()`. |
| `frontend/src/shared/api/hooks.ts` | `useImportFolder` consume el stream con `onProgress`, `complete` y `error`; fallback compatible; misma invalidación. |
| `frontend/src/features/library/importWorkflow.ts` | `importManual` propaga progreso archivo por archivo y fija el 100 % con `flushSync` + `nextPaintFrame()` antes de `sessionStorage` + navegar. |
| `frontend/src/features/viewer/ReceiptEditor.tsx` | Fechas de emisión/vencimiento en `DD-MM-AAAA` (lectura y edición), validación y conversión a ISO en el PATCH. |
| `frontend/src/features/viewer/DocumentView.tsx` | Sin cambio de JSX: hereda `formatUploadedAt` → «Cargado el DD-MM-AAAA HH:MM». |
| `frontend/src/features/library/LibraryView.tsx` | Emisión y carga con el nuevo formato. |
| `frontend/src/features/library/ImportReviewView.tsx` | Fecha de emisión y detalle de duplicado en `DD-MM-AAAA`. |
| `frontend/src/features/home/HomeView.tsx` | Recientes en `DD-MM-AAAA`. |
| `frontend/src/features/search/components/ResultCard.tsx` | Fecha de emisión `DD-MM-AAAA`. |
| `frontend/src/features/search/components/SelectionQueue.tsx` | Fecha de emisión `DD-MM-AAAA`. |
| `frontend/src/features/settings/components/SystemTab.tsx` | `<option>` de respaldo con `archivo · DD-MM-AAAA HH:MM · tamaño`. |
| `docs/architecture/04-api-and-component-contract.md` | Nueva §21 con los contratos de UI de `IMP19-T02`. |
| `tests/frontend/imp19-t02-designer.test.tsx` (nuevo) | 13 pruebas (CA-01, CA-03, CA-05). |
| `tests/frontend/imp19-t02-import-stream.test.tsx` (nuevo) | 9 pruebas (helper NDJSON, `useImportFolder`, modal). |
| `tests/frontend/imp19-t02-import-progress.test.tsx` (nuevo) | 3 pruebas (progreso intermedio, 100 %, error). |
| `tests/frontend/{f05-t00-import-folder, imp-t02-auth-ux, imp-t03-receipts-ui, imp11-t01-upload-date, imp13-t02-paseb, imp14-t02-designer, imp15-t02-designer, imp16-t01-single-duplicates, imp17-t02-login, imp2-t02-clean-viewer, imp6-t02-ui, imp7-t02-ui, imp8-t01-workflow}` | Aserciones actualizadas al formato real (`DD-MM-AAAA`, copy de progreso) sin debilitarlas. |

`EvalsView.tsx` no requirió JSX: usa `formatUploadedAt` y hereda el nuevo contrato. `SearchFilters.tsx` conserva `<input type="date">` ISO. `receiptModel.ts` no cambia: la conversión vive en el editor antes del PATCH.

## 3. CA-01 — Login sin «SUNAT»

- `auth.hero.eyebrow` ES `COMPROBANTES · BOLETAS Y FACTURAS`; EN `RECEIPTS · INVOICES & SALES RECEIPTS`.
- Verificado en navegador real: `hasSunat = false` y 0 scroll vertical a 1440×900 y 1366×768 (Claro y Oscuro, ES; también EN a 1440×900). A 360×800 no hay overflow horizontal (`scrollWidth == clientWidth == 360`); el scroll vertical móvil es normal.

| Viewport / tema | scrollHeight − clientHeight | scrollWidth − clientWidth | ¿«SUNAT»? |
|---|---|---|---|
| 1440×900 Claro | 0 | 0 | No |
| 1440×900 Oscuro | 0 | 0 | No |
| 1366×768 Claro | 0 | 0 | No |
| 1366×768 Oscuro | 0 | 0 | No |
| 360×800 Claro | 62 (móvil) | 0 | No |
| 360×800 Oscuro | 62 (móvil) | 0 | No |
| 1440×900 EN Claro/Oscuro | 0 | 0 | No |

## 4. CA-02 — Progreso real al importar carpeta

### Implementación
- `requestNdjsonStream(path, { method, body, onMessage, signal })`: `credentials: "include"`, `Content-Type: application/json`, `401 → notifyUnauthorized`, `4xx/5xx` como `ApiError`, `TextDecoder` con buffer por `\n`.
- Devuelve `"unsupported"` sin lanzar si no hay `body.getReader()`, el `Content-Type` no es `application/x-ndjson` o la petición no llegó a abrirse. `useImportFolder` repite el mismo cuerpo en `import-folder`; un fallo a mitad de lectura **no** hace fallback (evita duplicados).
- `useImportFolder({ …, onProgress })` traduce `progress`/`complete`/`error`; `onSuccess` conserva la invalidación de `documents`, `receiptsSummary`, `searchAll` y `quota`.
- `importManual` actualiza `BatchProgress` archivo por archivo y fija el 100 % con `flushSync` + `nextPaintFrame()` antes de escribir `doclenz.importReviewBatch` y navegar a `/import-review`.
- Modal: `<progress value={processed} max={total}>` y texto vivo `Importando archivo X de N (P %) — nombre` (`library.importFolder.progress.live`), cierre `Lote procesado al 100 % (N archivos).`

### Evidencia real en navegador (NDJSON de 20 archivos sintéticos)
`Importando archivo 6 de 20 (25 %) — boleta-sintetica-06.pdf`, `value=5`, `max=20`; diálogo sin scroll vertical en 1440×900 y 1366×768 (`dialogVerticalScroll = false`) y sin overflow horizontal en 360.

## 5. CA-03 — Fechas `DD-MM-AAAA`

- `formatDateDMY("2026-10-20") = "20-10-2026"`; vacío/inválido → `null`; acepta el inicio de un instante ISO y valida calendario real.
- `parseDateDMYToISO("20-10-2026") = "2026-10-20"`; vacío → `""`; `30-02-2026`, `32-01-2026`, `29-02-2026`, ISO `2026-10-20`, `20/10/2026`, `1-2-2026` y texto → `null`.
- `formatUploadedAt` → `DD-MM-AAAA HH:MM` (`04-12-2026 00:13` en `America/Lima`); `<time dateTime>` conserva la ISO.
- Visor: lectura y edición en `DD-MM-AAAA`, `inputMode="numeric"`, placeholder completo (`.receipt-date-input` 12 ch), mensaje `Usa el formato DD-MM-AAAA.` / `Use DD-MM-YYYY format.`; el PATCH envía ISO y vacío → `null`. Evidencia medida: edición `01-12-2026` / `31-12-2026`, placeholder `DD-MM-AAAA`.
- Biblioteca: `10-12-2026` y `11-12-2026 04:20`; Inicio, Revisión de lote (fila y duplicado), Búsqueda, Evals y respaldos con el mismo formato.
- BD/API/OpenAPI y `date_from`/`date_to` no cambian. `BulkEditDialog` no edita fechas.

## 6. CA-05 — Selector de respaldo con fecha y hora

Cada opción: `{filename} · {DD-MM-AAAA HH:MM} · {tamaño}`; el `value` sigue siendo el `filename`.

| Caso | Texto medido |
|---|---|
| Diario (ES, 1440) | `doclenz-backup-20261212-01.zip · 12-12-2026 10:05 · 143 B` |
| UUID legado (ES, 360) | `doclenz-backup-0123456789abcdef0123456789abcdef.zip · 01-12-2026 03:05 · 143 B` |

Sin overflow horizontal a 360 (`scrollWidth == clientWidth == 360`).

## 7. TDD RED → GREEN

- **RED real:** `imp19-t02-designer` no resolvía `shared/ui/dates` y `imp19-t02-import-stream` fallaba 7/9 (`endpoints.importFolderStream is not a function`, helper inexistente, copy antiguo). Evidencia: `IMP19-T02-red.txt`.
- **GREEN:** 3 archivos nuevos × 25 pruebas (`13 + 9 + 3`) en verde. Evidencia: `IMP19-T02-green.txt`.
- **Suite completa:** **87 archivos / 709 pruebas passed** (base 684 + 25 nuevas). Evidencia: `IMP19-T02-suite.txt`.
- No se debilitó ninguna aserción: se cambió el valor esperado al formato/copy real y se añadieron comprobaciones (progreso intermedio, 100 % antes de navegar, fallback, ISO en PATCH, filtros ISO intactos).

## 8. Verificación estática

| Comando | Resultado |
|---|---|
| `pnpm typecheck` | 0 errores |
| `pnpm lint` | 0 errores |
| `pnpm build` | OK (solo warning preexistente de chunk > 500 kB) |
| `pnpm test` | 709/709 |
| `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** |

Evidencias: `IMP19-T02-quality.txt`, `IMP19-T02-suite.txt`, `IMP19-T02-hygiene.txt`.

## 9. Evidencia visual (`impeccable`, procedimiento manual)

- **Engine:** `0.1.5` no disponible (`engine-probe` → «Configura IMPECCABLE_BIN…»). Se aplicó el procedimiento manual (`audit` + `polish` + `harden`) sobre la fuente visual aprobada (Dirección A · Mesa de trabajo Navy, tokens semánticos, cero gradientes).
- **Entorno:** Uvicorn + Vite reales, BD SQLite y PDF/PNG sintéticos en `tests/.tmp/IMP19-T02` (retirados), `DOCLENZ_IMPORT_ALLOWED_ROOTS` acotado a la carpeta sintética. Sin datos de Lino.
- **Capturas (18):** Login ES/EN × 1440×900/1366×768/360×800 × Claro/Oscuro; Biblioteca, Visor lectura/edición y Recuperación (sección) en 1440×900 Claro y 360×800 Oscuro; modal importando (25 %) en 1440×900 Claro, 1366×768 Oscuro y 360×800 Claro.
- **Mediciones:** `IMP19-T02-measurements.json` (0 scroll vertical de Login en escritorio, 0 overflow horizontal global, textos de fecha/progreso/opciones y ausencia de «SUNAT»).
- **Limitación:** en 360 px el `<select>` nativo recorta visualmente el nombre largo (comportamiento del control); el texto completo de la opción y el resumen `Seleccionado` están en el DOM (`selectedText` medido). El modal con la ruta manual desplegada sí requiere scroll vertical a 360×800 (no exigido; en 1366×768 y 1440×900 no hay scroll).

## 10. Handoff a `IMP19-T03` (fuera de mi ámbito)

- `tests/e2e/battery.py` **debe actualizarse** por Tester/Architect (no toqué `tests/e2e/`):
  - línea ~3527: regex `^Procesando \d+ de 3 \(\d+ %\)` → `^Importando archivo \d+ de 3 \(\d+ %\) — .+`.
  - escenario IMP15 CA-02 (~8330–8380): placeholder/valores `AAAA-MM-DD`/`2026-05-22` → `DD-MM-AAAA`/`22-05-2026` y verificar el PATCH ISO.
- Añadir escenarios E2E de CA-01 (eyebrow sin «SUNAT»), CA-02 (barra intermedia real y 100 % antes de `/import-review`) y CA-05 (texto de opción con fecha/hora).
- Reprogramar/actualizar capturas existentes que mostraban el progreso «Procesando …».
- Normalización de higiene: se ajustó una línea de `reports/implementation/IMP19/IMP19-T02-task.md` para que la ruta del endpoint lleve el prefijo completo `/api/v1` y el escáner P4 no interprete el segmento relativo como ruta del host.

## 11. Riesgos y residuales

| ID | Severidad | Descripción | Estado |
|---|---|---|---|
| `R01` | MEDIA (handoff) | El arnés E2E aún espera el copy/fechas antiguos; fallará hasta que `IMP19-T03` lo actualice. | Diferido a Tester/Architect |
| `R02` | BAJA | En 360 px el `<select>` nativo recorta el nombre del respaldo; el `<option>` completo y el resumen accesible conservan el texto. | Aceptado para `P-05b` si Lino lo considera |
| `R03` | INFO | El modal a 360×800 con la ruta manual desplegada hace scroll vertical interno; en 1366×768/1440×900 no hay scroll (criterio cumplido). | Sin acción |
| `R04` | INFO | Durante pruebas de captura, dos importaciones simultáneas provocaron un `database is locked` transitorio en la BD **sintética**; la captura final secuencial no lo reprodujo. No afecta a producto ni a la suite. | Sin acción |
