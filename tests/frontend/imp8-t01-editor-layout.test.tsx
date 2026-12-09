/**
 * IMP8-T01 · CA-03 — campos largos completamente legibles en el visor/editor.
 *
 * Editables: `textarea rows={2}` para direcciones y descripción de ítem.
 * Lectura: texto completo (`readonly-value-multiline`). Layout: clases
 * `field-full` / `field-two-thirds` en la grilla de Emisor y Cliente.
 */

import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ReceiptEditor } from "../../frontend/src/features/viewer/ReceiptEditor";

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
});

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
      <ReceiptEditor
        source={makeSource()}
        documentId="doc-1"
        mode={mode}
        showActions={false}
      />
    </I18nProvider>,
  );
}

describe("IMP8-T01 · CA-03 · ReceiptEditor · campos completos", () => {
  it("1. direcciones de emisor y cliente usan textarea rows=2 a ancho completo", () => {
    renderEditor("edit");

    const issuerAddress = screen.getByLabelText("Dirección del emisor");
    expect(issuerAddress.tagName).toBe("TEXTAREA");
    expect(issuerAddress).toHaveAttribute("rows", "2");
    expect(issuerAddress).toHaveValue(ISSUER_ADDRESS);
    expect(issuerAddress.closest(".field")).toHaveClass("field-full");

    const customerAddress = screen.getByLabelText("Dirección del cliente");
    expect(customerAddress.tagName).toBe("TEXTAREA");
    expect(customerAddress).toHaveAttribute("rows", "2");
    expect(customerAddress.closest(".field")).toHaveClass("field-full");
  });

  it("2. razón social del emisor ocupa 2/3 y el nombre del cliente va a ancho completo", () => {
    renderEditor("edit");

    expect(screen.getByLabelText("Razón social del emisor").closest(".field")).toHaveClass(
      "field-two-thirds",
    );
    expect(screen.getByLabelText("Nombre del cliente").closest(".field")).toHaveClass(
      "field-full",
    );
    // RUC y documento del cliente mantienen su columna compacta.
    expect(screen.getByLabelText("RUC del emisor").closest(".field")).not.toHaveClass(
      "field-full",
    );
  });

  it("3. la descripción del ítem se edita en un textarea amplio", () => {
    renderEditor("edit");

    const description = screen.getByLabelText("Descripción 1");
    expect(description.tagName).toBe("TEXTAREA");
    expect(description).toHaveAttribute("rows", "2");
    expect(description).toHaveClass("item-description");
    expect(description).toHaveValue(ITEM_DESCRIPTION);
  });

  it("4. en lectura las direcciones muestran el texto completo multilínea", () => {
    renderEditor("read");

    const issuer = screen.getByText(ISSUER_ADDRESS);
    expect(issuer).toHaveClass("readonly-value");
    expect(issuer).toHaveClass("readonly-value-multiline");
    expect(issuer).not.toHaveAttribute("aria-hidden");

    const customer = screen.getByText(CUSTOMER_ADDRESS);
    expect(customer).toHaveClass("readonly-value-multiline");
  });

  it("5. en lectura no se renderizan textareas de dirección", () => {
    renderEditor("read");

    expect(screen.queryByLabelText("Dirección del emisor", { selector: "textarea" })).toBeNull();
    expect(screen.queryByLabelText("Dirección del cliente", { selector: "textarea" })).toBeNull();
  });
});
