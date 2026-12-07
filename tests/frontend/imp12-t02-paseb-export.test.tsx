/**
 * IMP12-T02 · Pase B — CA-04 «Exportar seleccionados a Excel».
 *
 * RED → GREEN: la barra de selección de `/library` y `/search` expone la acción
 * con estado de descarga, envía solo `document_ids` confirmados y no toca el
 * export global existente. Datos 100 % sintéticos.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  documents: { items: [] as AnyRecord[], total: 0, page: 1, page_size: 10 },
  quota: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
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

    useDocuments: () => ({ data: mocks.documents, isPending: false, isError: false }),
    useQuota: () => ({ data: mocks.quota, isPending: false, isError: false }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: mocks.exportReceipts,
      isPending: mocks.exportPending,
      isError: false,
    }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useSearch: () => ({ data: mocks.searchData, isPending: false, isError: false }),
    useQueryAnswer: () => ({ mutateAsync: vi.fn(), data: undefined, isPending: false, isError: false }),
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

vi.mock(import("../../frontend/src/features/library/uploadWorkflow"), () => ({
  useReceiptUpload: () => ({
    progress: null,
    errorKey: null,
    upload: vi.fn(),
  }),
}));

vi.mock(import("../../frontend/src/features/library/importWorkflow"), () => ({
  useFolderImportWorkflow: () => ({
    importOpen: false,
    importState: { kind: "idle" },
    openImport: vi.fn(),
    closeImport: vi.fn(),
    importManual: vi.fn(),
    importSelection: vi.fn(),
  }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { SearchView } from "../../frontend/src/features/search/SearchView";

function wrap(node: ReactNode, path: string) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/" element={<div data-testid="home-placeholder">Inicio</div>} />
            <Route path="*" element={node} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function receipt(id: string, overrides: AnyRecord = {}): AnyRecord {
  return {
    id: `r-${id}`,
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
    validation_warnings_json: [],
    is_manually_edited: false,
    items: [],
    ...overrides,
  };
}

function libraryDocument(id: string) {
  return {
    id,
    title: `${id}.pdf`,
    profile_id: "factura",
    document_date: "2026-12-01",
    status: "ready",
    uploaded_by: "u-admin",
    created_at: "2026-12-01T10:00:00Z",
    receipt: receipt(id),
  };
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
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.exportReceipts.mockReset();
  mocks.exportReceipts.mockResolvedValue({
    blob: new Blob(["xlsx"]),
    filename: "doclenz-comprobantes-2026-12-05.xlsx",
  });
  mocks.exportPending = false;
  mocks.bulkUpdate.mockReset();
  mocks.bulkDelete.mockReset();
  mocks.documents = {
    items: [libraryDocument("doc-1"), libraryDocument("doc-2")],
    total: 2,
    page: 1,
    page_size: 10,
  };
  mocks.searchData = {
    items: [searchResult("doc-1"), searchResult("doc-2"), searchResult("doc-sin-ficha", false)],
    total: 3,
    page: 1,
    page_size: 20,
  };
});

describe("IMP12-T02 · CA-04 · export seleccionados en Biblioteca", () => {
  it("1. aparece con selección, envía solo los ids y muestra el archivo", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />, "/library");

    expect(screen.queryByTestId("selection-export")).toBeNull();

    const rowChecks = screen.getAllByTestId("library-row-select");
    await user.click(rowChecks[0]);

    const exportButton = screen.getByTestId("selection-export");
    expect(exportButton).toHaveAccessibleName("Exportar seleccionados a Excel");
    await user.click(exportButton);

    await waitFor(() =>
      expect(mocks.exportReceipts).toHaveBeenCalledWith({ document_ids: ["doc-1"] }),
    );
    expect(await screen.findByText(/Excel descargado/)).toHaveTextContent(
      "doclenz-comprobantes-2026-12-05.xlsx",
    );
  });

  it("2. el export global conserva su contrato sin `document_ids`", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />, "/library");

    await user.click(screen.getByRole("button", { name: "Exportar a Excel" }));

    await waitFor(() => expect(mocks.exportReceipts).toHaveBeenCalledTimes(1));
    const payload = mocks.exportReceipts.mock.calls[0][0];
    expect(payload).toMatchObject({ receipt_type: null });
    expect(payload).not.toHaveProperty("document_ids");
  });
});

describe("IMP13-T02 · Loop 1 · H-02 · fallback de Biblioteca", () => {
  it("4. «← Atrás» en /library cae a Inicio (/) cuando se abrió directo", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />, "/library");

    await user.click(screen.getByTestId("library-back"));

    expect(screen.getByTestId("home-placeholder")).toHaveTextContent("Inicio");
  });
});

describe("IMP12-T02 · CA-04 · export seleccionados en Búsqueda", () => {
  it("3. el único export vive junto a Resultados y envía solo los ids confirmados", async () => {
    const user = userEvent.setup();
    wrap(<SearchView />, "/search");

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    await screen.findByTestId("search-select-all");
    await user.click(screen.getByTestId("search-select-all"));

    const bar = screen.getByTestId("search-selection-bar");
    expect(within(bar).queryByTestId("search-selection-export")).toBeNull();

    const exportButton = screen.getByTestId("search-export");
    expect(exportButton).toHaveAccessibleName("Exportar a Excel");
    await user.click(exportButton);

    await waitFor(() =>
      expect(mocks.exportReceipts).toHaveBeenCalledWith({
        document_ids: ["doc-1", "doc-2"],
      }),
    );
  });
});
