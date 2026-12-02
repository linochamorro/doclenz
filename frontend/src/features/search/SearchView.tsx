/**
 * Búsqueda híbrida con filtros combinables, paginación completa, citas y
 * exportación Excel del subconjunto filtrado (`IMP6-T02 · CA-04/CA-05`).
 *
 * `IMP6-T03-A01`: la consulta solo se lanza tras un envío válido (texto o al
 * menos un filtro). Al montar se muestra un estado inicial y no se consulta la
 * biblioteca; `SearchResults` es el único componente que invoca `useSearch`.
 */

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { useExportReceiptsXlsx, useSearch } from "../../shared/api/hooks";
import type {
  ExportReceiptsParams,
  SearchRequest,
} from "../../shared/api/v1-planned-types";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { QueryPanel } from "../query/QueryPanel";
import { ResultCard } from "./components/ResultCard";
import {
  SearchFilters,
  emptyFilters,
  hasActiveFilters,
  hasSearchInput,
  type FilterValues,
} from "./components/SearchFilters";
import { termsFromQuery } from "./components/SafeHighlight";

const DEFAULT_PAGE_SIZE = 20;

interface SubmittedSearch {
  query: string;
  filters: FilterValues;
}

type ExportState =
  | { kind: "idle" }
  | { kind: "success"; filename: string }
  | { kind: "error" };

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

interface SearchResultsProps {
  /** Consulta ya validada (sin `page`/`page_size`, los gestiona el panel). */
  baseRequest: SearchRequest;
  terms: string[];
}

/**
 * `A01`: componente que ejecuta `useSearch`. Solo se monta cuando hay una
 * búsqueda válida, de modo que la carga inicial de `/search` no emite ninguna
 * petición ni pinta la biblioteca completa.
 */
function SearchResults({ baseRequest, terms }: SearchResultsProps) {
  const { t } = useI18n();
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(DEFAULT_PAGE_SIZE);

  const request = useMemo<SearchRequest>(
    () => ({ ...baseRequest, page, page_size: pageSize }),
    [baseRequest, page, pageSize],
  );
  const searchQuery = useSearch(request);

  // El backend comunica el tamaño de página efectivo; se adopta para paginar.
  const reportedSize = searchQuery.data?.page_size;
  useEffect(() => {
    if (reportedSize !== undefined && reportedSize > 0 && reportedSize !== pageSize) {
      setPageSize(reportedSize);
    }
  }, [reportedSize, pageSize]);

  const items = searchQuery.data?.items ?? [];
  const total = searchQuery.data?.total ?? 0;
  const currentPage = searchQuery.data?.page ?? page;
  const lastPage = Math.max(1, Math.ceil(total / pageSize));
  const start = total === 0 ? 0 : (currentPage - 1) * pageSize + 1;
  const end = Math.min(currentPage * pageSize, total);

  function goToPage(next: number) {
    setPage(Math.min(Math.max(1, next), lastPage));
  }

  return (
    <>
      <p className="counter search-counter" aria-live="polite">
        {t("search.pagination.summary", { start, end, total })}
      </p>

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
          <button type="button" disabled={currentPage <= 1} onClick={() => goToPage(1)}>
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
    </>
  );
}

export function SearchView() {
  const { t } = useI18n();
  const exportReceipts = useExportReceiptsXlsx();
  // `IMP8-T01` (`CA-01`): «Buscar» desde Inicio llega con `?focus=query`.
  // Solo esa visita enfoca el campo; una visita normal no roba el foco.
  const [searchParams] = useSearchParams();
  const focusQuery = searchParams.get("focus") === "query";

  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState<FilterValues>(emptyFilters);
  const [submitted, setSubmitted] = useState<SubmittedSearch | null>(null);
  const [submitCount, setSubmitCount] = useState(0);
  const [requiredError, setRequiredError] = useState(false);
  const [exportState, setExportState] = useState<ExportState>({ kind: "idle" });

  useEffect(() => {
    if (!focusQuery) {
      return;
    }
    document.getElementById("search-query")?.focus();
  }, [focusQuery]);

  const baseRequest = useMemo<SearchRequest>(() => {
    const parsed = parseQuery(submitted?.query ?? "");
    return {
      query: parsed.text,
      // IMP-T03: el filtro de tipo de comprobante se envía como `profile_id`
      // (el backend persiste boleta/factura en ese campo).
      profile_id: optional(submitted?.filters.receipt_type ?? ""),
      date_from: optional(submitted?.filters.date_from ?? ""),
      date_to: optional(submitted?.filters.date_to ?? ""),
      // IMP6-T02 (`CA-04`): rango de montos sobre comprobantes confirmados.
      amount_min: optional(submitted?.filters.amount_min ?? ""),
      amount_max: optional(submitted?.filters.amount_max ?? ""),
      phrase: optional(submitted?.filters.phrase ?? "") ?? optional(parsed.phrase),
      mode: submitted?.filters.mode ?? "hybrid",
      page: 1,
      page_size: DEFAULT_PAGE_SIZE,
    };
  }, [submitted]);

  const filtersActive = submitted !== null && hasActiveFilters(submitted.filters);

  /** `CA-05`: exporta con los filtros de la búsqueda ejecutada. */
  const exportParams = useMemo<ExportReceiptsParams>(() => {
    const applied = submitted?.filters;
    const parsed = parseQuery(submitted?.query ?? "");
    const receiptType =
      applied?.receipt_type === "boleta" || applied?.receipt_type === "factura"
        ? applied.receipt_type
        : null;
    return {
      receipt_type: receiptType,
      date_from: optional(applied?.date_from ?? ""),
      date_to: optional(applied?.date_to ?? ""),
      amount_min: optional(applied?.amount_min ?? ""),
      amount_max: optional(applied?.amount_max ?? ""),
      q: optional(parsed.text),
    };
  }, [submitted]);

  const terms = useMemo(() => termsFromQuery(submitted?.query ?? ""), [submitted]);

  function handleSubmit() {
    // `A01`: sin texto, frase ni filtros no se consulta ni se pinta nada.
    if (!hasSearchInput(query, filters)) {
      setRequiredError(true);
      return;
    }
    setRequiredError(false);
    setSubmitCount((current) => current + 1);
    setSubmitted({ query, filters });
    setExportState({ kind: "idle" });
  }

  function handleQueryChange(value: string) {
    setQuery(value);
    if (requiredError) {
      setRequiredError(false);
    }
  }

  function handleFiltersChange(patch: Partial<FilterValues>) {
    setFilters((current) => ({ ...current, ...patch }));
    if (requiredError) {
      setRequiredError(false);
    }
  }

  async function handleExport() {
    setExportState({ kind: "idle" });
    try {
      const result = await exportReceipts.mutateAsync(exportParams);
      setExportState({ kind: "success", filename: result.filename });
    } catch {
      setExportState({ kind: "error" });
    }
  }

  return (
    <section className="view">
      <header className="view-header">
        <h1>{t("view.search.title")}</h1>
        <p className="view-subtitle">{t("view.search.subtitle")}</p>
      </header>

      <SearchFilters
        query={query}
        filters={filters}
        onQueryChange={handleQueryChange}
        onFiltersChange={handleFiltersChange}
        onSubmit={handleSubmit}
        formError={requiredError ? "search.validation.required" : null}
      />

      <section className="search-results" aria-label={t("search.results.title")}>
        <div className="toolbar">
          <h2>{t("search.results.title")}</h2>
          <div className="toolbar-actions">
            <button
              type="button"
              className="button-secondary"
              disabled={!filtersActive || exportReceipts.isPending}
              aria-busy={exportReceipts.isPending}
              onClick={() => {
                void handleExport();
              }}
            >
              {exportReceipts.isPending ? t("export.downloading") : t("export.action")}
            </button>
          </div>
        </div>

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

        {submitted === null ? (
          <div className="empty-state" role="status" data-testid="search-initial">
            <h2>{t("search.initial.title")}</h2>
            <p>{t("search.initial.description")}</p>
          </div>
        ) : (
          <SearchResults
            key={submitCount}
            baseRequest={baseRequest}
            terms={terms}
          />
        )}
      </section>

      <QueryPanel />
    </section>
  );
}
