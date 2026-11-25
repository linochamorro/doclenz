/** Visor de páginas/fragmentos, edición de campos y borrado conforme a RBAC. */

import { useEffect, useRef, useState } from "react";

import { useFocusTrap } from "../../shared/a11y/useFocusTrap";
import {
  ApiError,
  requestBlob,
  sanitizeFilename,
  saveBlobAs,
} from "../../shared/api/client";
import { endpoints } from "../../shared/api/endpoints";
import {
  useDeleteDocument,
  useDocument,
  useUpdateDocumentFields,
} from "../../shared/api/hooks";
import type { DocumentDetail } from "../../shared/api/v1-planned-types";
import { canDeleteDocument } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";
import { normalizeReceipt } from "../receipts/receiptModel";
import { ReceiptEditor } from "./ReceiptEditor";

interface HistoryEntry {
  field?: string;
  changed_by: string;
  changed_at: string;
}

type DetailWithHistory = DocumentDetail & { history?: HistoryEntry[] };

export interface DocumentViewProps {
  /** El contenedor de ruta inyecta el id; también permite uso embebido en pruebas. */
  documentId?: string;
}

export function DocumentView({ documentId }: DocumentViewProps) {
  const { t } = useI18n();
  const { user } = useAuth();
  const id = documentId ?? "";

  const documentQuery = useDocument(id);
  const updateFields = useUpdateDocumentFields(id);
  const deleteDocument = useDeleteDocument();

  const detail = documentQuery.data as DetailWithHistory | undefined;
  // IMP-T03: el visor muestra la ficha estructurada cuando el documento es un
  // comprobante SUNAT (boleta/factura); los documentos legacy siguen con el
  // editor de campos extraídos.
  const receipt = detail ? normalizeReceipt(detail) : null;
  const [selectedPage, setSelectedPage] = useState(1);
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<TranslationKey | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<TranslationKey | null>(null);
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!detail) {
      return;
    }
    setFieldValues(Object.fromEntries(detail.fields.map((field) => [field.name, field.value])));
    setSelectedPage(detail.pages[0]?.page_number ?? 1);
  }, [detail]);

  useFocusTrap({
    active: confirmOpen,
    containerRef: dialogRef,
    onClose: () => setConfirmOpen(false),
    initialFocus: "container",
  });

  if (documentQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (documentQuery.isError || !detail) {
    return (
      <section className="view">
        <div className="empty-state" role="alert">
          <h2>{t("viewer.notfound")}</h2>
        </div>
      </section>
    );
  }

  const page = detail.pages.find((candidate) => candidate.page_number === selectedPage) ?? detail.pages[0];
  const chunks = page
    ? page.text
        .split(/\n\s*\n/)
        .map((chunk) => chunk.trim())
        .filter((chunk) => chunk !== "")
    : [];
  const canDelete = canDeleteDocument(user, detail);
  // Derivado del DTO: cuando el backend entrega nuevos datos (por ejemplo tras
  // re-extraer), el editor se remonta con la ficha vigente sin useEffect obsoleto.
  const receiptSyncKey = detail.receipt ? JSON.stringify(detail.receipt) : "";

  async function handleDownload() {
    setDownloading(true);
    setDownloadError(null);
    try {
      const { blob, filename } = await requestBlob(endpoints.documentDownload(id));
      saveBlobAs(blob, filename ?? sanitizeFilename(detail?.title ?? "document"));
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setDownloadError("viewer.download.expired");
      } else if (error instanceof ApiError && error.status === 403) {
        setDownloadError("viewer.download.forbidden");
      } else {
        setDownloadError("viewer.download.error");
      }
    } finally {
      setDownloading(false);
    }
  }

  async function saveFields() {
    setSaved(false);
    setSaveError(null);
    try {
      await updateFields.mutateAsync({
        fields: Object.entries(fieldValues).map(([name, value]) => ({ name, value })),
      });
      setSaved(true);
    } catch {
      setSaveError("state.error.title");
    }
  }

  return (
    <section className="view">
      <header className="view-header document-header">
        <div>
          <h1>{detail.title}</h1>
          <p className="view-subtitle">{t("viewer.title")}</p>
        </div>
        <div className="document-actions">
          <button
            className="button-secondary"
            type="button"
            disabled={downloading}
            aria-busy={downloading}
            onClick={() => {
              void handleDownload();
            }}
          >
            {downloading ? t("viewer.downloading") : t("viewer.download")}
          </button>
          {downloadError ? (
            <span className="form-error" role="alert">
              {t(downloadError)}
            </span>
          ) : null}
          {canDelete ? (
            <button
              className="button-danger"
              type="button"
              onClick={() => setConfirmOpen(true)}
            >
              {t("common.delete")}
            </button>
          ) : null}
        </div>
      </header>

      <div className="viewer-grid">
        <section className="panel viewer-pages" aria-label={t("viewer.pages")}>
          <h2>{t("viewer.pages")}</h2>
          <ul className="page-list">
            {detail.pages.map((candidate) => (
              <li key={candidate.page_number}>
                <button
                  type="button"
                  aria-current={candidate.page_number === selectedPage ? "page" : undefined}
                  onClick={() => setSelectedPage(candidate.page_number)}
                >
                  {t("viewer.page", { page: candidate.page_number })}
                </button>
              </li>
            ))}
          </ul>
          <h3>{t("viewer.chunks")}</h3>
          <ol className="chunk-list">
            {chunks.map((chunk, index) => (
              <li key={`${selectedPage}-${index}`} className="chunk">
                {chunk}
              </li>
            ))}
          </ol>
        </section>

        {receipt ? (
          <ReceiptEditor key={receiptSyncKey} source={detail} documentId={id} />
        ) : (
          <section className="panel viewer-fields" aria-label={t("viewer.fields")}>
            <h2>{t("viewer.fields")}</h2>
            <div className="field-list">
              {detail.fields.map((field, index) => (
                <div className="field" key={`${field.name}-${index}`}>
                  <label htmlFor={`field-${index}`}>{field.name}</label>
                  <input
                    id={`field-${index}`}
                    value={fieldValues[field.name] ?? field.value}
                    onChange={(event) =>
                      setFieldValues((current) => ({
                        ...current,
                        [field.name]: event.target.value,
                      }))
                    }
                  />
                </div>
              ))}
            </div>
            <div className="form-actions">
              <button
                className="button-primary"
                type="button"
                disabled={updateFields.isPending}
                onClick={() => {
                  void saveFields();
                }}
              >
                {t("viewer.fields.save")}
              </button>
              {saved ? (
                <span className="inline-confirm" role="status">
                  {t("viewer.fields.saved")}
                </span>
              ) : null}
              {saveError ? (
                <span className="form-error" role="alert">
                  {t(saveError)}
                </span>
              ) : null}
            </div>
  
            <h3>{t("viewer.history")}</h3>
            {detail.history && detail.history.length > 0 ? (
              <ul className="history-list">
                {detail.history.map((entry, index) => (
                  <li key={`${entry.changed_at}-${index}`}>
                    {t("viewer.history.by", { who: entry.changed_by, when: entry.changed_at })}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="cell-secondary">{t("viewer.history.empty")}</p>
            )}
          </section>
        )}
      </div>

      {confirmOpen ? (
        <div className="dialog-backdrop">
          <div
            className="alertdialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="viewer-delete-title"
            aria-describedby="viewer-delete-description"
            tabIndex={-1}
            ref={dialogRef}
          >
            <h2 id="viewer-delete-title">{t("viewer.delete.title")}</h2>
            <p id="viewer-delete-description">{t("viewer.delete.description")}</p>
            <div className="form-actions">
              <button
                className="button-danger"
                type="button"
                onClick={() => {
                  void deleteDocument.mutateAsync(id);
                  setConfirmOpen(false);
                }}
              >
                {t("common.delete")}
              </button>
              <button
                className="button-secondary"
                type="button"
                onClick={() => setConfirmOpen(false)}
              >
                {t("common.cancel")}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
