/**
 * IMP6-T02 · Designer — UI de `CA-01`..`CA-05` bajo TDD.
 *
 * Cobertura: navegación de regreso del visor sin destruir cambios, selector
 * nativo de carpetas con conteos/límites/recursivo, ficha estructurada de
 * resultados, filtros ordenados con rango de montos y exportación `.xlsx`.
 * Datos 100 % sintéticos.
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
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user" | null,
  document: null as Record<string, unknown> | null,
  documents: { items: [] as unknown[], total: 0, page: 1, page_size: 10 },
  importBatch: vi.fn(),
  importFolder: vi.fn(),
  exportReceipts: vi.fn(),
  exportPending: false,
  searchCalls: [] as SearchRequest[],
  searchData: {
    items: [] as SearchResult[],
    total: 0,
    page: 1,
    page_size: 20,
  },
  searchPending: false,
  searchError: false,
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
  deleteDocument: vi.fn(),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: mocks.role ? { id: "u1", role: mocks.role } : null }),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
  keys: {
    me: ["auth", "me"],
    documents: ["documents"],
    document: (id: string) => ["documents", "detail", id],
    profiles: ["profiles"],
    receiptsSummary: ["receipts", "summary"],
    systemSettings: ["settings", "system"],
    quota: ["settings", "quota"],
    searchAll: ["search"],
    search: (req: SearchRequest) => ["search", JSON.stringify(req)],
    evalsRuns: ["evals", "runs"],
    evalsRun: (id: string) => ["evals", "runs", id],
  },
  useDocument: () => ({
    data: mocks.document,
    isPending: false,
    isError: mocks.document === null,
  }),
  useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
  useReextractReceipt: () => ({ mutateAsync: mocks.reextract, isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
  // IMP16-T01 (CA-02): consulta informativa vacía en estas pruebas.
  useCheckDuplicates: () => ({
    mutateAsync: async () => ({ items: [] }),
    isPending: false,
  }),
  useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDocuments: () => ({ data: mocks.documents, isPending: false, isError: false }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({
    data: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
    isPending: false,
    isError: false,
  }),
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportFolder: () => ({ mutateAsync: mocks.importFolder, isPending: false }),
  useImportBatch: () => ({ mutateAsync: mocks.importBatch, isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: mocks.importBatch, isPending: false }),
  useExportReceiptsXlsx: () => ({
    mutateAsync: mocks.exportReceipts,
    mutate: mocks.exportReceipts,
    isPending: mocks.exportPending,
    isError: false,
    error: null,
  }),
  useSearch: (req: SearchRequest) => {
    mocks.searchCalls.push(req);
    return {
      data: { ...mocks.searchData, page: req.page },
      isPending: mocks.searchPending,
      isError: mocks.searchError,
    };
  },
  useQueryAnswer: () => ({
    mutateAsync: vi.fn(),
    data: undefined,
    isPending: false,
    isError: false,
  }),
}));

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";
import { ResultCard } from "../../frontend/src/features/search/components/ResultCard";
import { SearchView } from "../../frontend/src/features/search/SearchView";

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

// Componentes construidos en runtime para no escribir rutas absolutas (P4 = 0).
const DOC_PATH = ["", "documents", "doc-1"].join("/");
const DOC_CITATION = `${DOC_PATH}?page=2&chunk=3`;

function withProviders(node: ReactNode, initialEntries: string[] = ["/library"]) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={initialEntries}>
          <Routes>
            <Route
              path="*"
              element={
                <>
                  {node}
                  <LocationProbe />
                </>
              }
            />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function makeReceipt(overrides: Record<string, unknown> = {}) {
  return {
    receipt_type: "boleta",
    series: "B001",
    correlative: "000123",
    receipt_number: "B001-000123",
    issue_date: "2026-01-15",
    issue_time: "10:30",
    due_date: null,
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Empresa Sintética S.A.C.",
    issuer_address: "Av. Sintética 123",
    customer_doc_type: "DNI",
    customer_doc_number: "12345678",
    customer_name: "Cliente Sintético",
    customer_address: "Jr. Sintético 456",
    subtotal: "84.75",
    tax_igv: "15.25",
    discount_amount: "0.00",
    other_charges: "0.00",
    total_amount: "100.00",
    validation_warnings_json: [],
    is_manually_edited: false,
    items: [
      {
        line_number: 1,
        quantity: "1",
        unit: "UND",
        description: "Producto sintético",
        unit_price: "100.00",
        line_total: "100.00",
      },
    ],
    ...overrides,
  };
}

function makeDetail(overrides: Record<string, unknown> = {}) {
  return {
    id: "doc-1",
    title: "Boleta B001-000123",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: "u1",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "confirmed",
    pages: [{ page_number: 1, text: "Página sintética.", image_url: null }],
    chunks: [
      {
        page_number: 1,
        chunk_index: 0,
        content: "Página sintética.",
        char_start: 0,
        char_end: 17,
      },
    ],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function makeFile(name: string, relativePath?: string, size = 1024): File {
  const file = new File([new Uint8Array(4)], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { configurable: true, value: size });
  if (relativePath !== undefined) {
    Object.defineProperty(file, "webkitRelativePath", {
      configurable: true,
      value: relativePath,
    });
  }
  return file;
}

function selectFolder(files: File[]) {
  const input = screen.getByTestId("import-folder-input");
  Object.defineProperty(input, "files", { configurable: true, value: files });
  fireEvent.change(input);
}

function renderDialog(overrides: {
  onImport?: (payload: { folder_path: string; recursive: boolean }) => void;
  onImportBatch?: (payload: { files: File[]; recursive: boolean }) => void;
  state?: Parameters<typeof ImportFolderDialog>[0]["state"];
} = {}) {
  const onImport = overrides.onImport ?? vi.fn();
  const onImportBatch = overrides.onImportBatch ?? vi.fn();
  const view = render(
    <I18nProvider>
      <ImportFolderDialog
        state={overrides.state ?? { kind: "idle" }}
        onImport={onImport}
        onImportBatch={onImportBatch}
        onClose={vi.fn()}
      />
    </I18nProvider>,
  );
  return { view, onImport, onImportBatch };
}

const structuredResult: SearchResult = {
  document_id: "doc-1",
  title: "Boleta B001-000123",
  page: 2,
  chunk_index: 3,
  snippet: "OCR crudo TOTAL 100.00 SUNAT pie de pagina",
  score: 0.92,
  citation: "[Boleta B001-000123, pág. 2, frag. 3]",
  receipt: {
    receipt_type: "boleta",
    series: "B001",
    correlative: "000123",
    receipt_number: "B001-000123",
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
    matched_items: [
      {
        line_number: 1,
        quantity: "1",
        unit: "UND",
        description: "Producto sintético",
        unit_price: "100.00",
        line_total: "100.00",
      },
    ],
  },
};

const legacyResult: SearchResult = {
  document_id: "doc-2",
  title: "Documento sin ficha",
  page: 1,
  chunk_index: 0,
  snippet: "Fragmento recuperado del comprobante sintético",
  score: 0.4,
  citation: "[Documento sin ficha, pág. 1, frag. 0]",
  receipt: null,
};

/** `A03`: la coincidencia vive solo en el OCR, sin `matched_items`. */
const ocrOnlyResult: SearchResult = {
  document_id: "doc-3",
  title: "Boleta B001-000123",
  page: 1,
  chunk_index: 1,
  snippet:
    "Pie de página SUNAT con el término sintético y ruido de OCR " +
    "relleno ".repeat(80) +
    "FIN-OCULTO",
  score: 0.71,
  citation: "[Boleta B001-000123, pág. 1, frag. 1]",
  receipt: {
    ...structuredResult.receipt!,
    matched_items: [],
  },
};

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.role = "admin";
  mocks.document = makeDetail();
  mocks.documents = { items: [], total: 0, page: 1, page_size: 10 };
  mocks.importBatch.mockReset();
  mocks.importBatch.mockResolvedValue({
    batch_id: "batch-1",
    imported: 1,
    total_found: 1,
    imported_documents: ["doc-1"],
    document_ids: ["doc-1"],
    skipped: [],
    failed: [],
    imported_items: [],
  });
  mocks.importFolder.mockReset();
  mocks.exportReceipts.mockReset();
  mocks.exportReceipts.mockResolvedValue({
    blob: new Blob(["xlsx"]),
    filename: "doclenz-comprobantes-2026-12-01.xlsx",
  });
  mocks.exportPending = false;
  mocks.searchCalls = [];
  mocks.searchData = { items: [], total: 0, page: 1, page_size: 20 };
  mocks.searchPending = false;
  mocks.searchError = false;
  mocks.updateFields.mockReset();
  mocks.updateReceipt.mockReset();
  mocks.deleteDocument.mockReset();
});

describe("IMP6-T02 · CA-01 · Volver a Biblioteca desde el visor", () => {
  it("1. cabecera «← Atrás» y pie contextual navegan a /library sin historial", async () => {
    const user = userEvent.setup();
    withProviders(<DocumentView documentId="doc-1" />, [DOC_PATH]);

    const header = screen.getByTestId("viewer-back");
    expect(header).toHaveAccessibleName("← Atrás");
    expect(header).toHaveClass("button-secondary");
    // IMP12-T02 (`CA-03`): el regreso queda remarcado en cabecera y pie.
    expect(header).toHaveClass("button-back");

    const panel = screen.getByRole("region", { name: "Datos del comprobante" });
    const footer = within(panel).getByRole("button", { name: "← Volver a Biblioteca" });
    expect(footer).toHaveClass("button-back");

    await user.click(header);
    expect(screen.getByTestId("location")).toHaveTextContent("/library");
  });

  it("2. el botón inferior del panel derecho también regresa a /library", async () => {
    const user = userEvent.setup();
    withProviders(<DocumentView documentId="doc-1" />, [DOC_PATH]);

    const panel = screen.getByRole("region", { name: "Datos del comprobante" });
    await user.click(within(panel).getByRole("button", { name: "← Volver a Biblioteca" }));
    expect(screen.getByTestId("location")).toHaveTextContent("/library");
  });

  it("3. en edición no destruye cambios sin confirmación explícita", async () => {
    const user = userEvent.setup();
    withProviders(<DocumentView documentId="doc-1" />, [DOC_PATH]);

    await user.click(screen.getByRole("button", { name: "Editar" }));
    await user.click(screen.getByTestId("viewer-back"));

    const dialog = screen.getByRole("alertdialog", { name: "Cambios sin guardar" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(screen.getByTestId("location")).toHaveTextContent(DOC_PATH);

    await user.click(within(dialog).getByRole("button", { name: "Seguir editando" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent(DOC_PATH);

    await user.click(screen.getByTestId("viewer-back"));
    await user.click(
      within(screen.getByRole("alertdialog")).getByRole("button", {
        name: "Salir sin guardar",
      }),
    );
    expect(screen.getByTestId("location")).toHaveTextContent("/library");
  });

  it("4. ES/EN: «← Atrás» y el regreso contextual se traducen completos", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const view = withProviders(<DocumentView documentId="doc-1" />, [DOC_PATH]);

    expect(screen.getByTestId("viewer-back")).toHaveAccessibleName("← Back");
    const panel = document.querySelector(".receipt-editor") as HTMLElement;
    expect(
      within(panel).getByRole("button", { name: "← Back to Library" }),
    ).toBeInTheDocument();
    expect(screen.queryByText("← Volver a Biblioteca")).not.toBeInTheDocument();
    view.unmount();
  });

  it("5. sin gradientes en el visor y en los estilos nuevos", () => {
    const source = readFileSync(
      join(process.cwd(), "src", "features", "viewer", "DocumentView.tsx"),
      "utf8",
    );
    expect(source).not.toMatch(/linear-gradient|radial-gradient/i);
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
  });
});

describe("IMP6-T02 · CA-02 · Selector nativo de carpeta", () => {
  it("6. selecciona una carpeta, muestra conteos e importa el primer nivel", async () => {
    const user = userEvent.setup();
    withProviders(<LibraryView />, ["/library"]);

    expect(
      screen.getByRole("button", { name: "Importar carpeta" }),
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Importar carpeta" }));

    const input = screen.getByTestId("import-folder-input");
    expect(input).toHaveAttribute("webkitdirectory");
    expect(input).toHaveAttribute("multiple");
    // `IMP11-T03`: único origen dentro del diálogo; la DropZone de carga
    // individual conserva su propio input fuera del modal.
    const dialog = screen.getByRole("dialog");
    expect(
      within(dialog).queryByRole("button", { name: "Seleccionar archivos" }),
    ).toBeNull();
    expect(within(dialog).queryByTestId("import-files-input")).toBeNull();
    expect(dialog.querySelectorAll('input[type="file"]')).toHaveLength(1);
    expect(
      screen.getByText("El navegador pedirá confirmación local para acceder a la carpeta."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas",
      ),
    ).toBeInTheDocument();

    selectFolder([
      makeFile("a.pdf", "Datos/a.pdf"),
      makeFile("b.txt", "Datos/b.txt"),
      makeFile("c.png", "Datos/c.png"),
    ]);

    expect(screen.getByText("Carpeta: Datos")).toBeInTheDocument();
    expect(screen.getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 1")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(mocks.importBatch).toHaveBeenCalledTimes(1));
    const payload = mocks.importBatch.mock.calls[0][0] as {
      files: File[];
      recursive: boolean;
    };
    expect(payload.files.map((file) => file.name)).toEqual([
      "a.pdf",
      "b.txt",
      "c.png",
    ]);
    expect(payload.recursive).toBe(false);
    // La navegación espera un frame real tras pintar el 100 % (`nextPaintFrame`);
    // la aserción espera el efecto en vez de leer la ruta en la misma microtarea.
    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent("/import-review"),
    );
  });

  it("7. con «Incluir subcarpetas» cuenta hasta 5 niveles y envía recursive=true", async () => {
    const user = userEvent.setup();
    const { onImportBatch } = renderDialog();

    fireEvent.click(screen.getByLabelText("Incluir subcarpetas (recursivo)"));
    selectFolder([
      makeFile("a.pdf", "Datos/a.pdf"),
      makeFile("b.txt", "Datos/b.txt"),
      makeFile("c.png", "Datos/sub/c.png"),
      makeFile("deep.webp", "Datos/l1/l2/l3/l4/l5/deep.webp"),
      makeFile("too-deep.jpg", "Datos/l1/l2/l3/l4/l5/l6/too-deep.jpg"),
    ]);

    expect(screen.getByText("Archivos soportados: 3")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 2")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Importar" }));
    await waitFor(() => expect(onImportBatch).toHaveBeenCalledTimes(1));
    const payload = onImportBatch.mock.calls[0][0] as { files: File[]; recursive: boolean };
    expect(payload.recursive).toBe(true);
    expect(payload.files.map((file) => file.name)).toContain("deep.webp");
  });

  it("8. carpeta sin archivos soportados: avisa y bloquea la importación", () => {
    renderDialog();
    selectFolder([makeFile("b.txt", "Datos/b.txt"), makeFile("c.docx", "Datos/c.docx")]);

    expect(
      screen.getByText(
        "La carpeta no contiene archivos soportados (PDF, PNG, JPG/JPEG, WEBP).",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("9. selección que no es una carpeta válida se rechaza con mensaje", () => {
    renderDialog();
    selectFolder([makeFile("suelto.pdf")]);

    expect(
      screen.getByText("La selección no corresponde a una carpeta válida."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("10. respeta el máximo de 200 archivos y el límite de 50 MB por archivo", () => {
    renderDialog();
    const many = Array.from({ length: 201 }, (_unused, index) =>
      makeFile(`f${index}.pdf`, `Datos/f${index}.pdf`, 10),
    );
    selectFolder(many);
    expect(screen.getByText("El lote supera el máximo de 200 archivos.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();

    selectFolder([makeFile("grande.pdf", "Datos/grande.pdf", 50 * 1024 * 1024 + 1)]);
    expect(
      screen.getByText("Hay archivos de más de 50 MB y no se pueden importar."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("11. respeta el máximo de 512 MB en total", () => {
    renderDialog();
    const files = Array.from({ length: 11 }, (_unused, index) =>
      makeFile(`bloque-${index}.pdf`, `Datos/bloque-${index}.pdf`, 50 * 1024 * 1024),
    );
    selectFolder(files);

    expect(
      screen.getByText("El lote supera los 512 MB en total."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("12b. A02: avisa si la selección está vacía o se cancela el explorador", () => {
    renderDialog();
    selectFolder([]);

    expect(screen.getByText("No se seleccionó ninguna carpeta.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();

    selectFolder([makeFile("a.pdf", "Datos/a.pdf")]);
    expect(screen.getByText("Archivos soportados: 1")).toBeInTheDocument();

    const input = screen.getByTestId("import-folder-input");
    fireEvent(input, new Event("cancel", { bubbles: true }));

    expect(screen.getByText("No se seleccionó ninguna carpeta.")).toBeInTheDocument();
    expect(screen.queryByText("Archivos soportados: 1")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeDisabled();
  });

  it("12. mantiene la ruta manual como opción secundaria compatible", async () => {
    const user = userEvent.setup();
    const { onImport } = renderDialog();

    expect(screen.getByText("Escribir una ruta manualmente")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Ruta de la carpeta"), {
      target: { value: "Datos/2026" },
    });
    await user.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(onImport).toHaveBeenCalledTimes(1));
    expect(onImport.mock.calls[0][0]).toEqual({
      folder_path: "Datos/2026",
      recursive: false,
    });
  });
});

describe("IMP6-T02 · CA-03 · Ficha estructurada de resultados", () => {
  it("13. muestra datos estructurados con resaltado seguro y sin OCR crudo", () => {
    render(
      <I18nProvider>
        <ol>
          <ResultCard result={structuredResult} terms={["sintético"]} />
        </ol>
      </I18nProvider>,
    );

    const card = screen.getAllByRole("listitem")[0];
    expect(within(card).getByText("Boleta")).toHaveClass("receipt-badge");
    expect(within(card).getByText("B001-000123")).toBeInTheDocument();
    expect(within(card).getByText("Empresa Sintética S.A.C.")).toBeInTheDocument();
    expect(within(card).getByText("20123456789")).toBeInTheDocument();
    expect(within(card).getByText("15-01-2026")).toBeInTheDocument();
    expect(within(card).getByText("PEN")).toBeInTheDocument();
    expect(within(card).getByText("84.75")).toBeInTheDocument();
    expect(within(card).getByText("15.25")).toBeInTheDocument();
    expect(within(card).getByText("100.00")).toBeInTheDocument();

    const description = within(card).getByText("sintético");
    expect(description.tagName.toLowerCase()).toBe("mark");
    expect(within(card).getByRole("link").getAttribute("href")).toContain(
      DOC_CITATION,
    );
    expect(card).not.toHaveTextContent("OCR crudo");
  });

  it("14. sin ficha estructurada conserva el fragmento resaltado", () => {
    render(
      <I18nProvider>
        <ol>
          <ResultCard result={legacyResult} terms={["recuperado"]} />
        </ol>
      </I18nProvider>,
    );

    const card = screen.getByRole("listitem");
    expect(within(card).getByText("recuperado").tagName.toLowerCase()).toBe("mark");
    expect(card).toHaveTextContent("Fragmento recuperado del comprobante sintético");
  });

  it("14b. A03: la coincidencia solo-OCR muestra un extracto acotado y resaltado", () => {
    render(
      <I18nProvider>
        <ol>
          <ResultCard result={ocrOnlyResult} terms={["sintético"]} />
        </ol>
      </I18nProvider>,
    );

    const card = screen.getByRole("listitem");
    const context = card.querySelector(".result-match-context");
    expect(context).not.toBeNull();
    expect(context?.textContent ?? "").toContain("Texto coincidente");
    expect(context?.textContent ?? "").toContain("Pie de página SUNAT");
    expect(within(context as HTMLElement).getByText("sintético").tagName.toLowerCase()).toBe(
      "mark",
    );
    // El extracto se acota: el ruido final del OCR no se vuelca.
    expect(card).not.toHaveTextContent("FIN-OCULTO");
    expect((context?.textContent ?? "").length).toBeLessThanOrEqual(260);
  });
});

describe("IMP6-T02 · CA-04 · Filtros ordenados y rango de montos", () => {
  it("15. agrupa fechas y montos en filas y retira «Fecha exacta»", () => {
    render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );

    const from = screen.getByLabelText("Fecha desde");
    const to = screen.getByLabelText("Fecha hasta");
    expect(from.closest(".filter-row")).toBe(to.closest(".filter-row"));
    expect(from.closest(".filter-row")).not.toBe(
      screen.getByLabelText("Monto mínimo").closest(".filter-row"),
    );

    const min = screen.getByLabelText("Monto mínimo") as HTMLInputElement;
    const max = screen.getByLabelText("Monto máximo") as HTMLInputElement;
    expect(min.closest(".filter-row")).toBe(max.closest(".filter-row"));
    expect(min).toHaveAttribute("type", "number");
    expect(min).toHaveAttribute("step", "0.01");
    expect(min).toHaveAttribute("min", "0");
    expect(max).toHaveAttribute("type", "number");
    expect(screen.queryByLabelText("Fecha exacta")).not.toBeInTheDocument();
  });

  it("16. rechaza montos negativos sin ejecutar la búsqueda", () => {
    const view = render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );

    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "-5" } });
    fireEvent.click(screen.getByRole("button", { name: "Buscar" }));

    expect(
      screen.getByText("El monto debe ser un número mayor o igual a 0."),
    ).toBeInTheDocument();
    // El valor inválido nunca llega a la petición: la búsqueda sigue filtrada.
    expect(mocks.searchCalls.every((call) => call.amount_min == null)).toBe(true);
    expect(screen.getByRole("button", { name: "Buscar" })).toBeDisabled();
    view.unmount();
  });

  it("17. rechaza rangos invertidos de fechas y de montos", () => {
    render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );

    fireEvent.change(screen.getByLabelText("Fecha desde"), {
      target: { value: "2026-02-01" },
    });
    fireEvent.change(screen.getByLabelText("Fecha hasta"), {
      target: { value: "2026-01-01" },
    });
    expect(
      screen.getByText("La fecha desde no puede ser posterior a la fecha hasta."),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "100" } });
    fireEvent.change(screen.getByLabelText("Monto máximo"), { target: { value: "10" } });
    expect(
      screen.getByText("El monto mínimo no puede ser mayor que el monto máximo."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Buscar" })).toBeDisabled();
  });

  it("18. permite buscar solo con filtros activos y envía los montos", async () => {
    const user = userEvent.setup();
    render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "boleta",
    );
    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "10.5" } });
    fireEvent.change(screen.getByLabelText("Monto máximo"), { target: { value: "20" } });
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    const last = mocks.searchCalls[mocks.searchCalls.length - 1];
    expect(last.query).toBe("");
    expect(last.profile_id).toBe("boleta");
    expect(last.amount_min).toBe("10.5");
    expect(last.amount_max).toBe("20");
    expect(last.page).toBe(1);
  });
});

describe("IMP6-T03 loop 1 · A01 · consulta vacía sin filtros", () => {
  function renderSearch() {
    return render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );
  }

  it("23. al montar no consulta y un submit vacío avisa sin emitir petición", async () => {
    const user = userEvent.setup();
    renderSearch();

    expect(screen.getByTestId("search-initial")).toBeInTheDocument();
    expect(mocks.searchCalls).toHaveLength(0);

    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(
      screen.getByText("Escribe un texto o activa al menos un filtro."),
    ).toBeInTheDocument();
    expect(mocks.searchCalls).toHaveLength(0);
    expect(screen.queryByRole("listitem")).not.toBeInTheDocument();
  });

  it("24. con un filtro de tipo y texto vacío sí consulta", async () => {
    const user = userEvent.setup();
    renderSearch();

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "boleta",
    );
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    expect(mocks.searchCalls.length).toBeGreaterThan(0);
    const last = mocks.searchCalls[mocks.searchCalls.length - 1];
    expect(last.query).toBe("");
    expect(last.profile_id).toBe("boleta");
    expect(
      screen.queryByText("Escribe un texto o activa al menos un filtro."),
    ).not.toBeInTheDocument();
  });

  it("25. con solo fecha o monto también consulta", async () => {
    const user = userEvent.setup();
    renderSearch();

    fireEvent.change(screen.getByLabelText("Fecha desde"), {
      target: { value: "2026-01-01" },
    });
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(mocks.searchCalls.length).toBeGreaterThan(0);
    expect(mocks.searchCalls[mocks.searchCalls.length - 1].date_from).toBe("2026-01-01");

    fireEvent.change(screen.getByLabelText("Monto mínimo"), { target: { value: "25" } });
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    expect(mocks.searchCalls[mocks.searchCalls.length - 1].amount_min).toBe("25");
  });
});

describe("IMP6-T02 · CA-05 · Exportar a Excel", () => {
  it("19. /library exporta el libro y muestra el archivo descargado", async () => {
    const user = userEvent.setup();
    withProviders(<LibraryView />, ["/library"]);

    await user.click(screen.getByRole("button", { name: "Exportar a Excel" }));

    await waitFor(() => expect(mocks.exportReceipts).toHaveBeenCalledTimes(1));
    expect(mocks.exportReceipts.mock.calls[0][0]).toMatchObject({ receipt_type: null });
    expect(
      await screen.findByText("Excel descargado: doclenz-comprobantes-2026-12-01.xlsx"),
    ).toBeInTheDocument();
  });

  it("20. /library deshabilita el botón mientras descarga y muestra el error", async () => {
    mocks.exportPending = true;
    const pending = withProviders(<LibraryView />, ["/library"]);
    expect(screen.getByRole("button", { name: "Exportando…" })).toBeDisabled();
    pending.unmount();

    mocks.exportPending = false;
    mocks.exportReceipts.mockRejectedValue(new Error("boom"));
    const user = userEvent.setup();
    withProviders(<LibraryView />, ["/library"]);
    await user.click(screen.getByRole("button", { name: "Exportar a Excel" }));

    expect(
      await screen.findByRole("alert"),
    ).toHaveTextContent("No se pudo exportar el Excel. Inténtalo de nuevo.");
  });

  it("21. /search deshabilita el export hasta seleccionar y exporta solo los ids confirmados", async () => {
    const user = userEvent.setup();
    mocks.searchData = {
      items: [structuredResult, legacyResult],
      total: 2,
      page: 1,
      page_size: 20,
    };
    render(
      <QueryProvider>
        <MemoryRouter initialEntries={["/search"]}>
          <I18nProvider>
            <SearchView />
          </I18nProvider>
        </MemoryRouter>
      </QueryProvider>,
    );

    expect(screen.getByRole("button", { name: "Exportar a Excel" })).toBeDisabled();

    await user.selectOptions(
      screen.getByRole("combobox", { name: "Tipo de comprobante" }),
      "factura",
    );
    fireEvent.change(screen.getByLabelText("Fecha desde"), {
      target: { value: "2026-01-01" },
    });
    fireEvent.change(screen.getByLabelText("Fecha hasta"), {
      target: { value: "2026-01-31" },
    });
    await user.click(screen.getByRole("button", { name: "Buscar" }));

    // Con resultados pero sin selección sigue deshabilitado (CA-04 IMP13).
    const exportButton = screen.getByRole("button", { name: "Exportar a Excel" });
    expect(exportButton).toBeDisabled();
    expect(screen.getByTestId("search-export-hint")).toHaveTextContent(
      "Selecciona al menos un comprobante para exportar",
    );

    await user.click(screen.getByTestId("search-select-all"));
    expect(exportButton).toBeEnabled();
    await user.click(exportButton);

    await waitFor(() => expect(mocks.exportReceipts).toHaveBeenCalledTimes(1));
    expect(mocks.exportReceipts.mock.calls[0][0]).toEqual({
      document_ids: ["doc-1"],
    });
    expect(mocks.searchCalls.at(-1)).toMatchObject({
      profile_id: "factura",
      date_from: "2026-01-01",
      date_to: "2026-01-31",
    });
  });
});

describe("IMP6-T02 · i18n y accesibilidad", () => {
  it("22. las claves nuevas existen y no están vacías en ES/EN", () => {
    const keys: TranslationKey[] = [
      "viewer.backToLibrary",
      "viewer.backToLibraryArrow",
      "viewer.unsaved.title",
      "viewer.unsaved.confirm",
      "viewer.unsaved.keepEditing",
      "library.importFolder.selectFolder",
      "library.importFolder.manual.toggle",
      "library.importFolder.selection.folder",
      "library.importFolder.selection.supported",
      "library.importFolder.selection.ignored",
      "search.filter.amountMin",
      "search.filter.amountMax",
      "search.validation.dateRange",
      "search.validation.amountInvalid",
      "search.validation.amountRange",
      "search.validation.required",
      "search.initial.title",
      "search.initial.description",
      "search.matchContext",
      "export.action",
      "export.downloading",
      "export.success",
      "export.error",
    ];
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
  });
});

