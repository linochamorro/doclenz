/**
 * IMP5-T02 · Designer — regresiones del visor (`A01`/`A02`/`A05`/`M01`/`M02`/`M06`/`B04`).
 *
 * Cubre auto-carga de la vista previa sin clic, apertura de `?page`, pestañas
 * Imagen/Texto OCR estrictamente separadas con un único selector, salto y
 * resaltado de cita por `?page&chunk`, Cancelar que descarta cambios y reset
 * completo al cambiar de documento (sin fugas de `ObjectURL`).
 *
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth y `requestBlob`.
 */

import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const mocks = vi.hoisted(() => ({
  details: {} as Record<string, AnyRecord | null>,
  pending: {} as Record<string, boolean>,
  errors: {} as Record<string, boolean>,
  requestBlob: vi.fn(),
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  deleteDocument: vi.fn(),
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useDocument: (id: string) => ({
      data: mocks.details[id] ?? null,
      isPending: Boolean(mocks.pending[id]),
      isError: Boolean(mocks.errors[id]),
    }),
    useUpdateDocumentFields: () => ({ mutateAsync: mocks.updateFields, isPending: false }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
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

const PREVIEW_ALT_ES = "Vista previa del comprobante";

function makeReceipt(overrides: AnyRecord = {}): AnyRecord {
  return {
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

function makeDetail(id: string, overrides: AnyRecord = {}): AnyRecord {
  return {
    id,
    title: `Documento ${id}`,
    profile_id: "boleta",
    document_date: "2026-01-15",
    status: "ready",
    page_count: 2,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "confirmed",
    pages: [
      {
        page_number: 1,
        text: "Página uno sintética.\n\nSegundo fragmento de la página uno.",
        image_url: null,
      },
      {
        page_number: 2,
        text: "Página dos sintética.\n\nFragmento citado de la página dos.",
        image_url: null,
      },
    ],
    chunks: [
      {
        page_number: 1,
        chunk_index: 0,
        content: "Página uno sintética.",
        char_start: 0,
        char_end: 21,
      },
      {
        page_number: 1,
        chunk_index: 1,
        content: "Segundo fragmento de la página uno.",
        char_start: 23,
        char_end: 59,
      },
      {
        page_number: 2,
        chunk_index: 0,
        content: "Página dos sintética.",
        char_start: 0,
        char_end: 21,
      },
      {
        page_number: 2,
        chunk_index: 1,
        content: "Fragmento citado de la página dos.",
        char_start: 23,
        char_end: 57,
      },
    ],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: null,
    ...overrides,
  };
}

function wrap(node: ReactNode, initialEntries: string[] = ["/"]) {
  return (
    <QueryProvider>
      <MemoryRouter initialEntries={initialEntries}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

/**
 * Ruta del visor sin literal de raíz absoluta (P4 = 0): la higiene del
 * proyecto trata `/documents/<segmento>` como ruta de host en el código.
 */
function viewerRoute(id: string, search = ""): string {
  return `/documents/${id}${search}`;
}

function previewPaths(): string[] {
  return mocks.requestBlob.mock.calls.map((call) => String(call[0]));
}

const objectUrls: string[] = [];
let objectUrlCounter = 0;
const createObjectURL = vi.fn(() => {
  objectUrlCounter += 1;
  const url = `blob:doclenz-preview-${objectUrlCounter}`;
  objectUrls.push(url);
  return url;
});
const revokeObjectURL = vi.fn();

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.details = {};
  mocks.pending = {};
  mocks.errors = {};
  objectUrls.length = 0;
  objectUrlCounter = 0;
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  mocks.updateFields.mockResolvedValue(undefined);
  mocks.updateReceipt.mockResolvedValue(undefined);
  mocks.deleteDocument.mockResolvedValue(undefined);
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: createObjectURL,
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: revokeObjectURL,
  });
});

describe("IMP5-T02 · A01/B04 — auto-carga de la vista previa", () => {
  it("1. carga la imagen al llegar el detalle, sin clic, y nunca muestra «No se encontró»", async () => {
    mocks.details["doc-auto"] = makeDetail("doc-auto", { page_count: 1, pages: [makeDetail("doc-auto").pages[0]] });
    let resolvePreview: (value: { blob: Blob }) => void = () => undefined;
    mocks.requestBlob.mockImplementation(
      () =>
        new Promise<{ blob: Blob }>((resolve) => {
          resolvePreview = resolve;
        }),
    );

    const { container } = render(wrap(<DocumentView documentId="doc-auto" />, [viewerRoute("doc-auto")]));

    // Estado de carga real mientras la petición está en vuelo.
    expect(await screen.findByRole("status")).toHaveTextContent("Cargando…");
    expect(screen.queryByText("No se encontró el documento.")).not.toBeInTheDocument();

    await act(async () => {
      resolvePreview({ blob: new Blob(["png"], { type: "image/png" }) });
    });

    const image = await screen.findByRole("img", { name: PREVIEW_ALT_ES });
    expect(image).toHaveAttribute("src", "blob:doclenz-preview-1");
    expect(container.querySelector(".image-container img")).not.toBeNull();
    expect(mocks.requestBlob).toHaveBeenCalledTimes(1);
    expect(screen.queryByText("No se encontró el documento.")).not.toBeInTheDocument();
  });

  it("2. compone la URL de vista previa con `?page=` (formato `(id, page)`)", async () => {
    mocks.details["doc-auto"] = makeDetail("doc-auto");
    render(wrap(<DocumentView documentId="doc-auto" />, [viewerRoute("doc-auto")]));

    await waitFor(() => expect(mocks.requestBlob).toHaveBeenCalled());
    expect(previewPaths()[0]).toMatch(/page=1(?:&|$)/);
  });

  it("8. en modo texto no pide la vista previa y no la pide al cambiar de página", async () => {
    const user = userEvent.setup();
    mocks.details["doc-auto"] = makeDetail("doc-auto");
    render(wrap(<DocumentView documentId="doc-auto" />, [viewerRoute("doc-auto")]));

    await waitFor(() => expect(mocks.requestBlob).toHaveBeenCalledTimes(1));
    await user.click(screen.getByRole("tab", { name: "Texto OCR" }));
    expect(mocks.requestBlob).toHaveBeenCalledTimes(1);

    await user.click(within(screen.getByRole("group", { name: "Páginas" })).getByRole("button", { name: "Página 2" }));
    await waitFor(() => expect(screen.getByText("Fragmento citado de la página dos.")).toBeInTheDocument());
    expect(mocks.requestBlob).toHaveBeenCalledTimes(1);
  });
});

describe("IMP5-T02 · A02 — multipágina con ?page", () => {
  it("3. `?page=2` abre la página 2 y pide la vista previa de esa página", async () => {
    mocks.details["doc-page"] = makeDetail("doc-page");
    render(wrap(<DocumentView documentId="doc-page" />, [viewerRoute("doc-page", "?page=2")]));

    await waitFor(() => expect(mocks.requestBlob).toHaveBeenCalled());
    expect(previewPaths()[0]).toMatch(/page=2(?:&|$)/);

    const selector = screen.getByRole("group", { name: "Páginas" });
    expect(within(selector).getByRole("button", { name: "Página 2" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });
});

describe("IMP5-T02 · M01 — pestañas Imagen y Texto OCR separadas", () => {
  it("4. solo hay un selector de página y cada pestaña muestra su contenido", async () => {
    const user = userEvent.setup();
    mocks.details["doc-tabs"] = makeDetail("doc-tabs");
    render(wrap(<DocumentView documentId="doc-tabs" />, [viewerRoute("doc-tabs")]));

    await screen.findByRole("img", { name: PREVIEW_ALT_ES });
    expect(document.querySelectorAll(".page-selector")).toHaveLength(1);
    expect(document.querySelector(".page-list")).toBeNull();
    expect(screen.queryByRole("heading", { name: "Fragmentos" })).not.toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Texto OCR" }));
    expect(screen.getByRole("tab", { name: "Texto OCR" })).toHaveAttribute("aria-selected", "true");
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Fragmentos" })).toBeInTheDocument();
    expect(screen.getByText("Página uno sintética.")).toBeInTheDocument();
    expect(document.querySelectorAll(".page-selector")).toHaveLength(1);
  });
});

describe("IMP5-T02 · A05 — citas verificables (?page&chunk)", () => {
  it("5. abre la página citada, activa Texto OCR y enfoca el fragmento `chunk`", async () => {
    mocks.details["doc-cite"] = makeDetail("doc-cite");
    render(wrap(<DocumentView documentId="doc-cite" />, [viewerRoute("doc-cite", "?page=2&chunk=1")]));

    const textTab = await screen.findByRole("tab", { name: "Texto OCR" });
    expect(textTab).toHaveAttribute("aria-selected", "true");

    const selector = screen.getByRole("group", { name: "Páginas" });
    expect(within(selector).getByRole("button", { name: "Página 2" })).toHaveAttribute(
      "aria-current",
      "page",
    );

    const highlighted = await screen.findByText("Fragmento citado de la página dos.");
    expect(highlighted.closest("li")).toHaveClass("chunk-highlight");
    await waitFor(() => expect(document.activeElement).toBe(highlighted.closest("li")));
  });

  it("9. una cita no pide la vista previa porque abre directamente el texto", async () => {
    mocks.details["doc-cite"] = makeDetail("doc-cite");
    render(wrap(<DocumentView documentId="doc-cite" />, [viewerRoute("doc-cite", "?page=2&chunk=0")]));

    await screen.findByRole("tab", { name: "Texto OCR" });
    expect(mocks.requestBlob).not.toHaveBeenCalled();
  });
});

describe("IMP5-T02 · M02 — Cancelar descarta cambios", () => {
  it("6. Cancelar vuelve a los valores de `source` y no deja valores stale al reabrir", async () => {
    const user = userEvent.setup();
    mocks.details["doc-edit"] = makeDetail("doc-edit", {
      review_status: "confirmed",
      page_count: 1,
      pages: [makeDetail("doc-edit").pages[0]],
      receipt: makeReceipt(),
    });
    render(wrap(<DocumentView documentId="doc-edit" />, [viewerRoute("doc-edit")]));

    await user.click(await screen.findByRole("button", { name: "Editar" }));
    const series = await screen.findByLabelText("Serie");
    await user.clear(series);
    await user.type(series, "B999");

    await user.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByLabelText("Serie")).not.toBeInTheDocument();
    expect(screen.getByText("B001")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Editar" }));
    expect(await screen.findByLabelText("Serie")).toHaveValue("B001");
  });
});

describe("IMP5-T02 · M06 — cambio entre documentos", () => {
  it("7. al cambiar `documentId` revoca la URL previa y reinicia pestaña, página y preview", async () => {
    mocks.details["doc-a"] = makeDetail("doc-a");
    mocks.details["doc-b"] = makeDetail("doc-b");

    const view = render(wrap(<DocumentView documentId="doc-a" />, [viewerRoute("doc-a")]));
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });
    expect(screen.getByRole("heading", { name: "Documento doc-a" })).toBeInTheDocument();

    view.rerender(wrap(<DocumentView documentId="doc-b" />, [viewerRoute("doc-b")]));

    expect(await screen.findByRole("heading", { name: "Documento doc-b" })).toBeInTheDocument();
    await waitFor(() => expect(revokeObjectURL).toHaveBeenCalledWith("blob:doclenz-preview-1"));

    const paths = previewPaths();
    expect(paths).toHaveLength(2);
    expect(paths[1]).toContain(`${viewerRoute("doc-b")}/preview`);
    expect(paths[1]).toMatch(/page=1(?:&|$)/);

    // La pestaña y la página vuelven al estado inicial del nuevo documento.
    expect(screen.getByRole("tab", { name: "Imagen" })).toHaveAttribute("aria-selected", "true");
    const selector = screen.getByRole("group", { name: "Páginas" });
    expect(within(selector).getByRole("button", { name: "Página 1" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });

  it("10. al desmontar con una petición en vuelo se aborta y no se crea ObjectURL", async () => {
    mocks.details["doc-auto"] = makeDetail("doc-auto", {
      page_count: 1,
      pages: [makeDetail("doc-auto").pages[0]],
    });
    let capturedSignal: AbortSignal | undefined;
    mocks.requestBlob.mockImplementation((_path: string, signal?: AbortSignal) => {
      capturedSignal = signal;
      return new Promise(() => undefined);
    });

    const view = render(wrap(<DocumentView documentId="doc-auto" />, [viewerRoute("doc-auto")]));
    await waitFor(() => expect(capturedSignal).toBeDefined());

    view.unmount();
    expect(capturedSignal?.aborted).toBe(true);
    expect(createObjectURL).not.toHaveBeenCalled();
  });
});
