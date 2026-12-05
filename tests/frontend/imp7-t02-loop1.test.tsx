/**
 * IMP7-T02 · Loop 1 — TDD de la causa raíz.
 *
 * `CA-04`: guardar un borrador abierto desde `/import-review` debe enviar
 * `keep_draft: true` (el backend mantiene `draft`); el flujo normal de
 * Biblioteca conserva el PATCH sin el flag. `CA-02`: el 100 % del progreso
 * debe pintarse antes de navegar a `/import-review`.
 *
 * 100 % datos sintéticos.
 */

import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  BatchProgress,
  ImportBatchSummary,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

const requestMock = vi.hoisted(() => vi.fn());
const requestBlobMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: requestMock,
    requestBlob: requestBlobMock,
  };
});

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user" | null,
  document: null as Record<string, unknown> | null,
  documents: { items: [] as unknown[], total: 0, page: 1, page_size: 10 },
  quota: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
  profiles: { items: [{ id: "boleta", name: "Boleta" }], total: 1 },
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
  deleteDocument: vi.fn(),
  uploadDocument: vi.fn(),
  importFolder: vi.fn(),
  importBatchSequential: vi.fn(),
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
  exportReceipts: vi.fn(),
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
  useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
  useDocuments: () => ({ data: mocks.documents, isPending: false, isError: false }),
  useQuota: () => ({ data: mocks.quota, isPending: false, isError: false }),
  useProfiles: () => ({ data: mocks.profiles, isPending: false, isError: false }),
  useImportFolder: () => ({ mutateAsync: mocks.importFolder, isPending: false }),
  useImportBatchSequential: () => ({
    mutateAsync: mocks.importBatchSequential,
    isPending: false,
  }),
  useCheckDuplicates: () => ({ mutateAsync: mocks.checkDuplicates, isPending: false }),
  useConfirmBatch: () => ({ mutateAsync: mocks.confirmBatch, isPending: false }),
  useExportReceiptsXlsx: () => ({
    mutateAsync: mocks.exportReceipts,
    isPending: false,
    isError: false,
  }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

const STORAGE_KEY = "doclenz.importReviewBatch";
const DOC_PATH = ["", "documents", "doc-1"].join("/");

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

function makeFile(name: string, relativePath = `Datos/${name}`): File {
  const file = new File([new Uint8Array(4)], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { configurable: true, value: 1024 });
  Object.defineProperty(file, "webkitRelativePath", { configurable: true, value: relativePath });
  return file;
}

function selectFolder(files: File[]) {
  const input = screen.getByTestId("import-folder-input");
  Object.defineProperty(input, "files", { configurable: true, value: files });
  // eslint-disable-next-line testing-library/no-node-access
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

function makeReceipt(overrides: Record<string, unknown> = {}) {
  return {
    receipt_type: "factura",
    series: "F001",
    correlative: "00000123",
    receipt_number: "F001-00000123",
    issue_date: "2026-12-01",
    issue_time: "10:30",
    due_date: null,
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Nexo Sintético S.A.C.",
    issuer_address: "Av. Sintética 123",
    customer_doc_type: "DNI",
    customer_doc_number: "12345678",
    customer_name: "Cliente Sintético",
    customer_address: "Jr. Sintético 456",
    subtotal: "100.00",
    tax_igv: "18.00",
    discount_amount: "0.00",
    other_charges: "0.00",
    total_amount: "118.00",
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
    title: "Factura F001-00000123",
    profile_id: "factura",
    document_date: "2026-12-01",
    status: "ready",
    page_count: 1,
    uploaded_by: "u1",
    created_at: "2026-12-01T10:00:00Z",
    review_status: "draft",
    pages: [{ page_number: 1, text: "Página sintética.", image_url: null }],
    chunks: [],
    fields: [],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function renderViewer(initialEntry: string) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route
              path="/documents/:id"
              element={
                <>
                  <DocumentView documentId="doc-1" />
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/library"
              element={
                <>
                  <div data-testid="library-placeholder" />
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/import-review"
              element={
                <>
                  <div data-testid="review-placeholder" />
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

function renderLibrary() {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/library"]}>
          <Routes>
            <Route
              path="*"
              element={
                <>
                  <LibraryView />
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

const batchSummary: ImportBatchSummary = {
  batch_id: "batch-loop1",
  imported: 2,
  total_found: 2,
  imported_documents: ["d1", "d2"],
  document_ids: ["d1", "d2"],
  skipped: [],
  failed: [],
  imported_items: [],
};

let rafCallbacks: FrameRequestCallback[] = [];

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);
  mocks.role = "admin";
  mocks.document = makeDetail();
  mocks.documents = { items: [], total: 0, page: 1, page_size: 10 };
  mocks.quota = { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false };
  mocks.profiles = { items: [{ id: "boleta", name: "Boleta" }], total: 1 };

  mocks.updateFields.mockReset();
  mocks.updateReceipt.mockReset();
  mocks.updateReceipt.mockResolvedValue(makeDetail({ review_status: "draft" }));
  mocks.reextract.mockReset();
  mocks.deleteDocument.mockReset();
  mocks.uploadDocument.mockReset();
  mocks.importFolder.mockReset();
  mocks.importBatchSequential.mockReset();
  mocks.importBatchSequential.mockResolvedValue(batchSummary);
  mocks.checkDuplicates.mockReset();
  mocks.confirmBatch.mockReset();
  mocks.exportReceipts.mockReset();

  requestMock.mockReset();
  requestMock.mockImplementation((method: string, path: string) => {
    const match = /^\/documents\/([^/?]+)$/.exec(path);
    if (method === "GET" && match) {
      return Promise.resolve({ ...makeDetail(), id: match[1] });
    }
    return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
  });
  requestBlobMock.mockReset();
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });

  rafCallbacks = [];
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
    rafCallbacks.push(callback);
    return rafCallbacks.length;
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP7-T02 Loop 1 · CA-04 · keep_draft en el PATCH", () => {
  it("1. desde /import-review el PATCH incluye keep_draft y vuelve al lote", async () => {
    const user = userEvent.setup();
    renderViewer(`${DOC_PATH}?from=import-review`);

    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as Record<string, unknown>;
    expect(payload.keep_draft).toBe(true);
    expect(payload).not.toHaveProperty("review_status");
    await waitFor(() => expect(screen.getByTestId("review-placeholder")).toBeInTheDocument());
    expect(screen.getByTestId("location")).toHaveTextContent("/import-review");
  });

  it("2. el flujo normal de Biblioteca no envía keep_draft", async () => {
    const user = userEvent.setup();
    mocks.document = makeDetail({ review_status: "confirmed" });
    renderViewer(DOC_PATH);

    await user.click(screen.getByRole("button", { name: "Editar" }));
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as Record<string, unknown>;
    expect(payload).not.toHaveProperty("keep_draft");
    expect(screen.getByTestId("location")).toHaveTextContent(DOC_PATH);
  });
});

describe("IMP7-T02 Loop 1 · CA-02 · el 100 % se pinta antes de navegar", () => {
  it("3. el último progreso se renderiza y la navegación espera un frame", async () => {
    const user = userEvent.setup();
    let emitProgress: ((progress: BatchProgress) => void) | null = null;
    let resolveBatch!: (summary: ImportBatchSummary) => void;
    mocks.importBatchSequential.mockImplementation(
      (variables: { onProgress?: (progress: BatchProgress) => void }) => {
        emitProgress = variables.onProgress ?? null;
        return new Promise<ImportBatchSummary>((resolve) => {
          resolveBatch = resolve;
        });
      },
    );

    renderLibrary();
    await screen.findByText("Todavía no hay documentos");
    await user.click(screen.getByRole("button", { name: "Importar carpeta" }));

    selectFolder([makeFile("uno.pdf"), makeFile("dos.pdf")]);
    await user.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(emitProgress).not.toBeNull());

    // Último tick real: progreso al 100 % y resolución del lote en el mismo acto.
    await act(async () => {
      emitProgress!({ processed: 2, total: 2, currentName: "" });
      resolveBatch(batchSummary);
    });

    expect(screen.getByTestId("import-progress")).toHaveAttribute("value", "2");
    const text = screen.getByTestId("import-progress-text");
    expect(text).toHaveTextContent("100 %");
    expect(text).toHaveTextContent("Lote procesado al 100 % (2 archivos).");
    // Aún no navegó: falta el frame de pintura.
    expect(screen.getByTestId("location")).toHaveTextContent("/library");
    expect(sessionStorage.getItem(STORAGE_KEY)).toBeNull();

    act(() => {
      const pending = rafCallbacks;
      rafCallbacks = [];
      pending.forEach((callback) => callback(0));
    });

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent("/import-review"),
    );
    expect(sessionStorage.getItem(STORAGE_KEY)).toContain("d2");
  });
});
