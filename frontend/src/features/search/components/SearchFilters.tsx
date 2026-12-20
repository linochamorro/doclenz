/**
 * Formulario controlado de consulta y filtros combinables de búsqueda.
 *
 * IMP6-T02 (`CA-04`): filas lógicas (tipo · rango de fechas · rango de
 * montos), sin «Fecha exacta» redundante en la UI, con validación de
 * negativos/rangos invertidos y búsqueda permitida solo con filtros activos.
 *
 * IMP25-T01 (`CA-01`/`CA-02`): se retiraron «Frase exacta» y «Modo» de la UI;
 * los filtros visibles son tipo, fechas y montos, con «Buscar» y «Limpiar
 * filtros».
 */

import type { FormEvent } from "react";

import type { SearchField } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";

export interface FilterValues {
  /** IMP-T03: filtro rápido por tipo de comprobante (boleta/factura). */
  receipt_type: string;
  date_from: string;
  date_to: string;
  /** `CA-04`: rango de montos sobre `receipts.total_amount`. */
  amount_min: string;
  amount_max: string;
  /** `IMP24-T02` (`CA-02`): coincidencia literal sensible a tildes. */
  exact: boolean;
  /** `IMP24B-T01` (`CA-02`): campo «Buscar en» (`all` por defecto). */
  field: SearchField;
}

export function emptyFilters(): FilterValues {
  return {
    receipt_type: "",
    date_from: "",
    date_to: "",
    amount_min: "",
    amount_max: "",
    exact: false,
    field: "all",
  };
}

/** `CA-04`: ¿hay algún filtro activo que justifique una búsqueda sin texto? */
export function hasActiveFilters(filters: FilterValues): boolean {
  return (
    filters.receipt_type !== "" ||
    filters.date_from !== "" ||
    filters.date_to !== "" ||
    filters.amount_min.trim() !== "" ||
    filters.amount_max.trim() !== ""
  );
}

/**
 * `CA-02` (`IMP25-T01`): ¿hay algo que limpiar en `/search`? Cuenta texto,
 * filtros visibles, alcance/campo, búsqueda exacta y una búsqueda ya enviada.
 */
export function hasClearableSearch(
  query: string,
  filters: FilterValues,
  submitted = false,
): boolean {
  return (
    query.trim() !== "" ||
    hasActiveFilters(filters) ||
    filters.field !== "all" ||
    filters.exact === true ||
    submitted
  );
}

/**
 * `IMP6-T03-A01`: una búsqueda necesita texto libre o al menos un filtro
 * activo. Evita que «Buscar» vacío devuelva la biblioteca completa.
 */
export function hasSearchInput(query: string, filters: FilterValues): boolean {
  return query.trim() !== "" || hasActiveFilters(filters);
}

export type FilterError = "dateRange" | "amountInvalid" | "amountRange";

const FILTER_ERROR_KEYS: Record<FilterError, TranslationKey> = {
  dateRange: "search.validation.dateRange",
  amountInvalid: "search.validation.amountInvalid",
  amountRange: "search.validation.amountRange",
};

/** Importes admitidos por el API: decimal no negativo con hasta 2 decimales. */
const AMOUNT_PATTERN = /^\d+(?:\.\d{1,2})?$/;

/** `CA-04`: errores de rango; una lista vacía significa formulario válido. */
export function validateFilters(filters: FilterValues): FilterError[] {
  const errors: FilterError[] = [];
  if (
    filters.date_from !== "" &&
    filters.date_to !== "" &&
    filters.date_from > filters.date_to
  ) {
    errors.push("dateRange");
  }

  const amounts = [filters.amount_min, filters.amount_max].map((value) => value.trim());
  const invalid = amounts.some((value) => value !== "" && !AMOUNT_PATTERN.test(value));
  if (invalid) {
    errors.push("amountInvalid");
  } else if (
    amounts[0] !== "" &&
    amounts[1] !== "" &&
    Number(amounts[0]) > Number(amounts[1])
  ) {
    errors.push("amountRange");
  }
  return errors;
}

export interface SearchFiltersProps {
  query: string;
  filters: FilterValues;
  onQueryChange: (value: string) => void;
  onFiltersChange: (patch: Partial<FilterValues>) => void;
  onSubmit: () => void;
  /**
   * `A01`: aviso cuando no hay texto ni filtros. Se muestra junto al botón
   * para no romper la pantalla ni ejecutar la búsqueda.
   */
  formError?: TranslationKey | null;
  /** `IMP25-T01` (`CA-02`): limpia consulta, filtros, envío y errores. */
  onClear: () => void;
  /** Deshabilita «Limpiar filtros» cuando no hay nada que limpiar. */
  clearDisabled?: boolean;
}

/** `IMP24B-T01` (`CA-02`): exactamente los 7 valores del contrato `SearchField`. */
export const SEARCH_FIELDS: readonly { value: SearchField; key: TranslationKey }[] = [
  { value: "all", key: "search.field.all" },
  { value: "issuer_name", key: "search.field.issuer_name" },
  { value: "issuer_ruc", key: "search.field.issuer_ruc" },
  { value: "customer_name", key: "search.field.customer_name" },
  { value: "customer_doc_number", key: "search.field.customer_doc_number" },
  { value: "receipt_number", key: "search.field.receipt_number" },
  { value: "items", key: "search.field.items" },
];

export function SearchFilters({
  query,
  filters,
  onQueryChange,
  onFiltersChange,
  onSubmit,
  formError = null,
  onClear,
  clearDisabled = false,
}: SearchFiltersProps) {
  const { t } = useI18n();
  const errors = validateFilters(filters);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (errors.length > 0) {
      return;
    }
    onSubmit();
  }

  return (
    <form className="panel search-form" onSubmit={handleSubmit} noValidate>
      <div className="field">
        <label htmlFor="search-query">{t("search.query.label")}</label>
        <input
          id="search-query"
          type="text"
          placeholder={t("search.query.placeholder")}
          value={query}
          onChange={(event) => onQueryChange(event.target.value)}
        />
      </div>

      {/* `IMP24B-T01` (`CA-02`): alcance y búsqueda exacta visibles bajo la barra,
          fuera del fieldset de filtros secundarios. Una sola instancia del checkbox. */}
      <div className="search-scope-row">
        <div className="field search-scope-field">
          <label htmlFor="search-field">{t("search.filter.field")}</label>
          <select
            id="search-field"
            data-testid="search-field"
            value={filters.field}
            onChange={(event) =>
              onFiltersChange({ field: event.target.value as SearchField })
            }
          >
            {SEARCH_FIELDS.map((field) => (
              <option key={field.value} value={field.value}>
                {t(field.key)}
              </option>
            ))}
          </select>
        </div>
        <div className="search-scope-exact">
          <label className="search-exact-toggle" htmlFor="search-exact">
            <input
              id="search-exact"
              data-testid="search-exact"
              type="checkbox"
              checked={filters.exact === true}
              aria-describedby="search-exact-hint"
              onChange={(event) => onFiltersChange({ exact: event.target.checked })}
            />
            <span>{t("search.filter.exact")}</span>
          </label>
          <span id="search-exact-hint" className="field-hint">
            {t("search.filter.exactHint")}
          </span>
        </div>
      </div>

      <fieldset className="filter-fieldset">
        <legend>{t("search.filters.title")}</legend>

        <div className="filter-row">
          <div className="field">
            <label htmlFor="search-receipt-type">{t("search.filter.receiptType")}</label>
            <select
              id="search-receipt-type"
              value={filters.receipt_type}
              onChange={(event) => onFiltersChange({ receipt_type: event.target.value })}
            >
              <option value="">{t("search.allReceipts")}</option>
              <option value="boleta">{t("receipt.type.boleta")}</option>
              <option value="factura">{t("receipt.type.factura")}</option>
            </select>
          </div>
        </div>

        <div className="filter-row filter-row-2">
          <div className="field">
            <label htmlFor="search-date-from">{t("search.filter.dateFrom")}</label>
            <input
              id="search-date-from"
              type="date"
              value={filters.date_from}
              aria-invalid={errors.includes("dateRange") ? "true" : undefined}
              aria-describedby={errors.includes("dateRange") ? "search-filter-errors" : undefined}
              onChange={(event) => onFiltersChange({ date_from: event.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="search-date-to">{t("search.filter.dateTo")}</label>
            <input
              id="search-date-to"
              type="date"
              value={filters.date_to}
              aria-invalid={errors.includes("dateRange") ? "true" : undefined}
              aria-describedby={errors.includes("dateRange") ? "search-filter-errors" : undefined}
              onChange={(event) => onFiltersChange({ date_to: event.target.value })}
            />
          </div>
        </div>

        <div className="filter-row filter-row-2">
          <div className="field">
            <label htmlFor="search-amount-min">{t("search.filter.amountMin")}</label>
            <input
              id="search-amount-min"
              type="number"
              inputMode="decimal"
              min={0}
              step="0.01"
              value={filters.amount_min}
              aria-invalid={
                errors.includes("amountInvalid") || errors.includes("amountRange")
                  ? "true"
                  : undefined
              }
              aria-describedby={
                errors.includes("amountInvalid") || errors.includes("amountRange")
                  ? "search-filter-errors"
                  : undefined
              }
              onChange={(event) => onFiltersChange({ amount_min: event.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="search-amount-max">{t("search.filter.amountMax")}</label>
            <input
              id="search-amount-max"
              type="number"
              inputMode="decimal"
              min={0}
              step="0.01"
              value={filters.amount_max}
              aria-invalid={
                errors.includes("amountInvalid") || errors.includes("amountRange")
                  ? "true"
                  : undefined
              }
              aria-describedby={
                errors.includes("amountInvalid") || errors.includes("amountRange")
                  ? "search-filter-errors"
                  : undefined
              }
              onChange={(event) => onFiltersChange({ amount_max: event.target.value })}
            />
          </div>
        </div>

        {errors.length > 0 ? (
          <div className="filter-errors" id="search-filter-errors">
            {errors.map((error) => (
              <p key={error} className="form-error" role="alert">
                {t(FILTER_ERROR_KEYS[error])}
              </p>
            ))}
          </div>
        ) : null}
      </fieldset>

      <div className="form-actions">
        <button className="button-primary" type="submit" disabled={errors.length > 0}>
          {t("common.search")}
        </button>
        <button
          className="button-secondary search-clear-filters"
          type="button"
          data-testid="search-clear-filters"
          disabled={clearDisabled}
          onClick={onClear}
        >
          {t("search.action.clear")}
        </button>
      </div>

      {formError ? (
        <p className="form-error" role="alert">
          {t(formError)}
        </p>
      ) : null}
    </form>
  );
}
