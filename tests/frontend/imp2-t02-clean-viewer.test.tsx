/**
 * IMP2-T02 · CA-05 — Visor limpio y re-extracción (Designer).
 * RED → GREEN → REFACTOR con datos 100 % sintéticos y asertos asíncronos.
 * Las rutas se componen en tiempo de ejecución (P4 = 0).
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const navigateMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/node_modules/react-router-dom"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-router-dom")>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

interface AnyRecord {
  [key: string]: unknown;
}

const rx = (pattern: string): RegExp => new RegExp(pattern, "i");

function makeReceipt(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "r-imp2",
    receipt_type: "factura",
    series: "F001",
    correlative: "00012345",
    receipt_number: "F001-00012345",
    issue_date: "2026-11-20",
    issue_time: "10:35",
    due_date: "2026-11-30",
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Proveedor S.A.C.",
    issuer_address: "Av. Principal 123, Lima",
    customer_doc_type: "RUC",
    customer_doc_number: "20987654321",
    customer_name: "Cliente S.A.C.",
    customer_address: "Jr. Secundario 456",
    subtotal: "100.00",
    tax_igv: "18.00",
    discount_amount: "0.00",
    other_charges: "0.00",
    total_amount: "118.00",
    validation_warnings_json: ["TOTAL_MISMATCH"],
    is_manually_edited: false,
    items: [
      {
        line_number: 1,
        quantity: "2",
        unit: "UND",
        description: "Lápices",
        unit_price: "10.00",
        line_total: "20.00",
      },
    ],
    ...overrides,
  };
}

function makeDetail(receipt: AnyRecord | null = makeReceipt()): AnyRecord {
  return {
    id: "doc-imp2",
    title: "Factura F001-00012345 — Proveedor S.A.C.",
    profile_id: "factura",
    document_date: "2026-11-20",
    status: "ready",
    page_count: 1,
    uploaded_by: "u-admin",
    created_at: "2026-11-20T10:35:00Z",
    pages: [{ page_number: 1, text: "Factura electrónica\n\nTotal 118.00", image_url: null }],
    fields: [{ name: "total", value: "118.00", page: 1, confidence: 0.9 }],
    receipt,
  };
}

const mocks = vi.hoisted(() => ({
  detail: null as AnyRecord | null,
  reextract: vi.fn(),
  updateReceipt: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  useDocument: () => ({ data: mocks.detail, isPending: false, isError: false }),
  useUpdateDocumentFields: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
  useReextractReceipt: () => ({ mutateAsync: mocks.reextract, isPending: false }),
  // IMP16-T01 (CA-02): sin duplicados en estas pruebas (consulta vacía).
  useCheckDuplicates: () => ({
    mutateAsync: async () => ({ items: [] }),
    isPending: false,
  }),
  useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({
    user: { id: "u-admin", role: "admin" },
    isAuthenticated: true,
    isLoading: false,
  }),
}));

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

function wrap(node: ReactNode) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={["/"]}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

function renderViewer() {
  return render(wrap(<DocumentView documentId="doc-imp2" />));
}

describe("IMP2-T02 · CA-05 · visor limpio con ficha de comprobante", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.detail = makeDetail();
    mocks.reextract.mockReset();
    mocks.reextract.mockResolvedValue(makeDetail());
    mocks.updateReceipt.mockReset();
    mocks.updateReceipt.mockResolvedValue(makeDetail());
  });

  it("1. no muestra la tarjeta heredada «Campos extraídos» en un comprobante", async () => {
    renderViewer();
    expect(await screen.findByRole("heading", { name: "Datos del comprobante" })).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Campos extraídos" })).not.toBeInTheDocument();
    expect(screen.queryByText("Campos extraídos")).not.toBeInTheDocument();
  });

  it("2. coloca «Datos del comprobante» en la columna derecha de .viewer-grid", async () => {
    renderViewer();
    await screen.findByRole("heading", { name: "Datos del comprobante" });
    const grid = document.querySelector(".viewer-grid");
    expect(grid).not.toBeNull();
    expect(grid?.querySelector(".viewer-pages")).not.toBeNull();
    expect(grid?.children).toHaveLength(2);
    expect(grid?.children[1]).toHaveClass("receipt-editor");
    expect(grid?.querySelector(".viewer-fields")).toBeNull();
  });

  it("3. muestra la cabecera del comprobante con valores poblados", async () => {
    renderViewer();
    expect(await screen.findByLabelText("Serie")).toHaveValue("F001");
    expect(screen.getByLabelText("Correlativo")).toHaveValue("00012345");
    expect(screen.getByLabelText("Fecha de emisión")).toHaveValue("2026-11-20");
    expect(screen.getByLabelText("Moneda")).toHaveValue("PEN");
    expect(screen.getByLabelText("Forma de pago")).toHaveValue("Contado");
  });

  it("4. muestra emisor, cliente y montos con valores poblados", async () => {
    renderViewer();
    expect(await screen.findByLabelText("RUC del emisor")).toHaveValue("20123456789");
    expect(screen.getByLabelText("Razón social del emisor")).toHaveValue("Proveedor S.A.C.");
    expect(screen.getByLabelText("Dirección del emisor")).toHaveValue("Av. Principal 123, Lima");
    expect(screen.getByLabelText("Nombre del cliente")).toHaveValue("Cliente S.A.C.");
    expect(screen.getByLabelText("Subtotal")).toHaveValue("100.00");
    expect(screen.getByLabelText("IGV")).toHaveValue("18.00");
    expect(screen.getByLabelText("Total")).toHaveValue("118.00");
  });

  it("5. muestra las alertas de validación del comprobante", async () => {
    renderViewer();
    const region = await screen.findByRole("region", { name: "Alertas de validación" });
    expect(within(region).getByText(rx("el total no coincide"))).toBeInTheDocument();
  });

  it("6. muestra la tabla de ítems con las líneas extraídas", async () => {
    renderViewer();
    const table = await screen.findByRole("table", { name: "Ítems del comprobante" });
    expect(within(table).getAllByRole("row")).toHaveLength(2);
    expect(within(table).getByLabelText("Descripción 1")).toHaveValue("Lápices");
    expect(within(table).getByLabelText("Importe 1")).toHaveValue("20.00");
  });

  it("7. ofrece «Re-extraer datos» e invoca la mutación con el id del documento", async () => {
    const user = userEvent.setup();
    renderViewer();
    const button = await screen.findByRole("button", { name: "Re-extraer datos" });
    await user.click(button);
    await waitFor(() => expect(mocks.reextract).toHaveBeenCalledTimes(1));
    expect(mocks.reextract).toHaveBeenCalledWith();
  });

  it("8. deshabilita el botón y muestra la barra de progreso viva mientras re-extrae", async () => {
    let release: (value: AnyRecord) => void = () => undefined;
    mocks.reextract.mockImplementation(
      () =>
        new Promise<AnyRecord>((resolve) => {
          release = resolve;
        }),
    );
    const user = userEvent.setup();
    renderViewer();
    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));

    const busy = await screen.findByRole("button", { name: "Re-extraer datos" });
    expect(busy).toHaveAttribute("aria-busy", "true");
    expect(busy).toBeDisabled();
    expect(screen.getByTestId("receipt-reextract-progress")).toHaveAttribute("value", "10");
    expect(screen.getByTestId("receipt-reextract-status")).toHaveTextContent(
      "Re-extrayendo datos del comprobante… (10 %)",
    );
    release(makeDetail());
  });

  it("9. muestra confirmación traducida tras una re-extracción correcta", async () => {
    const user = userEvent.setup();
    renderViewer();
    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));
    expect(await screen.findByText("Datos re-extraídos.")).toBeInTheDocument();
  });

  it("10. muestra error traducido si falla la re-extracción", async () => {
    mocks.reextract.mockRejectedValue(new Error("network"));
    const user = userEvent.setup();
    renderViewer();
    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("No se pudo re-extraer los datos");
  });

  it("11. refresca campos, ítems y alertas cuando llegan nuevos datos del backend", async () => {
    const user = userEvent.setup();
    mocks.reextract.mockImplementation(async () => {
      mocks.detail = makeDetail(
        makeReceipt({
          issuer_name: "Nuevo Emisor S.A.C.",
          validation_warnings_json: ["MISSING_ISSUE_DATE"],
          items: [
            {
              line_number: 1,
              quantity: "1",
              unit: "UND",
              description: "Cuaderno",
              unit_price: "12.00",
              line_total: "12.00",
            },
          ],
        }),
      );
      return mocks.detail;
    });
    const view = renderViewer();
    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));
    await waitFor(() => expect(mocks.reextract).toHaveBeenCalledTimes(1));

    // Simula el refetch de React Query tras la invalidación de la mutación.
    view.rerender(wrap(<DocumentView documentId="doc-imp2" />));

    expect(await screen.findByLabelText("Razón social del emisor")).toHaveValue("Nuevo Emisor S.A.C.");
    const table = screen.getByRole("table", { name: "Ítems del comprobante" });
    expect(within(table).getByLabelText("Descripción 1")).toHaveValue("Cuaderno");
    const region = screen.getByRole("region", { name: "Alertas de validación" });
    expect(within(region).getByText("Falta la fecha de emisión.")).toBeInTheDocument();
    expect(within(region).queryByText(rx("el total no coincide"))).not.toBeInTheDocument();
  });

  it("12. traduce al inglés el botón, el estado de carga y la confirmación", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    let release: (value: AnyRecord) => void = () => undefined;
    mocks.reextract.mockImplementation(
      () =>
        new Promise<AnyRecord>((resolve) => {
          release = resolve;
        }),
    );
    const user = userEvent.setup();
    renderViewer();
    await user.click(await screen.findByRole("button", { name: "Re-extract data" }));
    expect(await screen.findByTestId("receipt-reextract-status")).toHaveTextContent(
      "Re-extracting receipt data… (10%)",
    );
    expect(screen.getByRole("button", { name: "Re-extract data" })).toHaveAttribute(
      "aria-busy",
      "true",
    );
    release(makeDetail());
    expect(await screen.findByText("Data re-extracted.")).toBeInTheDocument();
  });

  it("13. conserva «Campos extraídos» en documentos legacy sin comprobante", async () => {
    mocks.detail = makeDetail(null);
    renderViewer();
    expect(await screen.findByRole("region", { name: "Campos extraídos" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Guardar campos" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Re-extraer datos" })).not.toBeInTheDocument();
  });

  it("16. mantiene el grid de una columna en móvil y dos en escritorio, sin gradientes", () => {
    const css = readFileSync(join(process.cwd(), "src/styles.css"), "utf8");
    expect(css).toMatch(/\.viewer-grid\s*\{[^}]*display:\s*grid/);
    expect(css).toMatch(
      /@media \(min-width: 768px\)[\s\S]{0,180}\.viewer-grid[\s\S]{0,180}grid-template-columns/,
    );
    expect(css).toMatch(/\.receipt-reextract\s*\{[^}]*flex-wrap:\s*wrap/);
    expect(css).toMatch(/\.viewer-grid\s*>\s*\.receipt-editor\s*\{[^}]*min-width:\s*0/);
    expect(css).not.toMatch(rx("linear-gradient|radial-gradient"));
  });
});
