/**
 * IMP10-T02 (`CA-02`) — persistencia del lote vivo en `sessionStorage`.
 *
 * `/import-review` guarda el resumen del lote en `doclenz.importReviewBatch`
 * para sobrevivir a recargas y a la ida/vuelta al visor. Este módulo concentra
 * la lectura/escritura y la marca editorial que introduce el visor: el único
 * «Guardar» del lote conserva el borrador y lo marca `is_manually_edited`.
 * La confirmación (y la retirada del lote) ocurre en «Guardar lote».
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
