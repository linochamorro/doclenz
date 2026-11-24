/**
 * Inicio real (IMP-T02): consume `GET /api/v1/receipts/summary` y muestra
 * tarjetas de totales, acumulado por moneda, comprobantes recientes y
 * accesos rápidos. Estados: carga, error, vacío accionable y normal.
 */

import { FolderInput, Search, Upload } from "lucide-react";
import { Link } from "react-router-dom";

import { useReceiptsSummary } from "../../shared/api/hooks";
import type { ReceiptSummary } from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";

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
                <td>{receipt.issue_date ?? "—"}</td>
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

function QuickLinks() {
  const { t } = useI18n();

  return (
    <section className="panel home-quick" aria-label={t("home.quick.title")}>
      <h2>{t("home.quick.title")}</h2>
      <div className="home-quick-links">
        <Link className="quick-link" to="/library">
          <Upload size={18} aria-hidden={true} />
          <span>{t("home.quick.upload")}</span>
        </Link>
        <Link className="quick-link" to="/library">
          <FolderInput size={18} aria-hidden={true} />
          <span>{t("home.quick.import")}</span>
        </Link>
        <Link className="quick-link" to="/search">
          <Search size={18} aria-hidden={true} />
          <span>{t("home.quick.search")}</span>
        </Link>
      </div>
    </section>
  );
}

export function HomeView() {
  const { t } = useI18n();
  const { data, isPending, isError } = useReceiptsSummary();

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

      <QuickLinks />
    </section>
  );
}
