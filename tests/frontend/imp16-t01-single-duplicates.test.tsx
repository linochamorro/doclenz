/**
 * IMP16-T01 · Designer — `CA-02` duplicados en la carga individual.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - un borrador abierto fuera del lote consulta `check-duplicates` al cargar,
 *   al editar `receipt_type/series/correlative` y tras «Re-extraer datos»;
 * - con coincidencia confirmada aparece «Posible duplicado» con los datos del
 *   existente y solo `Conservar ambos` / `Reemplazar anterior`;
 * - `Guardar` queda bloqueado sin decisión y no se envía nada;
 * - `Conservar ambos` guarda y confirma con el flujo normal;
 * - `Reemplazar anterior` hace PATCH con `keep_draft` y después `confirm-batch`
 *   con `replace_pairs`; si falla, el borrador editado permanece;
 * - el flujo del lote (`?from=import-review`) no se altera.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  details: {} as Record<string, AnyRecord | null>,
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
  updateReceipt: vi.fn(),
  reextractReceipt: vi.fn(),
  updateFields: vi.fn(),
  deleteDocument: vi.fn(),
  requestBlob: vi.fn(),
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
    useReextractReceipt: () => ({ mutateAsync: mocks.reextractReceipt, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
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

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    requestBlob: mocks.requestBlob,
  };
});

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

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

function duplicateResponse(overrides: AnyRecord = {}): AnyRecord {
  return {
    items: [
      {
        document_id: "doc-1",
        receipt_type: "boleta",
        series: "B001",
        correlative: "000123",
        matches: [
          {
            document_id: "doc-existing",
            receipt_number: "B001-000123",
            issuer_name: "Emisor Existente S.A.C.",
            issue_date: "2026-01-10",
            total_amount: "100.00",
            can_replace: true,
            ...overrides,
          },
        ],
        batch_duplicate_ids: [],
      },
    ],
  };
}

function wrap(initialEntry: string, node: ReactNode = <DocumentView documentId="doc-1" />) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route path="/documents/:id" element={node} />
            <Route path="/import-review" element={<div data-testid="review-placeholder" />} />
            <Route path="/library" element={<div data-testid="library-placeholder" />} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

async function findDuplicate() {
  return screen.findByTestId("viewer-duplicate");
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.details = { "doc-1": makeDetail() };
  mocks.requestBlob.mockReset();
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp16-duplicates",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
  mocks.checkDuplicates.mockReset();
  mocks.checkDuplicates.mockResolvedValue(duplicateResponse());
  mocks.updateReceipt.mockReset();
  mocks.updateReceipt.mockResolvedValue(makeDetail());
  mocks.reextractReceipt.mockReset();
  mocks.reextractReceipt.mockResolvedValue(makeDetail());
  mocks.updateFields.mockReset();
  mocks.deleteDocument.mockReset();
  mocks.confirmBatch.mockReset();
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["doc-1"] });
});

describe("IMP16-T01 · CA-02 · detección en carga individual", () => {
  it("1. consulta al cargar y muestra «Posible duplicado» con los datos del existente", async () => {
    wrap(DOC_PATH);

    const alert = await findDuplicate();
    expect(mocks.checkDuplicates).toHaveBeenCalledWith({ document_ids: ["doc-1"] });
    expect(within(alert).getByText("Posible duplicado")).toBeInTheDocument();
    expect(alert).toHaveTextContent(
      "Ya existe un comprobante confirmado: B001-000123 · Emisor Existente S.A.C. · 2026-01-10 · 100.00",
    );
    // Solo las 2 decisiones no redundantes dentro del bloque.
    const decisions = within(alert).getByRole("group", { name: "Resolver duplicado" });
    const buttons = within(decisions).getAllByRole("button");
    expect(buttons).toHaveLength(2);
    expect(buttons[0]).toHaveTextContent("Conservar ambos");
    expect(buttons[1]).toHaveTextContent("Reemplazar anterior");
    // «Eliminar» sigue disponible en las acciones del editor para descartar el borrador.
    expect(screen.getAllByRole("button", { name: "Eliminar" }).length).toBeGreaterThan(0);
  });

  it("2. bloquea «Guardar» mientras no haya decisión y no envía nada", async () => {
    const user = userEvent.setup();
    wrap(DOC_PATH);

    await findDuplicate();
    const save = screen.getByRole("button", { name: "Guardar" });
    expect(save).toBeDisabled();
    expect(screen.getByTestId("viewer-duplicate-save-blocked")).toHaveTextContent(
      "Elige Conservar ambos o Reemplazar anterior para poder guardar.",
    );

    await user.click(save);
    expect(mocks.updateReceipt).not.toHaveBeenCalled();
    expect(mocks.confirmBatch).not.toHaveBeenCalled();
  });

  it("3. el flujo del lote no consulta duplicados (regresión)", async () => {
    wrap(`${DOC_PATH}?from=import-review`);

    expect(await screen.findByRole("button", { name: "Guardar" })).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Guardar" })).toBeInTheDocument(),
    );
    expect(mocks.checkDuplicates).not.toHaveBeenCalled();
    expect(screen.queryByTestId("viewer-duplicate")).toBeNull();
  });

  it("4. vuelve a consultar al editar serie o correlativo", async () => {
    const user = userEvent.setup();
    wrap(DOC_PATH);

    await findDuplicate();
    expect(mocks.checkDuplicates).toHaveBeenCalledTimes(1);

    const series = screen.getByLabelText("Serie");
    await user.clear(series);
    await user.type(series, "B002");

    await waitFor(() => expect(mocks.checkDuplicates).toHaveBeenCalledTimes(2));
    expect(mocks.checkDuplicates).toHaveBeenLastCalledWith({ document_ids: ["doc-1"] });
  });

  it("5. vuelve a consultar tras «Re-extraer datos»", async () => {
    const user = userEvent.setup();
    wrap(DOC_PATH);

    await findDuplicate();
    expect(mocks.checkDuplicates).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole("button", { name: "Re-extraer datos" }));

    await waitFor(() => expect(mocks.reextractReceipt).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(mocks.checkDuplicates).toHaveBeenCalledTimes(2));
  });
});

describe("IMP16-T01 · CA-02 · decisiones del duplicado", () => {
  it("6. «Conservar ambos» guarda y confirma con el flujo normal", async () => {
    const user = userEvent.setup();
    wrap(DOC_PATH);

    const alert = await findDuplicate();
    await user.click(within(alert).getByRole("button", { name: /Conservar ambos/ }));
    const save = screen.getByRole("button", { name: "Guardar" });
    expect(save).toBeEnabled();

    await user.click(save);

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(payload).not.toHaveProperty("keep_draft");
    expect(mocks.confirmBatch).not.toHaveBeenCalled();
    expect(await screen.findByText("Comprobante guardado.")).toBeInTheDocument();
  });

  it("7. «Reemplazar anterior» hace PATCH con keep_draft y confirm-batch con replace_pairs", async () => {
    const user = userEvent.setup();
    wrap(DOC_PATH);

    const alert = await findDuplicate();
    await user.click(within(alert).getByRole("button", { name: /Reemplazar anterior/ }));
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const patch = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(patch.keep_draft).toBe(true);

    await waitFor(() => expect(mocks.confirmBatch).toHaveBeenCalledTimes(1));
    const confirm = mocks.confirmBatch.mock.calls[0][0] as AnyRecord;
    expect(confirm.document_ids).toEqual(["doc-1"]);
    expect(confirm.replace_pairs).toEqual([
      { document_id: "doc-1", replace_document_id: "doc-existing" },
    ]);
    expect(await screen.findByTestId("viewer-duplicate-replaced")).toHaveTextContent(
      "Comprobante guardado y anterior reemplazado.",
    );
  });

  it("8. «Reemplazar anterior» se deshabilita con motivo si `can_replace=false`", async () => {
    mocks.checkDuplicates.mockResolvedValue(duplicateResponse({ can_replace: false }));
    wrap(DOC_PATH);

    const alert = await findDuplicate();
    const replace = within(alert).getByRole("button", { name: /Reemplazar anterior/ });
    expect(replace).toBeDisabled();
    expect(alert).toHaveTextContent(
      "Sin permiso para reemplazar un comprobante de otro usuario.",
    );
  });

  it("9. si falla el reemplazo, el borrador editado permanece", async () => {
    const user = userEvent.setup();
    mocks.confirmBatch.mockRejectedValue(new Error("network"));
    wrap(DOC_PATH);

    const alert = await findDuplicate();
    await user.click(within(alert).getByRole("button", { name: /Reemplazar anterior/ }));
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No se pudo reemplazar el comprobante anterior. El borrador editado se conserva.",
    );
    // El PATCH se aplicó como borrador y la vista sigue editable para reintentar.
    expect((mocks.updateReceipt.mock.calls[0][0] as AnyRecord).keep_draft).toBe(true);
    expect(screen.getByLabelText("Serie")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Guardar" })).toBeEnabled();
  });

  it("10. paridad EN de las decisiones del duplicado", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    wrap(DOC_PATH);

    const alert = await findDuplicate();
    expect(within(alert).getByText("Possible duplicate")).toBeInTheDocument();
    expect(within(alert).getByRole("button", { name: /Keep both/ })).toBeInTheDocument();
    expect(within(alert).getByRole("button", { name: /Replace existing/ })).toBeInTheDocument();
  });
});
