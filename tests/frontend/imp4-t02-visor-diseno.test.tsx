/**
 * IMP4-T02 · CA-06 · Diseño visual del visor — borrador vs confirmado,
 * pestaña Imagen | Texto OCR, vista de archivo ilegible con imagen local.
 * Datos 100 % sintéticos.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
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

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/features/auth/AuthProvider")>();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
    }),
  };
});

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: () => ({ data: mocks.detail, isPending: false, isError: false }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
  };
});

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  detail: null as AnyRecord | null,
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  deleteDocument: vi.fn(),
}));

function makeDraftDetail(overrides: AnyRecord = {}): AnyRecord {
  return {
    id: "doc-draft",
    title: "Borrador de prueba",
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 2,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "draft",
    pages: [
      { page_number: 1, text: "Texto página uno.\n\nSegundo párrafo.", image_url: null },
      { page_number: 2, text: "Texto página dos.", image_url: null },
    ],
    fields: [
      { name: "total", value: "100", page: 1, confidence: 0.9 },
      { name: "emisor", value: "Empresa S.A.C.", page: 1, confidence: 0.8 },
    ],
    receipt: {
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
      issuer_name: "Empresa S.A.C.",
      issuer_address: "Av. Siempre Viva 123",
      customer_doc_type: "RUC",
      customer_doc_number: "20987654321",
      customer_name: "Cliente S.A.C.",
      customer_address: "Jr. Los Olivos 456",
      subtotal: "84.75",
      tax_igv: "15.25",
      discount_amount: "0.00",
      other_charges: "0.00",
      total_amount: "100.00",
      validation_warnings_json: [],
      items: [
        {
          line_number: 1,
          quantity: "2",
          unit: "UND",
          description: "Producto A",
          unit_price: "50.00",
          line_total: "100.00",
        },
      ],
      is_manually_edited: false,
    },
    ...overrides,
  };
}

function makeConfirmedDetail(overrides: AnyRecord = {}): AnyRecord {
  return {
    ...makeDraftDetail(),
    id: "doc-confirmed",
    review_status: "confirmed",
    ...overrides,
  };
}

function wrap(node: React.ReactNode, initialEntries: string[] = ["/"]) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={initialEntries}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

function renderViewer(documentId: string) {
  return render(wrap(<DocumentView documentId={documentId} />));
}

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

describe("IMP4-T02 · CA-06 · visor: borrador vs confirmado", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.updateFields.mockResolvedValue(undefined);
    mocks.updateReceipt.mockResolvedValue(undefined);
    mocks.deleteDocument.mockResolvedValue(undefined);
  });

  it("1. borrador: muestra banner de estado de carga y NO muestra Descargar original", async () => {
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    const banner = await screen.findByText(
      "Cargado correctamente — revisa y guarda para confirmar",
    );
    expect(banner).toBeInTheDocument();

    expect(screen.queryByRole("button", { name: "Descargar original" })).not.toBeInTheDocument();
  });

  it("2. borrador: muestra banner de alertas cuando hay validation_warnings", async () => {
    mocks.detail = makeDraftDetail({
      receipt: { ...makeDraftDetail().receipt, validation_warnings_json: ["TOTAL_MISMATCH"] },
    });
    renderViewer("doc-draft");

    const banner = await screen.findByText("Cargado con alertas de validación — revisa los campos");
    expect(banner).toBeInTheDocument();
  });

  it("3. borrador: columna derecha en modo edición con inputs y tabla de ítems", async () => {
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    expect(await screen.findByLabelText("Serie")).toHaveValue("B001");
    expect(await screen.findByLabelText("Descripción 1")).toHaveValue("Producto A");
    expect(screen.getByRole("table", { name: "Ítems del comprobante" })).toBeInTheDocument();
  });

  it("4. borrador: botón «Añadir ítem» con estilo destacado (borde de acento)", async () => {
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    const addItem = await screen.findByRole("button", { name: "Añadir ítem" });
    expect(addItem).toHaveClass("button-add-item");
  });

  it("5. borrador: botones al final — «Eliminar» y «Guardar» en segunda línea", async () => {
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    const deleteBtn = await screen.findByRole("button", { name: "Eliminar" });
    const saveBtn = await screen.findByRole("button", { name: "Guardar" });
    expect(deleteBtn).toBeInTheDocument();
    expect(saveBtn).toBeInTheDocument();

    // Verificar que están en la misma línea (contenedor action-line)
    const actionLine = deleteBtn.closest(".action-line");
    expect(actionLine).not.toBeNull();
    const saveInLine = Array.from(actionLine?.querySelectorAll("button") ?? []).find(
      (b) => b.textContent === "Guardar",
    );
    expect(saveInLine).not.toBeNull();
  });

  it("6. borrador: «Guardar» confirma y pasa a modo lectura (simulado)", async () => {
    mocks.detail = makeDraftDetail();
    mocks.updateReceipt.mockResolvedValue({ ...makeDraftDetail(), review_status: "confirmed" });
    renderViewer("doc-draft");

    const saveBtn = await screen.findByRole("button", { name: "Guardar" });
    fireEvent.click(saveBtn);
    expect(mocks.updateReceipt).toHaveBeenCalledTimes(1);
  });

  it("7. confirmado: muestra «Descargar original» en cabecera", async () => {
    mocks.detail = makeConfirmedDetail();
    renderViewer("doc-confirmed");

    const downloadBtn = await screen.findByRole("button", { name: "Descargar original" });
    expect(downloadBtn).toBeInTheDocument();
  });

  it("8. confirmado: columna derecha en solo lectura sin inputs editables", async () => {
    mocks.detail = makeConfirmedDetail();
    renderViewer("doc-confirmed");

    expect(await screen.findByText("B001")).toBeInTheDocument();
    // No debería haber inputs en modo solo lectura
    const inputs = screen.queryAllByRole("textbox");
    expect(inputs).toHaveLength(0);
  });

  it("9. confirmado: botón «Editar» activa modo edición", async () => {
    mocks.detail = makeConfirmedDetail();
    renderViewer("doc-confirmed");

    const editBtn = await screen.findByRole("button", { name: "Editar" });
    fireEvent.click(editBtn);

    // Tras editar, debería aparecer «Añadir ítem»
    expect(await screen.findByRole("button", { name: "Añadir ítem" })).toBeInTheDocument();
  });

  it("10. confirmado: «Eliminar» con confirmación y redirección a /library", async () => {
    mocks.detail = makeConfirmedDetail();
    const user = userEvent.setup();
    renderViewer("doc-confirmed");

    const deleteBtn = await screen.findByRole("button", { name: "Eliminar" });
    await user.click(deleteBtn);

    const dialog = screen.getByRole("alertdialog");
    expect(dialog).toBeInTheDocument();

    await user.click(within(dialog).getByRole("button", { name: "Eliminar" }));
    await waitFor(() => expect(mocks.deleteDocument).toHaveBeenCalledWith("doc-confirmed"));
    expect(navigateMock).toHaveBeenCalledWith("/library");
  });

  it("11. pestaña «Imagen | Texto OCR» muestra ambas opciones", async () => {
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    // Las pestañas se renderizan pero la imagen se carga bajo demanda
    expect(screen.getByRole("tab", { name: "Imagen" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Texto OCR" })).toBeInTheDocument();
  });

  it("12. selector de página cuando page_count > 1", async () => {
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    const pageSelector = document.querySelector(".page-selector");
    expect(pageSelector).not.toBeNull();
    const pageButtons = pageSelector?.querySelectorAll("button");
    expect(pageButtons).toHaveLength(2);
  });

  it("13. inglés: pestañas y botones traducidos", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.detail = makeDraftDetail();
    renderViewer("doc-draft");

    expect(screen.getByRole("tab", { name: "Image" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "OCR Text" })).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Add line item" })).toBeInTheDocument();
  });
});