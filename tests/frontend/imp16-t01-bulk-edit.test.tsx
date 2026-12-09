/**
 * IMP16-T01 · Designer — `CA-04` fix de «Editar en lote» en Búsqueda.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - `document_ids` se congela al abrir el modal y nunca viaja vacío aunque la
 *   selección se limpie tras el primer guardado;
 * - error y resultado son mutuamente excluyentes (nunca ambos a la vez);
 * - tras un éxito, `Aplicar a seleccionados` queda deshabilitado hasta que se
 *   modifique un campo; «Cerrar» limpia el estado por completo.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  searchData: { items: [] as AnyRecord[], total: 0, page: 1, page_size: 20 },
  bulkUpdate: vi.fn(),
  bulkPending: false,
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useFolderPreview: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useSearch: () => ({ data: mocks.searchData, isPending: false, isError: false }),
    useBulkUpdateReceipts: () => ({
      mutateAsync: mocks.bulkUpdate,
      isPending: mocks.bulkPending,
    }),
    useBulkDeleteDocuments: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: vi.fn(),
      isPending: false,
      isError: false,
    }),
  };
});

import { SearchView } from "../../frontend/src/features/search/SearchView";

function wrap(node: ReactNode) {
  return render(
    <I18nProvider>
      <MemoryRouter initialEntries={["/search"]}>
        <Routes>
          <Route path="*" element={node} />
        </Routes>
      </MemoryRouter>
    </I18nProvider>,
  );
}

function result(id: string, issuerName: string): AnyRecord {
  return {
    document_id: id,
    title: `Resultado ${id}`,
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
      receipt_number: `F001-00000${id.slice(-1)}`,
      issue_date: "2026-12-01",
      currency: "PEN",
      issuer_name: issuerName,
      issuer_ruc: "20123456789",
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: `Cliente ${id}`,
      subtotal: "100.00",
      tax_igv: "18.00",
      total_amount: "118.00",
      matched_items: [],
    },
  };
}

async function openBulkEdit() {
  const user = userEvent.setup();
  wrap(<SearchView />);
  await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
  await user.click(screen.getByRole("button", { name: "Buscar" }));
  await screen.findByTestId("search-select-all");
  await user.click(screen.getByTestId("search-select-all"));
  await user.click(screen.getByTestId("search-bulk-edit"));
  return user;
}

async function applyIssuerName(user: ReturnType<typeof userEvent.setup>, value: string) {
  const dialog = screen.getByRole("dialog", { name: "Editar en lote" });
  const check = within(dialog).getByRole("checkbox", {
    name: "Aplicar Razón social del emisor",
  }) as HTMLInputElement;
  if (!check.checked) {
    await user.click(check);
  }
  const input = within(dialog).getByLabelText("Razón social del emisor");
  await user.clear(input);
  await user.type(input, value);
  await user.click(within(dialog).getByTestId("bulk-apply"));
  return dialog;
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.bulkPending = false;
  mocks.bulkUpdate.mockReset();
  mocks.bulkUpdate.mockResolvedValue({
    updated_ids: ["doc-1", "doc-2"],
    forbidden_ids: [],
    not_found_ids: [],
  });
  mocks.searchData = {
    items: [result("doc-1", "Emisor Uno S.A.C."), result("doc-2", "Emisor Dos S.A.C.")],
    total: 2,
    page: 1,
    page_size: 20,
  };
});

describe("IMP16-T01 · CA-04 · snapshot de selección y exclusividad", () => {
  it("1. tras un guardado exitoso, «Aplicar» queda deshabilitado hasta cambiar un campo", async () => {
    const user = await openBulkEdit();
    const dialog = await applyIssuerName(user, "Emisor Unificado S.A.C.");

    await waitFor(() => expect(mocks.bulkUpdate).toHaveBeenCalledTimes(1));
    expect(await within(dialog).findByTestId("bulk-result")).toHaveTextContent(
      "2 comprobantes actualizados.",
    );
    expect(within(dialog).queryByTestId("bulk-error")).toBeNull();
    expect(within(dialog).getByTestId("bulk-apply")).toBeDisabled();
  });

  it("2. cambiar un campo rehabilita el envío sin reenviar una lista vacía", async () => {
    const user = await openBulkEdit();
    const dialog = await applyIssuerName(user, "Emisor Unificado S.A.C.");
    await waitFor(() => expect(mocks.bulkUpdate).toHaveBeenCalledTimes(1));
    // La selección visible se limpió tras el guardado.
    expect(screen.queryByTestId("search-selection-bar")).toBeNull();

    const currencyCheck = within(dialog).getByRole("checkbox", { name: "Aplicar Moneda" });
    await user.click(currencyCheck);
    const currency = within(dialog).getByLabelText("Moneda");
    await user.clear(currency);
    await user.type(currency, "USD");
    expect(within(dialog).getByTestId("bulk-apply")).toBeEnabled();

    await user.click(within(dialog).getByTestId("bulk-apply"));

    await waitFor(() => expect(mocks.bulkUpdate).toHaveBeenCalledTimes(2));
    const secondPayload = mocks.bulkUpdate.mock.calls[1][0] as AnyRecord;
    // Snapshot congelado al abrir el modal: nunca `[]`.
    expect(secondPayload.document_ids).toEqual(["doc-1", "doc-2"]);
    expect(secondPayload.fields).toMatchObject({ currency: "USD" });
  });

  it("3. un error posterior retira el resultado anterior (nunca ambos a la vez)", async () => {
    const user = await openBulkEdit();
    const dialog = await applyIssuerName(user, "Emisor Unificado S.A.C.");
    await waitFor(() => expect(mocks.bulkUpdate).toHaveBeenCalledTimes(1));
    expect(within(dialog).getByTestId("bulk-result")).toBeInTheDocument();

    mocks.bulkUpdate.mockRejectedValueOnce(new Error("boom"));
    const currencyCheck = within(dialog).getByRole("checkbox", { name: "Aplicar Moneda" });
    await user.click(currencyCheck);
    await user.click(within(dialog).getByTestId("bulk-apply"));

    expect(await within(dialog).findByTestId("bulk-error")).toHaveTextContent(
      "No se pudieron actualizar los comprobantes seleccionados.",
    );
    expect(within(dialog).queryByTestId("bulk-result")).toBeNull();
    expect(within(dialog).queryAllByRole("alert")).toHaveLength(1);
  });

  it("4. un éxito posterior retira el error anterior", async () => {
    const user = await openBulkEdit();
    mocks.bulkUpdate.mockRejectedValueOnce(new Error("boom"));
    const dialog = await applyIssuerName(user, "Emisor Unificado S.A.C.");
    expect(await within(dialog).findByTestId("bulk-error")).toBeInTheDocument();

    const currencyCheck = within(dialog).getByRole("checkbox", { name: "Aplicar Moneda" });
    await user.click(currencyCheck);
    await user.click(within(dialog).getByTestId("bulk-apply"));

    expect(await within(dialog).findByTestId("bulk-result")).toBeInTheDocument();
    expect(within(dialog).queryByTestId("bulk-error")).toBeNull();
  });

  it("5. «Cerrar» limpia resultado y error, y reabrir vuelve a congelar la selección", async () => {
    const user = await openBulkEdit();
    const dialog = await applyIssuerName(user, "Emisor Unificado S.A.C.");
    await waitFor(() => expect(within(dialog).getByTestId("bulk-result")).toBeInTheDocument());

    await user.click(within(dialog).getByTestId("bulk-close"));
    expect(screen.queryByRole("dialog", { name: "Editar en lote" })).toBeNull();

    // Sin selección no hay modal; se vuelve a seleccionar todo y se reabre.
    await user.click(screen.getByTestId("search-select-all"));
    await user.click(screen.getByTestId("search-bulk-edit"));
    const reopened = screen.getByRole("dialog", { name: "Editar en lote" });
    expect(within(reopened).queryByTestId("bulk-result")).toBeNull();
    expect(within(reopened).queryByTestId("bulk-error")).toBeNull();
    expect(within(reopened).getByTestId("bulk-apply")).toBeDisabled();
  });

  it("6. el modal nunca se abre con una lista vacía aunque la selección cambie", async () => {
    const user = userEvent.setup();
    wrap(<SearchView />);
    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-select-all");
    await user.click(screen.getByTestId("search-select-all"));
    await user.click(screen.getByTestId("search-bulk-edit"));
    const dialog = screen.getByRole("dialog", { name: "Editar en lote" });

    // La barra desaparece, pero el modal conserva el conteo congelado.
    await user.click(within(dialog).getByRole("checkbox", { name: "Aplicar Forma de pago" }));
    await user.click(within(dialog).getByTestId("bulk-apply"));

    await waitFor(() => expect(mocks.bulkUpdate).toHaveBeenCalledTimes(1));
    expect((mocks.bulkUpdate.mock.calls[0][0] as AnyRecord).document_ids).toEqual([
      "doc-1",
      "doc-2",
    ]);
    expect(within(dialog).getByText("2 comprobantes seleccionados")).toBeInTheDocument();
  });
});
