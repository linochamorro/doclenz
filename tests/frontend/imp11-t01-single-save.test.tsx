/**
 * IMP11-T01 · Designer — CA-02 botón único «Guardar» en «Ver completo» del lote.
 *
 * Contrato observable:
 * - con `?from=import-review` solo existe un botón primario `Guardar`/`Save`;
 * - guarda con `keep_draft=true`, marca la fila como `Editado` y vuelve a
 *   `/import-review` sin retirar el documento del lote;
 * - `Aceptar y guardar todo el lote` en `/import-review` conserva su semántica y confirma todo
 *   el lote de una vez.
 *
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth y blobs.
 */

import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  MemoryRouter,
  Route,
  Routes,
  useLocation,
} from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const STORAGE_KEY = "doclenz.importReviewBatch";

const mocks = vi.hoisted(() => ({
  details: {} as Record<string, AnyRecord | null>,
  request: vi.fn(),
  requestBlob: vi.fn(),
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
  deleteDocument: vi.fn(),
  uploadDocument: vi.fn(),
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: (id: string) => ({
      data: mocks.details[id] ?? null,
      isPending: false,
      isError: false,
    }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextract, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
    useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
    useCheckDuplicates: () => ({ mutateAsync: mocks.checkDuplicates, isPending: false }),
    useConfirmBatch: () => ({ mutateAsync: mocks.confirmBatch, isPending: false }),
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

vi.mock("../../frontend/src/shared/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: mocks.request,
    requestBlob: mocks.requestBlob,
  };
});

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";
import { removeBatchDocuments } from "../../frontend/src/features/library/importReviewBatch";

const PREVIEW_ALT_ES = "Vista previa del comprobante";
const DOC_PATH = ["", "documents", "doc-1"].join("/");

function makeReceipt(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "r-1",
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

function makeDetail(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "doc-1",
    title: "Boleta sintética",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "draft",
    pages: [{ page_number: 1, text: "Página uno sintética.", image_url: null }],
    chunks: [],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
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
              path="/import-review"
              element={
                <>
                  <div data-testid="review-placeholder" />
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
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function renderReview() {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/import-review"]}>
          <Routes>
            <Route path="*" element={<ImportReviewView />} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function storeBatch(
  items: { id: string; name?: string }[],
  extra: { skipped?: number; failed?: number } = {},
): void {
  const skipped = extra.skipped ?? 0;
  const failed = extra.failed ?? 0;
  const summary = {
    imported: items.length,
    total_found: items.length + skipped + failed,
    imported_documents: items.map((item) => item.id),
    imported_items: items.map((item, index) => ({
      document_id: item.id,
      name: item.name ?? `comprobante-${index + 1}.pdf`,
      receipt_type: "boleta",
      receipt_number: null,
      validation_warnings: [],
    })),
    skipped: Array.from({ length: skipped }, (_value, index) => ({
      name: `omitido-${index + 1}.txt`,
      reason: "UNSUPPORTED_MEDIA_TYPE",
    })),
    failed: Array.from({ length: failed }, (_value, index) => ({
      name: `fallido-${index + 1}.pdf`,
      reason: "UNREADABLE_RECEIPT",
    })),
  };
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(summary));
}

function readBatch(): AnyRecord {
  return JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "{}") as AnyRecord;
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.clear();
  mocks.details = {};
  mocks.request.mockReset();
  mocks.requestBlob.mockReset();
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp11-save",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
  mocks.updateFields.mockResolvedValue(undefined);
  mocks.updateReceipt.mockResolvedValue(undefined);
  mocks.reextract.mockResolvedValue(makeDetail());
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockResolvedValue(makeDetail());
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockResolvedValue({ confirmed: 2, document_ids: ["doc-1", "doc-9"] });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP11-T01 · CA-02 — botón único «Guardar» del lote", () => {
  it("1. desde el lote solo existe un botón primario «Guardar»", async () => {
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    const save = await screen.findByRole("button", { name: "Guardar" });
    expect(save).toHaveClass("button-primary");
    expect(screen.queryByRole("button", { name: "Guardar en el lote" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Guardar y confirmar" })).not.toBeInTheDocument();
  });

  it("2. «Guardar» conserva el borrador, marca Editado y vuelve a /import-review", async () => {
    const user = userEvent.setup();
    storeBatch([{ id: "doc-1" }, { id: "doc-9" }]);
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    await user.click(await screen.findByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(payload.keep_draft).toBe(true);
    expect(payload).not.toHaveProperty("review_status");
    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/import-review"));

    const batch = readBatch();
    expect(batch.imported_documents).toEqual(["doc-1", "doc-9"]);
    const items = batch.imported_items as AnyRecord[];
    expect(items.find((item) => item.document_id === "doc-1")).toMatchObject({
      is_manually_edited: true,
    });
  });

  it("3. el botón único nunca confirma ni retira la fila, aunque sea la última pendiente", async () => {
    const user = userEvent.setup();
    storeBatch([{ id: "doc-1" }]);
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    await user.click(await screen.findByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect((mocks.updateReceipt.mock.calls[0][0] as AnyRecord).keep_draft).toBe(true);
    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/import-review"));

    const batch = readBatch();
    expect(batch.imported).toBe(1);
    expect(batch.total_found).toBe(1);
    expect(batch.imported_documents).toEqual(["doc-1"]);
  });

  it("4. EN muestra «Save» sin acciones redundantes del lote", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    expect(await screen.findByRole("img", { name: "Receipt preview" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save to batch" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save & confirm" })).not.toBeInTheDocument();
  });

  it("5. «Aceptar y guardar todo el lote» sigue confirmando todos los comprobantes de una vez", async () => {
    const user = userEvent.setup();
    storeBatch([{ id: "doc-1" }, { id: "doc-9" }]);
    mocks.request.mockImplementation((_method: string, path: string) =>
      Promise.resolve(makeDetail({ id: path.includes("doc-9") ? "doc-9" : "doc-1" })),
    );

    renderReview();

    const saveBatch = await screen.findByTestId("import-accept-all-bottom");
    await waitFor(() => expect(saveBatch).toBeEnabled());
    await user.click(saveBatch);

    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    const payload = mocks.confirmBatch.mock.calls[0][0] as AnyRecord;
    expect(payload.document_ids).toEqual(["doc-1", "doc-9"]);
    expect(payload).not.toHaveProperty("replace_pairs");
  });

  it("6. «Aceptar y guardar todo el lote» retira del storage solo los documentos confirmados", async () => {
    const user = userEvent.setup();
    storeBatch([{ id: "doc-1" }, { id: "doc-9" }], { skipped: 1, failed: 1 });
    mocks.request.mockImplementation((_method: string, path: string) =>
      Promise.resolve(makeDetail({ id: path.includes("doc-9") ? "doc-9" : "doc-1" })),
    );

    renderReview();

    const saveBatch = await screen.findByTestId("import-accept-all-bottom");
    await waitFor(() => expect(saveBatch).toBeEnabled());
    await user.click(saveBatch);

    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    await waitFor(() => {
      const batch = readBatch();
      expect(batch.imported).toBe(0);
      expect(batch.imported_documents).toEqual([]);
      expect(batch.imported_items).toEqual([]);
    });

    const batch = readBatch();
    // `total_found` descuenta solo los 2 documentos retirados, no los
    // omitidos/fallidos ajenos.
    expect(batch.total_found).toBe(2);
    expect((batch.skipped as AnyRecord[]).map((item) => item.name)).toEqual(["omitido-1.txt"]);
    expect((batch.failed as AnyRecord[]).map((item) => item.name)).toEqual(["fallido-1.pdf"]);
  });

  it("7. un fallo de «Aceptar y guardar todo el lote» no retira nada del storage", async () => {
    const user = userEvent.setup();
    storeBatch([{ id: "doc-1" }, { id: "doc-9" }]);
    mocks.request.mockImplementation((_method: string, path: string) =>
      Promise.resolve(makeDetail({ id: path.includes("doc-9") ? "doc-9" : "doc-1" })),
    );
    mocks.confirmBatch.mockRejectedValue(new Error("network"));

    renderReview();

    const saveBatch = await screen.findByTestId("import-accept-all-bottom");
    await waitFor(() => expect(saveBatch).toBeEnabled());
    await user.click(saveBatch);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No se pudo guardar el lote. Inténtalo de nuevo.",
    );
    const batch = readBatch();
    expect(batch.imported).toBe(2);
    expect(batch.total_found).toBe(2);
    expect(batch.imported_documents).toEqual(["doc-1", "doc-9"]);
    expect((batch.imported_items as AnyRecord[]).map((item) => item.document_id)).toEqual([
      "doc-1",
      "doc-9",
    ]);
  });

  it("8. removeBatchDocuments no descuenta duplicados ni ids ausentes", () => {
    storeBatch([{ id: "doc-1" }, { id: "doc-9" }], { skipped: 1 });

    const pending = removeBatchDocuments(["doc-1", "doc-9", "doc-9", "doc-ausente"]);

    expect(pending).toBe(0);
    const batch = readBatch();
    expect(batch.imported).toBe(0);
    expect(batch.total_found).toBe(1);
    expect(batch.imported_documents).toEqual([]);
    expect(batch.imported_items).toEqual([]);
    expect((batch.skipped as AnyRecord[]).map((item) => item.name)).toEqual(["omitido-1.txt"]);

    // Un id ausente no vuelve a descontar un lote ya vacío.
    expect(removeBatchDocuments(["doc-ausente"])).toBe(0);
    expect(readBatch().total_found).toBe(1);
  });
});
