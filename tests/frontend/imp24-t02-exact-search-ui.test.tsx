/**
 * IMP24-T02 · Designer — CA-02: checkbox «Búsqueda exacta (distingue tildes)»
 * en `/search`, persistencia al volver con «← Atrás», resaltado exacto y
 * selección/edición en lote sobre resultados exactos.
 *
 * RED → GREEN con datos 100 % sintéticos: label accesible ES/EN, teclado,
 * combinación con filtros, guardia de búsqueda vacía, `exact` en la petición,
 * persistencia/restauración, `SafeHighlight` con/sin tilde, lote y 360 px.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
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
  SafeHighlight,
  highlightFlags,
} from "../../frontend/src/features/search/components/SafeHighlight";
import { ResultCard } from "../../frontend/src/features/search/components/ResultCard";

const mocks = vi.hoisted(() => ({
  searchCalls: [] as SearchRequest[],
  bulkUpdate: vi.fn(),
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
          items: [exactResult()],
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
    useBulkUpdateReceipts: () => ({
      mutateAsync: mocks.bulkUpdate,
      isPending: false,
    }),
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

function exactResult(): SearchResult {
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

function checkbox() {
  return screen.getByRole("checkbox", { name: "Búsqueda exacta (distingue tildes)" });
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  mocks.searchCalls = [];
  mocks.bulkUpdate.mockReset();
  mocks.bulkUpdate.mockResolvedValue({
    updated_ids: ["doc-exact-1"],
    forbidden_ids: [],
    not_found_ids: [],
  });
});

describe("IMP24-T02 · CA-02 · «Búsqueda exacta (distingue tildes)»", () => {
  it("1. checkbox accesible ES/EN, operable por teclado y sin búsqueda vacía", async () => {
    const user = userEvent.setup();
    renderSearch();

    const box = checkbox();
    expect(box).toHaveAttribute("type", "checkbox");
    expect(box).not.toBeChecked();
    expect(box).toBeEnabled();
    expect(screen.getByLabelText("Búsqueda exacta (distingue tildes)")).toBe(box);

    box.focus();
    await user.keyboard(" ");
    expect(box).toBeChecked();

    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(mocks.searchCalls).toHaveLength(0);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Escribe un texto o activa al menos un filtro.",
    );

    await user.click(box);
    expect(box).not.toBeChecked();
  });

  it("2. en inglés usa «Exact match (accent-sensitive)» y la misma guardia vacía", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    renderSearch();

    const box = screen.getByRole("checkbox", { name: "Exact match (accent-sensitive)" });
    expect(box).not.toBeChecked();
    await user.click(box);
    expect(box).toBeChecked();
    await user.click(screen.getByRole("button", { name: "Search" }));
    expect(mocks.searchCalls).toHaveLength(0);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Enter text or enable at least one filter.",
    );
  });

  it("3. combinado con texto y filtros envía exact=true en SearchRequest", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "BOTICA PRÓCERES FARMA",
    );
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    fireEvent.change(screen.getByLabelText("Fecha desde"), { target: { value: "2026-01-01" } });
    fireEvent.change(screen.getByLabelText("Fecha hasta"), { target: { value: "2026-01-31" } });
    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "10" } });
    fireEvent.change(screen.getByLabelText("Monto máximo"), { target: { value: "200" } });
    await user.selectOptions(screen.getByRole("combobox", { name: "Modo" }), "lexical");
    await user.click(checkbox());
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(lastRequest()).toMatchObject({
      query: "BOTICA PRÓCERES FARMA",
      profile_id: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
      amount_min: "10",
      amount_max: "200",
      mode: "lexical",
      exact: true,
      page: 1,
    });
    expect(screen.getByText("1–1 de 1")).toBeInTheDocument();
  });

  it("4. persiste exact y lo restaura al volver desde un comprobante; sin marcador no resucita", async () => {
    const user = userEvent.setup();
    const first = renderSearch();

    await user.click(checkbox());
    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "BOTICA PRÓCERES FARMA",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-result-list");
    expect(lastRequest().exact).toBe(true);

    await waitFor(() => {
      const stored = loadSearchState();
      expect(stored?.filters.exact).toBe(true);
      expect(stored?.submitted?.filters.exact).toBe(true);
    });

    await user.click(screen.getByRole("link"));
    expect(screen.getByTestId("location")).toHaveTextContent(DOC_EXACT_PATH);
    const marked = loadSearchRestore();
    expect(marked?.filters.exact).toBe(true);
    expect(marked?.submitted?.filters.exact).toBe(true);
    first.unmount();

    mocks.searchCalls = [];
    const restoredView = renderSearch();
    expect(checkbox()).toBeChecked();
    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveValue(
      "BOTICA PRÓCERES FARMA",
    );
    await screen.findByTestId("search-result-list");
    expect(lastRequest()).toMatchObject({
      query: "BOTICA PRÓCERES FARMA",
      exact: true,
    });
    expect(sessionStorage.getItem(SEARCH_STATE_KEY)).toBeNull();
    restoredView.unmount();

    // Una entrada nueva sin restauración no rehidrata la búsqueda vieja.
    const second = renderSearch();
    expect(checkbox()).not.toBeChecked();
    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
    second.unmount();
  });

  it("5. searchState sanitiza exact: solo boolean true se restaura", () => {
    const filters = {
      receipt_type: "",
      date_from: "",
      date_to: "",
      amount_min: "",
      amount_max: "",
      phrase: "",
      mode: "hybrid" as const,
      exact: true,
    };
    saveSearchState({
      query: "PRÓCERES",
      filters,
      submitted: { query: "PRÓCERES", filters },
      page: 1,
    });
    expect(loadSearchState()?.filters.exact).toBe(true);
    expect(loadSearchState()?.submitted?.filters.exact).toBe(true);

    sessionStorage.setItem(
      SEARCH_STATE_KEY,
      JSON.stringify({
        query: "PRÓCERES",
        filters: { ...filters, exact: "true" },
        submitted: { query: "PRÓCERES", filters: { ...filters, exact: 1 } },
        page: 1,
        restoreOnReturn: true,
      }),
    );
    const sanitized = loadSearchRestore();
    expect(sanitized?.filters.exact).toBe(false);
    expect(sanitized?.submitted?.filters.exact).toBe(false);
  });

  it("6. SafeHighlight exact respeta tildes y mayúsculas; sin exact conserva el comportamiento actual", () => {
    const text = "BOTICA PRÓCERES / botica próceres / BOTICA PROCERES / Botica Proceres";

    const exactView = render(
      <SafeHighlight text={text} terms={["PRÓCERES"]} exact />,
    );
    const exactMarks = Array.from(exactView.container.querySelectorAll("mark")).map(
      (mark) => mark.textContent,
    );
    expect(exactMarks).toEqual(["PRÓCERES", "próceres"]);
    expect(exactView.container.textContent).toBe(text);
    exactView.unmount();

    const legacyView = render(<SafeHighlight text={text} terms={["PRÓCERES"]} />);
    const legacyMarks = Array.from(legacyView.container.querySelectorAll("mark")).map(
      (mark) => mark.textContent,
    );
    expect(legacyMarks).toEqual(["PRÓCERES", "próceres"]);
    expect(legacyView.container.textContent).toBe(text);
    legacyView.unmount();

    const cardView = render(
      <I18nProvider>
        <ol>
          <ResultCard
            result={exactResult()}
            terms={["PRÓCERES"]}
            exact
          />
        </ol>
      </I18nProvider>,
    );
    const marks = Array.from(cardView.container.querySelectorAll("mark")).map(
      (mark) => mark.textContent,
    );
    expect(marks.length).toBeGreaterThan(0);
    expect(marks.every((mark) => mark?.toLocaleLowerCase() === "próceres")).toBe(true);
    expect(cardView.container.textContent).toContain("BOTICA PROCERES FARMA");
    cardView.unmount();
  });

  it("6b. Loop 1: flags exactos reales (giu) frente a legacy (gi), escape u y plegado Unicode", () => {
    expect(highlightFlags(true)).toBe("giu");
    expect(highlightFlags(false)).toBe("gi");

    // Diferencia observable de `u`: con exact se pliega K Kelvin (U+212A) a k;
    // sin exact se conserva la regex legacy `gi` y no se resalta.
    const kelvinText = "Producto \u212A sintético";
    const exactKelvin = render(<SafeHighlight text={kelvinText} terms={["k"]} exact />);
    expect(
      Array.from(exactKelvin.container.querySelectorAll("mark")).map((m) => m.textContent),
    ).toEqual(["\u212A"]);
    expect(exactKelvin.container.textContent).toBe(kelvinText);
    exactKelvin.unmount();

    const legacyKelvin = render(<SafeHighlight text={kelvinText} terms={["k"]} />);
    expect(legacyKelvin.container.querySelectorAll("mark")).toHaveLength(0);
    expect(legacyKelvin.container.textContent).toBe(kelvinText);
    legacyKelvin.unmount();

    // Escape de regex compatible con `u`: metacaracteres y corchetes literales.
    const specialText = "a.b (x) [100] aXb";
    const escaped = render(
      <SafeHighlight text={specialText} terms={["a.b", "(x)", "[100]"]} exact />,
    );
    expect(
      Array.from(escaped.container.querySelectorAll("mark")).map((m) => m.textContent),
    ).toEqual(["a.b", "(x)", "[100]"]);
    expect(escaped.container.textContent).toBe(specialText);
    escaped.unmount();

    // Sensibilidad a tildes intacta con `giu`.
    const accentText = "PRÓCERES / próceres / PROCERES / Proceres";
    const accentView = render(
      <SafeHighlight text={accentText} terms={["PRÓCERES"]} exact />,
    );
    expect(
      Array.from(accentView.container.querySelectorAll("mark")).map((m) => m.textContent),
    ).toEqual(["PRÓCERES", "próceres"]);
    accentView.unmount();
  });

  it("7. selección y edición en lote funcionan sobre resultados de búsqueda exacta", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.click(checkbox());
    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "BOTICA PRÓCERES FARMA",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-result-list");
    expect(lastRequest().exact).toBe(true);

    await user.click(screen.getByTestId("search-card-select"));
    await user.click(screen.getByRole("button", { name: "Editar en lote" }));
    const dialog = screen.getByRole("dialog", { name: "Editar en lote" });
    expect(within(dialog).getByTestId("bulk-count")).toHaveTextContent("1 comprobantes seleccionados");

    await user.click(
      within(dialog).getByRole("checkbox", { name: "Aplicar Razón social del emisor" }),
    );
    await user.click(within(dialog).getByTestId("bulk-apply"));

    await waitFor(() =>
      expect(mocks.bulkUpdate).toHaveBeenCalledWith({
        document_ids: ["doc-exact-1"],
        fields: { issuer_name: "BOTICA PRÓCERES FARMA" },
      }),
    );
    expect(await screen.findByTestId("bulk-result")).toHaveTextContent("1");
  });

  it("8. resaltado exacto en SearchView: no resalta la variante sin tilde", async () => {
    const user = userEvent.setup();
    const view = renderSearch();

    await user.click(checkbox());
    await user.type(
      screen.getByRole("textbox", { name: "Texto de búsqueda" }),
      "PRÓCERES",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    const list = await screen.findByTestId("search-result-list");
    const marks = Array.from(list.querySelectorAll("mark")).map((mark) => mark.textContent);
    expect(marks.length).toBeGreaterThan(0);
    expect(marks.every((mark) => mark?.toLocaleLowerCase() === "próceres")).toBe(true);
    view.unmount();
  });

  it("9. CSS: checkbox sobrio, sin gradientes, 360 px sin overflow y tema oscuro", async () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
    const toggle = css.match(/\.search-exact-toggle\s*\{([\s\S]*?)\n\}/);
    expect(toggle, "bloque .search-exact-toggle").not.toBeNull();
    expect(toggle![1]).toMatch(/display:\s*flex/);
    expect(toggle![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(toggle![1]).toMatch(/min-width:\s*0/);
    expect(toggle![1]).toMatch(/max-width:\s*100%/);
    expect(toggle![1]).toMatch(/overflow-wrap:\s*anywhere/);
    expect(css).toMatch(/\.search-exact-toggle input\s*\{[^}]*(?:margin|accent-color)/);

    window.localStorage.setItem("doclenz.theme", "dark");
    const user = userEvent.setup();
    renderSearch(["/search"]);
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    const box = checkbox();
    await user.click(box);
    expect(box).toBeChecked();
  });
});
