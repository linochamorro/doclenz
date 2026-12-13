/**
 * IMP7-T02 · Designer — UI de `CA-01`..`CA-04` bajo TDD (RED → GREEN).
 *
 * Cobertura: dos orígenes de importación (archivos/carpeta) sin falso error de
 * carpeta, progreso real archivo por archivo, detección y decisión explícita de
 * duplicados con bloqueo de «Guardar lote», y regreso desde «Ver completo» al
 * lote sin confirmar el borrador. Datos 100 % sintéticos.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type {
  BatchProgress,
  ImportBatchSummary,
} from "../../frontend/src/shared/api/v1-planned-types";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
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
import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";
import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

const STORAGE_KEY = "doclenz.importReviewBatch";
const DOC_PATH = ["", "documents", "doc-1"].join("/");
const DRAFT_DOC_PATH = ["", "documents", "draft-1"].join("/");
const REVIEW_PATH = ["", "import-review"].join("/");

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
}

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

function renderDialog(state: Parameters<typeof ImportFolderDialog>[0]["state"] = { kind: "idle" }) {
  return render(
    <I18nProvider>
      <ImportFolderDialog
        state={state}
        onImport={vi.fn()}
        onImportBatch={vi.fn()}
        onClose={vi.fn()}
      />
    </I18nProvider>,
  );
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

function detailResponse(id: string, receipt: Record<string, unknown>) {
  return {
    id,
    title: `${id}.pdf`,
    original_filename: `${id}.pdf`,
    mime_type: "application/pdf",
    detected_format: "pdf",
    size_bytes: 128,
    ocr_status: "done",
    profile_id: "factura",
    uploaded_by: "u1",
    can_delete: true,
    chunks: [],
    pages: [],
    fields: [],
    receipt,
  };
}

function storeBatch(documentIds: string[]) {
  sessionStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      imported: documentIds.length,
      total_found: documentIds.length,
      imported_documents: documentIds,
      imported_items: documentIds.map((documentId) => ({
        document_id: documentId,
        name: documentId === "draft-1" ? "factura.pdf" : "factura-copia.pdf",
        receipt_type: "factura",
        receipt_number: "F001-00000123",
        validation_warnings: [],
      })),
      skipped: [],
      failed: [],
    }),
  );
}

const batchSummary: ImportBatchSummary = {
  batch_id: "batch-1",
  imported: 1,
  total_found: 1,
  imported_documents: ["doc-1"],
  document_ids: ["doc-1"],
  skipped: [],
  failed: [],
  imported_items: [],
};

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);
  mocks.role = "admin";
  mocks.document = makeDetail();
  mocks.documents = { items: [], total: 0, page: 1, page_size: 10 };
  mocks.quota = { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false };
  mocks.profiles = { items: [{ id: "boleta", name: "Boleta" }], total: 1 };

  mocks.updateFields.mockReset();
  mocks.updateFields.mockResolvedValue({});
  mocks.updateReceipt.mockReset();
  mocks.updateReceipt.mockResolvedValue(makeDetail({ review_status: "draft" }));
  mocks.reextract.mockReset();
  mocks.deleteDocument.mockReset();
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockReset();
  mocks.importFolder.mockReset();
  mocks.importBatchSequential.mockReset();
  mocks.importBatchSequential.mockResolvedValue(batchSummary);
  mocks.checkDuplicates.mockReset();
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockReset();
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["doc-1"] });
  mocks.exportReceipts.mockReset();

  requestMock.mockReset();
  requestMock.mockImplementation((method: string, path: string) => {
    const match = /^\/documents\/([^/?]+)$/.exec(path);
    if (method === "GET" && match) {
      return Promise.resolve(detailResponse(match[1], makeReceipt()));
    }
    return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
  });
  requestBlobMock.mockReset();
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(() => "blob:imp7-t02"),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
});

describe("IMP7-T02 · CA-01 · origen único de carpeta (IMP11-T03)", () => {
  it("1. solo carpeta; resumen, límites con 5 niveles y recursivo intactos", () => {
    renderDialog();

    // `IMP11-T03`: «Seleccionar archivos» se retiró; los archivos sueltos ya
    // tienen su DropZone/carga individual.
    expect(screen.queryByRole("button", { name: "Seleccionar archivos" })).toBeNull();
    expect(screen.queryByTestId("import-files-input")).toBeNull();
    expect(screen.queryByText("Evita la confirmación del navegador")).toBeNull();
    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toBeInTheDocument();

    const folderInput = screen.getByTestId("import-folder-input");
    expect(folderInput).toHaveAttribute("webkitdirectory");
    expect(folderInput).toHaveAttribute("multiple");
    expect(document.querySelectorAll('input[type="file"]')).toHaveLength(1);

    // La nota del permiso local acompaña al único selector de carpeta.
    expect(
      screen.getByText("El navegador pedirá confirmación local para acceder a la carpeta."),
    ).toBeInTheDocument();

    selectFolder([
      makeFile("a.pdf", "Datos/a.pdf"),
      makeFile("b.png", "Datos/b.png"),
      makeFile("c.txt", "Datos/c.txt"),
    ]);
    expect(screen.getByText("Carpeta: Datos")).toBeInTheDocument();
    expect(screen.getByText("Archivos soportados: 2")).toBeInTheDocument();
    expect(screen.getByText("Archivos ignorados: 1")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas",
      ),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Incluir subcarpetas (recursivo)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();

    // La ruta manual (compatibilidad con el Gate vigente) sigue disponible.
    expect(screen.getByLabelText("Ruta de la carpeta")).toBeInTheDocument();
  });

  it("1b. en inglés queda un solo origen y la nota se traduce completa", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderDialog();

    expect(screen.queryByRole("button", { name: "Select files" })).toBeNull();
    expect(screen.getByRole("button", { name: "Select folder" })).toBeInTheDocument();
    expect(
      screen.getByText(
        "Your browser will ask for local confirmation to access the folder.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("Skips the browser confirmation")).toBeNull();
  });
});

describe("IMP7-T02 · CA-02 · progreso real archivo por archivo", () => {
  it("2. muestra <progress> 2/5 con el nombre saneado y el 100 % al terminar", async () => {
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

    withProviders(<LibraryView />, ["/library"]);
    await screen.findByText("Todavía no hay documentos");
    await user.click(screen.getByRole("button", { name: "Importar carpeta" }));

    selectFolder([
      makeFile("uno.pdf", "Datos/uno.pdf"),
      makeFile("dos.pdf", "Datos/dos.pdf"),
      makeFile("tres.pdf", "Datos/tres.pdf"),
      makeFile("cuatro.pdf", "Datos/cuatro.pdf"),
      makeFile("factura.pdf", "Datos/factura.pdf"),
    ]);
    await user.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(emitProgress).not.toBeNull());
    act(() => {
      emitProgress!({ processed: 2, total: 5, currentName: "Carpeta/factura.pdf" });
    });

    const progress = screen.getByTestId("import-progress");
    expect(progress).toHaveAttribute("value", "2");
    expect(progress).toHaveAttribute("max", "5");
    expect(progress).toHaveAttribute("aria-valuenow", "2");
    expect(progress).toHaveAttribute("aria-valuemin", "0");
    expect(progress).toHaveAttribute("aria-valuemax", "5");
    const live = screen.getByTestId("import-progress-text");
    expect(live).toHaveAttribute("aria-live", "polite");
    expect(live).toHaveTextContent("Importando archivo 3 de 5 (40 %) — factura.pdf");

    act(() => {
      emitProgress!({ processed: 5, total: 5, currentName: "" });
    });
    expect(screen.getByTestId("import-progress")).toHaveAttribute("value", "5");
    expect(screen.getByTestId("import-progress-text")).toHaveTextContent("100 %");

    await act(async () => {
      resolveBatch({
        ...batchSummary,
        imported: 5,
        total_found: 5,
        imported_documents: ["d1", "d2", "d3", "d4", "d5"],
        document_ids: ["d1", "d2", "d3", "d4", "d5"],
      });
    });

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent("/import-review"),
    );
    expect(sessionStorage.getItem(STORAGE_KEY)).toContain("d5");
  });

  it("2b. un fallo intermedio no aborta: el resumen final conserva fallidos", async () => {
    const user = userEvent.setup();
    mocks.importBatchSequential.mockResolvedValue({
      ...batchSummary,
      imported: 1,
      total_found: 3,
      imported_documents: ["ok-1"],
      document_ids: ["ok-1"],
      failed: [{ name: "rechazada.pdf", reason: "NOT_A_RECEIPT" }],
      skipped: [{ name: "notas.txt", reason: "UNSUPPORTED_EXTENSION" }],
    });

    withProviders(<LibraryView />, ["/library"]);
    await screen.findByText("Todavía no hay documentos");
    await user.click(screen.getByRole("button", { name: "Importar carpeta" }));
    selectFolder([
      makeFile("ok-1.pdf", "Datos/ok-1.pdf"),
      makeFile("rechazada.pdf", "Datos/rechazada.pdf"),
      makeFile("notas.txt", "Datos/notas.txt"),
    ]);
    await user.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent("/import-review"),
    );
    const stored = JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "{}") as {
      failed?: unknown[];
      skipped?: unknown[];
    };
    expect(stored.failed).toHaveLength(1);
    expect(stored.skipped).toHaveLength(1);
  });
});

describe("IMP7-T02 · CA-03 · duplicados y decisión explícita", () => {
  const duplicateItem = (canReplace: boolean) => ({
    document_id: "draft-1",
    receipt_type: "factura" as const,
    series: "F001",
    correlative: "00000123",
    matches: [
      {
        document_id: "confirmed-9",
        receipt_number: "F001-00000123",
        issuer_name: "Nexo S.A.C.",
        issue_date: "2026-12-01",
        total_amount: "118.00",
        can_replace: canReplace,
      },
    ],
    batch_duplicate_ids: ["draft-2"],
  });

  it("3. badge, dos decisiones, reemplazo bloqueado sin permiso y aceptar todo bloqueado", async () => {
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({ items: [duplicateItem(false)] });

    withProviders(<ImportReviewView />, ["/import-review"]);

    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());
    const badge = screen.getByTestId("import-duplicate-badge");
    expect(badge).toHaveTextContent("Posible duplicado");
    const duplicateBox = badge.closest(".import-duplicate") as HTMLElement;
    expect(within(duplicateBox).getByText(/Nexo S\.A\.C\./)).toBeInTheDocument();
    expect(within(duplicateBox).getByText(/F001-00000123/)).toBeInTheDocument();
    expect(within(duplicateBox).getByText(/factura-copia\.pdf/)).toBeInTheDocument();

    // IMP15-T02 (`CA-01`): la alerta solo decide; no repite acciones de fila.
    const actions = screen.getByTestId("import-duplicate-actions");
    expect(within(actions).getAllByRole("button")).toHaveLength(2);
    expect(
      within(actions).getByRole("button", { name: "Conservar ambos" }),
    ).toBeInTheDocument();
    const replace = within(actions).getByRole("button", { name: "Reemplazar anterior" });
    expect(replace).toBeDisabled();
    expect(
      screen.getByText("Sin permiso para reemplazar un comprobante de otro usuario."),
    ).toBeInTheDocument();
    expect(within(actions).queryByRole("button", { name: /Cargar nuevamente/ })).toBeNull();
    expect(within(actions).queryByRole("button", { name: /Eliminar del lote/ })).toBeNull();
    // La fila conserva sus propias acciones para el borrador.
    expect(screen.getByRole("button", { name: /Volver a cargar factura\.pdf/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Eliminar factura\.pdf/ })).toBeInTheDocument();

    // IMP12-T02 (`CA-03`): ambas acciones de aceptar todo el lote se bloquean.
    const save = screen.getByTestId("import-accept-all-bottom");
    expect(save).toBeDisabled();
    expect(screen.getByTestId("import-accept-all-top")).toBeDisabled();
    expect(screen.getByTestId("import-save-blocked")).toHaveTextContent(
      "Queda 1 duplicado sin resolver",
    );

    const keep = within(actions).getByRole("button", { name: "Conservar ambos" });
    await userEvent.setup().click(keep);
    expect(keep).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("import-accept-all-bottom")).toBeEnabled();
    expect(screen.getByTestId("import-accept-all-top")).toBeEnabled();

    await userEvent.setup().click(screen.getByTestId("import-accept-all-bottom"));
    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    expect(mocks.confirmBatch.mock.calls[0][0]).toMatchObject({
      document_ids: expect.arrayContaining(["draft-1", "draft-2"]),
    });
    expect(mocks.confirmBatch.mock.calls[0][0].replace_pairs).toBeUndefined();
  });

  it("4. «Reemplazar anterior» envía replace_pairs y respeta aria-pressed", async () => {
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({ items: [duplicateItem(true)] });

    withProviders(<ImportReviewView />, ["/import-review"]);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    const actions = screen.getByTestId("import-duplicate-actions");
    const replace = within(actions).getByRole("button", { name: "Reemplazar anterior" });
    expect(replace).toBeEnabled();
    await userEvent.setup().click(replace);
    expect(replace).toHaveAttribute("aria-pressed", "true");

    await userEvent.setup().click(screen.getByTestId("import-accept-all-bottom"));
    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    expect(mocks.confirmBatch.mock.calls[0][0]).toMatchObject({
      document_ids: ["draft-1"],
      replace_pairs: [{ document_id: "draft-1", replace_document_id: "confirmed-9" }],
    });
  });

  it("5. «Eliminar» de la fila borra solo el borrador y re-evalúa los restantes", async () => {
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({ items: [duplicateItem(true)] });

    withProviders(<ImportReviewView />, ["/import-review"]);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    const row = screen.getByText("factura.pdf").closest("article") as HTMLElement;
    await userEvent.setup().click(
      within(row).getByRole("button", { name: /Eliminar factura\.pdf/ }),
    );

    await waitFor(() => expect(mocks.deleteDocument).toHaveBeenCalledWith("draft-1"));
    await waitFor(() => expect(screen.queryByText("factura.pdf")).not.toBeInTheDocument());
    expect(screen.getByText("factura-copia.pdf")).toBeInTheDocument();
    await waitFor(() =>
      expect(mocks.checkDuplicates.mock.calls.at(-1)?.[0]).toEqual({
        document_ids: ["draft-2"],
      }),
    );
  });
});

describe("IMP7-T02 · CA-04 · regreso a Revisión de lote", () => {
  function renderViewer(initialEntry: string, document: Record<string, unknown>) {
    mocks.document = document;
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
                path="/import-review"
                element={
                  <>
                    <div data-testid="review-placeholder" />
                    <LocationProbe />
                  </>
                }
              />
              <Route path="/library" element={<div data-testid="library-placeholder" />} />
            </Routes>
          </MemoryRouter>
        </I18nProvider>
      </QueryProvider>,
    );
  }

  it("6. «← Atrás» en cabecera y regreso contextual al lote en el pie", async () => {
    const user = userEvent.setup();
    renderViewer(`${DOC_PATH}?from=import-review`, makeDetail());

    const header = screen.getByTestId("viewer-back");
    expect(header).toHaveAccessibleName("← Atrás");
    const panel = screen.getByRole("region", { name: "Datos del comprobante" });
    expect(
      within(panel).getByRole("button", { name: "← Volver a Revisión de lote" }),
    ).toHaveClass("button-back");
    expect(screen.queryByText("← Volver a Biblioteca")).not.toBeInTheDocument();

    // El borrador está en edición: volver pide confirmación explícita.
    await user.click(header);
    const dialog = screen.getByRole("alertdialog", { name: "Cambios sin guardar" });
    await user.click(within(dialog).getByRole("button", { name: "Salir sin guardar" }));
    expect(screen.getByTestId("review-placeholder")).toBeInTheDocument();
    expect(screen.getByTestId("location")).toHaveTextContent(REVIEW_PATH);
  });

  it("7. Guardar hace solo PATCH del borrador y vuelve al lote", async () => {
    const user = userEvent.setup();
    renderViewer(`${DOC_PATH}?from=import-review`, makeDetail());

    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect(mocks.confirmBatch).not.toHaveBeenCalled();
    expect(mocks.updateReceipt.mock.calls[0][0]).not.toHaveProperty("review_status");
    await waitFor(() => expect(screen.getByTestId("review-placeholder")).toBeInTheDocument());
  });

  it("8. Eliminar borra el borrador y vuelve a /import-review", async () => {
    const user = userEvent.setup();
    renderViewer(`${DOC_PATH}?from=import-review`, makeDetail());

    await user.click(screen.getByRole("button", { name: "Eliminar" }));
    const dialog = screen.getByRole("alertdialog", { name: "Eliminar documento" });
    await user.click(within(dialog).getByRole("button", { name: "Eliminar" }));

    await waitFor(() => expect(mocks.deleteDocument).toHaveBeenCalledWith("doc-1"));
    await waitFor(() => expect(screen.getByTestId("review-placeholder")).toBeInTheDocument());
  });

  it("9. volver con ediciones sin guardar abre el diálogo y sale al lote", async () => {
    const user = userEvent.setup();
    renderViewer(`${DOC_PATH}?from=import-review`, makeDetail());

    await user.click(screen.getByTestId("viewer-back"));
    const dialog = screen.getByRole("alertdialog", { name: "Cambios sin guardar" });
    expect(dialog).toBeInTheDocument();

    await user.click(within(dialog).getByRole("button", { name: "Salir sin guardar" }));
    expect(screen.getByTestId("review-placeholder")).toBeInTheDocument();
  });

  it("10. sin `from` el visor cae a Biblioteca con «← Atrás»", async () => {
    const user = userEvent.setup();
    renderViewer(DOC_PATH, makeDetail({ review_status: "confirmed" }));

    await user.click(screen.getByTestId("viewer-back"));
    expect(screen.getByTestId("library-placeholder")).toBeInTheDocument();
  });
});

describe("IMP7-T02 · al volver, /import-review refresca y re-evalúa duplicados", () => {
  it("11. reconciliación de datos editados y nueva consulta de duplicados", async () => {
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [
        {
          document_id: "draft-1",
          receipt_type: "factura",
          series: "F001",
          correlative: "00000123",
          matches: [
            {
              document_id: "confirmed-9",
              receipt_number: "F001-00000123",
              issuer_name: "Nexo S.A.C.",
              issue_date: "2026-12-01",
              total_amount: "118.00",
              can_replace: true,
            },
          ],
          batch_duplicate_ids: [],
        },
      ],
    });

    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === DRAFT_DOC_PATH) {
        return Promise.resolve(
          detailResponse(
            "draft-1",
            makeReceipt({ issuer_name: "Emisor Editado en el visor" }),
          ),
        );
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });

    const first = withProviders(<ImportReviewView />, ["/import-review"]);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());
    expect(screen.getByText("Emisor Editado en el visor")).toBeInTheDocument();
    expect(mocks.checkDuplicates.mock.calls.at(-1)?.[0]).toEqual({
      document_ids: ["draft-1"],
    });

    first.unmount();

    // Segunda vuelta: el borrador trae los datos editados y se re-evalúa.
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === DRAFT_DOC_PATH) {
        return Promise.resolve(
          detailResponse(
            "draft-1",
            makeReceipt({ issuer_name: "Emisor Editado de nuevo" }),
          ),
        );
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });

    withProviders(<ImportReviewView />, ["/import-review"]);
    await waitFor(() =>
      expect(screen.getByText("Emisor Editado de nuevo")).toBeInTheDocument(),
    );
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());
    expect(mocks.checkDuplicates).toHaveBeenCalledTimes(2);
  });
});

describe("IMP7-T02 · i18n, a11y y estilos", () => {
  it("12. claves nuevas completas en ES/EN, sin gradientes y con testids estables", () => {
    const keys: TranslationKey[] = [
      "library.importFolder.folderPermissionNote",
      "library.importFolder.limits.text",
      "library.importFolder.progress.live",
      "library.importFolder.progress.done",
      "library.importFolder.progress.preparing",
      "library.importFolder.error.tooManyFiles",
      "library.importFolder.error.batchTooLarge",
      "library.upload.uploading",
      "library.upload.processing",
      "library.upload.completed",
      "view.importReview.duplicates.badge",
      "view.importReview.duplicates.keep",
      "view.importReview.duplicates.replace",
      "view.importReview.duplicates.replaceBlocked",
      "view.importReview.duplicates.replaceBlockedBatchOnly",
      "view.importReview.duplicates.replaceBlockedTaken",
      "view.importReview.duplicates.batchDetail",
      "view.importReview.duplicates.existingDetail",
      "view.importReview.duplicates.saveBlockedOne",
      "view.importReview.duplicates.saveBlockedOther",
      "view.importReview.error.invalidReplacePair",
      "viewer.backToBatchReview",
      "viewer.backToBatchReviewArrow",
    ];
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
    // `IMP11-T03`: las claves del origen de archivos sueltos ya no existen.
    for (const removed of [
      "library.importFolder.selectFiles",
      "library.importFolder.filesHint",
      "library.importFolder.limits.textFiles",
      "library.importFolder.selection.labelFiles",
      "library.importFolder.selection.files",
      "library.importFolder.selection.emptyFiles",
      "library.importFolder.selection.noSupportedFiles",
    ]) {
      expect(removed in es).toBe(false);
      expect(removed in en).toBe(false);
    }

    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
    const dialog = readFileSync(
      join(process.cwd(), "src", "features", "library", "components", "ImportFolderDialog.tsx"),
      "utf8",
    );
    expect(dialog).not.toMatch(/linear-gradient|radial-gradient/i);
    expect(dialog).not.toContain('data-testid="import-files-input"');
    expect(dialog).not.toContain("import-files-hint");
    expect(dialog).toContain('data-testid="import-folder-input"');
    const review = readFileSync(
      join(process.cwd(), "src", "features", "library", "ImportReviewView.tsx"),
      "utf8",
    );
    expect(review).toContain('data-testid="import-duplicate-badge"');
    expect(review).toContain('data-testid="import-duplicate-actions"');
    expect(review).toContain('data-testid="import-save-blocked"');
  });
});
