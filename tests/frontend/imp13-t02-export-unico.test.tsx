/**
 * `IMP13-T02` · `CA-04` — un único «Exportar a Excel» en Búsqueda.
 *
 * RED → GREEN: el botón vive junto a «Resultados», permanece deshabilitado con
 * 0 seleccionados (con aviso/título), se habilita con ≥1 y exporta solo los
 * `document_ids` seleccionados que tienen comprobante confirmado. La barra de
 * selección ya no duplica la acción. Datos 100 % sintéticos.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  exportReceipts: vi.fn(),
  exportPending: false,
  searchData: { items: [] as AnyRecord[], total: 0, page: 1, page_size: 20 },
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
      isPending: mocks.exportPending,
      isError: false,
    }),
    useSearch: () => ({ data: mocks.searchData, isPending: false, isError: false }),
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

function wrap(node: ReactNode) {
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

function searchResult(id: string, withReceipt = true): AnyRecord {
  return {
    document_id: id,
    title: `Resultado ${id}`,
    page: 1,
    chunk_index: 0,
    snippet: "total sintético",
    score: 0.8,
    citation: "[Resultado, pág. 1]",
    can_delete: true,
    receipt: withReceipt
      ? {
          receipt_type: "factura",
          series: "F001",
          correlative: "00000123",
          receipt_number: `F001-00000${id.slice(-1)}`,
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
        }
      : null,
  };
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.exportReceipts.mockReset();
  mocks.exportReceipts.mockResolvedValue({
    blob: new Blob(["xlsx"]),
    filename: "doclenz-comprobantes-2026-12-06.xlsx",
  });
  mocks.exportPending = false;
  mocks.bulkUpdate.mockReset();
  mocks.bulkDelete.mockReset();
  mocks.searchData = {
    items: [searchResult("doc-1"), searchResult("doc-2"), searchResult("doc-sin-ficha", false)],
    total: 3,
    page: 1,
    page_size: 20,
  };
});

async function submitSearch(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
  await user.click(screen.getByRole("button", { name: "Buscar" }));
  await screen.findByTestId("search-select-all");
}

describe("IMP13-T02 · CA-04 · export único junto a Resultados", () => {
  it("1. con 0 seleccionados está deshabilitado y muestra el aviso", async () => {
    const user = userEvent.setup();
    wrap(<SearchView />);

    const initialButton = screen.getByTestId("search-export");
    expect(initialButton).toBeDisabled();
    expect(initialButton).toHaveAttribute(
      "title",
      "Selecciona al menos un comprobante para exportar",
    );
    expect(screen.getByTestId("search-export-hint")).toHaveTextContent(
      "Selecciona al menos un comprobante para exportar",
    );

    await submitSearch(user);

    const resultsToolbar = screen.getByTestId("search-export").closest(".toolbar");
    expect(resultsToolbar).toHaveTextContent("Resultados");
    expect(screen.getByTestId("search-export")).toBeDisabled();
    expect(screen.getByTestId("search-export-hint")).toBeInTheDocument();
  });

  it("2. con ≥1 seleccionado se habilita, no duplica la acción en la barra y envía los ids confirmados", async () => {
    const user = userEvent.setup();
    wrap(<SearchView />);
    await submitSearch(user);

    await user.click(screen.getByTestId("search-select-all"));

    const bar = screen.getByTestId("search-selection-bar");
    expect(within(bar).queryByTestId("search-selection-export")).toBeNull();
    expect(within(bar).queryByRole("button", { name: "Exportar a Excel" })).toBeNull();

    const exportButton = screen.getByTestId("search-export");
    expect(exportButton).toBeEnabled();
    expect(screen.queryByTestId("search-export-hint")).toBeNull();

    await user.click(exportButton);

    await waitFor(() =>
      expect(mocks.exportReceipts).toHaveBeenCalledWith({
        document_ids: ["doc-1", "doc-2"],
      }),
    );
    expect(await screen.findByText(/Excel descargado/)).toHaveTextContent(
      "doclenz-comprobantes-2026-12-06.xlsx",
    );
  });

  it("3. una selección parcial exporta solo ese documento", async () => {
    const user = userEvent.setup();
    wrap(<SearchView />);
    await submitSearch(user);

    await user.click(screen.getAllByTestId("search-card-select")[1]);
    const exportButton = screen.getByTestId("search-export");
    expect(exportButton).toBeEnabled();
    await user.click(exportButton);

    await waitFor(() =>
      expect(mocks.exportReceipts).toHaveBeenCalledWith({ document_ids: ["doc-2"] }),
    );
  });

  it("4. el aviso de exportación existe en ES y EN", () => {
    expect(es["export.selectRequired"].trim()).not.toBe("");
    expect(en["export.selectRequired"].trim()).not.toBe("");
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
  });
});
