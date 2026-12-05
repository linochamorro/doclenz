/**
 * IMP12-T02 · Pase B — CA-05 edición masiva desde Búsqueda.
 *
 * RED → GREEN: botón «Editar en lote», modal accesible con conteo, aviso RBAC,
 * precarga del primer comprobante, envío **solo** de los campos marcados,
 * confirmación con `updated/forbidden/not_found`, estado busy/error y cierre
 * con Escape. Datos 100 % sintéticos.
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
  bulkDelete: vi.fn(),
  exportReceipts: vi.fn(),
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
    useBulkDeleteDocuments: () => ({ mutateAsync: mocks.bulkDelete, isPending: false }),
    useExportReceiptsXlsx: () => ({
      mutateAsync: mocks.exportReceipts,
      isPending: false,
      isError: false,
    }),
    useQueryAnswer: () => ({ mutateAsync: vi.fn(), data: undefined, isPending: false, isError: false }),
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

function result(
  id: string,
  overrides: { can_delete?: boolean; issuer_name?: string; currency?: string; receipt?: boolean } = {},
): AnyRecord {
  const withReceipt = overrides.receipt !== false;
  return {
    document_id: id,
    title: `Resultado ${id}`,
    page: 1,
    chunk_index: 0,
    snippet: "total sintético",
    score: 0.8,
    citation: "[Resultado, pág. 1]",
    can_delete: overrides.can_delete ?? true,
    receipt: withReceipt
      ? {
          receipt_type: "factura",
          series: "F001",
          correlative: "00000123",
          receipt_number: `F001-00000${id.slice(-1)}`,
          issue_date: "2026-12-01",
          currency: overrides.currency ?? "PEN",
          issuer_name: overrides.issuer_name ?? `Emisor ${id}`,
          issuer_ruc: "20123456789",
          customer_doc_type: "DNI",
          customer_doc_number: "12345678",
          customer_name: `Cliente ${id}`,
          subtotal: "100.00",
          tax_igv: "18.00",
          total_amount: "118.00",
          matched_items: [],
        }
      : null,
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

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.bulkPending = false;
  mocks.bulkUpdate.mockReset();
  mocks.bulkUpdate.mockResolvedValue({
    updated_ids: ["doc-1"],
    forbidden_ids: ["doc-2"],
    not_found_ids: [],
  });
  mocks.bulkDelete.mockReset();
  mocks.exportReceipts.mockReset();
  mocks.searchData = {
    items: [
      result("doc-1", { issuer_name: "Emisor Uno S.A.C." }),
      result("doc-2", { can_delete: false, issuer_name: "Emisor Dos S.A.C." }),
    ],
    total: 2,
    page: 1,
    page_size: 20,
  };
});

describe("IMP12-T02 · CA-05 · modal de edición masiva", () => {
  it("1. abre un diálogo accesible con conteo, aviso RBAC y precarga del primero", async () => {
    await openBulkEdit();

    const dialog = await screen.findByRole("dialog", { name: "Editar en lote" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(within(dialog).getByText("2 comprobantes seleccionados")).toBeInTheDocument();
    expect(
      within(dialog).getByText("1 seleccionados no se modificarán por permisos."),
    ).toBeInTheDocument();
    expect(within(dialog).getByLabelText("Razón social del emisor")).toHaveValue(
      "Emisor Uno S.A.C.",
    );
    expect(within(dialog).getByLabelText("Moneda")).toHaveValue("PEN");
    // El foco inicial queda dentro del diálogo (focus trap).
    expect(dialog.contains(document.activeElement)).toBe(true);
  });

  it("2. envía solo los campos marcados y muestra el resumen actualizado", async () => {
    const user = await openBulkEdit();
    const dialog = screen.getByRole("dialog", { name: "Editar en lote" });

    const apply = within(dialog).getByTestId("bulk-apply");
    expect(apply).toBeDisabled();

    await user.click(within(dialog).getByRole("checkbox", { name: "Aplicar Razón social del emisor" }));
    const issuer = within(dialog).getByLabelText("Razón social del emisor");
    await user.clear(issuer);
    await user.type(issuer, "Emisor Unificado S.A.C.");

    await user.click(within(dialog).getByRole("checkbox", { name: "Aplicar Moneda" }));
    const currency = within(dialog).getByLabelText("Moneda");
    await user.clear(currency);
    await user.type(currency, "USD");

    await user.click(within(dialog).getByTestId("bulk-apply"));

    await waitFor(() => expect(mocks.bulkUpdate).toHaveBeenCalledTimes(1));
    const payload = mocks.bulkUpdate.mock.calls[0][0] as AnyRecord;
    expect(payload.document_ids).toEqual(["doc-1", "doc-2"]);
    expect(payload.fields).toEqual({
      issuer_name: "Emisor Unificado S.A.C.",
      currency: "USD",
    });
    // Campos no marcados no viajan ni con valores por defecto.
    expect(payload.fields).not.toHaveProperty("issuer_ruc");
    expect(payload.fields).not.toHaveProperty("customer_name");

    const confirmation = await within(dialog).findByTestId("bulk-result");
    expect(confirmation).toHaveTextContent("1 comprobantes actualizados.");
    expect(confirmation).toHaveTextContent("1 no se modificaron por permisos.");
    expect(confirmation).toHaveTextContent("0 ya no existían.");
    // La selección se limpia para no reaplicar sobre ids ya actualizados.
    expect(screen.queryByTestId("search-selection-bar")).toBeNull();
  });

  it("3. muestra un error estable y mantiene el modal abierto", async () => {
    const user = await openBulkEdit();
    mocks.bulkUpdate.mockRejectedValueOnce(new Error("boom"));
    const dialog = screen.getByRole("dialog", { name: "Editar en lote" });

    await user.click(within(dialog).getByRole("checkbox", { name: "Aplicar Forma de pago" }));
    await user.click(within(dialog).getByTestId("bulk-apply"));

    const alert = await within(dialog).findByRole("alert");
    expect(alert).toHaveTextContent(
      "No se pudieron actualizar los comprobantes seleccionados.",
    );
    expect(screen.getByRole("dialog", { name: "Editar en lote" })).toBeInTheDocument();
    expect(within(dialog).queryByTestId("bulk-result")).toBeNull();
  });

  it("4. Escape cierra el diálogo sin aplicar", async () => {
    const user = await openBulkEdit();
    const dialog = screen.getByRole("dialog", { name: "Editar en lote" });

    await user.keyboard("{Escape}");

    expect(screen.queryByRole("dialog", { name: "Editar en lote" })).toBeNull();
    expect(mocks.bulkUpdate).not.toHaveBeenCalled();
    expect(dialog.isConnected).toBe(false);
  });

  it("5. el modal no se abre sin selección", async () => {
    const user = userEvent.setup();
    wrap(<SearchView />);
    await user.type(screen.getByRole("textbox", { name: "Texto de búsqueda" }), "total");
    await user.click(screen.getByRole("button", { name: "Buscar" }));
    await screen.findByTestId("search-select-all");

    expect(screen.queryByTestId("search-bulk-edit")).toBeNull();
  });

  it("6. paridad ES/EN de las etiquetas del modal", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    wrap(<SearchView />);
    await user.type(screen.getByRole("textbox", { name: "Search text" }), "total");
    await user.click(screen.getByRole("button", { name: "Search" }));
    await screen.findByTestId("search-select-all");
    await user.click(screen.getByTestId("search-select-all"));
    await user.click(screen.getByTestId("search-bulk-edit"));

    const dialog = await screen.findByRole("dialog", { name: "Bulk edit" });
    expect(within(dialog).getByText("2 receipts selected")).toBeInTheDocument();
    expect(within(dialog).getByLabelText("Issuer name")).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Apply to selected" })).toBeInTheDocument();
  });
});
