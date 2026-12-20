/**
 * IMP25-T01 · Designer — CA-01/CA-02: `/search` simplificado (sin «Frase
 * exacta» ni «Modo») y botón accesible «Limpiar filtros» / «Clear filters».
 *
 * RED → GREEN con datos 100 % sintéticos: controles visibles, ausencia de
 * controles/claves retiradas en ES/EN, contrato retrocompatible (`mode:
 * "hybrid"` fijo y `phrase` desde comillas), estado persistido sin
 * `phrase`/`mode` tolerando legacy, habilitación/deshabilitación, limpieza
 * total (estado, storage, selección, página y errores), CSS 360 px y temas.
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
} from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type {
  SearchRequest,
  SearchResult,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";
import {
  SEARCH_STATE_KEY,
  loadSearchRestore,
  loadSearchState,
  saveSearchState,
} from "../../frontend/src/features/search/searchState";
import {
  emptyFilters,
  hasActiveFilters,
  hasSearchInput,
} from "../../frontend/src/features/search/components/SearchFilters";

const mocks = vi.hoisted(() => ({
  searchCalls: [] as SearchRequest[],
  searchTotal: 45,
}));

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: vi.fn(),
      isPending: false,
      isError: false,
    }),
    useSearch: (request: SearchRequest) => {
      mocks.searchCalls.push(request);
      return {
        data: {
          items: [syntheticResult()],
          total: mocks.searchTotal,
          page: request.page ?? 1,
          page_size: 20,
        },
        isPending: false,
        isError: false,
      };
    },
    useQueryAnswer: () => ({
      mutateAsync: vi.fn(),
      data: undefined,
      isPending: false,
      isError: false,
    }),
    useBulkDeleteDocuments: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBulkUpdateReceipts: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

import { SearchView } from "../../frontend/src/features/search/SearchView";

const DOC_ROUTE = ["", "documents", ":documentId"].join("/");

function syntheticResult(): SearchResult {
  return {
    document_id: "doc-imp25-1",
    title: "Boleta B001-000123 — BOTICA PRÓCERES FARMA",
    page: 1,
    chunk_index: 0,
    snippet: "BOTICA PRÓCERES FARMA",
    score: 1,
    citation: "[Boleta B001-000123, pág. 1, frag. 0]",
    can_delete: true,
    receipt: {
      receipt_type: "boleta",
      series: "B001",
      correlative: "000123",
      receipt_number: "B001-000123",
      issue_date: "2026-12-01",
      currency: "PEN",
      issuer_name: "BOTICA PRÓCERES FARMA",
      issuer_ruc: "20123456789",
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: "Cliente Sintético",
      subtotal: "100.00",
      tax_igv: "18.00",
      total_amount: "118.00",
      matched_items: [],
    },
  };
}

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

function renderSearch(initialEntries: string[] = ["/search"]) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <ThemeProvider>
          <MemoryRouter initialEntries={initialEntries}>
            <Routes>
              <Route path="/search" element={<SearchView />} />
              <Route
                path={DOC_ROUTE}
                element={
                  <div>
                    <p>Detalle sintético</p>
                    <LocationProbe />
                  </div>
                }
              />
            </Routes>
          </MemoryRouter>
        </ThemeProvider>
      </I18nProvider>
    </QueryProvider>,
  );
}

function lastRequest(): SearchRequest {
  return mocks.searchCalls[mocks.searchCalls.length - 1];
}

function clearButton(): HTMLButtonElement {
  return screen.getByTestId("search-clear-filters") as HTMLButtonElement;
}

function fieldSelect(): HTMLSelectElement {
  return screen.getByTestId("search-field") as HTMLSelectElement;
}

function exactBox(): HTMLInputElement {
  return screen.getByTestId("search-exact") as HTMLInputElement;
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  mocks.searchCalls = [];
  mocks.searchTotal = 45;
});

describe("IMP25-T01 · CA-01 · /search simplificado sin «Frase exacta» ni «Modo»", () => {
  it("1. ES: solo quedan los controles aprobados y desaparecen #search-phrase/#search-mode", () => {
    renderSearch();

    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveAttribute(
      "id",
      "search-query",
    );
    const select = fieldSelect();
    expect(select).toHaveAttribute("id", "search-field");
    expect(screen.getByLabelText("Buscar en:")).toBe(select);
    expect(select.options).toHaveLength(7);
    expect(screen.getByLabelText("Búsqueda exacta (distingue tildes)")).toBe(exactBox());
    expect(screen.getByLabelText("Tipo de comprobante")).toHaveAttribute(
      "id",
      "search-receipt-type",
    );
    expect(screen.getByLabelText("Fecha desde")).toHaveAttribute("id", "search-date-from");
    expect(screen.getByLabelText("Fecha hasta")).toHaveAttribute("id", "search-date-to");
    expect(screen.getByLabelText("Monto mínimo")).toHaveAttribute("id", "search-amount-min");
    expect(screen.getByLabelText("Monto máximo")).toHaveAttribute("id", "search-amount-max");
    expect(screen.getByRole("button", { name: "Buscar" })).toHaveAttribute("type", "submit");

    const clear = clearButton();
    expect(clear).toHaveTextContent("Limpiar filtros");
    expect(clear).toHaveAttribute("type", "button");
    expect(clear).toHaveClass("button-secondary");
    expect(clear).toBeDisabled();

    expect(document.getElementById("search-phrase")).toBeNull();
    expect(document.getElementById("search-mode")).toBeNull();
    expect(screen.queryByLabelText("Frase exacta")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Modo")).not.toBeInTheDocument();
    expect(screen.queryByText("Frase exacta")).not.toBeInTheDocument();
    expect(screen.queryByText("Modo")).not.toBeInTheDocument();
    expect(screen.queryByText("Híbrido")).not.toBeInTheDocument();
    expect(screen.queryByText("Léxico")).not.toBeInTheDocument();
    expect(screen.queryByText("Semántico")).not.toBeInTheDocument();

    expect("search.filter.phrase" in es).toBe(false);
    expect("search.filter.mode" in es).toBe(false);
    expect("search.mode.hybrid" in es).toBe(false);
    expect("search.mode.lexical" in es).toBe(false);
    expect("search.mode.semantic" in es).toBe(false);
    expect(Object.values(es)).not.toContain("Frase exacta");
    expect(Object.values(es)).not.toContain("Modo");
    expect(es["search.action.clear"]).toBe("Limpiar filtros");
  });

  it("2. EN: «Clear filters» y ausencia de «Exact phrase»/«Mode» también en inglés", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderSearch();

    expect(screen.getByRole("textbox", { name: "Search text" })).toBeInTheDocument();
    expect(screen.getByLabelText("Search in:")).toBe(fieldSelect());
    expect(screen.getByLabelText("Exact match (accent-sensitive)")).toBe(exactBox());
    expect(screen.getByLabelText("Receipt type")).toBeInTheDocument();
    expect(screen.getByLabelText("From date")).toBeInTheDocument();
    expect(screen.getByLabelText("To date")).toBeInTheDocument();
    expect(screen.getByLabelText("Minimum amount")).toBeInTheDocument();
    expect(screen.getByLabelText("Maximum amount")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Search" })).toBeInTheDocument();
    expect(clearButton()).toHaveTextContent("Clear filters");
    expect(clearButton()).toBeDisabled();

    expect(document.getElementById("search-phrase")).toBeNull();
    expect(document.getElementById("search-mode")).toBeNull();
    expect(screen.queryByText("Exact phrase")).not.toBeInTheDocument();
    expect(screen.queryByText("Mode")).not.toBeInTheDocument();
    expect(screen.queryByText("Hybrid")).not.toBeInTheDocument();
    expect(screen.queryByText("Lexical")).not.toBeInTheDocument();
    expect(screen.queryByText("Semantic")).not.toBeInTheDocument();

    expect("search.filter.phrase" in en).toBe(false);
    expect("search.filter.mode" in en).toBe(false);
    expect("search.mode.hybrid" in en).toBe(false);
    expect("search.mode.lexical" in en).toBe(false);
    expect("search.mode.semantic" in en).toBe(false);
    expect(Object.values(en)).not.toContain("Exact phrase");
    expect(Object.values(en)).not.toContain("Mode");
    expect(en["search.action.clear"]).toBe("Clear filters");
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
  });

  it("3. contrato retrocompatible: mode híbrido fijo y phrase solo desde comillas", async () => {
    const user = userEvent.setup();
    const first = renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    fireEvent.change(screen.getByLabelText("Fecha desde"), { target: { value: "2026-01-01" } });
    fireEvent.change(screen.getByLabelText("Fecha hasta"), { target: { value: "2026-01-31" } });
    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Monto máximo"), { target: { value: "200" } });
    await user.selectOptions(fieldSelect(), "issuer_ruc");
    await user.click(exactBox());
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(lastRequest()).toMatchObject({
      query: "factura",
      profile_id: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
      amount_min: "10",
      amount_max: "200",
      phrase: null,
      mode: "hybrid",
      exact: true,
      field: "issuer_ruc",
      page: 1,
    });
    expect(lastRequest()).not.toHaveProperty("date_eq");
    first.unmount();

    mocks.searchCalls = [];
    renderSearch();
    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      '"Suiza Labs" contrato',
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(lastRequest()).toMatchObject({
      query: "contrato",
      phrase: "Suiza Labs",
      mode: "hybrid",
      exact: false,
      field: "all",
    });
  });

  it("4. FilterValues/emptyFilters sin phrase ni mode; searchState ignora legacy sin romper", () => {
    const defaults = emptyFilters();
    expect(Object.keys(defaults).sort()).toEqual([
      "amount_max",
      "amount_min",
      "date_from",
      "date_to",
      "exact",
      "field",
      "receipt_type",
    ]);
    expect(defaults).not.toHaveProperty("phrase");
    expect(defaults).not.toHaveProperty("mode");
    expect(hasActiveFilters(defaults)).toBe(false);
    expect(hasSearchInput("", defaults)).toBe(false);

    const legacyFilters = {
      receipt_type: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
      amount_min: "10",
      amount_max: "200",
      phrase: "Suiza Labs",
      mode: "lexical",
      exact: true,
      field: "items",
    };
    sessionStorage.setItem(
      SEARCH_STATE_KEY,
      JSON.stringify({
        query: "total",
        filters: legacyFilters,
        submitted: { query: "total", filters: legacyFilters },
        page: 2,
        restoreOnReturn: true,
      }),
    );

    const restored = loadSearchRestore();
    expect(restored).not.toBeNull();
    expect(restored?.query).toBe("total");
    expect(restored?.page).toBe(2);
    expect(restored?.filters).toMatchObject({
      receipt_type: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
      amount_min: "10",
      amount_max: "200",
      exact: true,
      field: "items",
    });
    expect(restored?.filters).not.toHaveProperty("phrase");
    expect(restored?.filters).not.toHaveProperty("mode");
    expect(restored?.submitted?.filters).not.toHaveProperty("phrase");
    expect(restored?.submitted?.filters).not.toHaveProperty("mode");

    saveSearchState({
      query: "total",
      filters: { ...emptyFilters(), receipt_type: "boleta" },
      submitted: { query: "total", filters: { ...emptyFilters(), receipt_type: "boleta" } },
      page: 1,
    });
    const raw = JSON.parse(sessionStorage.getItem(SEARCH_STATE_KEY) ?? "{}") as {
      filters?: Record<string, unknown>;
      submitted?: { filters?: Record<string, unknown> };
    };
    expect(raw.filters).not.toHaveProperty("phrase");
    expect(raw.filters).not.toHaveProperty("mode");
    expect(raw.submitted?.filters).not.toHaveProperty("phrase");
    expect(raw.submitted?.filters).not.toHaveProperty("mode");
    expect(loadSearchState()?.filters.receipt_type).toBe("boleta");
  });
});

describe("IMP25-T01 · CA-02 · «Limpiar filtros» / «Clear filters»", () => {
  it("5. se habilita con texto, cualquier filtro visible, field, exact o búsqueda enviada", async () => {
    const user = userEvent.setup();
    renderSearch();

    expect(clearButton()).toBeDisabled();

    const query = screen.getByRole("textbox", { name: "Texto de búsqueda" });
    await user.type(query, "factura");
    expect(clearButton()).toBeEnabled();
    await user.clear(query);
    expect(clearButton()).toBeDisabled();

    await user.selectOptions(fieldSelect(), "issuer_name");
    expect(clearButton()).toBeEnabled();
    await user.selectOptions(fieldSelect(), "all");
    expect(clearButton()).toBeDisabled();

    await user.click(exactBox());
    expect(clearButton()).toBeEnabled();
    await user.click(exactBox());
    expect(clearButton()).toBeDisabled();

    const type = screen.getByLabelText("Tipo de comprobante");
    await user.selectOptions(type, "boleta");
    expect(clearButton()).toBeEnabled();
    await user.selectOptions(type, "");
    expect(clearButton()).toBeDisabled();

    const from = screen.getByLabelText("Fecha desde");
    fireEvent.change(from, { target: { value: "2026-01-01" } });
    expect(clearButton()).toBeEnabled();
    fireEvent.change(from, { target: { value: "" } });
    expect(clearButton()).toBeDisabled();

    const amount = screen.getByLabelText("Monto mínimo");
    fireEvent.change(amount, { target: { value: "10" } });
    expect(clearButton()).toBeEnabled();
    fireEvent.change(amount, { target: { value: "" } });
    expect(clearButton()).toBeDisabled();

    await user.type(query, "factura");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-result-list");
    await user.clear(query);
    expect(clearButton()).toBeEnabled();
  });

  it("6. el clic limpia consulta, filtros, envío, página, storage y selección sin consultar", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "BOTICA");
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    fireEvent.change(screen.getByLabelText("Fecha desde"), { target: { value: "2026-01-01" } });
    fireEvent.change(screen.getByLabelText("Fecha hasta"), { target: { value: "2026-01-31" } });
    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Monto máximo"), { target: { value: "200" } });
    await user.selectOptions(fieldSelect(), "issuer_ruc");
    await user.click(exactBox());
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-result-list");
    await waitFor(() => expect(loadSearchState()).not.toBeNull());

    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    await waitFor(() => expect(lastRequest().page).toBe(2));
    await user.click(screen.getByTestId("search-select-all"));
    expect(screen.getByTestId("search-selection-bar")).toBeInTheDocument();

    const callsBeforeClear = mocks.searchCalls.length;
    await user.click(clearButton());

    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
    expect(screen.queryByTestId("search-result-list")).not.toBeInTheDocument();
    expect(screen.queryByTestId("search-selection-bar")).not.toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveValue("");
    expect(fieldSelect()).toHaveValue("all");
    expect(exactBox()).not.toBeChecked();
    expect(screen.getByLabelText("Tipo de comprobante")).toHaveValue("");
    expect(screen.getByLabelText("Fecha desde")).toHaveValue("");
    expect(screen.getByLabelText("Fecha hasta")).toHaveValue("");
    expect(screen.getByLabelText("Monto mínimo")).toHaveValue(null);
    expect(screen.getByLabelText("Monto máximo")).toHaveValue(null);
    expect(clearButton()).toBeDisabled();
    expect(sessionStorage.getItem(SEARCH_STATE_KEY)).toBeNull();
    expect(mocks.searchCalls).toHaveLength(callsBeforeClear);

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(lastRequest()).toMatchObject({
      query: "factura",
      profile_id: null,
      date_from: null,
      date_to: null,
      amount_min: null,
      amount_max: null,
      phrase: null,
      mode: "hybrid",
      exact: false,
      field: "all",
      page: 1,
    });
  });

  it("7. el clic limpia errores de validación y deja el botón deshabilitado", async () => {
    const user = userEvent.setup();
    renderSearch();

    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "-5" } });
    expect(
      screen.getByText("El monto debe ser un número mayor o igual a 0."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Buscar" })).toBeDisabled();
    expect(clearButton()).toBeEnabled();

    await user.click(clearButton());

    expect(
      screen.queryByText("El monto debe ser un número mayor o igual a 0."),
    ).not.toBeInTheDocument();
    expect(screen.getByLabelText("Monto mínimo")).toHaveValue(null);
    expect(screen.getByRole("button", { name: "Buscar" })).toBeEnabled();
    expect(clearButton()).toBeDisabled();
    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
  });

  it("8. CSS sobrio sin gradientes, 360 px sin overflow y tema oscuro operable", async () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
    const clear = css.match(/\.search-clear-filters\s*\{([\s\S]*?)\n\}/);
    expect(clear, "bloque .search-clear-filters").not.toBeNull();
    expect(clear![1]).toMatch(/min-width:\s*0/);
    expect(clear![1]).toMatch(/max-width:\s*100%/);
    expect(clear![1]).toMatch(/overflow-wrap:\s*anywhere/);
    const actions = css.match(/\.form-actions\s*\{([\s\S]*?)\n\}/);
    expect(actions).not.toBeNull();
    expect(actions![1]).toMatch(/flex-wrap:\s*wrap/);

    window.localStorage.setItem("doclenz.theme", "dark");
    const user = userEvent.setup();
    renderSearch();
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    expect(clearButton()).toBeDisabled();
    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "factura");
    expect(clearButton()).toBeEnabled();
    await user.click(clearButton());
    expect(clearButton()).toBeDisabled();
  });
});
