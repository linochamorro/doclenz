# IMP12-T01 — Cierre del Architect — Picker nativo, export filtrado y edición masiva

- **Bloque:** `P-05-IMP12` · **Tarea:** `IMP12-T01` · **Riesgo:** 3
- **Base:** `e1bfcd3` · **HEAD de tarea:** `aef8a8e` · **Fecha:** `2026-12-05` · **P4 = 0**
- **Dictamen:** **`PASSED`**

## Resultado
- **CA-02 `POST /system/pick-folder`:** solo loopback + auth cookie/CSRF, `DOCLENZ_DISABLE_NATIVE_PICKER`, detección de escritorio, `tkinter.filedialog.askdirectory` en threadpool con `withdraw`/`destroy`; headless/error → `{supported:false,...}` sin 500 ni detalles. Preview `POST /documents/import-folder/preview` con `path_policy`, límites 200/50 MB/512 MB/5 y solo basenames saneados.
- **CA-04 export filtrado:** `document_ids` repetido/coma, dedupe, tope 200, solo confirmados, desconocidos ignorados; conserva anti Formula Injection, 2 hojas y `Fecha de carga` local.
- **CA-05 `POST /receipts/bulk-update`:** `extra="forbid"`, 1..200 ids, solo los 9 campos permitidos, RBAC admin/propietario (`forbidden_ids`/`not_found_ids`), un commit con rollback, `is_manually_edited/updated_by/updated_at`, `Document.title`, resumen y embeddings reindexados.
- **Contratos:** 39 operaciones, 0 drift, guardia 4/4, `operationId` únicos.
- **TDD:** 40 pruebas nuevas (CA-02 21, CA-04 6, CA-05 6, contratos 6, anti-N+1 1); backend **766+766** (+3 skipped); `ruff`/`mypy --strict` 0 (91).

## Loop 1 (inspección directa)
- **Defecto:** `bulk_update_receipts` accedía a `document.receipt` por fila (hasta 3 SELECT/documento; 15 SELECT con 4 ids).
- **Fix:** `selectinload(Document.receipt).selectinload(Receipt.items)` + precarga por lote del chunk resumen; 6 SELECT con 1 y con 4 documentos; guardia RED→GREEN.

## Residuales (`P-05b`, sin `G-10`)
- Diálogo nativo real no ejercitado en headless (validación manual de Lino).
- `L02`: `currency: null` en bulk-update puede producir 500 por NOT NULL; tipar no nulo.
- Verificación PostgreSQL del endpoint en CI.

- Architect: `architect` (OpenCode Harness) · `2026-12-05`
