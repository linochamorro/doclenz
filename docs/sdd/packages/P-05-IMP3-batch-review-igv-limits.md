# Paquete de fase — `P-05-IMP3`: Notificaciones de tope de carga, fix `IGV(18.00)` y página de revisión post-lote

- **Proyecto:** DocLenz (`T2` — Webapp fullstack)
- **Fase / Bloque:** Fase Final — Bloque de Mejora 3 **`P-05-IMP3`** (`IMP3-T01`..`IMP3-T03`)
- **Harness asignado:** `Pi Harness` (único harness activo; 0 paralelismo)
- **Riesgo máximo del bloque:** `2` (sin cambios de esquema de BD ni nuevas dependencias; toca dominio de extracción SUNAT, DTO de respuesta de importación por lote, contratos OpenAPI/TS, Biblioteca y nueva vista de revisión post-lote)
- **Fecha de emisión:** `2026-11-25` · **Solicitado por Lino:** `2026-11-25`
- **Carpeta de reportes del bloque:** `reports/implementation/IMP3/` · **Cierre de bloque:** `reports/verification/P05-IMP3-architect.md`

---

## 1. Objetivo verificable del bloque

Resolver los 3 hallazgos detectados por Lino durante la validación en `/library` y el visor:
1. **Fix `IGV(18.00)` en extractor SUNAT (`backend/app/domain/receipts.py`):** corregir `_amount_from_line()` para ignorar tasas porcentuales entre paréntesis **sin símbolo `%`** (ej. `IGV(18.00): S/ 42.07`, `IGV (18.00)`), evitando capturar `18.00` como monto de IGV y eliminando el falso `TOTAL_MISMATCH`. Aprovechar para atender `OBS-01` (`r"^TOTAL\s+DESCUENTOS\b"` en `_DISCOUNT_LABELS`).
2. **Notificaciones de topes de carga (`DropZone.tsx` e `ImportFolderDialog.tsx`):**
   - En subida individual (*Examinar* o *Arrastrar*): indicar claramente en la tarjeta que solo se carga **1 documento por vez** y, cuando el usuario arrastre **más de 1 archivo**, mostrar una notificación/advertencia visible indicando que solo se procederá a cargar un documento (el primero).
   - En **Importar carpeta**: mostrar visiblemente los límites del lote (**máx. 200 archivos**, **50 MB por archivo**, **512 MB en total por lote**, hasta **5 niveles** si incluye subcarpetas).
3. **Página de revisión al finalizar carga por lote (`RF-02b`):**
   - Enriquecer `FolderImportResponse` con `imported_items[]` (manteniendo los campos existentes por compatibilidad) para exponer `document_id`, `name`, `receipt_type`, `receipt_number` y `validation_warnings`.
   - Al terminar la carga por lote, abrir automáticamente una **página dedicada de revisión de lote** (`/import-review`) listando todos los archivos procesados con su estado al costado:
     - **Cargado correctamente** (sin alertas): muestra **solo botón `Editar`**.
     - **Con alertas de validación / campo por revisar**: muestra qué alerta tiene y botones **`Aceptar`** (autorizar/confirmar el registro en la revisión del lote) y **`Editar`** (ir al visor del documento para corregir campos).
     - **Ilegible / Rechazado / Omitido**: muestra su estado y motivo traducido claramente.
4. **Detenerse al cerrar `IMP3-T03`** para validación de Lino antes de `P-05b` (`F05-T05`, `G-11`, `G-12`).

---

## 2. Alcance y exclusiones

### Incluye (`IMP3-T01`..`IMP3-T03`)
- **Backend:** `backend/app/domain/receipts.py`, `backend/app/modules/ingestion/{schemas,folder_import}.py`, `tests/{unit,integration,e2e}/`.
- **Contratos:** `docs/architecture/openapi-v1.json`, `docs/architecture/contracts-manifest.json`, `frontend/src/shared/api/schema.ts`, `frontend/src/shared/api/v1-planned-types.ts`.
- **Frontend:** `frontend/src/features/library/`, `frontend/src/features/shell/Views.tsx`, `frontend/src/shared/i18n/dictionaries.ts`, `frontend/src/styles.css`, `tests/frontend/`.
- **Evidencia y estado:** `docs/sdd/tasks.md`, `STATE.md`, `reports/implementation/IMP3/`, `reports/verification/P05-IMP3-architect.md`.

### Excluye (PROHIBIDO en `P-05-IMP3`)
- **NO** incluir datos privados ni archivos reales de comprobantes en el repositorio, pruebas ni reportes (100 % datos sintéticos).
- **NO** ejecutar `F05-T05`, **NO** borrar `temporary/` (`G-11`), **NO** hacer `git push` ni crear remoto (`G-12`), **NO** instalar paquetes nuevos (`G-8`), **NO** usar Docker (`G-7`), **NO** llamar APIs LLM reales (`G-5`), **NO** escribir en `%TEMP%`.

---

## 3. Especificación técnica detallada por tarea

### `IMP3-T01` — Backend: Fix `IGV(18.00)` + `OBS-01` + `imported_items` en `FolderImportResponse` (`Riesgo 2`)
1. **Fix `_amount_from_line()` en `backend/app/domain/receipts.py`:**
   - Corregir la limpieza de tasas porcentuales para que elimine tanto `(18%)` / `18%` como `(18.00)` / `(18)` entre paréntesis antes de buscar importes (`re.sub(r"\(\s*\d{1,3}(?:\.\d+)?\s*%?\s*\)|\b\d{1,3}(?:\.\d+)?\s*%", " ", tail, flags=re.I)` o equivalente verificado).
   - Verificar con el caso exacto sintético: `Gravada: S/ 233.73`, `IGV(18.00): S/ 42.07`, `TOTAL A PAGAR: S/ 275.80` → debe extraer `subtotal = 233.73`, `tax_igv = 42.07`, `total_amount = 275.80` y **0 warnings** `TOTAL_MISMATCH`.
   - Atender `OBS-01`: añadir `r"^TOTAL\s+DESCUENTOS\b"` en `_DISCOUNT_LABELS`.
2. **Enriquecer `FolderImportResponse` (`backend/app/modules/ingestion/schemas.py` y `folder_import.py`):**
   - Añadir modelo `FolderImportSuccessItem` con: `document_id: str`, `name: str`, `receipt_type: ReceiptType`, `receipt_number: str | None = None`, `validation_warnings: list[str] = Field(default_factory=list)`.
   - Añadir `imported_items: list[FolderImportSuccessItem] = Field(default_factory=list)` a `FolderImportResponse`, conservando `imported`, `total_found`, `imported_documents`, `skipped` y `failed` intactos.
   - Poblar `imported_items` en `run_folder_import()` con el `receipt_data` ya extraído (sin consultas extra innecesarias).
3. **Pruebas TDD sintéticas (`tests/unit/` y `tests/integration/`):**
   - Pruebas unitarias de `IGV(18.00): S/ 42.07`, `IGV (18.00): 42.07`, `IGV(18%): S/ 42.07`, `TOTAL DESCUENTOS` y `recompute_warnings` sin falso `TOTAL_MISMATCH`.
   - Pruebas de `run_folder_import` / `POST /api/v1/documents/import-folder` verificando que `imported_items` incluye `document_id`, `name`, `receipt_type`, `receipt_number` y `validation_warnings` tanto para comprobantes limpios como para comprobantes con alertas.

### `IMP3-T02` — Contratos OpenAPI/TS + Topes en UI + Página de revisión post-lote (`Riesgo 2`)
1. **Regenerar contratos:** `openapi-v1.json`, `frontend/src/shared/api/schema.ts`, `contracts-manifest.json` (`export-contracts.py --check = 0` y guardia SHA-256 `4/4`). Sincronizar `v1-planned-types.ts` si aplica.
2. **Notificaciones de topes en `DropZone.tsx` (`frontend/src/features/library/components/DropZone.tsx`):**
   - Mostrar claramente en el texto de la tarjeta que solo se sube **1 documento por vez**.
   - En `handleDrop`: si `event.dataTransfer.files.length > 1`, activar una **notificación/advertencia visible** (`role="status"` o `role="alert"`) indicando que se arrastraron varios archivos y **solo se procederá a cargar un documento** (procesando `files[0]`).
3. **Indicador de límites en `ImportFolderDialog.tsx`:**
   - Mostrar de forma visible y clara los topes del lote: **máximo 200 archivos**, **50 MB por archivo**, **512 MB en total por lote** y hasta **5 niveles** de subcarpetas.
4. **Nueva página de revisión post-lote (`/import-review`):**
   - Al completarse `importFolder` (`POST /api/v1/documents/import-folder`), guardar el resultado del lote (en memoria/contexto o `sessionStorage` acotado, para conservar estado si el usuario entra a editar un documento y regresa) y navegar automáticamente a `/import-review` (cerrando el modal).
   - La página muestra:
     - Resumen superior del lote (encontrados, importados, omitidos, fallidos) y botón para volver a Biblioteca (`/library`).
     - Listado/tabla con **cada archivo** del lote y su **estado al costado**:
       - **Importado correctamente** (`validation_warnings.length === 0`): badge/estado positivo (*«Cargado correctamente»*) y **solo botón `Editar`** (enlaza al visor del documento).
       - **Importado con alertas** (`validation_warnings.length > 0`): badge/estado de advertencia mostrando qué campo/alerta requiere revisión (usando `warningTranslationKey`) + botones **`Aceptar`** (marca el ítem como autorizado/aceptado en la revisión del lote) y **`Editar`** (enlaza al visor del documento para editar campos).
       - **Fallido / Omitido** (`failed` / `skipped`): muestra estado y motivo traducido (ej. ilegible `UNREADABLE_RECEIPT`, no-comprobante `NOT_A_RECEIPT`, formato no admitido).
   - Paridad completa ES/EN en `dictionaries.ts`, cero gradientes, WCAG AA Claro/Oscuro.
5. **Pruebas frontend TDD (`tests/frontend/`):** cubrir advertencia multi-archivo en `DropZone`, aviso de límites en `ImportFolderDialog`, navegación a `/import-review` y renderizado/acciones (`Aceptar` + `Editar` en alertas vs solo `Editar` en correctos vs estado en ilegibles/fallidos).

### `IMP3-T03` — Gate E2E Human-Like real + DoD (`Riesgo 2`)
1. **Ampliar Gate E2E Human-Like (`tests/e2e/`, `continue-on-failure`, 0 muletas):**
   - Probar subida de comprobante sintético con `IGV(18.00): S/ 42.07` verificando en el visor que `IGV` muestra `42.07` y **no** aparece alerta `TOTAL_MISMATCH`.
   - Probar en `DropZone` el arrastre de múltiples archivos verificando la advertencia visible de que solo se cargará 1 documento, y verificar en `ImportFolderDialog` la visualización de límites del lote.
   - Probar flujo completo de **Importar carpeta** con carpeta sintética mixta (comprobante limpio + comprobante con alerta de validación + archivo ilegible) → apertura automática de `/import-review` → verificar que el limpio solo tiene `Editar`, el de alerta tiene `Aceptar` y `Editar` (probar ambos), y el ilegible muestra su estado/motivo.
2. **DoD completo y parada obligatoria:**
   - Backend en orden canónico e invertido (`0 failed`), frontend (`0 failed`), E2E (`0 failed`), `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `export-contracts.py --check`, guardia SHA-256, `uv audit`, `pnpm audit`, `check-hygiene.py = 0 (P4 = 0)` tras cada escritura de evidencia, y teardown (`0` listeners en 8000/5173, `0` archivos en `%TEMP%`).
   - Entregar `reports/verification/P05-IMP3-architect.md`, actualizar `docs/sdd/tasks.md` y `STATE.md`, commit local sin push y **detenerse** para validación de Lino antes de `P-05b`.

---

## 4. Criterios de aceptación verificables (`CA-01`..`CA-07`)

| ID | Criterio verificable | Verifica | Evidencia |
|---|---|---|---|
| `CA-01` | Fix `IGV(18.00): S/ 42.07` + `OBS-01` (`TOTAL DESCUENTOS`) en `receipts.py` sin falso `TOTAL_MISMATCH` (≥ 6 pruebas) | Tester | `reports/implementation/IMP3/IMP3-T01-tester.md` |
| `CA-02` | `FolderImportResponse.imported_items` devuelve `document_id`, `name`, `receipt_type`, `receipt_number` y `validation_warnings` manteniendo compatibilidad + suite backend en ambos órdenes `0 failed` (≥ 4 pruebas nuevas) | Tester | `reports/implementation/IMP3/IMP3-T01-tester.md` |
| `CA-03` | Contratos OpenAPI/TS regenerados sin drift (`export-contracts.py --check = 0`) y guardia SHA-256 `4/4` | Tester | `reports/implementation/IMP3/IMP3-T02-tester.md` |
| `CA-04` | `DropZone` muestra tope de 1 documento y advertencia explícita al arrastrar múltiples archivos; `ImportFolderDialog` muestra límites del lote (`200` archivos, `50 MB`, `512 MB`, `5` niveles) (≥ 5 pruebas frontend) | Tester | `reports/implementation/IMP3/IMP3-T02-tester.md` |
| `CA-05` | Página `/import-review` se abre al finalizar lote y muestra por cada archivo su estado: solo `Editar` en correctos, `Aceptar` + `Editar` en documentos con alertas, y motivo claro en ilegibles/fallidos; paridad ES/EN y WCAG AA (≥ 6 pruebas frontend + suite frontend `0 failed`) | Tester | `reports/implementation/IMP3/IMP3-T02-tester.md` |
| `CA-06` | Gate E2E Human-Like real (`continue-on-failure`, 0 muletas) cubriendo `IGV(18.00)`, advertencia multi-archivo, límites de lote y página `/import-review` (todos los previos + ≥ 3 escenarios nuevos, 100 % `PASSED`) | Tester | `reports/implementation/IMP3/IMP3-T03-tester.md` |
| `CA-07` | `ruff`, `mypy --strict`, `tsc`, `eslint`, `pnpm build`, `uv audit`, `pnpm audit`, `check-hygiene.py = 0` (`P4 = 0`), teardown `0`, `temporary/` intacto (`G-11`), `0` push (`G-12`) | Tester / Architect | `reports/verification/P05-IMP3-architect.md` |

---

## 5. Reglas de verificación aritmética, higiene continua y commits
1. En todo criterio `≥ N`, el Tester verifica aritmética real por **re-collect y reejecución** (`archivo::test`, sin duplicar conteos).
2. Normalizar rutas del host a `<PROJECT_ROOT>` y `<VENV>` en todo volcado o stack trace en `evidence/`.
3. Ejecutar `uv run --project backend python tools/scripts/check-hygiene.py` (`0 findings`) tras cada escritura de reporte o evidencia.
4. Regla **«sin reportes, no hay commit»**: commit local en `main` al cerrar cada tarea, **sin `git push`**.
