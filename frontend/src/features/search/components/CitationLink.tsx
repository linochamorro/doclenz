/**
 * Cita verificable `[documento, página, fragmento]` como texto y enlace al
 * visor. El índice de fragmento se deriva de la cadena de cita del DTO cuando
 * no se aporta explícitamente, de modo que el destino incluye `page` y `chunk`.
 */

import { useI18n } from "../../../shared/i18n/I18nProvider";

export interface CitationLinkProps {
  documentId: string;
  title: string;
  page: number;
  citation: string;
  chunk?: number;
  score?: number;
  matchType?: string;
}

function deriveChunk(citation: string, explicit?: number): number {
  if (explicit !== undefined) {
    return explicit;
  }
  const numbers = citation.match(/\d+/g);
  return numbers && numbers.length > 0 ? Number(numbers[numbers.length - 1]) : 1;
}

export function CitationLink({
  documentId,
  title,
  page,
  citation,
  chunk,
  score,
  matchType,
}: CitationLinkProps) {
  const { t } = useI18n();
  const chunkIndex = deriveChunk(citation, chunk);
  const href = `/documents/${encodeURIComponent(documentId)}?page=${page}&chunk=${chunkIndex}`;

  return (
    <span className="citation">
      <a className="citation-link" href={href}>
        [{title}, {t("citation.page")} {page}, {t("citation.chunk")} {chunkIndex}]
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
