/**
 * `IMP13-T02` (`CA-05`) — estado de Búsqueda persistido en `sessionStorage`.
 *
 * Guarda `query`, `filters`, `submitted` y `page` para que, al abrir un
 * comprobante desde los resultados y volver con «← Atrás», la vista reaparezca
 * exactamente igual (mismos filtros, página y consulta activa). El flag
 * `restoreOnReturn` solo se activa al abrir un documento desde Búsqueda y se
 * consume/limpia al montar la vista; una entrada desde el menú lateral no
 * resucita búsquedas viejas.
 */

import {
  SEARCH_FIELDS,
  emptyFilters,
  type FilterValues,
} from "./components/SearchFilters";
import type { SearchField, SearchMode } from "../../shared/api/v1-planned-types";

export const SEARCH_STATE_KEY = "doclenz.searchState.v1";

const SEARCH_MODES: readonly SearchMode[] = ["hybrid", "lexical", "semantic"];

export interface SearchSubmitted {
  query: string;
  filters: FilterValues;
}

export interface StoredSearchState {
  query: string;
  filters: FilterValues;
  submitted: SearchSubmitted | null;
  page: number;
  /** Solo `true` si la vista se dejó abriendo un documento desde resultados. */
  restoreOnReturn: boolean;
}

/** Estado sin el flag de restauración (lo que escriben búsqueda y paginación). */
export type SearchSnapshot = Omit<StoredSearchState, "restoreOnReturn">;

function sanitizeFilters(value: unknown): FilterValues {
  const filters = emptyFilters();
  if (value === null || typeof value !== "object") {
    return filters;
  }
  const record = value as Record<string, unknown>;
  if (typeof record.receipt_type === "string") {
    filters.receipt_type = record.receipt_type;
  }
  if (typeof record.date_from === "string") {
    filters.date_from = record.date_from;
  }
  if (typeof record.date_to === "string") {
    filters.date_to = record.date_to;
  }
  if (typeof record.amount_min === "string") {
    filters.amount_min = record.amount_min;
  }
  if (typeof record.amount_max === "string") {
    filters.amount_max = record.amount_max;
  }
  if (typeof record.phrase === "string") {
    filters.phrase = record.phrase;
  }
  if (typeof record.mode === "string" && SEARCH_MODES.includes(record.mode as SearchMode)) {
    filters.mode = record.mode as SearchMode;
  }
  // `IMP24-T02` (`CA-02`): solo un booleano `true` activa la búsqueda exacta.
  if (record.exact === true) {
    filters.exact = true;
  }
  // `IMP24B-T01` (`CA-02`): `field` solo admite los 7 valores del contrato;
  // cualquier otro valor (incluido `document_title` obsoleto) cae a `all`.
  if (
    typeof record.field === "string" &&
    SEARCH_FIELDS.some((field) => field.value === (record.field as SearchField))
  ) {
    filters.field = record.field as SearchField;
  }
  return filters;
}

function sanitizeSubmitted(value: unknown): SearchSubmitted | null {
  if (value === null || typeof value !== "object") {
    return null;
  }
  const record = value as Record<string, unknown>;
  if (typeof record.query !== "string") {
    return null;
  }
  return { query: record.query, filters: sanitizeFilters(record.filters) };
}

function sanitizePage(value: unknown): number {
  return typeof value === "number" && Number.isInteger(value) && value > 0 ? value : 1;
}

/** Lectura pura del estado persistido (sin borrarlo). */
export function loadSearchState(): StoredSearchState | null {
  if (typeof sessionStorage === "undefined") {
    return null;
  }
  const raw = sessionStorage.getItem(SEARCH_STATE_KEY);
  if (!raw) {
    return null;
  }
  try {
    const parsed = JSON.parse(raw) as Partial<StoredSearchState> | null;
    if (parsed === null || typeof parsed !== "object") {
      return null;
    }
    return {
      query: typeof parsed.query === "string" ? parsed.query : "",
      filters: sanitizeFilters(parsed.filters),
      submitted: sanitizeSubmitted(parsed.submitted),
      page: sanitizePage(parsed.page),
      restoreOnReturn: parsed.restoreOnReturn === true,
    };
  } catch {
    return null;
  }
}

/** Estado a rehidratar solo si se marcó al abrir un documento desde Búsqueda. */
export function loadSearchRestore(): StoredSearchState | null {
  const state = loadSearchState();
  return state?.restoreOnReturn ? state : null;
}

function writeSearchState(state: StoredSearchState): void {
  if (typeof sessionStorage === "undefined") {
    return;
  }
  try {
    sessionStorage.setItem(SEARCH_STATE_KEY, JSON.stringify(state));
  } catch {
    // Sin persistencia local la búsqueda sigue funcionando en memoria.
  }
}

/** Persiste búsqueda/página activas sin marcar restauración. */
export function saveSearchState(snapshot: SearchSnapshot): void {
  writeSearchState({ ...snapshot, restoreOnReturn: false });
}

/** Marca el estado para rehidratarlo al volver desde un documento. */
export function markSearchRestore(snapshot: SearchSnapshot): void {
  writeSearchState({ ...snapshot, restoreOnReturn: true });
}

/** Limpia el estado tras restaurarlo o al abandonar la búsqueda. */
export function clearSearchState(): void {
  if (typeof sessionStorage === "undefined") {
    return;
  }
  try {
    sessionStorage.removeItem(SEARCH_STATE_KEY);
  } catch {
    // Sin storage no hay nada que limpiar.
  }
}
