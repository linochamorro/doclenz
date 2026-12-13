/**
 * IMP10-T02 (`CA-05`) — cola de revisión de los resultados seleccionados.
 *
 * Permite revisar en conjunto sin perder la búsqueda: panel embebido con
 * índice `X de N`, resumen de cada comprobante, navegación anterior/siguiente y
 * enlace de cita al visor. La tarjeta correspondiente se resalta y se desplaza
 * dentro de la lista (lo hace `SearchView` con `scrollIntoView`).
 */

import type { SearchResult } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";
import { formatDateDMY } from "../../../shared/ui/dates";
import { formatMoney } from "../../receipts/receiptModel";
import { CitationLink } from "./CitationLink";

export interface SelectionQueueProps {
  results: SearchResult[];
  index: number;
  onPrev: () => void;
  onNext: () => void;
  onClose: () => void;
  onGoTo: (index: number) => void;
  /** `IMP13-T02` (`CA-05`): avisa que se abre el documento citado. */
  onOpenDocument?: () => void;
}

function resultLabel(result: SearchResult): string {
  const receipt = result.receipt ?? null;
  return receipt?.receipt_number || result.title;
}

export function SelectionQueue({
  results,
  index,
  onPrev,
  onNext,
  onClose,
  onGoTo,
  onOpenDocument,
}: SelectionQueueProps) {
  const { t } = useI18n();
  if (results.length === 0) {
    return null;
  }
  const safeIndex = Math.min(Math.max(index, 0), results.length - 1);
  const current = results[safeIndex];
  const receipt = current.receipt ?? null;
  const chunkIndex = current.chunk_index;

  return (
    <section
      className="selection-queue panel"
      data-testid="search-queue"
      aria-label={t("selection.queue.title")}
    >
      <div className="selection-queue-header">
        <h3>{t("selection.queue.title")}</h3>
        <button
          type="button"
          className="button-secondary button-compact"
          aria-label={t("selection.queue.close")}
          onClick={onClose}
        >
          {t("common.close")}
        </button>
      </div>

      <p className="selection-queue-position" aria-live="polite">
        {t("selection.queue.position", {
          current: safeIndex + 1,
          total: results.length,
        })}
      </p>

      <ol className="selection-queue-list">
        {results.map((result, position) => (
          <li key={`${result.document_id}-${position}`}>
            <button
              type="button"
              className={
                position === safeIndex
                  ? "selection-queue-item selection-queue-item-active"
                  : "selection-queue-item"
              }
              aria-current={position === safeIndex ? "true" : undefined}
              onClick={() => onGoTo(position)}
            >
              <span className="selection-queue-item-index">{position + 1}</span>
              <span className="selection-queue-item-title">{resultLabel(result)}</span>
            </button>
          </li>
        ))}
      </ol>

      <div className="selection-queue-summary">
        {receipt ? (
          <dl className="result-receipt-grid">
            <div className="result-field">
              <dt>{t("receiptField.receipt_type")}</dt>
              <dd>{t(`receipt.type.${receipt.receipt_type}` as TranslationKey)}</dd>
            </div>
            <div className="result-field">
              <dt>{t("receiptField.issuer_name")}</dt>
              <dd>{receipt.issuer_name || "—"}</dd>
            </div>
            <div className="result-field">
              <dt>{t("receiptField.issue_date")}</dt>
              <dd>{formatDateDMY(receipt.issue_date) ?? "—"}</dd>
            </div>
            <div className="result-field result-field-total">
              <dt>{t("receiptField.total_amount")}</dt>
              <dd>
                {receipt.currency || "PEN"} {formatMoney(receipt.total_amount)}
              </dd>
            </div>
          </dl>
        ) : (
          <p className="selection-queue-fallback">{current.snippet}</p>
        )}

        <CitationLink
          documentId={current.document_id}
          title={current.title}
          page={current.page}
          citation={current.citation}
          chunkIndex={chunkIndex}
          onOpen={onOpenDocument}
        />
      </div>

      <div className="selection-queue-actions">
        <button
          type="button"
          className="button-secondary"
          disabled={safeIndex <= 0}
          onClick={onPrev}
        >
          {t("selection.queue.prev")}
        </button>
        <button
          type="button"
          className="button-secondary"
          disabled={safeIndex >= results.length - 1}
          onClick={onNext}
        >
          {t("selection.queue.next")}
        </button>
      </div>
    </section>
  );
}
