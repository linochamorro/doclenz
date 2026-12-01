/** Tarjeta de un resultado: fragmento resaltado de forma segura y su cita. */

import type { SearchResult } from "../../../shared/api/v1-planned-types";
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
}

export function ResultCard({ result, terms }: ResultCardProps) {
  const extended = result as ResultWithMatchType;
  const matchType = extended.match_type ?? extended.matchType;
  const chunkIndex = extended.chunk_index ?? extended.chunkIndex;

  return (
    <li className="result-card panel">
      <h3 className="result-title">{result.title}</h3>
      <p className="result-snippet">
        <SafeHighlight text={result.snippet} terms={terms} />
      </p>
      <CitationLink
        documentId={result.document_id}
        title={result.title}
        page={result.page}
        citation={result.citation}
        chunkIndex={chunkIndex}
        score={result.score}
        matchType={matchType}
      />
    </li>
  );
}
