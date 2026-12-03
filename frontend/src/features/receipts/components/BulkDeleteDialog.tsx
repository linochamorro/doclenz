/**
 * IMP10-T02 (`CA-05`) — confirmación y ejecución del borrado en lote.
 *
 * El diálogo es dueño de la mutación (`useBulkDeleteDocuments`) y del foco
 * atrapado; la vista solo aporta los ids exactos, recibe el resumen del backend
 * (`deleted_ids`, `forbidden_ids`, `not_found_ids`) y decide cómo informarlo.
 * Se monta únicamente cuando el usuario confirma, de modo que las vistas no
 * dependen de un `QueryClient` hasta que hay una acción real.
 */

import { useRef, useState } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import { useBulkDeleteDocuments } from "../../../shared/api/hooks";
import type { BulkDeleteResponse } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";

export interface BulkDeleteDialogProps {
  /** Ids exactos a enviar; la vista ya filtró los no eliminables. */
  documentIds: string[];
  /** Conteo exacto mostrado al usuario (coincide con `documentIds.length`). */
  count: number;
  /** Prefijo estable para `data-testid` (`selection-confirm`). */
  confirmTestId: string;
  onCancel: () => void;
  onDeleted: (summary: BulkDeleteResponse) => void;
}

export function BulkDeleteDialog({
  documentIds,
  count,
  confirmTestId,
  onCancel,
  onDeleted,
}: BulkDeleteDialogProps) {
  const { t } = useI18n();
  const mutation = useBulkDeleteDocuments();
  const [failed, setFailed] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const titleId = "bulk-delete-title";
  const descriptionId = "bulk-delete-description";

  useFocusTrap({
    active: true,
    containerRef: dialogRef,
    onClose: onCancel,
    initialFocus: "container",
  });

  async function confirm() {
    setFailed(false);
    try {
      const summary = await mutation.mutateAsync({ document_ids: documentIds });
      onDeleted(summary);
    } catch {
      // El error se informa dentro del diálogo sin cerrar: la selección sigue
      // intacta para reintentar o cancelar.
      setFailed(true);
    }
  }

  return (
    <div className="dialog-backdrop">
      <div
        className="alertdialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descriptionId}
        tabIndex={-1}
        ref={dialogRef}
      >
        <h2 id={titleId}>{t("selection.confirm.title")}</h2>
        <p id={descriptionId}>{t("selection.confirm.description", { count })}</p>
        {failed ? (
          <p className="form-error" role="alert">
            {t("selection.error")}
          </p>
        ) : null}
        <div className="form-actions">
          <button
            type="button"
            className="button-danger"
            data-testid={confirmTestId}
            disabled={mutation.isPending}
            onClick={() => {
              void confirm();
            }}
          >
            {mutation.isPending ? t("common.loading") : t("selection.deleteSelected")}
          </button>
          <button
            type="button"
            className="button-secondary"
            disabled={mutation.isPending}
            onClick={onCancel}
          >
            {t("common.cancel")}
          </button>
        </div>
      </div>
    </div>
  );
}
