/**
 * `IMP13-T02` · `CA-05` — restauración exacta de Búsqueda al volver.
 *
 * RED → GREEN: al buscar se persisten `query`, `filters`, `submitted` y
 * `page`; al abrir un documento desde los resultados se marca la restauración
 * y, al volver, la vista rehidrata la misma consulta/filtros/página. El
 * marcador se limpia tras restaurar para que el sidebar no resucite búsquedas
 * viejas. Datos 100 % sintéticos.
 */

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { SearchRequest } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import {
  SEARCH_STATE_KEY,
  loadSearchRestore,
  loadSearchState,
  markSearchRestore,
} from "../../frontend/src/features/search/searchState";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  searchCalls: [] as SearchRequest[],
  exportReceipts: vi.fn(),
  bulkUpdate: vi.fn(),
  bulkDelete: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: mocks.exportReceipts,
      isPending: false,
      isError: false,
    }),
    useSearch: (request: SearchRequest) => {
      mocks.searchCalls.push(request);
      const page = request.page ?? 1;
      return {
        data: {
          items: [resultForPage(page)],
          total: 45,
          page,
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
    useBulkDeleteDocuments: () => ({ mutateAsync: mocks.bulkDelete, isPending: false }),
    useBulkUpdateReceipts: () => ({ mutateAsync: mocks.bulkUpdate, isPending: false }),
  };
});

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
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

function resultForPage(page: number): AnyRecord {
  const id = `doc-p${page}`;
  return {
    document_id: id,
    title: `Resultado ${id}`,
    page: 1,
    chunk_index: 0,
    snippet: "total sintético",
    score: 0.8,
    citation: "[Resultado, pág. 1]",
    can_delete: true,
    receipt: {
      receipt_type: "factura",
      series: "F001",
      correlative: "00000123",
      receipt_number: `F001-0000${page}`,
      issue_date: "2026-12-01",
      currency: "PEN",
      issuer_name: `Emisor ${id}`,
      issuer_ruc: "20123456789",
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: `Cliente ${id}`,
      subtotal: "100.00",
      tax_igv: "18.00",
      total_amount: "118.00",
      matched_items: [],
    },
  };
}

function renderSearch(node: ReactNode) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <Routes>
            <Route path="*" element={node} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.searchCalls = [];
  mocks.exportReceipts.mockReset();
  mocks.bulkUpdate.mockReset();
  mocks.bulkDelete.mockReset();
});

describe("IMP13-T02 · CA-05 · persistencia y restauración de Búsqueda", () => {
  it("1. persiste query, filtros y página al buscar y paginar", async () => {
    const user = userEvent.setup();
    renderSearch(<SearchView />);

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-select-all");

    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    await waitFor(() => expect(mocks.searchCalls.at(-1)?.page).toBe(2));

    const stored = loadSearchState();
    expect(stored).not.toBeNull();
    expect(stored?.query).toBe("total");
    expect(stored?.filters.receipt_type).toBe("factura");
    expect(stored?.submitted).toMatchObject({ query: "total" });
    expect(stored?.page).toBe(2);
    expect(stored?.restoreOnReturn).toBe(false);
  });

  it("2. abrir un documento desde Búsqueda marca la restauración con la página activa", async () => {
    const user = userEvent.setup();
    renderSearch(<SearchView />);

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-select-all");
    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    await waitFor(() => expect(mocks.searchCalls.at(-1)?.page).toBe(2));

    const link = screen.getByRole("link");
    fireEvent.click(link);

    const restore = loadSearchRestore();
    expect(restore).not.toBeNull();
    expect(restore?.query).toBe("total");
    expect(restore?.page).toBe(2);
    expect(restore?.restoreOnReturn).toBe(true);
  });

  it("3. al volver rehidrata query, filtros, página y resultados; después limpia el marcador", async () => {
    const user = userEvent.setup();
    const first = renderSearch(<SearchView />);

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-select-all");
    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    await waitFor(() => expect(mocks.searchCalls.at(-1)?.page).toBe(2));
    fireEvent.click(screen.getByRole("link"));

    first.unmount();
    mocks.searchCalls = [];

    renderSearch(<SearchView />);

    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveValue("total");
    expect(screen.getByRole("combobox", { name: "Tipo de comprobante" })).toHaveValue("factura");
    await screen.findByTestId("search-select-all");
    await waitFor(() => expect(mocks.searchCalls.at(-1)?.page).toBe(2));
    expect(mocks.searchCalls.at(-1)).toMatchObject({
      query: "total",
      profile_id: "factura",
      page: 2,
    });
    expect(sessionStorage.getItem(SEARCH_STATE_KEY)).toBeNull();
  });

  it("4. un marcador de restauración consumido no resucita la búsqueda al volver", async () => {
    // Estado viejo con marcador pendiente: la primera visita lo consume.
    markSearchRestore({
      query: "total",
      filters: {
        receipt_type: "",
        date_from: "",
        date_to: "",
        amount_min: "",
        amount_max: "",
        phrase: "",
        mode: "hybrid",
      },
      submitted: {
        query: "total",
        filters: {
          receipt_type: "",
          date_from: "",
          date_to: "",
          amount_min: "",
          amount_max: "",
          phrase: "",
          mode: "hybrid",
        },
      },
      page: 1,
    });

    const first = renderSearch(<SearchView />);
    await screen.findByTestId("search-select-all");
    first.unmount();

    renderSearch(<SearchView />);
    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveValue("");
  });

  it("5. entrar desde el sidebar tras buscar no rehidrata la búsqueda vieja", async () => {
    const user = userEvent.setup();
    const first = renderSearch(<SearchView />);

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-select-all");

    // La búsqueda queda persistida, pero sin marcar restauración: salir por el
    // menú y volver debe mostrar la vista inicial, no resucitar la consulta.
    expect(loadSearchState()?.restoreOnReturn).toBe(false);
    first.unmount();

    renderSearch(<SearchView />);
    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveValue("");
  });
});
