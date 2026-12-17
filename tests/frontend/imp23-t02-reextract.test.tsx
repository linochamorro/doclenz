/**
 * IMP23-T02 · Designer — `CA-02`: re-extracción del visor con
 * `503 OCR_MODEL_UNAVAILABLE`.
 *
 * RED → GREEN con datos sintéticos: la alerta de re-extracción muestra el
 * mensaje accionable ES/EN del motor OCR y conserva el genérico para el resto
 * de fallos. Sin rutas del host ni `temporary/`.
 */

import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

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

const DOC_PATH = ["", "documents", "doc-1"].join("/");
const OCR_ES =
  "El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.";
const OCR_EN =
  "The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.";
const GENERIC_ES = "No se pudo re-extraer los datos. Inténtalo de nuevo.";

function makeDetail(): AnyRecord {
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
    pages: [{ page_number: 1, text: "Página sintética.", image_url: null }],
    chunks: [],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: {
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
    },
  };
}

function wrap(node: ReactNode) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[DOC_PATH]}>
          <Routes>
            <Route path="/documents/:id" element={node} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.details = { "doc-1": makeDetail() };
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
  mocks.updateFields.mockResolvedValue(undefined);
  mocks.updateReceipt.mockResolvedValue(undefined);
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockResolvedValue(makeDetail());
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["doc-1"] });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp23-preview",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP23-T02 · CA-02 · re-extracción en el visor", () => {
  it("1. 503 OCR_MODEL_UNAVAILABLE muestra el mensaje específico ES (no el genérico)", async () => {
    const user = userEvent.setup();
    mocks.reextract.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    wrap(<DocumentView documentId="doc-1" />);

    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(OCR_ES);
    expect(alert).not.toHaveTextContent(GENERIC_ES);
    expect(screen.queryByTestId("receipt-reextract-progress")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Re-extraer datos" })).toBeEnabled();
  });

  it("2. 503 OCR_MODEL_UNAVAILABLE muestra el mensaje específico EN", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    mocks.reextract.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    wrap(<DocumentView documentId="doc-1" />);

    await user.click(await screen.findByRole("button", { name: "Re-extract data" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(OCR_EN);
    expect(alert).not.toHaveTextContent("The data could not be re-extracted. Please try again.");
  });

  it("3. otros errores conservan el mensaje genérico de re-extracción", async () => {
    const user = userEvent.setup();
    mocks.reextract.mockRejectedValue(new ApiError(500, "OCR_FAILED"));
    wrap(<DocumentView documentId="doc-1" />);

    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(GENERIC_ES);
    expect(alert).not.toHaveTextContent(OCR_ES);
  });
});
