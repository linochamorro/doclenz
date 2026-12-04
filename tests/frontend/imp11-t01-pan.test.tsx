/**
 * IMP11-T01 · Designer — CA-01 arrastrar para mover la imagen ampliada.
 *
 * Contrato observable:
 * - con `zoom <= 100` el contenedor no intercepta punteros (`data-can-pan=false`)
 *   y el scroll no cambia;
 * - con `zoom > 100` aparece `data-can-pan=true`, el arrastre mueve el
 *   contenido en el sentido del puntero (`scrollLeft`/`scrollTop`) y expone
 *   `data-dragging`;
 * - `pointercancel`/`pointerup` terminan el arrastre y `Restablecer` devuelve
 *   el cursor normal;
 * - la imagen no se arrastra de forma nativa y el contenedor sigue siendo un
 *   `tabpanel` sin `tabIndex` (sin trampa de foco).
 *
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth y blobs.
 */

import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  details: {} as Record<string, AnyRecord | null>,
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
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useCheckDuplicates: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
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
    request: vi.fn(),
    requestBlob: mocks.requestBlob,
  };
});

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";

const PREVIEW_ALT_ES = "Vista previa del comprobante";
const DOC_PATH = ["", "documents", "doc-1"].join("/");

/** jsdom no implementa `PointerEvent`; se simula con las propiedades usadas. */
class TestPointerEvent extends MouseEvent {
  pointerId: number;
  pointerType: string;

  constructor(type: string, init: PointerEventInit = {}) {
    super(type, init);
    this.pointerId = init.pointerId ?? 1;
    this.pointerType = init.pointerType ?? "mouse";
  }
}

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

function renderViewer(node: ReactNode = <DocumentView documentId="doc-1" />) {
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

function imageContainer(): HTMLElement {
  return screen.getByTestId("viewer-image-container");
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.details = {};
  mocks.details["doc-1"] = makeDetail();
  mocks.requestBlob.mockReset();
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp11-preview",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
  vi.stubGlobal("PointerEvent", TestPointerEvent);
  Object.defineProperty(HTMLElement.prototype, "setPointerCapture", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
  Object.defineProperty(HTMLElement.prototype, "releasePointerCapture", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
  Object.defineProperty(HTMLElement.prototype, "hasPointerCapture", {
    configurable: true,
    writable: true,
    value: () => true,
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP11-T01 · CA-01 — drag-to-pan con zoom", () => {
  it("1. la imagen no es arrastrable de forma nativa y el tabpanel no atrapa el foco", async () => {
    renderViewer();
    const image = await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    expect(image).toHaveAttribute("draggable", "false");
    const container = imageContainer();
    expect(container).toHaveAttribute("role", "tabpanel");
    expect(container).not.toHaveAttribute("tabindex");
  });

  it("2. con zoom al 100 % no intercepta el puntero ni mueve el scroll", async () => {
    const user = userEvent.setup();
    renderViewer();
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    const container = imageContainer();
    expect(container).toHaveAttribute("data-can-pan", "false");
    expect(container).toHaveAttribute("data-dragging", "false");
    container.scrollLeft = 140;
    container.scrollTop = 90;

    fireEvent.pointerDown(container, { button: 0, clientX: 200, clientY: 200, pointerId: 1 });
    fireEvent.pointerMove(container, { clientX: 120, clientY: 160, pointerId: 1 });
    fireEvent.pointerUp(container, { pointerId: 1 });

    expect(container.scrollLeft).toBe(140);
    expect(container.scrollTop).toBe(90);
    expect(container).toHaveAttribute("data-dragging", "false");
    expect(HTMLElement.prototype.setPointerCapture).not.toHaveBeenCalled();

    // El zoom sigue disponible con el comportamiento intacto.
    await user.click(screen.getByTestId("viewer-zoom-in"));
    expect(screen.getByTestId("viewer-zoom-level")).toHaveTextContent("125 %");
  });

  it("3. con zoom > 100 % el arrastre mueve la imagen en el sentido del puntero", async () => {
    const user = userEvent.setup();
    renderViewer();
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    await user.click(screen.getByTestId("viewer-zoom-in"));
    const container = imageContainer();
    expect(container).toHaveAttribute("data-can-pan", "true");
    expect(container).toHaveAttribute("data-dragging", "false");

    container.scrollLeft = 200;
    container.scrollTop = 200;

    fireEvent.pointerDown(container, { button: 0, clientX: 300, clientY: 300, pointerId: 7 });
    expect(container).toHaveAttribute("data-dragging", "true");
    expect(HTMLElement.prototype.setPointerCapture).toHaveBeenCalledWith(7);

    // Arrastrar a la derecha/abajo desplaza el contenido en ese sentido:
    // `scrollLeft`/`scrollTop` disminuyen.
    fireEvent.pointerMove(container, { clientX: 360, clientY: 340, pointerId: 7 });
    expect(container.scrollLeft).toBe(140);
    expect(container.scrollTop).toBe(160);

    // Arrastrar a la izquierda/arriba aumenta el scroll.
    fireEvent.pointerMove(container, { clientX: 240, clientY: 220, pointerId: 7 });
    expect(container.scrollLeft).toBe(260);
    expect(container.scrollTop).toBe(280);

    fireEvent.pointerUp(container, { pointerId: 7 });
    expect(container).toHaveAttribute("data-dragging", "false");
    expect(HTMLElement.prototype.releasePointerCapture).toHaveBeenCalledWith(7);
  });

  it("4. pointercancel termina el arrastre y Restablecer devuelve el cursor normal", async () => {
    const user = userEvent.setup();
    renderViewer();
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    await user.click(screen.getByTestId("viewer-zoom-in"));
    const container = imageContainer();
    container.scrollLeft = 50;
    container.scrollTop = 50;
    fireEvent.pointerDown(container, { button: 0, clientX: 100, clientY: 100, pointerId: 9 });
    fireEvent.pointerMove(container, { clientX: 80, clientY: 80, pointerId: 9 });
    expect(container).toHaveAttribute("data-dragging", "true");

    fireEvent.pointerCancel(container, { pointerId: 9 });
    expect(container).toHaveAttribute("data-dragging", "false");
    fireEvent.pointerMove(container, { clientX: 10, clientY: 10, pointerId: 9 });
    expect(container.scrollLeft).toBe(70);
    expect(container.scrollTop).toBe(70);

    await user.click(screen.getByTestId("viewer-zoom-reset"));
    expect(container).toHaveAttribute("data-can-pan", "false");
    expect(container).toHaveAttribute("data-dragging", "false");
  });

  it("5. los cursores y la selección se expresan en CSS acotado al contenedor", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).toMatch(/\.image-container\[data-can-pan="true"\]\s*\{[^}]*cursor:\s*grab/);
    expect(css).toMatch(/\.image-container\[data-can-pan="true"\]\s*\{[^}]*max-height:\s*640px/);
    expect(css).toMatch(/\.image-container\[data-dragging="true"\]\s*\{[^}]*cursor:\s*grabbing/);
    expect(css).toMatch(/\.image-container\[data-dragging="true"\]\s*\{[^}]*user-select:\s*none/);
    expect(css).toMatch(/\.image-container\s*\{[^}]*overflow:\s*auto/);
  });
});
