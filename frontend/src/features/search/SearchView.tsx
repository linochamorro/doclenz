/** Búsqueda híbrida con filtros combinables, paginación completa y citas. */

import { useEffect, useMemo, useState } from "react";

import { useProfiles, useSearch } from "../../shared/api/hooks";
import type { SearchRequest } from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { QueryPanel } from "../query/QueryPanel";
import { ResultCard } from "./components/ResultCard";
import { SearchFilters, emptyFilters, type FilterValues } from "./components/SearchFilters";
import { termsFromQuery } from "./components/SafeHighlight";

const DEFAULT_PAGE_SIZE = 20;

interface SubmittedSearch {
  query: string;
  filters: FilterValues;
}

/** Separa la frase entre comillas del resto de términos de la consulta. */
function parseQuery(raw: string): { text: string; phrase: string } {
  let phrase = "";
  const text = raw
    .replace(/"([^"]+)"/g, (_match, captured: string) => {
      const clean = captured.trim();
      if (clean !== "" && phrase === "") {
        phrase = clean;
      }
      return " ";
    })
    .replace(/\s+/g, " ")
    .trim();
  return { text, phrase };
}

function optional(value: string): string | null {
  const trimmed = value.trim();
  return trimmed === "" ? null : trimmed;
}

export function SearchView() {
  const { t } = useI18n();
  const profilesQuery = useProfiles();

  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState<FilterValues>(emptyFilters);
  const [submitted, setSubmitted] = useState<SubmittedSearch | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(DEFAULT_PAGE_SIZE);

  const activeRequest = useMemo<SearchRequest>(() => {
    const parsed = parseQuery(submitted?.query ?? "");
    return {
      query: parsed.text,
      // IMP-T03: el filtro de tipo de comprobante se envía como `profile_id`
      // cuando no se ha elegido un perfil explícito en el selector legacy.
      profile_id:
        optional(submitted?.filters.profile_id ?? "") ??
        optional(submitted?.filters.receipt_type ?? ""),
      date_eq: optional(submitted?.filters.date_eq ?? ""),
      date_from: optional(submitted?.filters.date_from ?? ""),
      date_to: optional(submitted?.filters.date_to ?? ""),
      phrase: optional(submitted?.filters.phrase ?? "") ?? optional(parsed.phrase),
      mode: submitted?.filters.mode ?? "hybrid",
      page,
      page_size: pageSize,
    };
  }, [submitted, page, pageSize]);

  const searchQuery = useSearch(activeRequest);

  // El backend comunica el tamaño de página efectivo; se adopta para paginar.
  const reportedSize = searchQuery.data?.page_size;
  useEffect(() => {
    if (reportedSize !== undefined && reportedSize > 0 && reportedSize !== pageSize) {
      setPageSize(reportedSize);
    }
  }, [reportedSize, pageSize]);

  const terms = useMemo(() => termsFromQuery(submitted?.query ?? ""), [submitted]);
  const items = searchQuery.data?.items ?? [];
  const total = searchQuery.data?.total ?? 0;
  const currentPage = searchQuery.data?.page ?? page;
  const lastPage = Math.max(1, Math.ceil(total / pageSize));
  const start = total === 0 ? 0 : (currentPage - 1) * pageSize + 1;
  const end = Math.min(currentPage * pageSize, total);

  function handleSubmit() {
    setPage(1);
    setSubmitted({ query, filters });
  }

  function goToPage(next: number) {
    setPage(Math.min(Math.max(1, next), lastPage));
  }

  return (
    <section className="view">
      <header className="view-header">
        <h1>{t("view.search.title")}</h1>
        <p className="view-subtitle">{t("view.search.subtitle")}</p>
      </header>

      <SearchFilters
        profiles={profilesQuery.data?.items ?? []}
        query={query}
        filters={filters}
        onQueryChange={setQuery}
        onFiltersChange={(patch) => setFilters((current) => ({ ...current, ...patch }))}
        onSubmit={handleSubmit}
      />

      <section className="search-results" aria-label={t("search.results.title")}>
        <div className="toolbar">
          <h2>{t("search.results.title")}</h2>
          <span className="counter" aria-live="polite">
            {t("search.pagination.summary", { start, end, total })}
          </span>
        </div>

        {searchQuery.isPending ? (
          <p className="state-loading" role="status">
            {t("common.loading")}
          </p>
        ) : searchQuery.isError ? (
          <div className="empty-state" role="alert">
            <h2>{t("state.error.title")}</h2>
            <p>{t("state.error.description")}</p>
          </div>
        ) : items.length === 0 ? (
          <div className="empty-state" role="status">
            <h2>{t("search.empty.title")}</h2>
            <p>{t("search.empty.description")}</p>
          </div>
        ) : (
          <ol className="result-list">
            {items.map((result, index) => (
              <ResultCard
                key={`${result.document_id}-${result.page}-${index}`}
                result={result}
                terms={terms}
              />
            ))}
          </ol>
        )}

        {!searchQuery.isPending && !searchQuery.isError && total > 0 ? (
          <nav className="pagination" aria-label={t("search.pagination.label")}>
            <button
              type="button"
              disabled={currentPage <= 1}
              onClick={() => goToPage(1)}
            >
              {t("search.pagination.first")}
            </button>
            <button
              type="button"
              disabled={currentPage <= 1}
              onClick={() => goToPage(currentPage - 1)}
            >
              {t("search.pagination.prev")}
            </button>
            <button
              type="button"
              disabled={currentPage >= lastPage}
              onClick={() => goToPage(currentPage + 1)}
            >
              {t("search.pagination.next")}
            </button>
            <button
              type="button"
              disabled={currentPage >= lastPage}
              onClick={() => goToPage(lastPage)}
            >
              {t("search.pagination.last")}
            </button>
          </nav>
        ) : null}
      </section>

      <QueryPanel />
    </section>
  );
}
