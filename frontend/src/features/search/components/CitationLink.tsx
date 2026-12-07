/**
 * Cita verificable `[documento, página, fragmento]` como texto y enlace al
 * visor. El fragmento se toma del `chunk_index` que expone el DTO (`A05`);
 * nunca se deduce del último número del texto de la cita, porque importes y
 * RUC también son números y llevarían a un fragmento equivocado.
 */

import type { MouseEvent as ReactMouseEvent } from "react";
import { Link, useInRouterContext } from "react-router-dom";

import { useI18n } from "../../../shared/i18n/I18nProvider";

export interface CitationLinkProps {
  documentId: string;
  title: string;
  page: number;
  citation: string;
  /** Índice real del chunk en el backend; si falta, se enlaza solo la página. */
  chunkIndex?: number;
  matchType?: string;
  /** `IMP13-T02` (`CA-05`): notifica la apertura antes de navegar. */
  onOpen?: () => void;
}

export function CitationLink({
  documentId,
  title,
  page,
  citation,
  chunkIndex,
  matchType,
  onOpen,
}: CitationLinkProps) {
  const { t } = useI18n();
  const inRouter = useInRouterContext();
  const base = `/documents/${encodeURIComponent(documentId)}?page=${page}`;
  const href =
    chunkIndex !== undefined ? `${base}&chunk=${encodeURIComponent(String(chunkIndex))}` : base;
  const chunkLabel =
    chunkIndex !== undefined ? `, ${t("citation.chunk")} ${chunkIndex}` : "";

  /**
   * `IMP13-T02` Loop 1 (`H-01`): el clic primario sin modificadores marca la
   * restauración y deja que `Link` navegue por el Router (SPA). Ctrl/meta/shift
   * o botón secundario conservan el comportamiento nativo del navegador.
   */
  function handleClick(event: ReactMouseEvent<HTMLAnchorElement>) {
    if (
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    onOpen?.();
  }

  const label = (
    <>
      [{title}, {t("citation.page")} {page}
      {chunkLabel}]
    </>
  );

  return (
    <span className="citation">
      {inRouter ? (
        <Link className="citation-link" to={href} title={citation} onClick={handleClick}>
          {label}
        </Link>
      ) : (
        <a className="citation-link" href={href} title={citation} onClick={handleClick}>
          {label}
        </a>
      )}
      {matchType ? (
        <span className="citation-meta">{t("search.matchType")}: {matchType}</span>
      ) : null}
    </span>
  );
}
