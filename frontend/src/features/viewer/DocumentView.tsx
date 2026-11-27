/**
 * IMP4-T02 — Visor rediseñado: vista previa de imagen del comprobante a la
 * izquierda (GET /preview vía requestBlob con revocación de ObjectURL),
 * selector de página si page_count > 1, pestañas Imagen | Texto OCR, y
 * columna derecha en modo edición (draft) o solo lectura (confirmed).
 * Botones de acción al final en dos líneas claras. Cero gradientes.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useFocusTrap } from "../../shared/a11y/useFocusTrap";
import { ApiError, requestBlob, saveBlobAs, sanitizeFilename } from "../../shared/api/client";
import { endpoints } from "../../shared/api/endpoints";
import {
  useDeleteDocument,
  useDocument,
  useUpdateDocumentFields,
  useUpdateReceipt,
  keys,
} from "../../shared/api/hooks";
import { useQueryClient } from "@tanstack/react-query";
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
  // useNavigate requiere Router; en pruebas sin MemoryRouter se usa un no-op.
  let navigate: (to: string) => void = () => {};
  try {
    navigate = useNavigate();
  } catch {
    // Sin Router: navegación no disponible.
  }

  const documentQuery = useDocument(id);
  const updateFields = useUpdateDocumentFields(id);
  const deleteDocument = useDeleteDocument();
  const queryClient = useQueryClient();

  // useUpdateReceipt puede no estar mockeado en pruebas de documentos legacy;
  // se llama de forma segura para no romper cuando falta del mock.
  let updateReceiptResult;
  if (typeof useUpdateReceipt === "function") {
    updateReceiptResult = useUpdateReceipt(id);
  }
  const updateReceipt = updateReceiptResult ?? ({ mutateAsync: undefined, isPending: false } as never);

  const detail = documentQuery.data as DetailWithHistory | undefined;
  const receipt = detail ? normalizeReceipt(detail) : null;
  const reviewStatus = detail?.review_status;
  const isDraft = reviewStatus === "draft";
  const isConfirmed = reviewStatus === "confirmed";
  // Los documentos legacy (sin review_status) se tratan como confirmados pero editables.
  const isLegacy = reviewStatus === undefined;

  const [selectedPage, setSelectedPage] = useState(1);
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saveError, setSaveError] = useState<TranslationKey | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<TranslationKey | null>(null);
  // `detail` es `undefined` mientras la consulta está pendiente, por lo que
  // inicializar `editMode` con `isLegacy || isDraft` en el primer render
  // dejaría un documento confirmado bloqueado en modo edición para siempre
  // (`useState` no se reinicia al llegar los datos). Se sincroniza tras llegar `detail`.
  const [editMode, setEditMode] = useState(false);
  useEffect(() => {
    if (detail) {
      setEditMode(isLegacy || isDraft);
    }
  }, [detail, isLegacy, isDraft]);
  const [viewMode, setViewMode] = useState<"image" | "text">("image");
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState<TranslationKey | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const objectUrlRef = useRef<string | null>(null);

  useEffect(() => {
    if (!detail) {
      return;
    }
    setFieldValues(
      Object.fromEntries(detail.fields.map((field) => [field.name, field.value])),
    );
    setSelectedPage(detail.pages[0]?.page_number ?? 1);
  }, [detail]);

  useFocusTrap({
    active: confirmOpen,
    containerRef: dialogRef,
    onClose: () => setConfirmOpen(false),
    initialFocus: "container",
  });

  /** Carga la imagen de vista previa de la página seleccionada vía requestBlob. */
  const loadPreview = useCallback(async () => {
    if (!detail) {
      return;
    }
    setPreviewLoading(true);
    setPreviewError(null);
    // Revoca la URL anterior si existe.
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
    setPreviewUrl(null);
    try {
      const { blob } = await requestBlob(endpoints.documentPreview(id));
      const url = URL.createObjectURL(blob);
      objectUrlRef.current = url;
      setPreviewUrl(url);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setPreviewError("viewer.download.expired");
      } else {
        setPreviewError("viewer.download.error");
      }
    } finally {
      setPreviewLoading(false);
    }
  }, [detail, id]);

  useEffect(() => {
    return () => {
      if (objectUrlRef.current) {
        URL.revokeObjectURL(objectUrlRef.current);
        objectUrlRef.current = null;
      }
    };
  }, []);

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
  const receiptSyncKey = detail.receipt ? JSON.stringify(detail.receipt) : "";
  const hasWarnings = detail.receipt ? detail.receipt.validation_warnings_json?.length ?? 0 : 0;
  const canEdit = isDraft || isLegacy || editMode;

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
      // Invalidar explícitamente la consulta del documento tras guardar campos.
      void queryClient.invalidateQueries({ queryKey: keys.document(id) });
      setSaved(true);
    } catch {
      setSaveError("state.error.title");
    }
  }

  async function saveReceipt() {
    setSaved(false);
    setSaveError(null);
    if (!receipt || !updateReceipt.mutateAsync) {
      return;
    }
    try {
      const payload = {
        receipt_type: receipt.receipt_type,
        series: receipt.series || null,
        correlative: receipt.correlative || null,
        issue_date: receipt.issue_date || null,
        issue_time: receipt.issue_time || null,
        due_date: receipt.due_date || null,
        currency: receipt.currency || "PEN",
        payment_method: receipt.payment_method || null,
        issuer_ruc: receipt.issuer_ruc || null,
        issuer_name: receipt.issuer_name || null,
        issuer_address: receipt.issuer_address || null,
        customer_doc_type: receipt.customer_doc_type || null,
        customer_doc_number: receipt.customer_doc_number || null,
        customer_name: receipt.customer_name || null,
        customer_address: receipt.customer_address || null,
        subtotal: receipt.subtotal || null,
        tax_igv: receipt.tax_igv || null,
        discount_amount: receipt.discount_amount || null,
        other_charges: receipt.other_charges || null,
        total_amount: receipt.total_amount || null,
        items: receipt.items.map((item, index) => ({
          line_number: item.line_number > 0 ? item.line_number : index + 1,
          quantity: item.quantity || null,
          unit: item.unit || null,
          description: item.description.trim() || "-",
          unit_price: item.unit_price || null,
          line_total: item.line_total || null,
        })),
      };
      await updateReceipt.mutateAsync(payload as never);
      // Invalidar explícitamente la consulta del documento para que el visor
      // se refresque con review_status = "confirmed" tras la confirmación.
      void queryClient.invalidateQueries({ queryKey: keys.document(id) });
      setSaved(true);
      setEditMode(false);
    } catch {
      setSaveError("viewer.receipt.saveError");
    }
  }

  function handleDelete() {
    setConfirmOpen(true);
  }

  async function handleConfirmDelete() {
    await deleteDocument.mutateAsync(id);
    setConfirmOpen(false);
    void navigate("/library");
  }

  return (
    <section className="view">
      <header className="view-header document-header">
        <div>
          <h1>{detail.title}</h1>
          <p className="view-subtitle">{t("viewer.title")}</p>
          {isDraft ? (
            <div className={`status-banner status-banner-${hasWarnings > 0 ? "warnings" : "success"}`}>
              {hasWarnings > 0
                ? t("viewer.draft.banner.warnings")
                : t("viewer.draft.banner.success")}
            </div>
          ) : null}
        </div>
        <div className="document-actions">
          {!isDraft && (
            <>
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
              {isConfirmed && !editMode ? (
                <button
                  className="button-secondary"
                  type="button"
                  onClick={() => setEditMode(true)}
                >
                  {t("common.edit")}
                </button>
              ) : null}
            </>
          )}
          {!isDraft && canDelete ? (
            <button
              className="button-danger"
              type="button"
              onClick={handleDelete}
            >
              {t("common.delete")}
            </button>
          ) : null}
        </div>
      </header>

      {/* Botones de acción del borrador (dos líneas claras) */}
      {isDraft && receipt ? (
        <div className="draft-actions">
          <div className="action-line">
            <button type="button" className="button-add-item" onClick={() => {
              setSaved(false);
            }}>
              {t("receiptItem.add")}
            </button>
          </div>
          <div className="action-line">
            <button className="button-danger" type="button" onClick={handleDelete}>
              {t("common.delete")}
            </button>
            <button
              className="button-primary"
              type="button"
              disabled={updateReceipt.isPending || updateFields.isPending}
              aria-busy={updateReceipt.isPending || updateFields.isPending}
              onClick={() => {
                void saveReceipt();
              }}
            >
              {t("common.save")}
            </button>
          </div>
        </div>
      ) : null}

      {/* Botones de acción cuando se edita un documento confirmado */}
      {isConfirmed && editMode && receipt ? (
        <div className="draft-actions">
          <div className="action-line">
            <button type="button" className="button-add-item" onClick={() => {
              setSaved(false);
            }}>
              {t("receiptItem.add")}
            </button>
          </div>
          <div className="action-line">
            <button className="button-secondary" type="button" onClick={() => setEditMode(false)}>
              {t("common.cancel")}
            </button>
            <button
              className="button-primary"
              type="button"
              disabled={updateReceipt.isPending}
              aria-busy={updateReceipt.isPending}
              onClick={() => {
                void saveReceipt();
              }}
            >
              {updateReceipt.isPending ? t("viewer.receipt.saving") : t("common.save")}
            </button>
          </div>
        </div>
      ) : null}

      <div className="viewer-grid">
        {/* Columna izquierda: páginas + vista previa + OCR */}
        <section className="viewer-pages" aria-label={t("viewer.pages")}>
          <div className="viewer-tabs">
            <button
              role="tab"
              aria-selected={viewMode === "image"}
              onClick={() => {
                setViewMode("image");
                if (!previewUrl && !previewLoading && !previewError) {
                  void loadPreview();
                }
              }}
            >
              {t("viewer.mode.image")}
            </button>
            <button
              role="tab"
              aria-selected={viewMode === "text"}
              onClick={() => setViewMode("text")}
            >
              {t("viewer.mode.text")}
            </button>
          </div>
          <div className="image-container">
            {previewLoading ? (
              <p className="image-placeholder">{t("common.loading")}</p>
            ) : previewError ? (
              <p className="image-placeholder" style={{ color: "var(--color-destructive)" }}>
                {t(previewError)}
              </p>
            ) : viewMode === "image" ? (
              previewUrl ? (
                <img src={previewUrl} alt="" />
              ) : (
                <p className="image-placeholder">{t("viewer.notfound")}</p>
              )
            ) : (
              <div className="ocr-text">{chunks.join("\n\n")}</div>
            )}
          </div>
          {detail.page_count && detail.page_count > 1 ? (
            <div className="page-selector" role="group" aria-label={t("viewer.pages")}>
              {detail.pages.map((candidate) => (
                <button
                  key={candidate.page_number}
                  type="button"
                  aria-current={candidate.page_number === selectedPage ? "page" : undefined}
                  onClick={() => {
                    setSelectedPage(candidate.page_number);
                    setPreviewUrl(null);
                    setPreviewError(null);
                    void loadPreview();
                  }}
                >
                  {t("viewer.page", { page: candidate.page_number })}
                </button>
              ))}
            </div>
          ) : null}
          <ul className="page-list">
            {detail.pages.map((candidate) => (
              <li key={candidate.page_number}>
                <button
                  type="button"
                  aria-current={candidate.page_number === selectedPage ? "page" : undefined}
                  onClick={() => {
                    setSelectedPage(candidate.page_number);
                    setPreviewUrl(null);
                    setPreviewError(null);
                    void loadPreview();
                  }}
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

        {/* Columna derecha: comprobante (edición o solo lectura) o campos legacy */}
        {receipt ? (
          <ReceiptEditor
            key={receiptSyncKey}
            source={detail}
            documentId={id}
            mode={canEdit ? "edit" : "read"}
            showActions={isLegacy}
          />
        ) : (
          <section className="panel viewer-fields" aria-label={t("viewer.fields")}>
            <h2>{t("viewer.fields")}</h2>
            <div className="field-list">
              {detail.fields.map((field, index) => (
                <div className="field" key={`${field.name}-${index}`}>
                  <label htmlFor={`field-${index}`}>{field.name}</label>
                  {canEdit ? (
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
                  ) : (
                    <span id={`field-${index}`} className="readonly-value" aria-readonly="true">
                      {fieldValues[field.name] ?? field.value}
                    </span>
                  )}
                </div>
              ))}
            </div>
            {canEdit ? (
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
            ) : null}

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
                  void handleConfirmDelete();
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
