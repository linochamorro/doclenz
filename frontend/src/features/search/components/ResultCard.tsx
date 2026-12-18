/**
 * Tarjeta de un resultado de búsqueda.
 *
 * IMP6-T02 (`CA-03`): cuando el backend enriquece el resultado con la ficha
 * estructurada (`SearchResult.receipt`), se muestra una ficha limpia y
 * escaneable del comprobante (tipo, serie-correlativo, emisor/RUC, fecha,
 * moneda, subtotal/IGV/total e ítems coincidentes). El OCR crudo solo se usa
 * como respaldo cuando el comprobante no tiene ficha estructurada.
 */

import type { SearchResult } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";
import { formatDateDMY } from "../../../shared/ui/dates";
import { formatMoney } from "../../receipts/receiptModel";
import { CitationLink } from "./CitationLink";
import { SafeHighlight } from "./SafeHighlight";

type ResultWithMatchType = SearchResult & {
  match_type?: string;
  matchType?: string;
  /** `A05`: el DTO de búsqueda expone el chunk real de la cita. */
  chunk_index?: number;
  chunkIndex?: number;
};

export interface ResultCardProps {
  result: SearchResult;
  terms: string[];
  /** `CA-05`: muestra el checkbox de selección de la tarjeta. */
  selectable?: boolean;
  /** `CA-05`: estado del checkbox (selección por `document_id`). */
  selected?: boolean;
  /** `CA-05`: tarjeta enfocada por la cola «Ver seleccionados». */
  current?: boolean;
  onSelectedChange?: (selected: boolean) => void;
  /** `IMP13-T02` (`CA-05`): avisa que se abre el documento (marca restauración). */
  onOpenDocument?: () => void;
  /** `IMP24-T02` (`CA-02`): resaltado literal sensible a tildes. */
  exact?: boolean;
  /** Ancla estable para `scrollIntoView` desde la cola de revisión. */
  domId?: string;
}

/** `A03`: extracto de contexto acotado (el backend ya entrega ~180 caracteres). */
const CONTEXT_SNIPPET_LIMIT = 220;

function contextSnippet(snippet: string): string {
  const text = snippet.trim().replace(/\s+/g, " ");
  return text.length > CONTEXT_SNIPPET_LIMIT
    ? `${text.slice(0, CONTEXT_SNIPPET_LIMIT - 1).trimEnd()}…`
    : text;
}

export function ResultCard({
  result,
  terms,
  selectable = false,
  selected = false,
  current = false,
  onSelectedChange,
  onOpenDocument,
  exact = false,
  domId,
}: ResultCardProps) {
  const { t } = useI18n();
  const extended = result as ResultWithMatchType;
  const matchType = extended.match_type ?? extended.matchType;
  const chunkIndex = extended.chunk_index ?? extended.chunkIndex;
  const receipt = result.receipt ?? null;
  const title = receipt?.receipt_number || result.title;
  const cardClass = [
    "result-card",
    "panel",
    selectable ? "result-card-selectable" : "",
    selected ? "result-card-selected" : "",
    current ? "result-card-current" : "",
  ]
    .filter(Boolean)
    .join(" ");

  const checkbox = selectable ? (
    <input
      type="checkbox"
      className="result-select"
      data-testid="search-card-select"
      aria-label={t("selection.row.select", { title })}
      checked={selected}
      onChange={(event) => onSelectedChange?.(event.target.checked)}
    />
  ) : null;

  const citation = (
    <CitationLink
      documentId={result.document_id}
      title={result.title}
      page={result.page}
      citation={result.citation}
      chunkIndex={chunkIndex}
      matchType={matchType}
      onOpen={onOpenDocument}
    />
  );

  if (!receipt) {
    return (
      <li className={cardClass} id={domId}>
        {checkbox}
        <h3 className="result-title">{result.title}</h3>
        <p className="result-snippet">
          <SafeHighlight text={result.snippet} terms={terms} exact={exact} />
        </p>
        {citation}
      </li>
    );
  }

  const seriesCorrelative = [receipt.series, receipt.correlative].filter(Boolean).join("-");
  const number = receipt.receipt_number || seriesCorrelative || result.title;
  const matchedItems = receipt.matched_items ?? [];
  const typeKey = `receipt.type.${receipt.receipt_type}` as TranslationKey;
  // `A03`: coincidencia solo en OCR → una línea de contexto, no el bloque completo.
  const matchContext =
    matchedItems.length === 0 && result.snippet.trim() !== ""
      ? contextSnippet(result.snippet)
      : null;

  return (
    <li className={cardClass} id={domId}>
      {checkbox}
      <div className="result-receipt-header">
        <span className="receipt-badge">{t(typeKey)}</span>
        <h3 className="result-title">{number}</h3>
      </div>

      <dl className="result-receipt-grid">
        <div className="result-field">
          <dt>{t("receiptField.issuer_name")}</dt>
          <dd>{receipt.issuer_name || "—"}</dd>
        </div>
        <div className="result-field">
          <dt>{t("receiptField.issuer_ruc")}</dt>
          <dd>{receipt.issuer_ruc || "—"}</dd>
        </div>
        <div className="result-field">
          <dt>{t("receiptField.issue_date")}</dt>
          <dd>{formatDateDMY(receipt.issue_date) ?? "—"}</dd>
        </div>
        <div className="result-field">
          <dt>{t("receiptField.currency")}</dt>
          <dd>{receipt.currency || "PEN"}</dd>
        </div>
        <div className="result-field">
          <dt>{t("receiptField.subtotal")}</dt>
          <dd>{formatMoney(receipt.subtotal)}</dd>
        </div>
        <div className="result-field">
          <dt>{t("receiptField.tax_igv")}</dt>
          <dd>{formatMoney(receipt.tax_igv)}</dd>
        </div>
        <div className="result-field result-field-total">
          <dt>{t("receiptField.total_amount")}</dt>
          <dd>{formatMoney(receipt.total_amount)}</dd>
        </div>
      </dl>

      {matchContext ? (
        <p className="result-match-context">
          <span className="result-match-label">{t("search.matchContext")}: </span>
          <SafeHighlight text={matchContext} terms={terms} exact={exact} />
        </p>
      ) : null}

      {matchedItems.length > 0 ? (
        <div className="result-items">
          <h4>{t("viewer.receipt.section.items")}</h4>
          <ul>
            {matchedItems.map((item) => (
              <li key={`${item.line_number}-${item.description}`}>
                <span className="result-item-line">{item.line_number}</span>
                <span className="result-item-description">
                  <SafeHighlight text={item.description} terms={terms} exact={exact} />
                </span>
                {item.quantity ? (
                  <span className="cell-secondary">
                    {item.quantity}
                    {item.unit ? ` ${item.unit}` : ""}
                  </span>
                ) : null}
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {citation}
    </li>
  );
}
