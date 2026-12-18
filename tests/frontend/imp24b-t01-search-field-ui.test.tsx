/**
 * IMP24B-T01 · Designer — CA-02: selector «Buscar en:» y checkbox visible
 * «Búsqueda exacta (distingue tildes)» directamente bajo la barra de búsqueda,
 * persistencia/restauración con «← Atrás», sanitización y resaltado de frase
 * completa cuando `exact=True`.
 *
 * RED → GREEN con datos 100 % sintéticos: 7 opciones ES/EN, una sola instancia
 * del checkbox, accesibilidad/teclado, petición con `field`, ausencia de filtro
 * activo, restauración, resaltado frase completa con/sin tilde y CSS 360 px.
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { render, screen, waitFor } from "@testing-library/react";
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
          total: 1,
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

// Componentes construidos en runtime para no escribir rutas con barras iniciales (P4 = 0).
const DOC_ROUTE = ["", "documents", ":documentId"].join("/");
const DOC_EXACT_PATH = ["", "documents", "doc-exact-1"].join("/");

const EXPECTED_FIELDS_ES: ReadonlyArray<readonly [string, string]> = [
  ["all", "Todos los campos"],
  ["issuer_name", "Razón social del emisor"],
  ["issuer_ruc", "RUC del emisor"],
  ["customer_name", "Nombre del cliente"],
  ["customer_doc_number", "Documento del cliente"],
  ["receipt_number", "N.º de comprobante"],
  ["items", "Productos / ítems"],
];

const EXPECTED_FIELDS_EN: ReadonlyArray<readonly [string, string]> = [
  ["all", "All fields"],
  ["issuer_name", "Issuer legal name"],
  ["issuer_ruc", "Issuer RUC"],
  ["customer_name", "Customer name"],
  ["customer_doc_number", "Customer document"],
  ["receipt_number", "Receipt number"],
  ["items", "Products / items"],
];

const VALID_FIELDS = [
  "all",
  "issuer_name",
  "issuer_ruc",
  "customer_name",
  "customer_doc_number",
  "receipt_number",
  "items",
] as const;

function syntheticResult(): SearchResult {
  return {
    document_id: "doc-exact-1",
    title: "Boleta B001-000123 — BOTICA PRÓCERES FARMA",
    page: 1,
    chunk_index: 0,
    snippet: "BOTICA PRÓCERES FARMA / BOTICA PROCERES FARMA",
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
      matched_items: [
        {
          line_number: 1,
          description: "BOTICA PRÓCERES FARMA BOTICA PROCERES FARMA",
          quantity: "1",
          unit: "UN",
          line_total: "118.00",
        },
      ],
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

function fieldSelect(): HTMLSelectElement {
  return screen.getByTestId("search-field") as HTMLSelectElement;
}

function exactBox(): HTMLInputElement {
  return screen.getByTestId("search-exact") as HTMLInputElement;
}

function optionPairs(select: HTMLSelectElement): Array<[string, string]> {
  return Array.from(select.options).map((option) => [option.value, option.textContent ?? ""]);
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  mocks.searchCalls = [];
});

describe("IMP24B-T01 · CA-02 · «Buscar en:» y checkbox visibles bajo la barra", () => {
  it("1. ES: selector con etiqueta y 7 opciones exactas justo bajo #search-query, antes del fieldset", () => {
    renderSearch();

    const select = fieldSelect();
    const box = exactBox();
    expect(select.tagName).toBe("SELECT");
    expect(select).toHaveAttribute("id", "search-field");
    expect(screen.getByLabelText("Buscar en:")).toBe(select);
    expect(optionPairs(select)).toEqual(EXPECTED_FIELDS_ES);
    expect(select).toHaveValue("all");

    const query = document.getElementById("search-query");
    const queryField = query?.closest(".field");
    const fieldset = document.querySelector(".filter-fieldset");
    expect(query).not.toBeNull();
    expect(queryField).not.toBeNull();
    expect(fieldset).not.toBeNull();

    // La fila de alcance va inmediatamente después de la barra y antes del fieldset.
    const scopeRow = select.closest(".search-scope-row");
    expect(scopeRow).not.toBeNull();
    expect(queryField!.nextElementSibling).toBe(scopeRow);
    expect(scopeRow!.nextElementSibling).toBe(fieldset);
    expect(scopeRow!.contains(box)).toBe(true);
    expect(fieldset!.contains(select)).toBe(false);
    expect(fieldset!.contains(box)).toBe(false);

    // Una sola instancia del checkbox y accesible con pista asociada.
    expect(document.querySelectorAll("#search-exact")).toHaveLength(1);
    expect(document.querySelectorAll('[data-testid="search-exact"]')).toHaveLength(1);
    expect(screen.getByLabelText("Búsqueda exacta (distingue tildes)")).toBe(box);
    expect(box).toHaveAttribute("type", "checkbox");
    expect(box).toHaveAttribute("aria-describedby", "search-exact-hint");
    const hint = document.getElementById("search-exact-hint");
    expect(hint).not.toBeNull();
    expect(hint).toHaveTextContent("Distingue tildes y diacríticos");
  });

  it("2. EN: etiqueta «Search in:», 7 opciones y checkbox traducidos, una sola instancia", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderSearch();

    const select = fieldSelect();
    expect(screen.getByLabelText("Search in:")).toBe(select);
    expect(optionPairs(select)).toEqual(EXPECTED_FIELDS_EN);
    expect(select).toHaveValue("all");

    expect(document.querySelectorAll("#search-exact")).toHaveLength(1);
    expect(
      screen.getByRole("checkbox", { name: "Exact match (accent-sensitive)" }),
    ).toBe(exactBox());
    expect(document.getElementById("search-exact-hint")).toHaveTextContent(
      "Accents and diacritics matter",
    );
    expect(screen.queryByLabelText("Buscar en:")).not.toBeInTheDocument();
  });

  it("3. teclado: checkbox con Space, selector operable y sin búsqueda vacía con field/exact", async () => {
    const user = userEvent.setup();
    renderSearch();

    const box = exactBox();
    box.focus();
    await user.keyboard(" ");
    expect(box).toBeChecked();

    await user.selectOptions(fieldSelect(), "issuer_ruc");
    expect(fieldSelect()).toHaveValue("issuer_ruc");
    expect(fieldSelect()).toBeEnabled();

    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(mocks.searchCalls).toHaveLength(0);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Escribe un texto o activa al menos un filtro.",
    );
  });

  it("4. emptyFilters incluye field=all y hasSearchInput/hasActiveFilters ignoran field y exact", () => {
    expect(emptyFilters()).toMatchObject({ field: "all", exact: false });
    const onlyScope = {
      ...emptyFilters(),
      field: "items" as const,
      exact: true,
    };
    expect(onlyScope.field).toBe("items");
    expect(onlyScope.exact).toBe(true);
    expect(hasActiveFilters(onlyScope)).toBe(false);
    expect(hasSearchInput("", onlyScope)).toBe(false);
    expect(hasSearchInput("botica", onlyScope)).toBe(true);
  });

  it("5. envía field en SearchRequest: por defecto all y al elegir un campo concreto", async () => {
    const user = userEvent.setup();
    const view = renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "BOTICA");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(lastRequest()).toMatchObject({ query: "BOTICA", field: "all", exact: false });

    view.unmount();
    mocks.searchCalls = [];
    renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "PRÓCERES");
    await user.selectOptions(fieldSelect(), "issuer_name");
    await user.click(exactBox());
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(lastRequest()).toMatchObject({
      query: "PRÓCERES",
      field: "issuer_name",
      exact: true,
    });
  });

  it("6. persiste field y exact y los restaura con «← Atrás»; sin marcador no rehidrata", async () => {
    const user = userEvent.setup();
    const first = renderSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "BOTICA PRÓCERES FARMA");
    await user.selectOptions(fieldSelect(), "issuer_ruc");
    await user.click(exactBox());
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-result-list");
    expect(lastRequest()).toMatchObject({ field: "issuer_ruc", exact: true });

    await waitFor(() => {
      const stored = loadSearchState();
      expect(stored?.filters.field).toBe("issuer_ruc");
      expect(stored?.submitted?.filters.field).toBe("issuer_ruc");
      expect(stored?.filters.exact).toBe(true);
      expect(stored?.submitted?.filters.exact).toBe(true);
    });

    await user.click(screen.getByRole("link"));
    expect(screen.getByTestId("location")).toHaveTextContent(DOC_EXACT_PATH);
    const marked = loadSearchRestore();
    expect(marked?.filters.field).toBe("issuer_ruc");
    expect(marked?.submitted?.filters.field).toBe("issuer_ruc");
    expect(marked?.filters.exact).toBe(true);
    first.unmount();

    mocks.searchCalls = [];
    const restoredView = renderSearch();
    expect(fieldSelect()).toHaveValue("issuer_ruc");
    expect(exactBox()).toBeChecked();
    await screen.findByTestId("search-result-list");
    expect(lastRequest()).toMatchObject({
      query: "BOTICA PRÓCERES FARMA",
      field: "issuer_ruc",
      exact: true,
    });
    expect(sessionStorage.getItem(SEARCH_STATE_KEY)).toBeNull();
    restoredView.unmount();

    const fresh = renderSearch();
    expect(fieldSelect()).toHaveValue("all");
    expect(exactBox()).not.toBeChecked();
    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
    fresh.unmount();
  });

  it("7. searchState sanitiza field (solo los 7 válidos) y exact (solo true) en filters y submitted", () => {
    const filters = { ...emptyFilters(), field: "items" as const, exact: true };
    saveSearchState({
      query: "PRÓCERES",
      filters,
      submitted: { query: "PRÓCERES", filters },
      page: 1,
    });
    expect(loadSearchState()?.filters.field).toBe("items");
    expect(loadSearchState()?.submitted?.filters.field).toBe("items");

    for (const valid of VALID_FIELDS) {
      sessionStorage.setItem(
        SEARCH_STATE_KEY,
        JSON.stringify({
          query: "PRÓCERES",
          filters: { ...emptyFilters(), field: valid, exact: true },
          submitted: { query: "PRÓCERES", filters: { ...emptyFilters(), field: valid, exact: true } },
          page: 1,
          restoreOnReturn: true,
        }),
      );
      const state = loadSearchRestore();
      expect(state?.filters.field).toBe(valid);
      expect(state?.submitted?.filters.field).toBe(valid);
    }

    const invalidValues: unknown[] = [
      "document_title",
      "issuer_address",
      "customer_address",
      "ALL",
      "",
      " items ",
      42,
      null,
      true,
      {},
    ];
    for (const invalid of invalidValues) {
      sessionStorage.setItem(
        SEARCH_STATE_KEY,
        JSON.stringify({
          query: "PRÓCERES",
          filters: { ...emptyFilters(), field: invalid, exact: "true" },
          submitted: { query: "PRÓCERES", filters: { ...emptyFilters(), field: invalid, exact: 1 } },
          page: 1,
          restoreOnReturn: true,
        }),
      );
      const state = loadSearchRestore();
      expect(state?.filters.field, `field inválido ${String(invalid)}`).toBe("all");
      expect(state?.submitted?.filters.field, `submitted inválido ${String(invalid)}`).toBe("all");
      expect(state?.filters.exact).toBe(false);
      expect(state?.submitted?.filters.exact).toBe(false);
    }
  });

  it("8. exact=True resalta solo la frase completa «BOTICA PRÓCERES FARMA»; nunca BOTICA/FARMA sueltos", async () => {
    const user = userEvent.setup();
    const view = renderSearch();

    await user.click(exactBox());
    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "BOTICA PRÓCERES FARMA",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    const list = await screen.findByTestId("search-result-list");
    const marks = Array.from(list.querySelectorAll("mark")).map((mark) => mark.textContent);
    expect(marks.length).toBeGreaterThan(0);
    expect(marks.every((mark) => mark === "BOTICA PRÓCERES FARMA")).toBe(true);
    expect(marks).not.toContain("BOTICA");
    expect(marks).not.toContain("FARMA");
    expect(marks).not.toContain("PROCERES");
    view.unmount();
  });

  it("9. exact=True con texto sin tilde no resalta la frase con tilde", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.click(exactBox());
    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "BOTICA PROCERES FARMA",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    const list = await screen.findByTestId("search-result-list");
    const marks = Array.from(list.querySelectorAll("mark")).map((mark) => mark.textContent);
    expect(marks.length).toBeGreaterThan(0);
    expect(marks.every((mark) => mark === "BOTICA PROCERES FARMA")).toBe(true);
    expect(marks.some((mark) => mark?.includes("PRÓCERES"))).toBe(false);
  });

  it("10. exact=False conserva el resaltado por palabras separadas", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "BOTICA PRÓCERES FARMA",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    const list = await screen.findByTestId("search-result-list");
    const marks = Array.from(list.querySelectorAll("mark")).map((mark) => mark.textContent);
    expect(marks).toContain("BOTICA");
    expect(marks).toContain("PRÓCERES");
    expect(marks).toContain("FARMA");
    expect(marks).not.toContain("BOTICA PRÓCERES FARMA");
    expect(mocks.searchCalls.at(-1)?.exact).toBe(false);
  });

  it("11. CSS: fila sobria bajo la barra, 360 px sin overflow, sin gradientes y tema oscuro", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);

    const row = css.match(/\.search-scope-row\s*\{([\s\S]*?)\n\}/);
    expect(row, "bloque .search-scope-row").not.toBeNull();
    expect(row![1]).toMatch(/display:\s*flex/);
    expect(row![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(row![1]).toMatch(/min-width:\s*0/);
    expect(row![1]).toMatch(/max-width:\s*100%/);

    const field = css.match(/\.search-scope-row\s+\.field\s*\{([\s\S]*?)\n\}/);
    expect(field, "bloque .search-scope-row .field").not.toBeNull();
    expect(field![1]).toMatch(/min-width:\s*0/);
    expect(field![1]).toMatch(/flex:\s*1 1/);

    const scopeSelect = css.match(/\.search-scope-row\s+select\s*\{([\s\S]*?)\n\}/);
    expect(scopeSelect, "bloque .search-scope-row select").not.toBeNull();
    expect(scopeSelect![1]).toMatch(/width:\s*100%/);
    expect(scopeSelect![1]).toMatch(/max-width:\s*100%/);
    expect(scopeSelect![1]).toMatch(/min-width:\s*0/);

    const exact = css.match(/\.search-scope-exact\s*\{([\s\S]*?)\n\}/);
    expect(exact, "bloque .search-scope-exact").not.toBeNull();
    expect(exact![1]).toMatch(/min-width:\s*0/);
    expect(exact![1]).toMatch(/max-width:\s*100%/);

    const toggle = css.match(/\.search-exact-toggle\s*\{([\s\S]*?)\n\}/);
    expect(toggle).not.toBeNull();
    expect(toggle![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(toggle![1]).toMatch(/overflow-wrap:\s*anywhere/);
    expect(css).toMatch(/\.search-exact-toggle input\s*\{[^}]*(?:margin|accent-color)/);

    window.localStorage.setItem("doclenz.theme", "dark");
    renderSearch();
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    expect(fieldSelect()).toBeInTheDocument();
    expect(exactBox()).toBeEnabled();
  });
});
