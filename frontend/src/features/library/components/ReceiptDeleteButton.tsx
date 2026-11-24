/**
 * IMP-T03 — borrado de comprobantes desde la biblioteca, reforzado en la UI
 * por la matriz RBAC (admin: cualquiera; user: solo los propios). El bloqueo
 * real vive en el backend; aquí solo se muestra la acción permitida.
 */

import { useRef, useState } from "react";

import { useFocusTrap } from "../../../shared/a11y/useFocusTrap";
import { useDeleteDocument } from "../../../shared/api/hooks";
import { useI18n } from "../../../shared/i18n/I18nProvider";

export interface ReceiptDeleteButtonProps {
  documentId: string;
  title: string;
}

export function ReceiptDeleteButton({ documentId, title }: ReceiptDeleteButtonProps) {
  const { t } = useI18n();
  const remove = useDeleteDocument();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);

  useFocusTrap({
    active: open,
    containerRef: dialogRef,
    onClose: () => setOpen(false),
    initialFocus: "container",
  });

  async function confirm() {
    setBusy(true);
    try {
      await remove.mutateAsync(documentId);
      setOpen(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button
        type="button"
        className="button-danger button-compact"
        aria-label={t("library.row.delete")}
        onClick={() => setOpen(true)}
      >
        {t("common.delete")}
      </button>
      {open ? (
        <div className="dialog-backdrop">
          <div
            className="alertdialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby={`delete-receipt-${documentId}`}
            aria-describedby={`delete-receipt-${documentId}-description`}
            tabIndex={-1}
            ref={dialogRef}
          >
            <h2 id={`delete-receipt-${documentId}`}>{t("library.delete.title")}</h2>
            <p id={`delete-receipt-${documentId}-description`}>
              {t("library.delete.description", { title })}
            </p>
            <div className="form-actions">
              <button
                type="button"
                className="button-danger"
                disabled={busy}
                onClick={() => {
                  void confirm();
                }}
              >
                {t("common.delete")}
              </button>
              <button
                type="button"
                className="button-secondary"
                disabled={busy}
                onClick={() => setOpen(false)}
              >
                {t("common.cancel")}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
