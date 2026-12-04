/**
 * IMP10-T02 · Loop 1 — CA-03: la confirmación «Datos re-extraídos.» debe
 * sobrevivir al refetch que invalida React Query (nuevo `source`) y limpiarse
 * solo cuando el usuario inicia otra re-extracción, edita o cancela.
 *
 * Reproduce el defecto observado por el Gate: `resetFromSource()` se ejecuta
 * en el efecto de `[source, mode]` y borraba `reextracted` milisegundos después
 * de mostrarse. Datos 100 % sintéticos; solo se sustituyen los hooks HTTP.
 */

import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextract, isPending: false }),
  };
});

import { ReceiptEditor } from "../../frontend/src/features/viewer/ReceiptEditor";

const DONE_LABEL = "Datos re-extraídos.";
const REEXTRACT_LABEL = "Re-extraer datos";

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
    status: "ready",
    review_status: "draft",
    pages: [{ page_number: 1, text: "Página uno sintética.", image_url: null }],
    chunks: [],
    fields: [],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function editor(source: unknown, extra: Partial<Parameters<typeof ReceiptEditor>[0]> = {}) {
  return (
    <QueryProvider retry={0}>
      <I18nProvider>
        <ReceiptEditor source={source} documentId="doc-1" {...extra} />
      </I18nProvider>
    </QueryProvider>
  );
}

function rerenderEditor(
  view: ReturnType<typeof render>,
  source: unknown,
  extra: Partial<Parameters<typeof ReceiptEditor>[0]> = {},
) {
  view.rerender(editor(source, extra));
}

/** Libera el frame pendiente de `nextPaintFrame()` tras pintar el 100 %. */
async function flushPaintFrame(rafCallbacks: FrameRequestCallback[]) {
  act(() => {
    const pending = rafCallbacks.splice(0, rafCallbacks.length);
    pending.forEach((callback) => callback(0));
  });
}

describe("IMP10-T02 · Loop 1 — la confirmación de re-extracción sobrevive al refetch", () => {
  let rafCallbacks: FrameRequestCallback[] = [];

  beforeEach(() => {
    rafCallbacks = [];
    window.localStorage.setItem("doclenz.locale", "es");
    vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
      rafCallbacks.push(callback);
      return rafCallbacks.length;
    });
    mocks.updateReceipt.mockResolvedValue(undefined);
    mocks.reextract.mockResolvedValue(makeDetail());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  async function reextractOnce() {
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: REEXTRACT_LABEL }));
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    await flushPaintFrame(rafCallbacks);
    expect(await screen.findByTestId("receipt-reextract-done")).toHaveTextContent(DONE_LABEL);
    return user;
  }

  it("20. mantiene la confirmación tras un nuevo `source` y actualiza el formulario", async () => {
    const source = makeDetail();
    const view = render(editor(source));
    await reextractOnce();
    expect(screen.getByRole("button", { name: REEXTRACT_LABEL })).toBeEnabled();

    // React Query invalida la consulta y entrega un objeto nuevo con los datos
    // re-extraídos: el formulario se resetea pero la confirmación debe quedar.
    const refreshed = makeDetail({
      receipt: makeReceipt({ issuer_name: "Empresa Re-extraída S.A.C." }),
    });
    rerenderEditor(view, refreshed);

    expect(screen.getByTestId("receipt-reextract-done")).toHaveTextContent(DONE_LABEL);
    expect(screen.getAllByRole("status")).toHaveLength(1);
    expect(document.getElementById("receipt-issuer_name")).toHaveValue(
      "Empresa Re-extraída S.A.C.",
    );
    expect(screen.getByRole("button", { name: REEXTRACT_LABEL })).toBeEnabled();
  });

  it("21. limpia la confirmación al editar un campo tras el éxito", async () => {
    const view = render(editor(makeDetail()));
    const user = await reextractOnce();

    const issuer = document.getElementById("receipt-issuer_name") as HTMLInputElement;
    await user.type(issuer, " X");

    expect(screen.queryByTestId("receipt-reextract-done")).not.toBeInTheDocument();
    expect(screen.queryByText(DONE_LABEL)).not.toBeInTheDocument();
    view.unmount();
  });

  it("22. limpia la confirmación al cancelar la edición", async () => {
    const onCancel = vi.fn();
    render(editor(makeDetail(), { onCancel, isDraft: false }));
    const user = await reextractOnce();

    await user.click(screen.getByRole("button", { name: "Cancelar" }));

    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(screen.queryByTestId("receipt-reextract-done")).not.toBeInTheDocument();
  });

  it("23. limpia la confirmación al iniciar otra re-extracción", async () => {
    let release: (value: AnyRecord) => void = () => undefined;
    mocks.reextract.mockResolvedValueOnce(makeDetail());
    const view = render(editor(makeDetail()));
    const user = await reextractOnce();

    mocks.reextract.mockImplementationOnce(
      () =>
        new Promise<AnyRecord>((resolve) => {
          release = resolve;
        }),
    );
    await user.click(screen.getByRole("button", { name: REEXTRACT_LABEL }));

    expect(screen.queryByTestId("receipt-reextract-done")).not.toBeInTheDocument();
    expect(await screen.findByTestId("receipt-reextract-progress")).toBeInTheDocument();

    await act(async () => {
      release(makeDetail());
      await Promise.resolve();
      await Promise.resolve();
    });
    await flushPaintFrame(rafCallbacks);
    expect(await screen.findByTestId("receipt-reextract-done")).toBeInTheDocument();
    view.unmount();
  });
});
