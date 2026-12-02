/**
 * IMP-T03 — Biblioteca de comprobantes SUNAT. Sin selector de perfil en la
 * subida (la clasificación es automática), filtro rápido por tipo, tabla
 * orientada a boletas/facturas con badge, serie-número, emisor+RUC, fecha,
 * moneda+total y borrado conforme a RBAC. Avisos i18n explícitos para los
 * códigos de rechazo `NOT_A_RECEIPT`, `UNREADABLE_RECEIPT` y
 * `UNSUPPORTED_MEDIA_TYPE`.
 */

import { useState } from "react";

import {
  useDocuments,
  useExportReceiptsXlsx,
  useQuota,
} from "../../shared/api/hooks";
import { canDeleteDocument, canImportFolder } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../shared/i18n/dictionaries";
import { useAuth } from "../auth/AuthProvider";
import { formatMoney, normalizeReceipt } from "../receipts/receiptModel";
import { DropZone } from "./components/DropZone";
import { ImportFolderDialog } from "./components/ImportFolderDialog";
import { useFolderImportWorkflow } from "./importWorkflow";
import { useReceiptUpload } from "./uploadWorkflow";
import { QuotaBar } from "./components/QuotaBar";
import { ReceiptDeleteButton } from "./components/ReceiptDeleteButton";

const DEFAULT_QUOTA_MB = 512;
const PAGE_SIZE = 10;
const FILTERS = ["all", "boleta", "factura"] as const;
type ReceiptFilter = (typeof FILTERS)[number];

interface LibraryDocument {
  id: string;
  title: string;
  profile_id: string;
  document_date: string | null;
  status: string;
  uploaded_by: string;
  receipt?: unknown;
}

export function LibraryView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState<ReceiptFilter>("all");
  const [exportState, setExportState] = useState<
    { kind: "idle" } | { kind: "success"; filename: string } | { kind: "error" }
  >({ kind: "idle" });

  const documentsQuery = useDocuments({
    page,
    page_size: PAGE_SIZE,
    // IMP5-T03 (`M07`): el tipo se filtra en el servidor (`profile_id`) para
    // no limitar el filtro a los 10 documentos de la página actual.
    profile_id: filter === "all" ? null : filter,
  });
  // `A07`: la cuota real es legible por `admin` y `user`; nunca se consulta
  // `settings/system` desde aquí (esa ruta es solo para administradores).
  const quotaQuery = useQuota();
  const exportReceipts = useExportReceiptsXlsx();
  // `IMP8-T01`: flujos compartidos con Inicio; la vista solo consume su API.
  const uploadWorkflow = useReceiptUpload();
  const folderImport = useFolderImportWorkflow();
  const importAllowed = canImportFolder(user);

  const quota = quotaQuery.data;
  const quotaMb = quota && quota.quota_mb > 0 ? quota.quota_mb : DEFAULT_QUOTA_MB;
  const usedMb = quota ? quota.used_mb : 0;
  const blocked = quota?.blocked ?? false;

  const documents = (documentsQuery.data?.items ?? []) as LibraryDocument[];
  const total = documentsQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  /** `CA-05`: descarga el libro Excel con el filtro de tipo vigente. */
  async function handleExport() {
    setExportState({ kind: "idle" });
    try {
      const result = await exportReceipts.mutateAsync({
        receipt_type: filter === "all" ? null : filter,
      });
      setExportState({ kind: "success", filename: result.filename });
    } catch {
      setExportState({ kind: "error" });
    }
  }

  if (documentsQuery.isPending) {
    return (
      <section className="view">
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      </section>
    );
  }

  if (documentsQuery.isError) {
    return (
      <section className="view">
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      </section>
    );
  }

  const rows = documents.map((document) => {
    const receipt = normalizeReceipt(document);
    const inferred = document.profile_id === "boleta" ? "boleta" : "factura";
    return { document, receipt, type: (receipt?.receipt_type ?? inferred) as ReceiptFilter };
  });

  return (
    <section className="view">
      <header className="view-header library-header">
        <div>
          <h1>{t("view.library.title")}</h1>
          <p className="view-subtitle">{t("view.library.subtitle")}</p>
        </div>
        <div className="library-actions">
          {importAllowed ? (
            <button type="button" className="button-secondary" onClick={folderImport.openImport}>
              {t("library.importFolder.action")}
            </button>
          ) : null}
          <button
            type="button"
            className="button-secondary"
            disabled={exportReceipts.isPending}
            aria-busy={exportReceipts.isPending}
            onClick={() => {
              void handleExport();
            }}
          >
            {exportReceipts.isPending ? t("export.downloading") : t("export.action")}
          </button>
        </div>
      </header>

      {exportState.kind === "error" ? (
        <p className="form-error" role="alert">
          {t("export.error")}
        </p>
      ) : null}
      {exportState.kind === "success" ? (
        <p className="form-success" role="status">
          {t("export.success", { filename: exportState.filename })}
        </p>
      ) : null}

      <div className="library-grid">
        <QuotaBar usedMb={usedMb} quotaMb={quotaMb} />
        <div className="panel upload-panel">
          <DropZone
            usedMb={usedMb}
            quotaMb={quotaMb}
            disabled={uploadWorkflow.progress !== null}
            progress={uploadWorkflow.progress}
            onFile={(file) => {
              void uploadWorkflow.upload(file);
            }}
          />
          {uploadWorkflow.progress ? (
            <p className="state-loading" role="status">
              {uploadWorkflow.progress.phase === "processing"
                ? t("library.upload.processing")
                : `${uploadWorkflow.progress.percent} %`}
            </p>
          ) : null}
          {uploadWorkflow.errorKey ? (
            <p className="form-error" role="alert">
              {t(uploadWorkflow.errorKey)}
            </p>
          ) : null}
          {blocked ? (
            <p className="notice" role="note">
              {t("quota.blocked")}
            </p>
          ) : null}
        </div>
      </div>

      <div className="library-toolbar">
        <span className="counter">{t("library.filter.title")}</span>
        <div className="segmented" role="group" aria-label={t("library.filter.title")}>
          {FILTERS.map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={filter === value}
              className={filter === value ? "segmented-active" : undefined}
              onClick={() => {
                // IMP5-T03 (`M07`): al cambiar el filtro se vuelve a la
                // página 1 para no consultar una página fuera del rango.
                setFilter(value);
                setPage(1);
              }}
            >
              {t(value === "all" ? "library.filter.all" : `library.filter.${value}` as TranslationKey)}
            </button>
          ))}
        </div>
      </div>

      {total === 0 && filter === "all" ? (
        <div className="empty-state" role="status">
          <h2>{t("library.empty.title")}</h2>
          <p>{t("library.empty.description")}</p>
        </div>
      ) : rows.length === 0 ? (
        // IMP5-T03 (`M07`): hay datos (u otra página/filtro) pero esta
        // consulta no devuelve filas: «Sin resultados», nunca «Todavía no hay
        // documentos».
        <div className="empty-state" role="status">
          <h2>{t("state.empty.title")}</h2>
          <p>{t("state.empty.description")}</p>
        </div>
      ) : (
        <div className="table-scroll">
          <table className="data-table receipt-table">
            <thead>
              <tr>
                <th scope="col">{t("library.table.receiptType")}</th>
                <th scope="col">{t("library.table.number")}</th>
                <th scope="col">{t("library.table.issuer")}</th>
                <th scope="col">{t("library.table.date")}</th>
                <th scope="col">{t("library.table.total")}</th>
                <th scope="col">{t("common.actions")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(({ document, receipt, type }) => {
                const number = receipt?.receipt_number || document.title;
                const issuer = receipt?.issuer_name || "—";
                const ruc = receipt?.issuer_ruc || "";
                const date = receipt?.issue_date || document.document_date || "—";
                const money = `${receipt?.currency || "PEN"} ${formatMoney(receipt?.total_amount)}`;
                return (
                  <tr key={document.id}>
                    <td>
                      <span className="receipt-badge">{t(`receipt.type.${type}` as TranslationKey)}</span>
                    </td>
                    <td>
                      <a href={`/documents/${encodeURIComponent(document.id)}`}>{number}</a>
                    </td>
                    <td>
                      {issuer}
                      {ruc ? <span className="cell-secondary">{ruc}</span> : null}
                    </td>
                    <td>{date}</td>
                    <td>{money}</td>
                    <td className="table-actions">
                      {canDeleteDocument(user, document) ? (
                        <ReceiptDeleteButton documentId={document.id} title={number} />
                      ) : null}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {total > PAGE_SIZE ? (
        <nav className="pagination" aria-label={t("library.pagination.label")}>
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((current) => Math.max(1, current - 1))}
          >
            {t("library.pagination.prev")}
          </button>
          <span>
            {page} / {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((current) => Math.min(totalPages, current + 1))}
          >
            {t("library.pagination.next")}
          </button>
        </nav>
      ) : null}

      {folderImport.importOpen ? (
        <ImportFolderDialog
          state={folderImport.importState}
          onImport={(payload) => {
            void folderImport.importManual(payload);
          }}
          onImportBatch={(payload) => {
            void folderImport.importSelection(payload);
          }}
          onClose={folderImport.closeImport}
        />
      ) : null}
    </section>
  );
}
