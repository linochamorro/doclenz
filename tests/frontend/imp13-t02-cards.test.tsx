/**
 * `IMP13-T02` · `CA-01` — cards y celdas nítidas en el Visor.
 *
 * RED → GREEN: `ReceiptEditor` agrupa Cabecera, Emisor, Cliente, Montos e
 * Ítems en sub-cards con borde/cabecera y cada par etiqueta + valor/campo en
 * una celda con fondo sutil y borde, sin perder campos, montos ni ítems.
 * Datos 100 % sintéticos.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ReceiptEditor } from "../../frontend/src/features/viewer/ReceiptEditor";

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useUpdateReceipt: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: vi.fn(), isPending: false }),
    // IMP16-T01 (CA-02): el editor consulta duplicados solo en borrador individual.
    useCheckDuplicates: () => ({
      mutateAsync: vi.fn().mockResolvedValue({ items: [] }),
      isPending: false,
    }),
    useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

const ISSUER_ADDRESS =
  "Av. Los Próceres de la Independencia 1234, Urbanización Santa Beatriz, Lima";
const CUSTOMER_ADDRESS =
  "Jr. Las Begonias 456, Interior 12B, Distrito de San Isidro, Lima 15046";
const ITEM_DESCRIPTION =
  "Servicio de mantenimiento preventivo de equipos de cómputo, incluye repuestos";

function makeSource() {
  return {
    receipt: {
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
      issuer_address: ISSUER_ADDRESS,
      customer_doc_type: "DNI",
      customer_doc_number: "12345678",
      customer_name: "Cliente Sintético",
      customer_address: CUSTOMER_ADDRESS,
      subtotal: "100.00",
      tax_igv: "18.00",
      discount_amount: "0.00",
      other_charges: "0.00",
      total_amount: "118.00",
      validation_warnings_json: [],
      items: [
        {
          line_number: 1,
          quantity: "1",
          unit: "UND",
          description: ITEM_DESCRIPTION,
          unit_price: "100.00",
          line_total: "100.00",
        },
      ],
    },
  };
}

function renderEditor(mode: "edit" | "read") {
  return render(
    <I18nProvider>
      <ReceiptEditor source={makeSource()} documentId="doc-1" mode={mode} showActions />
    </I18nProvider>,
  );
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

describe("IMP13-T02 · CA-01 · sub-cards del Visor", () => {
  it("1. lectura: Cabecera, Emisor, Cliente, Montos e Ítems son sub-cards identificables", () => {
    renderEditor("read");

    for (const slug of ["header", "issuer", "customer", "amounts", "items"]) {
      const card = screen.getByTestId(`receipt-card-${slug}`);
      expect(card.tagName).toBe("SECTION");
      expect(card).toHaveClass("receipt-card");
      expect(within(card).getByRole("heading", { level: 3 })).toBeInTheDocument();
      expect(card).toHaveAttribute("aria-labelledby", `receipt-card-${slug}-title`);
    }

    expect(
      within(screen.getByTestId("receipt-card-header")).getByRole("heading", {
        name: "Cabecera",
      }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByTestId("receipt-card-items")).getByRole("heading", {
        name: "Ítems del comprobante",
      }),
    ).toBeInTheDocument();
  });

  it("2. lectura: RUC, razón social, tipo/número y nombre del cliente viven en celdas con borde", () => {
    renderEditor("read");

    const issuerCard = screen.getByTestId("receipt-card-issuer");
    const rucCell = within(issuerCard).getByText("RUC del emisor").closest(".field");
    expect(rucCell).toHaveClass("receipt-cell");
    expect(within(rucCell as HTMLElement).getByText("20123456789")).toHaveClass(
      "readonly-value",
    );

    const nameCell = within(issuerCard).getByText("Razón social del emisor").closest(".field");
    expect(nameCell).toHaveClass("receipt-cell");
    expect(within(nameCell as HTMLElement).getByText("Nexo Sintético S.A.C.")).toBeInTheDocument();

    const customerCard = screen.getByTestId("receipt-card-customer");
    const docTypeCell = within(customerCard)
      .getByText("Tipo de documento del cliente")
      .closest(".field");
    expect(docTypeCell).toHaveClass("receipt-cell");
    const customerNameCell = within(customerCard)
      .getByText("Nombre del cliente")
      .closest(".field");
    expect(within(customerNameCell as HTMLElement).getByText("Cliente Sintético")).toBeVisible();

    // Direcciones completas y montos dentro de sus cards.
    expect(within(issuerCard).getByText(ISSUER_ADDRESS)).toHaveClass(
      "readonly-value-multiline",
    );
    expect(within(customerCard).getByText(CUSTOMER_ADDRESS)).toHaveClass(
      "readonly-value-multiline",
    );
    expect(within(screen.getByTestId("receipt-card-amounts")).getByText("118.00")).toBeVisible();
  });

  it("3. edición: cada etiqueta conserva su campo y la celda en todas las secciones", () => {
    renderEditor("edit");

    const expectations: Array<{ label: string; slug: string; tagName: string }> = [
      { label: "Tipo de comprobante", slug: "header", tagName: "SELECT" },
      { label: "RUC del emisor", slug: "issuer", tagName: "INPUT" },
      { label: "Razón social del emisor", slug: "issuer", tagName: "INPUT" },
      { label: "Tipo de documento del cliente", slug: "customer", tagName: "INPUT" },
      { label: "Nombre del cliente", slug: "customer", tagName: "INPUT" },
      { label: "Dirección del emisor", slug: "issuer", tagName: "TEXTAREA" },
      { label: "Dirección del cliente", slug: "customer", tagName: "TEXTAREA" },
      { label: "Subtotal", slug: "amounts", tagName: "INPUT" },
      { label: "IGV", slug: "amounts", tagName: "INPUT" },
      { label: "Total", slug: "amounts", tagName: "INPUT" },
    ];

    for (const item of expectations) {
      const field = screen.getByLabelText(item.label);
      expect(field.tagName).toBe(item.tagName);
      const cell = field.closest(".field");
      expect(cell).toHaveClass("receipt-cell");
      expect(cell?.closest(`[data-testid="receipt-card-${item.slug}"]`)).not.toBeNull();
    }

    // Ítems editables y acción de añadir conservadas.
    const itemsCard = screen.getByTestId("receipt-card-items");
    expect(within(itemsCard).getByDisplayValue(ITEM_DESCRIPTION)).toHaveClass("item-description");
    expect(within(itemsCard).getByRole("table")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Añadir ítem" })).toBeInTheDocument();
  });

  it("4. CSS: cards y celdas con borde/fondo y grid responsivo, sin gradientes", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");

    expect(css).toMatch(
      /\.receipt-card\s*\{[^}]*border:\s*1px solid var\(--color-border-strong\)[^}]*background:\s*var\(--color-surface\)/,
    );
    expect(css).toMatch(/\.receipt-card-header\s*\{[^}]*border-bottom:\s*1px solid var\(--color-border\)/);
    expect(css).toMatch(
      /\.receipt-card \.receipt-field-grid \.field\.receipt-cell\s*\{[^}]*border:\s*1px solid var\(--color-border\)[^}]*background:\s*var\(--color-tint\)/,
    );
    expect(css).toMatch(
      /@media \(min-width: 768px\)[\s\S]{0,160}\.receipt-field-grid[\s\S]{0,160}grid-template-columns/,
    );
    expect(css).not.toMatch(/linear-gradient|radial-gradient/);
  });
});
