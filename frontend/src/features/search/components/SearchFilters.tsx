/** Formulario controlado de consulta y filtros combinables de búsqueda. */

import type { FormEvent } from "react";

import type { Profile, SearchMode } from "../../../shared/api/v1-planned-types";
import { useI18n } from "../../../shared/i18n/I18nProvider";
import type { TranslationKey } from "../../../shared/i18n/dictionaries";

export interface FilterValues {
  profile_id: string;
  /** IMP-T03: filtro rápido por tipo de comprobante (boleta/factura). */
  receipt_type: string;
  date_eq: string;
  date_from: string;
  date_to: string;
  phrase: string;
  mode: SearchMode;
}

export function emptyFilters(): FilterValues {
  return {
    profile_id: "",
    receipt_type: "",
    date_eq: "",
    date_from: "",
    date_to: "",
    phrase: "",
    mode: "hybrid",
  };
}

export interface SearchFiltersProps {
  profiles: Profile[];
  query: string;
  filters: FilterValues;
  onQueryChange: (value: string) => void;
  onFiltersChange: (patch: Partial<FilterValues>) => void;
  onSubmit: () => void;
}

const MODES: readonly { value: SearchMode; key: TranslationKey }[] = [
  { value: "hybrid", key: "search.mode.hybrid" },
  { value: "lexical", key: "search.mode.lexical" },
  { value: "semantic", key: "search.mode.semantic" },
];

export function SearchFilters({
  profiles,
  query,
  filters,
  onQueryChange,
  onFiltersChange,
  onSubmit,
}: SearchFiltersProps) {
  const { t } = useI18n();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <form className="panel search-form" onSubmit={handleSubmit}>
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

      <fieldset className="filter-fieldset">
        <legend>{t("search.filters.title")}</legend>
        <div className="filter-grid">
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
          <div className="field">
            <label htmlFor="search-profile">{t("search.filter.profile")}</label>
            <select
              id="search-profile"
              value={filters.profile_id}
              onChange={(event) => onFiltersChange({ profile_id: event.target.value })}
            >
              <option value="">{t("search.allProfiles")}</option>
              {profiles.map((profile) => (
                <option key={profile.id} value={profile.id}>
                  {profile.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="search-date-eq">{t("search.filter.dateEq")}</label>
            <input
              id="search-date-eq"
              type="date"
              value={filters.date_eq}
              onChange={(event) => onFiltersChange({ date_eq: event.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="search-date-from">{t("search.filter.dateFrom")}</label>
            <input
              id="search-date-from"
              type="date"
              value={filters.date_from}
              onChange={(event) => onFiltersChange({ date_from: event.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="search-date-to">{t("search.filter.dateTo")}</label>
            <input
              id="search-date-to"
              type="date"
              value={filters.date_to}
              onChange={(event) => onFiltersChange({ date_to: event.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="search-phrase">{t("search.filter.phrase")}</label>
            <input
              id="search-phrase"
              type="text"
              value={filters.phrase}
              onChange={(event) => onFiltersChange({ phrase: event.target.value })}
            />
          </div>
          <div className="field">
            <label htmlFor="search-mode">{t("search.filter.mode")}</label>
            <select
              id="search-mode"
              value={filters.mode}
              onChange={(event) => onFiltersChange({ mode: event.target.value as SearchMode })}
            >
              {MODES.map((mode) => (
                <option key={mode.value} value={mode.value}>
                  {t(mode.key)}
                </option>
              ))}
            </select>
          </div>
        </div>
      </fieldset>

      <div className="form-actions">
        <button className="button-primary" type="submit">
          {t("common.search")}
        </button>
      </div>
    </form>
  );
}
