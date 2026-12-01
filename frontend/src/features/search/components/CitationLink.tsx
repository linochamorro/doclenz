/**
 * Cita verificable `[documento, página, fragmento]` como texto y enlace al
 * visor. El fragmento se toma del `chunk_index` que expone el DTO (`A05`);
 * nunca se deduce del último número del texto de la cita, porque importes y
 * RUC también son números y llevarían a un fragmento equivocado.
 */

import { useI18n } from "../../../shared/i18n/I18nProvider";

export interface CitationLinkProps {
  documentId: string;
  title: string;
  page: number;
  citation: string;
  /** Índice real del chunk en el backend; si falta, se enlaza solo la página. */
  chunkIndex?: number;
  score?: number;
  matchType?: string;
}

export function CitationLink({
  documentId,
  title,
  page,
  citation,
  chunkIndex,
  score,
  matchType,
}: CitationLinkProps) {
  const { t } = useI18n();
  const base = `/documents/${encodeURIComponent(documentId)}?page=${page}`;
  const href =
    chunkIndex !== undefined ? `${base}&chunk=${encodeURIComponent(String(chunkIndex))}` : base;
  const chunkLabel =
    chunkIndex !== undefined ? `, ${t("citation.chunk")} ${chunkIndex}` : "";

  return (
    <span className="citation">
      <a className="citation-link" href={href} title={citation}>
        [{title}, {t("citation.page")} {page}
        {chunkLabel}]
      </a>
      {score !== undefined ? (
        <span className="citation-meta">{t("search.score")}: {score}</span>
      ) : null}
      {matchType ? (
        <span className="citation-meta">{t("search.matchType")}: {matchType}</span>
      ) : null}
    </span>
  );
}
