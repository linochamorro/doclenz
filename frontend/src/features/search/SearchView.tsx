/**
 * Búsqueda híbrida con filtros combinables, paginación completa, citas y
 * exportación Excel del subconjunto filtrado (`IMP6-T02 · CA-04/CA-05`).
 *
 * `IMP6-T03-A01`: la consulta solo se lanza tras un envío válido (texto o al
 * menos un filtro). Al montar se muestra un estado inicial y no se consulta la
 * biblioteca; `SearchResults` es el único componente que invoca `useSearch`.
 *
 * `IMP14-T02` (`CA-01`): el panel «Consulta / Preguntar» ya no se expone en
 * `/search`. `POST /query` se conserva en el backend por contrato y para las
 * Evals, pero no tiene superficie en esta vista.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { useExportReceiptsXlsx, useBulkUpdateReceipts, useSearch } from "../../shared/api/hooks";
import type {
  BulkDeleteResponse,
  BulkUpdateFields,
  BulkUpdateResponse,
  SearchReceipt,
  SearchRequest,
  SearchResult,
} from "../../shared/api/v1-planned-types";
import { selectedDeletableIds } from "../../shared/domain/selection";
import { useI18n } from "../../shared/i18n/I18nProvider";
import { BackButton } from "../../shared/ui/BackButton";
import { SelectionBar } from "../../shared/ui/SelectionBar";
import { ViewSizeSelector, type ViewSizeValue } from "../../shared/ui/ViewSizeSelector";
import { BulkDeleteDialog } from "../receipts/components/BulkDeleteDialog";
import { BulkEditDialog } from "./components/BulkEditDialog";
import { ResultCard } from "./components/ResultCard";
import { SelectionQueue } from "./components/SelectionQueue";
import {
  SearchFilters,
  emptyFilters,
  hasClearableSearch,
  hasSearchInput,
  type FilterValues,
} from "./components/SearchFilters";
import { termsFromQuery } from "./components/SafeHighlight";
import {
  clearSearchState,
  loadSearchRestore,
  markSearchRestore,
  saveSearchState,
} from "./searchState";

const DEFAULT_PAGE_SIZE = 20;
/** `IMP17-T02` (`CA-06`): «Todos» pide la vista completa (tope seguro del API). */
const ALL_PAGE_SIZE = 1000;
const VIEW_SIZES = [20, 50] as const;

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

/** Ancla DOM estable por tarjeta (documento + página + fragmento). */
function resultDomId(result: SearchResult): string {
  return ["search-card", result.document_id, result.page, result.chunk_index]
    .map((part) => encodeURIComponent(String(part)))
    .join("-");
}

interface SearchResultsProps {
  /** Consulta ya validada (sin `page`/`page_size`, los gestiona el panel). */
  baseRequest: SearchRequest;
  terms: string[];
  /** Página vigente controlada por `SearchView` para persistirla. */
  page: number;
  onPageChange: (page: number) => void;
  /** Marca la restauración antes de abrir un documento desde resultados. */
  onOpenDocument?: () => void;
}

/**
 * `A01`: componente que ejecuta `useSearch`. Solo se monta cuando hay una
 * búsqueda válida, de modo que la carga inicial de `/search` no emite ninguna
 * petición ni pinta la biblioteca completa.
 */
function SearchResults({
  baseRequest,
  terms,
  page,
  onPageChange,
  onOpenDocument,
}: SearchResultsProps) {
  const { t } = useI18n();
  // `IMP17-T02` (`CA-06`): 20/50/Todos; por defecto 20.
  const [viewSize, setViewSize] = useState<ViewSizeValue>(DEFAULT_PAGE_SIZE);
  const pageSize = viewSize === "all" ? ALL_PAGE_SIZE : viewSize;
  const allView = viewSize === "all";
  // IMP10-T02 (`CA-05`): selección por `document_id` de la página actual, cola
  // de revisión y confirmación del borrado en lote.
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [queueIndex, setQueueIndex] = useState<number | null>(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [bulkNotice, setBulkNotice] = useState<{
    deleted: number;
    forbidden: number;
    notFound: number;
  } | null>(null);

  const request = useMemo<SearchRequest>(
    () => ({ ...baseRequest, page, page_size: pageSize }),
    [baseRequest, page, pageSize],
  );
  const searchQuery = useSearch(request);
  const exportSelected = useExportReceiptsXlsx();
  const bulkUpdate = useBulkUpdateReceipts();
  // `CA-04`: descarga del subconjunto marcado, independiente del export global.
  const [selectedExportState, setSelectedExportState] = useState<ExportState>({ kind: "idle" });
  // `CA-05`: contexto del modal (estable aunque la selección se limpie al aplicar).
  const [bulkContext, setBulkContext] = useState<{ count: number; forbidden: number }>({
    count: 0,
    forbidden: 0,
  });
  const [bulkReference, setBulkReference] = useState<SearchReceipt | null>(null);
  const [bulkOpen, setBulkOpen] = useState(false);
  /**
   * `IMP16-T01` (`CA-04`): fotografía de `document_ids` tomada al abrir el
   * modal. `clearSelection()` vacía la selección tras guardar, pero el modal
   * sigue abierto y no puede reenviar una lista vacía.
   */
  const [bulkDocumentIds, setBulkDocumentIds] = useState<string[]>([]);
  const [bulkResult, setBulkResult] = useState<BulkUpdateResponse | null>(null);
  const [bulkError, setBulkError] = useState(false);

  // El backend comunica el tamaño de página efectivo; se adopta para paginar.
  // `IMP17-T02` (`CA-06`): con «Todos» la selección manda y no se sobrescribe.
  const reportedSize = searchQuery.data?.page_size;
  useEffect(() => {
    if (viewSize === "all") {
      return;
    }
    if (reportedSize !== undefined && reportedSize > 0 && reportedSize !== pageSize) {
      setViewSize(reportedSize);
    }
  }, [reportedSize, pageSize, viewSize]);

  const items = searchQuery.data?.items ?? [];
  const total = searchQuery.data?.total ?? 0;
  const currentPage = searchQuery.data?.page ?? page;
  const lastPage = Math.max(1, Math.ceil(total / pageSize));
  const start = total === 0 ? 0 : (currentPage - 1) * pageSize + 1;
  const end = Math.min(currentPage * pageSize, total);

  // Un documento puede aparecer en varios fragmentos: la selección se agrupa
  // por `document_id` para no duplicar ni borrar dos veces.
  const docIds = Array.from(new Set(items.map((result) => result.document_id)));
  const selectedResults = selectedIds
    .map((id) => items.find((result) => result.document_id === id))
    .filter((result): result is SearchResult => result !== undefined);
  const deletableIds = selectedDeletableIds(items, selectedIds);
  const foreignCount = selectedIds.length - deletableIds.length;
  const allSelected =
    docIds.length > 0 &&
    selectedIds.length === docIds.length &&
    docIds.every((id) => selectedIds.includes(id));
  const activeQueueIndex =
    queueIndex === null || selectedResults.length === 0
      ? null
      : Math.min(queueIndex, selectedResults.length - 1);
  const currentDomId =
    activeQueueIndex === null ? null : resultDomId(selectedResults[activeQueueIndex]);

  useEffect(() => {
    if (currentDomId === null) {
      return;
    }
    document.getElementById(currentDomId)?.scrollIntoView?.({
      block: "nearest",
    });
  }, [currentDomId]);

  function clearSelection() {
    setSelectedIds([]);
    setQueueIndex(null);
    setConfirmOpen(false);
  }

  function toggleSelection(documentId: string, checked: boolean) {
    setSelectedIds((previous) => {
      if (!checked) {
        return previous.filter((id) => id !== documentId);
      }
      return previous.includes(documentId) ? previous : [...previous, documentId];
    });
  }

  function handleBulkDeleted(summary: BulkDeleteResponse) {
    setBulkNotice({
      deleted: summary.deleted_ids.length,
      forbidden: summary.forbidden_ids.length,
      notFound: summary.not_found_ids.length,
    });
    clearSelection();
  }

  /** `CA-04`: solo se exportan resultados con comprobante confirmado. */
  const confirmedSelectedIds = selectedResults
    .filter((result) => result.receipt != null)
    .map((result) => result.document_id);

  async function handleExportSelected() {
    if (confirmedSelectedIds.length === 0) {
      return;
    }
    setSelectedExportState({ kind: "idle" });
    try {
      const exported = await exportSelected.mutateAsync({
        document_ids: confirmedSelectedIds,
      });
      setSelectedExportState({ kind: "success", filename: exported.filename });
    } catch {
      setSelectedExportState({ kind: "error" });
    }
  }

  /**
   * `CA-05` (`IMP12-T02`) + `IMP16-T01` (`CA-04`): el modal usa el primer
   * seleccionado como referencia, conserva el conteo/RBAC del momento de
   * apertura y **congela** los `document_ids` que enviará.
   */
  function openBulkEdit() {
    setBulkContext({ count: selectedIds.length, forbidden: foreignCount });
    setBulkReference(selectedResults[0]?.receipt ?? null);
    setBulkDocumentIds([...selectedIds]);
    setBulkResult(null);
    setBulkError(false);
    setBulkOpen(true);
  }

  async function handleBulkApply(fields: BulkUpdateFields) {
    // `CA-04`: nunca se envía `[]`; el snapshot es la única fuente de ids.
    const documentIds = bulkDocumentIds;
    if (documentIds.length === 0) {
      return;
    }
    setBulkError(false);
    setBulkResult(null);
    try {
      const response = await bulkUpdate.mutateAsync({
        document_ids: documentIds,
        fields,
      });
      setBulkResult({
        updated_ids: response.updated_ids ?? [],
        forbidden_ids: response.forbidden_ids ?? [],
        not_found_ids: response.not_found_ids ?? [],
      });
      setBulkError(false);
      // La mutación invalida las búsquedas activas: el refresco conserva los
      // filtros enviados. Se limpia la selección sin tocar el snapshot del modal.
      clearSelection();
    } catch {
      // `CA-04`: error y resultado son mutuamente excluyentes.
      setBulkResult(null);
      setBulkError(true);
    }
  }

  function closeBulkEdit() {
    setBulkOpen(false);
    setBulkResult(null);
    setBulkError(false);
    setBulkDocumentIds([]);
  }

  function goToPage(next: number) {
    // IMP10-T02 (`CA-05`): cambiar de página invalida la selección; nunca se
    // actúa sobre resultados que ya no están visibles.
    clearSelection();
    onPageChange(Math.min(Math.max(1, next), lastPage));
  }

  return (
    <>
      <div className="toolbar search-results-toolbar">
        <h2>{t("search.results.title")}</h2>
        <div className="toolbar-actions">
          <ViewSizeSelector
            id="search-view-size"
            label={t("search.viewSize.label")}
            sizes={VIEW_SIZES}
            value={viewSize}
            onChange={(next) => {
              // `CA-06`: cambiar de vista reinicia página y selección.
              clearSelection();
              onPageChange(1);
              setViewSize(next);
            }}
            testId="search-view-size"
          />
          <button
            type="button"
            className="button-secondary"
            data-testid="search-export"
            disabled={confirmedSelectedIds.length === 0 || exportSelected.isPending}
            aria-busy={exportSelected.isPending}
            title={
              confirmedSelectedIds.length === 0
                ? t("export.selectRequired")
                : t("export.action")
            }
            aria-describedby={
              confirmedSelectedIds.length === 0 ? "search-export-hint" : undefined
            }
            onClick={() => {
              void handleExportSelected();
            }}
          >
            {exportSelected.isPending ? t("export.downloading") : t("export.action")}
          </button>
        </div>
      </div>
      {confirmedSelectedIds.length === 0 ? (
        <p
          id="search-export-hint"
          className="field-hint search-export-hint"
          data-testid="search-export-hint"
        >
          {t("export.selectRequired")}
        </p>
      ) : null}

      <p className="counter search-counter" aria-live="polite">
        {t("search.pagination.summary", { start, end, total })}
      </p>

      {!searchQuery.isPending && !searchQuery.isError && items.length > 0 ? (
        <div className="search-selection-head">
          <label className="inline-check selection-select-all">
            <input
              type="checkbox"
              data-testid="search-select-all"
              aria-label={t("selection.selectAll")}
              checked={allSelected}
              onChange={(event) => {
                setSelectedIds(event.target.checked ? docIds : []);
                if (!event.target.checked) {
                  setQueueIndex(null);
                }
              }}
            />
            {t("selection.selectAll")}
          </label>
        </div>
      ) : null}

      {selectedIds.length > 0 ? (
        <>
          <SelectionBar
            testId="search-selection-bar"
            countTestId="search-selection-count"
            count={selectedIds.length}
          >
            <button
              type="button"
              className="button-secondary"
              data-testid="search-view-selected"
              onClick={() => setQueueIndex(0)}
            >
              {t("selection.viewSelected")}
            </button>
            <button
              type="button"
              className="button-secondary"
              data-testid="search-bulk-edit"
              onClick={openBulkEdit}
            >
              {t("bulk.action")}
            </button>
            <button
              type="button"
              className="button-danger"
              data-testid="search-selection-delete"
              disabled={deletableIds.length === 0}
              onClick={() => setConfirmOpen(true)}
            >
              {t("selection.deleteSelected")}
            </button>
            <button
              type="button"
              className="button-secondary"
              data-testid="search-selection-clear"
              onClick={clearSelection}
            >
              {t("selection.clear")}
            </button>
          </SelectionBar>
          {foreignCount > 0 ? (
            <p className="selection-warning" role="note">
              {t("selection.foreignWarning", { count: foreignCount })}
            </p>
          ) : null}
        </>
      ) : null}

      {bulkNotice ? (
        <div className="selection-notice" role="status" data-testid="search-selection-notice">
          <p>{t("selection.deleted", { count: bulkNotice.deleted })}</p>
          {bulkNotice.forbidden > 0 ? (
            <p>{t("selection.forbiddenNotice", { count: bulkNotice.forbidden })}</p>
          ) : null}
          {bulkNotice.notFound > 0 ? (
            <p>{t("selection.notFoundNotice", { count: bulkNotice.notFound })}</p>
          ) : null}
        </div>
      ) : null}

      {selectedExportState.kind === "error" ? (
        <p className="form-error" role="alert">
          {t("export.selectedError")}
        </p>
      ) : null}
      {selectedExportState.kind === "success" ? (
        <p className="form-success" role="status">
          {t("export.success", { filename: selectedExportState.filename })}
        </p>
      ) : null}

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
        <ol
          className={allView ? "result-list result-list-scroll" : "result-list"}
          data-testid="search-result-list"
        >
          {items.map((result, index) => {
            const domId = resultDomId(result);
            return (
              <ResultCard
                key={`${result.document_id}-${result.page}-${index}`}
                result={result}
                terms={terms}
                exact={baseRequest.exact === true}
                selectable
                selected={selectedIds.includes(result.document_id)}
                current={currentDomId === domId}
                onSelectedChange={(checked) => toggleSelection(result.document_id, checked)}
                onOpenDocument={onOpenDocument}
                domId={domId}
              />
            );
          })}
        </ol>
      )}

      {activeQueueIndex !== null && selectedResults.length > 0 ? (
        <SelectionQueue
          results={selectedResults}
          index={activeQueueIndex}
          onPrev={() => setQueueIndex(Math.max(0, activeQueueIndex - 1))}
          onNext={() =>
            setQueueIndex(Math.min(selectedResults.length - 1, activeQueueIndex + 1))
          }
          onGoTo={(next) => setQueueIndex(next)}
          onClose={() => setQueueIndex(null)}
          onOpenDocument={onOpenDocument}
        />
      ) : null}

      {confirmOpen && deletableIds.length > 0 ? (
        <BulkDeleteDialog
          documentIds={deletableIds}
          count={deletableIds.length}
          confirmTestId="selection-confirm"
          onCancel={() => setConfirmOpen(false)}
          onDeleted={handleBulkDeleted}
        />
      ) : null}

      {bulkOpen ? (
        <BulkEditDialog
          count={bulkContext.count}
          forbiddenCount={bulkContext.forbidden}
          reference={bulkReference}
          busy={bulkUpdate.isPending}
          error={bulkError}
          result={bulkResult}
          onClose={closeBulkEdit}
          onApply={(fields) => {
            void handleBulkApply(fields);
          }}
        />
      ) : null}

      {!searchQuery.isPending && !searchQuery.isError && total > pageSize ? (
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
  // `IMP8-T01` (`CA-01`): «Buscar» desde Inicio llega con `?focus=query`.
  // Solo esa visita enfoca el campo; una visita normal no roba el foco.
  const [searchParams] = useSearchParams();
  const focusQuery = searchParams.get("focus") === "query";

  // `CA-05` (`IMP13-T02`): rehidrata la búsqueda al volver desde un documento.
  const restored = useMemo(loadSearchRestore, []);
  const skipNextSaveRef = useRef(restored !== null);

  const [query, setQuery] = useState(restored?.query ?? "");
  const [filters, setFilters] = useState<FilterValues>(restored?.filters ?? emptyFilters);
  const [submitted, setSubmitted] = useState<SubmittedSearch | null>(
    restored?.submitted ?? null,
  );
  const [submitCount, setSubmitCount] = useState(restored?.submitted ? 1 : 0);
  const [page, setPage] = useState(restored?.page ?? 1);
  const [requiredError, setRequiredError] = useState(false);

  useEffect(() => {
    if (!focusQuery) {
      return;
    }
    document.getElementById("search-query")?.focus();
  }, [focusQuery]);

  // Consumido el marcador, se limpia: entrar desde el sidebar no reabre la
  // búsqueda anterior ni rehidrata una consulta vieja.
  useEffect(() => {
    if (restored) {
      clearSearchState();
    }
  }, [restored]);

  // Persiste `query`, `filters`, `submitted` y `page`; el estado recién
  // restaurado no se reescribe para no conservar el marcador de restauración.
  useEffect(() => {
    if (submitted === null) {
      return;
    }
    if (skipNextSaveRef.current) {
      skipNextSaveRef.current = false;
      return;
    }
    saveSearchState({ query, filters, submitted, page });
  }, [query, filters, submitted, page]);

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
      // IMP25-T01 (`CA-01`): contrato retrocompatible; «Modo» ya no se expone
      // en la UI y la frase solo se deriva de la sintaxis entre comillas.
      phrase: optional(parsed.phrase),
      mode: "hybrid",
      exact: submitted?.filters.exact === true,
      field: submitted?.filters.field ?? "all",
      page: 1,
      page_size: DEFAULT_PAGE_SIZE,
    };
  }, [submitted]);

  const terms = useMemo(() => {
    const raw = submitted?.query ?? "";
    // `IMP24B-T01` (`CA-02`): en modo exacto se resalta la frase completa sin
    // partir por espacios (`[query.trim()]`); nunca palabras sueltas.
    if (submitted?.filters.exact === true) {
      const phrase = raw.trim();
      return phrase === "" ? [] : [phrase];
    }
    return termsFromQuery(raw);
  }, [submitted]);

  function handleSubmit() {
    // `A01`: sin texto ni filtros no se consulta ni se pinta nada.
    if (!hasSearchInput(query, filters)) {
      setRequiredError(true);
      return;
    }
    setRequiredError(false);
    setPage(1);
    setSubmitCount((current) => current + 1);
    setSubmitted({ query, filters });
  }

  /**
   * `IMP25-T01` (`CA-02`): limpia consulta, filtros visibles, envío, página,
   * errores y storage; al desmontar `SearchResults` se descarta selección/cola.
   */
  function handleClearFilters() {
    setQuery("");
    setFilters(emptyFilters());
    setSubmitted(null);
    setSubmitCount(0);
    setPage(1);
    setRequiredError(false);
    skipNextSaveRef.current = false;
    clearSearchState();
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

  /** `CA-05`: al abrir un documento desde resultados se marca la restauración. */
  function handleOpenDocument() {
    if (submitted === null) {
      return;
    }
    markSearchRestore({ query, filters, submitted, page });
  }

  return (
    <section className="view">
      <header className="view-header">
        <BackButton fallback="/library" testId="search-back" />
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
        onClear={handleClearFilters}
        clearDisabled={!hasClearableSearch(query, filters, submitted !== null)}
      />

      <section className="search-results" aria-label={t("search.results.title")}>
        {submitted === null ? (
          <>
            <div className="toolbar">
              <h2>{t("search.results.title")}</h2>
              <div className="toolbar-actions">
                <button
                  type="button"
                  className="button-secondary"
                  data-testid="search-export"
                  disabled
                  title={t("export.selectRequired")}
                  aria-describedby="search-export-hint"
                >
                  {t("export.action")}
                </button>
              </div>
            </div>
            <p
              id="search-export-hint"
              className="field-hint search-export-hint"
              data-testid="search-export-hint"
            >
              {t("export.selectRequired")}
            </p>
            <div className="empty-state" role="status" data-testid="search-initial">
              <h2>{t("search.initial.title")}</h2>
              <p>{t("search.initial.description")}</p>
            </div>
          </>
        ) : (
          <SearchResults
            key={submitCount}
            baseRequest={baseRequest}
            terms={terms}
            page={page}
            onPageChange={setPage}
            onOpenDocument={handleOpenDocument}
          />
        )}
      </section>
    </section>
  );
}
