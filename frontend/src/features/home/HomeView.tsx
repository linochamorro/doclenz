/**
 * Inicio real (IMP-T02): consume `GET /api/v1/receipts/summary` y muestra
 * tarjetas de totales, acumulado por moneda, comprobantes recientes y
 * accesos rápidos. Estados: carga, error, vacío accionable y normal.
 *
 * `IMP8-T01` (`CA-01`): los accesos rápidos ejecutan la acción real — subir un
 * comprobante con el selector nativo y progreso vivo en Inicio, abrir el mismo
 * `ImportFolderDialog` de Biblioteca sin navegar, o ir a Búsqueda con el campo
 * enfocado — conservando la apariencia de Dirección A (`.quick-link`).
 */

import { FolderInput, Search, Upload } from "lucide-react";
import { useRef, type ChangeEvent } from "react";
import { Link } from "react-router-dom";

import { useReceiptsSummary } from "../../shared/api/hooks";
import type { ReceiptSummary } from "../../shared/api/v1-planned-types";
import { canImportFolder } from "../../shared/domain/rbac";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { formatDateDMY } from "../../shared/ui/dates";
import { useAuth } from "../auth/AuthProvider";
import { ImportFolderDialog } from "../library/components/ImportFolderDialog";
import { UploadProgressMeter } from "../library/components/UploadProgressMeter";
import { useFolderImportWorkflow } from "../library/importWorkflow";
import { useReceiptUpload } from "../library/uploadWorkflow";

/** Extensiones aceptadas por la recepción de comprobantes (`ADR-002`). */
const UPLOAD_ACCEPT = ".pdf,.png,.jpg,.jpeg,.webp";

function SummaryCards({ summary }: { summary: ReceiptSummary }) {
  const { t } = useI18n();

  return (
    <div className="home-cards">
      <article className="panel summary-card">
        <h2>{t("home.card.total")}</h2>
        <p className="summary-value">{summary.total_count}</p>
      </article>
      <article className="panel summary-card">
        <h2>{t("home.card.boletas")}</h2>
        <p className="summary-value">{summary.boleta_count}</p>
      </article>
      <article className="panel summary-card">
        <h2>{t("home.card.facturas")}</h2>
        <p className="summary-value">{summary.factura_count}</p>
      </article>
      <article className="panel summary-card">
        <h2>{t("home.card.currencies")}</h2>
        {summary.totals_by_currency.length > 0 ? (
          <ul className="summary-currencies">
            {summary.totals_by_currency.map((entry) => (
              <li key={entry.currency}>
                <span className="currency-code">{entry.currency}</span>{" "}
                <span className="currency-total">{entry.total}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="summary-empty-value">{t("home.noCurrency")}</p>
        )}
      </article>
    </div>
  );
}

function RecentTable({ summary }: { summary: ReceiptSummary }) {
  const { t } = useI18n();

  return (
    <section className="panel home-recent">
      <h2>{t("home.recent.title")}</h2>
      <div className="table-scroll">
        <table className="data-table">
          <caption className="sr-only">{t("home.recent.title")}</caption>
          <thead>
            <tr>
              <th scope="col">{t("home.recent.type")}</th>
              <th scope="col">{t("home.recent.number")}</th>
              <th scope="col">{t("home.recent.issuer")}</th>
              <th scope="col">{t("home.recent.date")}</th>
              <th scope="col">{t("home.recent.total")}</th>
            </tr>
          </thead>
          <tbody>
            {summary.recent.map((receipt) => (
              <tr key={receipt.id}>
                <td>
                  <span className="receipt-badge">
                    {receipt.receipt_type === "factura"
                      ? t("receipt.type.factura")
                      : t("receipt.type.boleta")}
                  </span>
                </td>
                <td>{receipt.receipt_number ?? "—"}</td>
                <td>{receipt.issuer_name ?? "—"}</td>
                <td>{formatDateDMY(receipt.issue_date) ?? "—"}</td>
                <td>
                  {receipt.total_amount ?? "—"} {receipt.currency}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function HomeView() {
  const { t } = useI18n();
  const { user } = useAuth();
  const { data, isPending, isError } = useReceiptsSummary();
  // `IMP8-T01`: mismos flujos que Biblioteca; Inicio solo consume su API.
  const uploadWorkflow = useReceiptUpload();
  const folderImport = useFolderImportWorkflow();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const importAllowed = canImportFolder(user);
  const uploading = uploadWorkflow.progress !== null;
  // `A03`: los dos flujos de Inicio navegan por su cuenta; se excluyen entre
  // sí para que no compitan dos navegaciones.
  const importing =
    folderImport.importOpen || folderImport.importState.kind === "loading";

  function handleUploadClick() {
    // El selector nativo se abre de forma síncrona dentro del gesto de clic.
    uploadWorkflow.clearError();
    fileInputRef.current?.click();
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      void uploadWorkflow.upload(file);
    }
  }

  return (
    <section className="view home-view">
      <header className="view-header">
        <h1>{t("view.home.title")}</h1>
        <p className="view-subtitle">{t("view.home.subtitle")}</p>
      </header>

      {isPending ? (
        <p className="state-loading" role="status">
          {t("common.loading")}
        </p>
      ) : null}

      {isError ? (
        <div className="empty-state" role="alert">
          <h2>{t("state.error.title")}</h2>
          <p>{t("state.error.description")}</p>
        </div>
      ) : null}

      {data && !isPending && !isError ? (
        data.total_count === 0 && data.recent.length === 0 ? (
          <div className="empty-state" role="status">
            <h2>{t("home.empty.title")}</h2>
            <p>{t("home.empty.description")}</p>
            <Link className="button-primary" to="/library">
              {t("home.empty.action")}
            </Link>
          </div>
        ) : (
          <div className="home-layout">
            <SummaryCards summary={data} />
            <RecentTable summary={data} />
          </div>
        )
      ) : null}

      <section className="panel home-quick" aria-label={t("home.quick.title")}>
        <h2>{t("home.quick.title")}</h2>
        <div className="home-quick-links">
          <button
            type="button"
            className="quick-link"
            onClick={handleUploadClick}
            disabled={uploading || importing}
            aria-busy={uploading || importing}
          >
            <Upload size={18} aria-hidden={true} />
            <span>{t("home.quick.upload")}</span>
          </button>
          <input
            ref={fileInputRef}
            data-testid="home-upload-input"
            className="visually-hidden-file"
            type="file"
            accept={UPLOAD_ACCEPT}
            aria-hidden="true"
            tabIndex={-1}
            onChange={handleFileChange}
          />
          {importAllowed ? (
            <button
              type="button"
              className="quick-link"
              onClick={folderImport.openImport}
              disabled={uploading || importing}
              aria-busy={uploading}
            >
              <FolderInput size={18} aria-hidden={true} />
              <span>{t("home.quick.import")}</span>
            </button>
          ) : null}
          <Link className="quick-link" to="/search?focus=query">
            <Search size={18} aria-hidden={true} />
            <span>{t("home.quick.search")}</span>
          </Link>
        </div>

        {uploadWorkflow.progress ? (
          <UploadProgressMeter
            progress={uploadWorkflow.progress}
            testId="home-upload-progress"
          />
        ) : null}
        {uploadWorkflow.errorKey ? (
          <p className="form-error home-upload-error" role="alert">
            {t(uploadWorkflow.errorKey)}
          </p>
        ) : null}
      </section>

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
          onPickNativeFolder={folderImport.pickNativeFolder}
          onPreviewNativeFolder={folderImport.previewNativeFolder}
        />
      ) : null}
    </section>
  );
}
