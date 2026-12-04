/**
 * IMP10-T02 · Loop 2 — CA-03: el refetch del detalle (mismo `id`) no debe
 * expulsar al usuario de la edición ni ocultar la confirmación de
 * «Re-extraer datos». El modo de edición solo se sincroniza al entrar en un
 * documento concreto (o al cambiar `id`), no en cada invalidación de React Query.
 *
 * Reproduce el fallo medido por el Gate (S67): comprobante confirmado en
 * edición → refetch → `setEditMode(false)` → modo lectura sin confirmación.
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth y `request`.
 */

import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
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
    useCheckDuplicates: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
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

const PREVIEW_ALT_ES = "Vista previa del comprobante";
const ISSUER_LABEL = "Razón social del emisor";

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
    review_status: "confirmed",
    pages: [{ page_number: 1, text: "Página uno sintética.", image_url: null }],
    chunks: [],
    fields: [],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function renderViewer(documentId: string) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[["", "documents", "doc-1"].join("/")]}>
          <Routes>
            <Route path="/documents/:id" element={<DocumentView documentId={documentId} />} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function rerenderViewer(view: ReturnType<typeof render>, documentId: string) {
  view.rerender(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[["", "documents", "doc-1"].join("/")]}>
          <Routes>
            <Route path="/documents/:id" element={<DocumentView documentId={documentId} />} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

async function enterEdit(user: ReturnType<typeof userEvent.setup>) {
  await screen.findByRole("img", { name: PREVIEW_ALT_ES });
  if (screen.queryByRole("button", { name: "Editar", exact: true })) {
    await user.click(screen.getByRole("button", { name: "Editar", exact: true }));
  }
  await screen.findByLabelText(ISSUER_LABEL);
}

describe("IMP10-T02 · Loop 2 — un refetch del mismo documento no abandona la edición", () => {
  let rafCallbacks: FrameRequestCallback[] = [];

  beforeEach(() => {
    rafCallbacks = [];
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.details = {};
    vi.clearAllMocks();
    vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
      rafCallbacks.push(callback);
      return rafCallbacks.length;
    });
    mocks.request.mockResolvedValue(makeDetail());
    mocks.requestBlob.mockResolvedValue({
      blob: new Blob(["preview-sintetica"], { type: "image/png" }),
    });
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      writable: true,
      value: () => "blob:doclenz-imp10-loop2-preview",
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
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  async function reextractAndConfirm() {
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Re-extraer datos" }));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    act(() => {
      const pending = rafCallbacks.splice(0, rafCallbacks.length);
      pending.forEach((callback) => callback(0));
    });
    expect(await screen.findByTestId("receipt-reextract-done")).toBeInTheDocument();
    return user;
  }

  it("24. confirmado en edición: el refetch del mismo `id` conserva edición y confirmación", async () => {
    mocks.details["doc-1"] = makeDetail();
    const view = renderViewer("doc-1");
    const user = userEvent.setup();
    await enterEdit(user);

    await reextractAndConfirm();

    // El hook invalida `keys.document(id)` y React Query entrega un objeto
    // nuevo con el mismo comprobante. Antes, el efecto `[detail]` ejecutaba
    // `setEditMode(false)` y el visor volvía a lectura.
    mocks.details["doc-1"] = makeDetail({ title: "Boleta sintética (refrescada)" });
    rerenderViewer(view, "doc-1");

    expect(await screen.findByLabelText(ISSUER_LABEL)).toHaveValue("Empresa Sintética S.A.C.");
    expect(screen.getByTestId("receipt-reextract-done")).toHaveTextContent("Datos re-extraídos.");
    expect(screen.queryByRole("button", { name: "Editar", exact: true })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Re-extraer datos" })).toBeEnabled();
  });

  it("25. cambiar de `id` reinicia el modo según el estado del documento", async () => {
    mocks.details["doc-1"] = makeDetail();
    mocks.details["doc-2"] = makeDetail({ id: "doc-2", title: "Boleta confirmada 2" });
    mocks.details["doc-3"] = makeDetail({
      id: "doc-3",
      title: "Borrador 3",
      review_status: "draft",
    });
    const view = renderViewer("doc-1");
    const user = userEvent.setup();
    await enterEdit(user);

    rerenderViewer(view, "doc-2");
    // Otro documento confirmado: vuelve a lectura.
    expect(await screen.findByRole("button", { name: "Editar", exact: true })).toBeInTheDocument();
    expect(screen.queryByLabelText(ISSUER_LABEL)).not.toBeInTheDocument();

    rerenderViewer(view, "doc-3");
    // Un borrador abre siempre en edición.
    expect(await screen.findByLabelText(ISSUER_LABEL)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Editar", exact: true })).not.toBeInTheDocument();
  });

  it("26. tras guardar se sale de edición y un refetch posterior no reabre el formulario", async () => {
    mocks.details["doc-1"] = makeDetail();
    const view = renderViewer("doc-1");
    const user = userEvent.setup();
    await enterEdit(user);

    await user.click(screen.getByRole("button", { name: "Guardar" }));

    expect(await screen.findByRole("button", { name: "Editar", exact: true })).toBeInTheDocument();
    expect(screen.queryByLabelText(ISSUER_LABEL)).not.toBeInTheDocument();
    expect(mocks.updateReceipt).toHaveBeenCalledTimes(1);

    mocks.details["doc-1"] = makeDetail({ title: "Boleta sintética (refrescada)" });
    rerenderViewer(view, "doc-1");

    expect(await screen.findByRole("button", { name: "Editar", exact: true })).toBeInTheDocument();
    expect(screen.queryByLabelText(ISSUER_LABEL)).not.toBeInTheDocument();
  });
});
