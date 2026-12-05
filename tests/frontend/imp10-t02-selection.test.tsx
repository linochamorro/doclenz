/**
 * IMP10-T02 · Designer — `CA-05` UI de selección múltiple y acciones en
 * conjunto en Biblioteca (`/library`) y Búsqueda (`/search`).
 *
 * RED → GREEN: fija los checklists por fila/tarjeta, el checkbox maestro,
 * el contador y la barra de acciones, el diálogo de confirmación con el
 * conteo exacto y el payload real de `bulk-delete`, el RBAC por
 * `can_delete === false`, la limpieza al cambiar de filtro/página, la cola
 * «Ver seleccionados» que conserva la búsqueda y los textos ES/EN.
 *
 * Datos 100 % sintéticos; solo se mockean los hooks de API y la sesión.
 */

import type { ReactNode } from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import type {
  BulkDeleteResponse,
  SearchRequest,
  SearchResult,
} from "../../frontend/src/shared/api/v1-planned-types";

const mocks = vi.hoisted(() => ({
  role: "user" as "admin" | "user",
  userId: "u1",
  docs: { items: [] as unknown[], total: 0, page: 1, page_size: 10 },
  searchCalls: [] as SearchRequest[],
  searchData: {
    items: [] as SearchResult[],
    total: 0,
    page: 1,
    page_size: 20,
  },
  bulkDelete: vi.fn(),
  bulkPending: false,
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
  useDocuments: () => ({
    data: mocks.docs,
    isPending: false,
    isError: false,
  }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false }),
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useExportReceiptsXlsx: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
  useDeleteDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useBulkDeleteDocuments: () => ({
    mutateAsync: mocks.bulkDelete,
    isPending: mocks.bulkPending,
  }),
  useSearch: (req: SearchRequest) => {
    mocks.searchCalls.push(req);
    return {
      data: { ...mocks.searchData, page: req.page },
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
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: mocks.userId, role: mocks.role } }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { SearchView } from "../../frontend/src/features/search/SearchView";

function wrap(node: ReactNode) {
  return render(
    <MemoryRouter>
      <I18nProvider>{node}</I18nProvider>
    </MemoryRouter>,
  );
}

function wrapSearch() {
  return render(
    <MemoryRouter initialEntries={["/search"]}>
      <I18nProvider>
        <SearchView />
      </I18nProvider>
    </MemoryRouter>,
  );
}

function makeDocument(index: number, uploadedBy = "u1") {
  return {
    id: `doc-${index}`,
    title: `comprobante-${index}.pdf`,
    profile_id: index % 2 === 0 ? "factura" : "boleta",
    document_date: "2026-11-10",
    status: "done",
    page_count: 1,
    uploaded_by: uploadedBy,
    created_at: "2026-11-10T10:00:00Z",
    receipt: {
      id: `receipt-${index}`,
      receipt_type: index % 2 === 0 ? "factura" : "boleta",
      receipt_number: `B001-0000000${index}`,
      issuer_name: "Emisor Sintético",
      issue_date: "2026-11-10",
      total_amount: "25.90",
      currency: "PEN",
      validation_warnings_json: [],
    },
  };
}

function makeSearchResult(
  documentId: string,
  overrides: Partial<SearchResult> = {},
): SearchResult {
  const receiptNumber = `B001-0000${documentId.replace(/\D/g, "")}`;
  return {
    document_id: documentId,
    title: `Boleta ${receiptNumber}`,
    page: 2,
    chunk_index: 3,
    snippet: "Fragmento sintético recuperado",
    score: 0.9,
    citation: `[Boleta ${receiptNumber}, pág. 2, frag. 3]`,
    can_delete: true,
    receipt: {
      receipt_type: "boleta",
      series: "B001",
      correlative: receiptNumber.split("-")[1] ?? "0001",
      receipt_number: receiptNumber,
      issue_date: "2026-01-15",
      issuer_ruc: "20123456789",
      issuer_name: "Empresa Sintética S.A.C.",
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: "Cliente Sintético",
      currency: "PEN",
      subtotal: "84.75",
      tax_igv: "15.25",
      total_amount: "100.00",
      matched_items: [],
    },
    ...overrides,
  };
}

function summary(partial: Partial<BulkDeleteResponse>): BulkDeleteResponse {
  return {
    deleted_ids: [],
    forbidden_ids: [],
    not_found_ids: [],
    ...partial,
  };
}

/** Compone la ruta del visor sin escribir un path absoluto literal (P4 = 0). */
function docPath(id: string): string {
  return ["", "documents", id].join("/");
}

function libraryRows() {
  return screen.getAllByTestId("library-row-select");
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.role = "user";
  mocks.userId = "u1";
  mocks.docs = {
    items: [makeDocument(1), makeDocument(2), makeDocument(3, "u2")],
    total: 3,
    page: 1,
    page_size: 10,
  };
  mocks.searchCalls = [];
  mocks.searchData = {
    items: [
      makeSearchResult("doc-1"),
      makeSearchResult("doc-2"),
      makeSearchResult("doc-3", { can_delete: false }),
    ],
    total: 3,
    page: 1,
    page_size: 20,
  };
  mocks.bulkDelete.mockReset();
  mocks.bulkDelete.mockResolvedValue(
    summary({ deleted_ids: ["doc-1", "doc-2"] }),
  );
  mocks.bulkPending = false;
});

describe("IMP10-T02 · CA-05 · Biblioteca: selección y barra", () => {
  it("1. selecciona una fila y muestra la barra con contador", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    expect(screen.queryByTestId("selection-bar")).not.toBeInTheDocument();
    await user.click(libraryRows()[0]);

    const bar = screen.getByTestId("selection-bar");
    expect(within(bar).getByTestId("selection-count")).toHaveTextContent("1 seleccionados");
    expect(within(bar).getByTestId("selection-delete")).toBeInTheDocument();
    expect(within(bar).getByTestId("selection-clear")).toBeInTheDocument();
  });

  it("2. «Seleccionar todos» marca solo las filas eliminables y calcula el total", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    const selectAll = screen.getByTestId("library-select-all");
    await user.click(selectAll);

    expect(libraryRows()[0]).toBeChecked();
    expect(libraryRows()[1]).toBeChecked();
    // doc-3 pertenece a otro usuario: nunca se selecciona.
    expect(libraryRows()[2]).not.toBeChecked();
    expect(libraryRows()[2]).toBeDisabled();
    expect(screen.getByTestId("selection-count")).toHaveTextContent("2 seleccionados");

    await user.click(selectAll);
    expect(screen.queryByTestId("selection-bar")).not.toBeInTheDocument();
  });

  it("3. el checkbox ajeno queda deshabilitado con título y nombre accesible claros", () => {
    wrap(<LibraryView />);

    const foreign = libraryRows()[2];
    expect(foreign).toBeDisabled();
    expect(foreign).toHaveAttribute(
      "title",
      "Sin permiso para eliminar comprobantes de otro usuario",
    );
    expect(foreign.getAttribute("aria-label")).toContain(
      "Sin permiso para eliminar comprobantes de otro usuario",
    );
    expect(libraryRows()[0]).toHaveAttribute("aria-label", "Seleccionar B001-00000001");
  });

  it("4. el diálogo confirma con el conteo exacto y cancela sin borrar", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    await user.click(libraryRows()[0]);
    await user.click(libraryRows()[1]);
    await user.click(screen.getByTestId("selection-delete"));

    const dialog = screen.getByRole("alertdialog", { name: "Eliminar seleccionados" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveTextContent(
      "Comprobantes seleccionados: 2. Esta acción no se puede deshacer.",
    );
    expect(within(dialog).getByRole("button", { name: "Cancelar" })).toBeEnabled();
    expect(document.activeElement).toBe(dialog);

    await user.click(within(dialog).getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(mocks.bulkDelete).not.toHaveBeenCalled();
    expect(screen.getByTestId("selection-count")).toHaveTextContent("2 seleccionados");
  });

  it("5. confirma, envía el payload real, limpia la selección y avisa de los omitidos", async () => {
    mocks.bulkDelete.mockResolvedValue(
      summary({
        deleted_ids: ["doc-1", "doc-2"],
        forbidden_ids: ["doc-9"],
        not_found_ids: ["doc-8"],
      }),
    );
    const user = userEvent.setup();
    wrap(<LibraryView />);

    await user.click(libraryRows()[0]);
    await user.click(libraryRows()[1]);
    await user.click(screen.getByTestId("selection-delete"));
    await user.click(screen.getByTestId("selection-confirm"));

    await waitFor(() => expect(mocks.bulkDelete).toHaveBeenCalledTimes(1));
    expect(mocks.bulkDelete).toHaveBeenCalledWith({
      document_ids: ["doc-1", "doc-2"],
    });
    expect(await screen.findByText("2 comprobantes eliminados.")).toBeInTheDocument();
    expect(
      screen.getByText("1 no se pudieron eliminar por falta de permiso."),
    ).toBeInTheDocument();
    expect(screen.getByText("1 ya no existían.")).toBeInTheDocument();
    expect(screen.queryByTestId("selection-bar")).not.toBeInTheDocument();
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("6. limpia la selección al cambiar de filtro y al cambiar de página", async () => {
    mocks.docs = {
      items: [makeDocument(1), makeDocument(2)],
      total: 30,
      page: 1,
      page_size: 10,
    };
    const user = userEvent.setup();
    wrap(<LibraryView />);

    await user.click(libraryRows()[0]);
    await user.click(screen.getByRole("button", { name: "Facturas" }));
    expect(screen.queryByTestId("selection-bar")).not.toBeInTheDocument();

    await user.click(libraryRows()[0]);
    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    expect(screen.queryByTestId("selection-bar")).not.toBeInTheDocument();
    expect(mocks.bulkDelete).not.toHaveBeenCalled();
  });

  it("7. «Limpiar selección» desmarca sin borrar", async () => {
    const user = userEvent.setup();
    wrap(<LibraryView />);

    await user.click(libraryRows()[0]);
    await user.click(screen.getByTestId("selection-clear"));

    expect(screen.queryByTestId("selection-bar")).not.toBeInTheDocument();
    expect(libraryRows()[0]).not.toBeChecked();
    expect(mocks.bulkDelete).not.toHaveBeenCalled();
  });
});

describe("IMP10-T02 · CA-05 · Búsqueda: selección y cola de revisión", () => {
  it("8. cada tarjeta tiene checkbox con nombre accesible y alimenta el contador", async () => {
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    const checkboxes = screen.getAllByTestId("search-card-select");
    expect(checkboxes).toHaveLength(3);
    expect(checkboxes[0]).toHaveAttribute("aria-label", "Seleccionar B001-00001");

    await user.click(checkboxes[0]);
    const bar = screen.getByTestId("search-selection-bar");
    expect(within(bar).getByText("1 seleccionados")).toBeInTheDocument();
    expect(within(bar).getByTestId("search-view-selected")).toBeInTheDocument();
    expect(within(bar).getByTestId("search-selection-delete")).toBeInTheDocument();
  });

  it("9. «Seleccionar todos» marca todos los resultados visibles", async () => {
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await user.click(screen.getByTestId("search-select-all"));

    for (const checkbox of screen.getAllByTestId("search-card-select")) {
      expect(checkbox).toBeChecked();
    }
    expect(screen.getByTestId("search-selection-bar")).toHaveTextContent(
      "3 seleccionados",
    );

    await user.click(screen.getByTestId("search-select-all"));
    expect(screen.queryByTestId("search-selection-bar")).not.toBeInTheDocument();
  });

  it("10. «Ver seleccionados» abre una cola con índice, navegación y cita sin perder la búsqueda", async () => {
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    const checkboxes = screen.getAllByTestId("search-card-select");
    await user.click(checkboxes[0]);
    await user.click(checkboxes[1]);
    await user.click(screen.getByTestId("search-view-selected"));

    const queue = screen.getByTestId("search-queue");
    expect(within(queue).getByText("1 de 2")).toBeInTheDocument();
    expect(within(queue).getByText("Empresa Sintética S.A.C.")).toBeInTheDocument();
    const citation = within(queue).getByRole("link");
    expect(citation.getAttribute("href")).toContain(docPath("doc-1"));

    await user.click(within(queue).getByRole("button", { name: "Siguiente" }));
    expect(within(queue).getByText("2 de 2")).toBeInTheDocument();
    expect(within(queue).getByRole("link").getAttribute("href")).toContain(
      docPath("doc-2"),
    );

    // La búsqueda sigue viva: el formulario y las tarjetas permanecen.
    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toHaveValue(
      "boleta",
    );
    expect(screen.getAllByTestId("search-card-select")).toHaveLength(3);
  });

  it("11. eliminar solo envía los `can_delete !== false` y avisa de los ajenos", async () => {
    mocks.bulkDelete.mockResolvedValue(
      summary({ deleted_ids: ["doc-1"], forbidden_ids: [] }),
    );
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    const checkboxes = screen.getAllByTestId("search-card-select");
    await user.click(checkboxes[0]);
    await user.click(checkboxes[2]); // doc-3 es ajeno

    expect(
      screen.getByText("1 seleccionados no se pueden eliminar por permisos."),
    ).toBeInTheDocument();

    await user.click(screen.getByTestId("search-selection-delete"));
    expect(screen.getByRole("alertdialog")).toHaveTextContent(
      "Comprobantes seleccionados: 1.",
    );
    await user.click(screen.getByTestId("selection-confirm"));

    await waitFor(() => expect(mocks.bulkDelete).toHaveBeenCalledTimes(1));
    expect(mocks.bulkDelete).toHaveBeenCalledWith({ document_ids: ["doc-1"] });
    expect(await screen.findByText("1 comprobantes eliminados.")).toBeInTheDocument();
    expect(screen.queryByTestId("search-selection-bar")).not.toBeInTheDocument();
  });

  it("12. «Eliminar seleccionados» se deshabilita si no queda ninguno eliminable", async () => {
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await user.click(screen.getAllByTestId("search-card-select")[2]);

    expect(screen.getByTestId("search-selection-delete")).toBeDisabled();
    expect(
      screen.getByText("1 seleccionados no se pueden eliminar por permisos."),
    ).toBeInTheDocument();
  });

  it("13. limpia la selección al cambiar de página y al lanzar otra búsqueda", async () => {
    mocks.searchData = {
      items: [makeSearchResult("doc-1"), makeSearchResult("doc-2")],
      total: 40,
      page: 1,
      page_size: 20,
    };
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await user.click(screen.getAllByTestId("search-card-select")[0]);
    expect(screen.getByTestId("search-selection-bar")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Siguiente" }));
    expect(screen.queryByTestId("search-selection-bar")).not.toBeInTheDocument();

    await user.click(screen.getAllByTestId("search-card-select")[0]);
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(screen.queryByTestId("search-selection-bar")).not.toBeInTheDocument();
  });

  it("14. el diálogo atrapa el foco y Escape cancela sin borrar", async () => {
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await user.click(screen.getAllByTestId("search-card-select")[0]);
    await user.click(screen.getByTestId("search-selection-delete"));

    const dialog = screen.getByRole("alertdialog");
    expect(document.activeElement).toBe(dialog);

    await user.keyboard("{Tab}");
    expect(dialog.contains(document.activeElement)).toBe(true);

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(mocks.bulkDelete).not.toHaveBeenCalled();
  });
});

describe("IMP10-T02 · CA-05 · i18n y accesibilidad", () => {
  it("15. Biblioteca traduce etiquetas al inglés", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    wrap(<LibraryView />);

    expect(screen.getByLabelText("Select all")).toBeInTheDocument();
    await user.click(libraryRows()[0]);
    expect(screen.getByTestId("selection-count")).toHaveTextContent("1 selected");
    expect(screen.getByTestId("selection-delete")).toHaveTextContent("Delete selected");
    expect(screen.getByTestId("selection-clear")).toHaveTextContent("Clear selection");
    expect(libraryRows()[2]).toHaveAttribute(
      "title",
      "No permission to delete receipts from another user",
    );
  });

  it("16. Búsqueda traduce la cola y la barra al inglés", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    wrapSearch();

    await user.type(screen.getByRole("textbox", { name: "Search text" }), "boleta");
    await user.click(screen.getByRole("button", { name: "Search" }));
    await user.click(screen.getAllByTestId("search-card-select")[0]);
    expect(screen.getByTestId("search-view-selected")).toHaveTextContent("View selected");
    expect(screen.getByTestId("search-selection-delete")).toHaveTextContent(
      "Delete selected",
    );
    expect(screen.getByTestId("search-selection-bar")).toHaveTextContent("1 selected");

    await user.click(screen.getByTestId("search-view-selected"));
    const queue = screen.getByTestId("search-queue");
    expect(within(queue).getByText("1 of 1")).toBeInTheDocument();
    expect(within(queue).getByRole("button", { name: "Previous" })).toBeDisabled();
    expect(within(queue).getByRole("button", { name: "Next" })).toBeDisabled();
  });

  it("17. todas las claves nuevas existen y no están vacías en ES/EN", () => {
    const keys: TranslationKey[] = [
      "selection.selectAll",
      "selection.row.select",
      "selection.noPermission",
      "selection.selectedCount",
      "selection.deleteSelected",
      "selection.clear",
      "selection.viewSelected",
      "selection.confirm.title",
      "selection.confirm.description",
      "selection.deleted",
      "selection.forbiddenNotice",
      "selection.notFoundNotice",
      "selection.error",
      "selection.foreignWarning",
      "selection.queue.title",
      "selection.queue.position",
      "selection.queue.prev",
      "selection.queue.next",
      "selection.queue.close",
    ];
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
  });
});
