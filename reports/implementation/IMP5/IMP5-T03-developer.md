# IMP5-T03 — Developer (fase 1): lote `as_draft`, recarga real, errores, filtros, i18n y tipos

- **Bloque:** `P-05-IMP5` · **Tarea:** `IMP5-T03` · **Riesgo:** `2`
- **Rol:** `Developer` (sesión hija independiente, OpenCode Harness)
- **Base:** `HEAD ddbca6b` · **Fecha:** `2026-12-01`
- **Estado:** `DONE` — fase 1 completa (`A03`, `A04`, `M08`, `B01`, `B02`, `B06`, `M07`, `D08`, `U05`, tipos `chunks`), suite frontend `0 failed`, `tsc`/`eslint` en `0` y `P4 = 0`.
- **Datos:** 100 % sintéticos · Sin Docker · Sin LLM reales · Sin dependencias nuevas · Sin `git push` · Sin `pnpm build` (fase 2) · `temporary/` intacto.

---

## 1. Causa raíz y resolución

| Defecto | Causa verificada | Resolución |
|---|---|---|
| `A03` lote visible antes de guardar | `LibraryView.handleImport` no enviaba `as_draft`; el backend creaba `confirmed` | Se envía `as_draft: true`; el backend crea `draft` y el listado (que solo expone `confirmed`) no los muestra hasta `confirm-batch` |
| `A04` «Volver a cargar» borraba y descartaba | La rama `ok/warnings` ignoraba el `File` y ejecutaba `deleteDocument` sin subir nada | Toda recarga sube el archivo (`review_status: "draft"`), sustituye la fila y solo después intenta borrar el documento anterior |
| `M08` errores silenciosos | `catch {}` en guardar lote y borrado optimista sin rollback | `try/catch` explícitos: rollback de fila+contadores al fallar eliminar, aviso visible al fallar guardar y al fallar la limpieza del anterior |
| `B01` omitidos contados como fallidos | El resumen sumaba `skipped + failed` en una sola línea | Contadores separados «Omitidos» y «Fallidos» (más «Con alertas») |
| `B02` progreso fijo en 0 | `<progress value={0} aria-valuenow={0}>` aunque el avance real es desconocido | Barra indeterminada (sin `value`/`aria-valuenow`) con `aria-valuetext` y etapa textual |
| `B06` fugas de `ObjectURL` | Las miniaturas se cacheaban sin revocar nunca | Revocación al desmontar, al reemplazar el documento y al eliminar/descartar filas |
| `M07` filtro en cliente | `visibleRows = rows.filter(...)` solo sobre la página actual | `profile_id` enviado a `useDocuments`, `page` a 1 al cambiar filtro y mensaje de «sin resultados» cuando la consulta queda vacía |
| `D08` error genérico de importación | `handleImport` siempre usaba `IMPORT_NETWORK_ERROR_KEY` | `importRequestErrorKey(ApiError.code)` con mensajes ES/EN por código real del backend |
| `U05` corruptos con error genérico | `uploadErrorKey` solo cubría 3 códigos | Mapa ampliado (`INVALID_UPLOAD`, `INVALID_IMAGE`, `PDF_TOO_MANY_PAGES`, `FILE_TOO_LARGE`, cuota, multipart, OCR, almacenamiento…) con `receipt.error.UNKNOWN` como cierre |
| Tipos sin `chunks` | `DocumentDetail` no reexportaba los fragmentos que el backend ya devuelve | `DocumentChunkDto` + `chunks` en `DocumentDetail` y adaptador actualizado |

---

## 2. Implementación por archivo

### 2.1 `frontend/src/features/library/LibraryView.tsx`
- `useDocuments({ page, page_size, profile_id: filter === "all" ? null : filter })` (`M07`).
- Botón de filtro hace `setFilter(value); setPage(1)`.
- `handleImport` añade `as_draft: true` (`A03`) y, en error, `messageKey: importRequestErrorKey(error)` (`D08`).
- Estados vacíos: biblioteca totalmente vacía (`total === 0 && filter === "all"`) → «Todavía no hay documentos»; consulta/página vacía → «Sin resultados».
- Eliminado el filtrado local `visibleRows`.

### 2.2 `frontend/src/features/library/ImportReviewView.tsx`
- `handleReload` único para filas `ok`/`warnings`/`skipped`/`failed`: `upload.mutateAsync({ review_status: "draft" })`, `replaceRow(...)` y, en filas con documento, `deleteDocument` **después** del éxito; el fallo de limpieza muestra `view.importReview.error.deleteOld` sin perder el archivo nuevo (`A04`).
- `handleDelete` optimista con `snapshotRows`/`snapshotSummary`: si falla, restaura fila y contadores y muestra `view.importReview.error.delete` (`M08`).
- `handleSaveBatch` muestra `view.importReview.error.saveBatch` y permanece en la revisión si falla (`M08`).
- Contadores `warningsCount`, `skippedCount`, `failedCount` por separado (`B01`).
- `releaseThumbnail`, limpieza de caché al desmontar, no crear URL tras desmontar y marcar `thumbnailError` si la miniatura falla (`B06`).
- `commitRows` centraliza filas + resumen + `sessionStorage` para no resucitar filas obsoletas.

### 2.3 `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `<progress>` sin `value`/`aria-valuenow`, con `aria-valuetext` y texto de etapa (`B02`).

### 2.4 `frontend/src/features/library/importFolder.ts`
- `REASON_KEYS` ampliado con todos los códigos reales de `FolderImportReason` y de `path_policy.py`.
- `importRequestErrorKey(error)` con mapa de errores de la petición (`FOLDER_NOT_FOUND`, `NOT_A_DIRECTORY`, `PROTECTED_PATH`, `PATH_OUTSIDE_ALLOWED_ROOT`, `INVALID_FOLDER_PATH`, `UNSUPPORTED_PATH_FORM`, `SYMLINK_ESCAPE`, cuota, reserva, almacenamiento) y fallback de red.

### 2.5 `frontend/src/features/receipts/receiptModel.ts`
- `uploadErrorKey` ampliado para archivos vacíos/corruptos y límites (`U05`), fallback `receipt.error.UNKNOWN`.

### 2.6 Tipos y adaptador
- `frontend/src/shared/api/v1-planned-types.ts`: `DocumentChunkDto = Frozen["DocumentChunkResponse"]` y `chunks: DocumentChunkDto[]` en `DocumentDetail`.
- `frontend/src/shared/api/adapters.ts`: `RawChunk` + mapeo a `chunks` (sin tocar `DocumentView.tsx`, que ya los consumía de forma opcional).

### 2.7 i18n (`frontend/src/shared/i18n/dictionaries.ts`)
Solo se añadieron claves de **errores de importación/carga** y del lote, en ES y EN:
- `receipt.error.INVALID_UPLOAD`, `INVALID_IMAGE`, `PDF_TOO_MANY_PAGES`, `FILE_TOO_LARGE`, `STORAGE_QUOTA_EXCEEDED`, `DISK_RESERVE_PROTECTED`, `INVALID_MULTIPART`, `INVALID_FILE_FIELD`, `OCR_FAILED`, `STORAGE_UNAVAILABLE`, `UNKNOWN`.
- `library.importFolder.reason.*` para códigos reales (`INVALID_UPLOAD`, `UNREADABLE_FILE`, `NOT_A_REGULAR_FILE`, `FOLDER_UNREADABLE`, `PERSISTENCE_FAILED`, `BATCH_TOO_LARGE`, `BATCH_TIME_BUDGET_EXCEEDED`, `FOLDER_NOT_FOUND`, `NOT_A_DIRECTORY`, `PROTECTED_PATH`, `PATH_OUTSIDE_ALLOWED_ROOT`, `INVALID_FOLDER_PATH`, `UNSUPPORTED_PATH_FORM`, `STORAGE_UNAVAILABLE`).
- `library.importFolder.error.*` (10 claves) para errores de la petición.
- `view.importReview.error.{reload,deleteOld,delete,saveBatch}`.
No se tocaron claves de Equipo, Settings, Evals, Perfiles, móvil ni diferidos de la fase 2.

---

## 3. TDD RED → GREEN → REFACTOR

### 3.1 RED real
- **Focalizado:** `imp5-t03-lote.test.tsx` contra el código productivo de `ddbca6b`: **15 failed | 1 passed (16)**; fallos por comportamiento (no por compilación): sin `as_draft`, sin `importRequestErrorKey`, `aria-valuenow="0"`, sin revocación, filtro sin `profile_id`, `Fallidos` sumando omitidos, `catch` silenciosos.
- **Suite completa con pruebas actualizadas:** **21 failed | 253 passed (274)** = 15 nuevas + 6 regresiones existentes que fijan el contrato nuevo (`f05-t00` ×2, `imp3-t02`, `imp4-t03`, `imp4-t05` ×2).
- Evidencias: `evidence/IMP5-T03-dev-red.txt` (focalizado) y `evidence/IMP5-T03-dev-red-suite.txt` (suite).

### 3.2 GREEN
- **16/16** en `imp5-t03-lote.test.tsx`.
- **274/274** en la suite frontend completa (35 archivos).
- Evidencias: `evidence/IMP5-T03-dev-focused.txt` y `evidence/IMP5-T03-dev-suite.txt`.

### 3.3 Cobertura de las 16 pruebas
| # | Caso | Criterio |
|---|---|---|
| 1 | `as_draft=true` y borrador ausente de Biblioteca | `A03` |
| 2 | Recarga de fila `ok`: draft, reemplazo y borrado solo tras éxito | `A04` |
| 3 | Recarga con subida fallida: fila intacta y 0 `DELETE` | `A04` |
| 4 | Fallo al borrar el anterior: archivo nuevo conservado + aviso | `A04`/`M08` |
| 5 | Fallo al eliminar: rollback de fila y contadores | `M08` |
| 6 | Fallo al guardar lote: aviso y sin navegación | `M08` |
| 7 | «Omitidos» separado de «Fallidos» | `B01` |
| 8 | Progreso indeterminado con `aria-valuetext` | `B02` |
| 9 | Revocación de miniatura al desmontar | `B06` |
| 10 | Revocación de miniatura al reemplazar documento | `B06` |
| 11 | `profile_id`, reset a página 1 y mensaje de página vacía | `M07` |
| 12 | Mapa ES/EN de errores de petición de importación | `D08` |
| 13 | Código real (`FOLDER_NOT_FOUND`) visible en el diálogo | `D08` |
| 14 | Mapa ES/EN de archivos corruptos/vacíos | `U05` |
| 15 | Códigos reales del lote con traducción | `D08` |
| 16 | `chunks` en `DocumentDetail`/`DocumentChunkDto` | Tipos |

### 3.4 REFACTOR
- `commitRows`/`replaceRow`/`releaseThumbnail`/`markThumbnailError` eliminan duplicación entre recarga, borrado y reconciliación.
- Se conservó el comportamiento previo de reconciliación con la BD (`FIX-04`) y de recarga de filas omitidas/fallidas (`FIX-01`).

---

## 4. Verificación

| Comprobación | Comando | Resultado |
|---|---|---|
| Focalizada T03 | `cd frontend; pnpm test -- --run tests/frontend/imp5-t03-lote.test.tsx` | **16 passed, 0 failed** |
| Suite frontend | `cd frontend; pnpm test -- --run` | **274 passed, 0 failed** (35 archivos) |
| Typecheck | `cd frontend; pnpm run typecheck` | 0 (`tsc --noEmit`) |
| Lint | `cd frontend; pnpm run lint` | 0 (`eslint src`) |
| Higiene | `python tools/scripts/check-hygiene.py` | **0 findings (P4 = 0)** tras cada evidencia |
| Build | No ejecutado | Reservado a la fase 2 (Designer) |

Evidencias: `IMP5-T03-dev-red.txt`, `IMP5-T03-dev-red-suite.txt`, `IMP5-T03-dev-focused.txt`, `IMP5-T03-dev-suite.txt`, `IMP5-T03-dev-static.txt`, `IMP5-T03-dev-hygiene.txt`.

---

## 5. Archivos del bloque

**Producto:**
- `frontend/src/features/library/LibraryView.tsx`
- `frontend/src/features/library/ImportReviewView.tsx`
- `frontend/src/features/library/components/ImportFolderDialog.tsx`
- `frontend/src/features/library/importFolder.ts`
- `frontend/src/features/receipts/receiptModel.ts`
- `frontend/src/shared/api/adapters.ts`
- `frontend/src/shared/api/v1-planned-types.ts`
- `frontend/src/shared/i18n/dictionaries.ts` (solo claves de errores de importación/carga y lote)

**Pruebas:**
- Nuevo: `tests/frontend/imp5-t03-lote.test.tsx`
- Actualizados por el contrato nuevo (nunca debilitados): `tests/frontend/f05-t00-import-folder.test.tsx`, `imp3-t02.test.tsx`, `imp4-t03-designer.test.tsx`, `imp4-t05-fix-lote.test.tsx`, `imp-t03-receipts-ui.test.tsx`.

**Reporte/evidencias:** este archivo + `reports/implementation/IMP5/evidence/IMP5-T03-dev-*`.

No se tocó `TeamView.tsx`, `SystemTab.tsx`, `EvalsView.tsx`, `SearchFilters.tsx`, `QueryPanel.tsx`, `ReceiptEditor.tsx`, `App.tsx`, `styles.css`, `favicon.svg`, `index.html`, `backend/`, `tests/e2e/`, `docs/images/`, `STATE.md`, `docs/sdd/tasks.md`, `IMP/`, `IMP2/`.

---

## 6. Riesgos y pendientes

- **Fallo de limpieza tras recarga (`A04`):** si la subida tiene éxito y el `DELETE` del borrador anterior falla, el documento nuevo se conserva (nunca se descarta el archivo) y se avisa; el borrador anterior queda huérfano en estado `draft`. Se propone limpieza posterior o reintento desde la revisión; no hay `G-10`.
- **Borradores huérfanos:** al no existir un endpoint de purga en este alcance, los drafts que no se confirman quedan en BD ocultos para la UI. Afecta a disco (cuota real), no a la vista; anotado para `P-05b`/T04.
- **Progreso del lote (`B02`):** el `POST import-folder` responde en una sola petición; no hay progreso por archivo sin cambiar contrato. La barra es indeterminada y honesta. Si el Tester exige etapas, requeriría streaming o polling nuevo (fuera de alcance).
- **Cambio de filtro (`M07`):** cada cambio de filtro dispara una consulta nueva y muestra el estado de carga de la tabla; no se conserva la tabla previa (`placeholderData`). Es correcto y consistente con el resto de vistas; se puede pulir en fase 2 si el Designer lo considera.
- **i18n:** las claves nuevas son solo de errores de importación/carga y del lote; la fase 2 del Designer sigue siendo dueña del resto de `dictionaries.ts`.
- **Sin `pnpm run build`:** reservado a la fase 2 para evitar colisión de `dist/`.


---

## 8. Ajuste táctico final (B08 paginación + contrato de respaldo) — append-only

- **Base:** HEAD f6d8328 (fase 2 ya commiteada) · **Fecha:** 2026-12-01
- **Estado:** DONE — ajuste quirúrgico sin cambios de comportamiento en el respaldo.

### 8.1 Cambios

- rontend/src/features/library/LibraryView.tsx: el <nav className="pagination"> usa 	("library.pagination.label") en lugar de library.table.number («Comprobante»).
- rontend/src/shared/i18n/dictionaries.ts: nuevas claves library.pagination.label = «Paginación de comprobantes» (ES) / «Receipt pagination» (EN).
- rontend/src/shared/api/v1-planned-types.ts: BackupResponse pasa a ser el schema real (Frozen["BackupResponse"]: ackup_id, rtifact_name, size_bytes, sha256, objects_checked, integrity_verified, 
etained?).
- rontend/src/features/settings/components/SystemTab.tsx: se elimina el alias local BackupArtifact, el import de components y el cast s unknown as; handleBackupConfirm usa directamente el tipo BackupResponse del hook. El mensaje y el comportamiento ya validados no cambian.
- 	ests/frontend/imp5-t03-pagination-backup.test.tsx (nuevo, 4 pruebas): etiqueta ES/EN de paginación, render de ackup_id + integrity_verified y ausencia de cast/alias local en SystemTab.

### 8.2 TDD RED → GREEN

- **RED real** (producto en 6d8328, prueba nueva): **3 failed | 1 passed (4)** — etiqueta ES/EN y cast local.
- **GREEN focalizado:** **4/4 passed**.
- Evidencias: vidence/IMP5-T03-dev-cleanup-red.txt y vidence/IMP5-T03-dev-cleanup-focused.txt.

### 8.3 Verificación

| Comprobación | Comando | Resultado |
|---|---|---|
| Focalizada | cd frontend; pnpm exec vitest run ../tests/frontend/imp5-t03-pagination-backup.test.tsx | **4 passed, 0 failed** |
| Suite frontend | cd frontend; pnpm test -- --run | **293 passed, 0 failed** |
| Typecheck | cd frontend; pnpm run typecheck | 0 |
| Lint | cd frontend; pnpm run lint | 0 |
| Higiene | python tools/scripts/check-hygiene.py | **0 findings (P4 = 0)** tras cada evidencia |
| Build | No ejecutado | Ya validado en fase 2; no se repite |

Evidencias: IMP5-T03-dev-cleanup-red.txt, IMP5-T03-dev-cleanup-focused.txt, IMP5-T03-dev-cleanup-suite.txt, IMP5-T03-dev-cleanup-static.txt, IMP5-T03-dev-cleanup-hygiene.txt.

### 8.4 Riesgos

- BackupResponse queda ligado al OpenAPI regenerado: cualquier cambio futuro del schema exige regenerar schema.ts (guardia de contratos vigente). Sin G-10.
- Sin cambios de riesgo funcional en respaldo, lote, filtros ni i18n de fase 2.
