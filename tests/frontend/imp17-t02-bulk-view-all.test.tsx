/**
 * IMP17-T02 · Designer — `CA-05` ocultar «Aplicar» tras éxito y `CA-06` «Ver todos».
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - `BulkEditDialog` con `result !== null` muestra solo el resumen y «Cerrar»
 *   (primario), sin `Aplicar a seleccionados`;
 * - Biblioteca ofrece `10 / 25 / 50 / Todos` (default 10) y Búsqueda
 *   `20 / 50 / Todos` (default 20);
 * - «Todos» pide `page_size=1000` a la API, oculta la paginación y permite
 *   seleccionar/exportar todo lo filtrado en un contenedor con scroll.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import type { ReactNode } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { endpoints } from "../../frontend/src/shared/api/endpoints";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  docCalls: [] as Array<Record<string, unknown>>,
  searchCalls: [] as Array<Record<string, unknown>>,
  documents: [] as AnyRecord[],
  documentsTotal: 0,
  searchItems: [] as AnyRecord[],
  searchTotal: 0,
  exportReceipts: vi.fn(),
  bulkUpdate: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDocuments: (params?: Record<string, unknown>) => {
      mocks.docCalls.push(params ?? {});
      return {
        data: {
          items: mocks.documents,
          total: mocks.documentsTotal,
          page: (params?.page as number | undefined) ?? 1,
          page_size: (params?.page_size as number | undefined) ?? 10,
        },
        isPending: false,
        isError: false,
      };
    },
    useQuota: () => ({
      data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
    useSearch: (req: Record<string, unknown>) => {
      mocks.searchCalls.push(req);
      return {
        data: {
          items: mocks.searchItems,
          total: mocks.searchTotal,
          page: req.page as number,
          page_size: req.page_size as number,
        },
        isPending: false,
        isError: false,
      };
    },
    useBulkUpdateReceipts: () => ({
      mutateAsync: mocks.bulkUpdate,
      isPending: false,
    }),
    useBulkDeleteDocuments: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: mocks.exportReceipts,
      isPending: false,
      isError: false,
      error: null,
    }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u1", role: "admin" } }),
}));

import { BulkEditDialog } from "../../frontend/src/features/search/components/BulkEditDialog";
import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { SearchView } from "../../frontend/src/features/search/SearchView";

function wrap(node: ReactNode, initial = "/") {
  return render(
    <MemoryRouter initialEntries={[initial]}>
      <I18nProvider>{node}</I18nProvider>
    </MemoryRouter>,
  );
}

function libraryDocument(index: number): AnyRecord {
  return {
    id: `doc-${index}`,
    title: `boleta-${index}.pdf`,
    profile_id: "boleta",
    document_date: "2026-12-01",
    status: "done",
    uploaded_by: "u1",
    created_at: "2026-12-01T10:00:00Z",
    receipt: {
      id: `receipt-${index}`,
      receipt_type: "boleta",
      receipt_number: `B001-000000${index}`,
      issuer_name: "Emisor Sintético",
      issue_date: "2026-12-01",
      total_amount: "25.90",
      currency: "PEN",
      validation_warnings_json: [],
    },
  };
}

function searchResult(index: number): AnyRecord {
  return {
    document_id: `doc-${index}`,
    title: `Resultado ${index}`,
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
      receipt_number: `F001-00000${index}`,
      issue_date: "2026-12-01",
      currency: "PEN",
      issuer_name: `Emisor ${index}`,
      issuer_ruc: "20123456789",
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: `Cliente ${index}`,
      subtotal: "100.00",
      tax_igv: "18.00",
      total_amount: "118.00",
      matched_items: [],
    },
  };
}

async function submitSearch() {
  const user = userEvent.setup();
  wrap(<SearchView />, "/search");
  await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
  await user.click(screen.getByRole("button", { name: "Buscar" }));
  await screen.findByTestId("search-select-all");
  return user;
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.docCalls = [];
  mocks.searchCalls = [];
  mocks.exportReceipts.mockReset();
  mocks.exportReceipts.mockResolvedValue({ filename: "comprobantes.xlsx" });
  mocks.bulkUpdate.mockReset();
  mocks.documents = Array.from({ length: 12 }, (_value, index) => libraryDocument(index + 1));
  mocks.documentsTotal = 120;
  mocks.searchItems = Array.from({ length: 25 }, (_value, index) => searchResult(index + 1));
  mocks.searchTotal = 120;
});

describe("IMP17-T02 · CA-05 · tras guardar en lote solo queda el resumen y «Cerrar»", () => {
  const baseProps = {
    count: 2,
    forbiddenCount: 0,
    reference: null,
    busy: false,
    error: false,
    onClose: vi.fn(),
    onApply: vi.fn(),
  };

  it("1. sin resultado muestra «Aplicar a seleccionados» y «Cerrar» secundario", () => {
    render(
      <I18nProvider>
        <BulkEditDialog {...baseProps} result={null} />
      </I18nProvider>,
    );

    expect(screen.getByTestId("bulk-apply")).toBeInTheDocument();
    expect(screen.getByTestId("bulk-close")).toHaveClass("button-secondary");
  });

  it("2. con resultado no renderiza «Aplicar» ni deshabilitado y «Cerrar» es primario", () => {
    render(
      <I18nProvider>
        <BulkEditDialog
          {...baseProps}
          result={{ updated_ids: ["doc-1", "doc-2"], forbidden_ids: [], not_found_ids: [] }}
        />
      </I18nProvider>,
    );

    expect(screen.queryByTestId("bulk-apply")).toBeNull();
    expect(
      screen.queryByRole("button", { name: "Aplicar a seleccionados" }),
    ).not.toBeInTheDocument();
    expect(screen.getByTestId("bulk-result")).toHaveTextContent("2 comprobantes actualizados.");
    expect(screen.getByTestId("bulk-close")).toHaveClass("button-primary");
  });

  it("3. error y éxito siguen siendo excluyentes", () => {
    const { unmount } = render(
      <I18nProvider>
        <BulkEditDialog {...baseProps} error={true} result={null} />
      </I18nProvider>,
    );
    expect(screen.getByTestId("bulk-error")).toBeInTheDocument();
    expect(screen.queryByTestId("bulk-result")).toBeNull();
    expect(screen.getByTestId("bulk-apply")).toBeInTheDocument();
    unmount();

    render(
      <I18nProvider>
        <BulkEditDialog
          {...baseProps}
          result={{ updated_ids: ["doc-1"], forbidden_ids: [], not_found_ids: [] }}
        />
      </I18nProvider>,
    );
    expect(screen.queryByTestId("bulk-error")).toBeNull();
    expect(screen.getByTestId("bulk-result")).toBeInTheDocument();
  });
});

describe("IMP17-T02 · CA-06 · «Ver todos» en Biblioteca", () => {
  it("4. selector 10/25/50/Todos con 10 por defecto y a11y", () => {
    wrap(<LibraryView />);

    const select = screen.getByLabelText("Comprobantes por vista");
    expect(select).toHaveValue("10");
    expect(
      Array.from((select as HTMLSelectElement).options).map((option) => option.value),
    ).toEqual(["10", "25", "50", "all"]);
    expect(
      Array.from((select as HTMLSelectElement).options).map((option) => option.textContent),
    ).toEqual(["10", "25", "50", "Todos"]);
    expect(mocks.docCalls[mocks.docCalls.length - 1].page_size).toBe(10);
  });

  it("5. «Todos» pide page_size=1000, oculta la paginación y usa scroll limpio", () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    expect(
      screen.getByRole("navigation", { name: "Paginación de comprobantes" }),
    ).toBeInTheDocument();

    user.selectOptions(screen.getByLabelText("Comprobantes por vista"), "all");

    return waitFor(() => {
      expect(mocks.docCalls[mocks.docCalls.length - 1].page_size).toBe(1000);
      expect(
        screen.queryByRole("navigation", { name: "Paginación de comprobantes" }),
      ).toBeNull();
      expect(screen.getByTestId("library-table-scroll")).toHaveClass("table-scroll-all");
    });
  });

  it("6. 25 por vista pagina y «Todos» construye page_size=1000 en la URL", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    user.selectOptions(screen.getByLabelText("Comprobantes por vista"), "25");
    await waitFor(() => expect(mocks.docCalls[mocks.docCalls.length - 1].page_size).toBe(25));
    expect(
      screen.getByRole("navigation", { name: "Paginación de comprobantes" }),
    ).toBeInTheDocument();

    expect(endpoints.documents({ page: 1, page_size: 1000 })).toContain("page_size=1000");
  });

  it("7. en «Todos» la selección y el export cubren todo lo filtrado", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    user.selectOptions(screen.getByLabelText("Comprobantes por vista"), "all");
    await waitFor(() =>
      expect(screen.getByTestId("library-table-scroll")).toHaveClass("table-scroll-all"),
    );

    await user.click(screen.getByTestId("library-select-all"));
    expect(screen.getByTestId("selection-count")).toHaveTextContent("12");

    await user.click(screen.getByTestId("selection-export"));
    await waitFor(() => expect(mocks.exportReceipts).toHaveBeenCalledTimes(1));
    const payload = mocks.exportReceipts.mock.calls[0][0] as AnyRecord;
    expect((payload.document_ids as string[]).length).toBe(12);
  });
});

describe("IMP17-T02 · CA-06 · «Ver todos» en Búsqueda", () => {
  it("8. selector 20/50/Todos con 20 por defecto", async () => {
    await submitSearch();

    const select = screen.getByLabelText("Resultados por vista");
    expect(select).toHaveValue("20");
    expect(
      Array.from((select as HTMLSelectElement).options).map((option) => option.value),
    ).toEqual(["20", "50", "all"]);
    expect(mocks.searchCalls[mocks.searchCalls.length - 1].page_size).toBe(20);
  });

  it("9. «Todos» pide page_size=1000, oculta paginación y da scroll a los resultados", async () => {
    const user = await submitSearch();

    expect(
      screen.getByRole("navigation", { name: "Paginación de resultados" }),
    ).toBeInTheDocument();

    user.selectOptions(screen.getByLabelText("Resultados por vista"), "all");

    await waitFor(() => {
      expect(mocks.searchCalls[mocks.searchCalls.length - 1].page_size).toBe(1000);
      expect(
        screen.queryByRole("navigation", { name: "Paginación de resultados" }),
      ).toBeNull();
      expect(screen.getByTestId("search-result-list")).toHaveClass("result-list-scroll");
    });
  });

  it("10. en «Todos» se selecciona y exporta todo lo filtrado", async () => {
    const user = await submitSearch();

    user.selectOptions(screen.getByLabelText("Resultados por vista"), "all");
    await waitFor(() =>
      expect(screen.getByTestId("search-result-list")).toHaveClass("result-list-scroll"),
    );

    await user.click(screen.getByTestId("search-select-all"));
    expect(screen.getByTestId("search-selection-count")).toHaveTextContent("25");

    await user.click(screen.getByTestId("search-export"));
    await waitFor(() => expect(mocks.exportReceipts).toHaveBeenCalledTimes(1));
    const payload = mocks.exportReceipts.mock.calls[0][0] as AnyRecord;
    expect((payload.document_ids as string[]).length).toBe(25);
  });

  it("11. 50 por vista vuelve a paginar", async () => {
    const user = await submitSearch();

    user.selectOptions(screen.getByLabelText("Resultados por vista"), "50");
    await waitFor(() =>
      expect(mocks.searchCalls[mocks.searchCalls.length - 1].page_size).toBe(50),
    );
    expect(
      screen.getByRole("navigation", { name: "Paginación de resultados" }),
    ).toBeInTheDocument();
  });
});

describe("IMP17-T02 · CA-06 · etiquetas EN", () => {
  it("12. los selectores y «Todos» se traducen", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    wrap(<LibraryView />);

    const viewSelect = screen.getByLabelText("Receipts per view") as HTMLSelectElement;
    expect(viewSelect).toHaveValue("10");
    expect(
      Array.from(viewSelect.options).map((option) => option.textContent),
    ).toEqual(["10", "25", "50", "All"]);

    user.selectOptions(viewSelect, "all");
    await waitFor(() => expect(mocks.docCalls[mocks.docCalls.length - 1].page_size).toBe(1000));
  });
});
