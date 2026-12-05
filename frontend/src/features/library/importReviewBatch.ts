/**
 * IMP10-T02 (`CA-02`) — persistencia del lote vivo en `sessionStorage`.
 *
 * `/import-review` guarda el resumen del lote en `doclenz.importReviewBatch`
 * para sobrevivir a recargas y a la ida/vuelta al visor. Este módulo concentra
 * la lectura/escritura y las mutaciones del lote: el visor marca el borrador
 * como `is_manually_edited`; «Aceptar y guardar todo el lote» retira los comprobantes ya
 * confirmados para que una vuelta a `/import-review` no los reenvíe.
 *
 * El flag `is_manually_edited` viaja solo en el resumen local (no es parte del
 * contrato de `ImportFolderSummary`); la vista lo reconcilia además contra el
 * `receipt.is_manually_edited` real del backend.
 */

import type {
  ImportFolderSuccessItem,
  ImportFolderSummary,
} from "../../shared/api/v1-planned-types";
import { IMPORT_REVIEW_STORAGE_KEY } from "./importWorkflow";

/** Ítem del resumen local con la marca editorial que expone el backend. */
export interface BatchSummaryItem extends ImportFolderSuccessItem {
  is_manually_edited?: boolean;
}

/** Resumen local del lote con ítems enriquecidos. */
export interface BatchSummary extends ImportFolderSummary {
  imported_items: BatchSummaryItem[];
}

/** Lote vigente o `null` si no existe / está corrupto. */
export function loadImportReviewBatch(): BatchSummary | null {
  if (typeof sessionStorage === "undefined") {
    return null;
  }
  const raw = sessionStorage.getItem(IMPORT_REVIEW_STORAGE_KEY);
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw) as BatchSummary;
  } catch {
    // Lote corrupto en `sessionStorage`: se ignora y la vista queda vacía.
    return null;
  }
}

/** Guarda el resumen del lote; nunca rompe la revisión si el storage falla. */
export function saveImportReviewBatch(summary: ImportFolderSummary): void {
  if (typeof sessionStorage === "undefined") {
    return;
  }
  try {
    sessionStorage.setItem(IMPORT_REVIEW_STORAGE_KEY, JSON.stringify(summary));
  } catch {
    // Sin persistencia local la revisión sigue funcionando en memoria.
  }
}

/**
 * `CA-02` (`IMP11-T01` Loop 1): retira de `imported_documents` e
 * `imported_items` los comprobantes confirmados y descuenta `imported` y
 * `total_found` por cada documento realmente retirado (ids duplicados o
 * ausentes no descuentan dos veces). `skipped`/`failed` ajenos se conservan.
 * Devuelve cuántos documentos siguen en `imported_documents`.
 */
export function removeBatchDocuments(documentIds: string[]): number {
  const batch = loadImportReviewBatch();
  if (!batch) {
    return 0;
  }
  const documents = batch.imported_documents ?? [];
  const items = batch.imported_items ?? [];
  const requested = new Set(documentIds);
  const present = new Set<string>([
    ...documents.filter((documentId) => requested.has(documentId)),
    ...items
      .map((item) => item.document_id)
      .filter((documentId): documentId is string => requested.has(documentId)),
  ]);
  if (present.size === 0) {
    return documents.length;
  }
  const nextDocuments = documents.filter((documentId) => !present.has(documentId));
  const nextItems = items.filter((item) => !present.has(item.document_id));
  saveImportReviewBatch({
    ...batch,
    imported: Math.max(0, batch.imported - present.size),
    total_found: Math.max(0, batch.total_found - present.size),
    imported_documents: nextDocuments,
    imported_items: nextItems,
  });
  return nextDocuments.length;
}

/**
 * `CA-02`: marca el documento como editado en el lote persistido para que la
 * fila muestre «Editado» al volver del visor, incluso antes de reconciliar.
 */
export function markBatchItemEdited(documentId: string): void {
  const batch = loadImportReviewBatch();
  if (!batch) {
    return;
  }
  const items = batch.imported_items ?? [];
  const target = items.find((item) => item.document_id === documentId);
  if (!target) {
    return;
  }
  target.is_manually_edited = true;
  saveImportReviewBatch({ ...batch, imported_items: items });
}
