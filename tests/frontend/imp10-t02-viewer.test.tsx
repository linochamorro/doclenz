/**
 * IMP10-T02 · Designer — CA-01 zoom, CA-02 «Editado»/guardar en lote y
 * CA-03 progreso de «Re-extraer datos».
 *
 * Datos 100 % sintéticos; solo se sustituyen hooks HTTP, auth, `request` y
 * `requestBlob`. Las rutas se componen en tiempo de ejecución (P4 = 0).
 */

import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import type { TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";

interface AnyRecord {
  [key: string]: unknown;
}

const STORAGE_KEY = "doclenz.importReviewBatch";

const mocks = vi.hoisted(() => ({
  details: {} as Record<string, AnyRecord | null>,
  request: vi.fn(),
  requestBlob: vi.fn(),
  updateFields: vi.fn(),
  updateReceipt: vi.fn(),
  reextract: vi.fn(),
  deleteDocument: vi.fn(),
  uploadDocument: vi.fn(),
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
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
    useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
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

vi.mock("../../frontend/src/shared/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: mocks.request,
    requestBlob: mocks.requestBlob,
  };
});

import { DocumentView } from "../../frontend/src/features/viewer/DocumentView";
import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";

const PREVIEW_ALT_ES = "Vista previa del comprobante";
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
    page_count: 2,
    uploaded_by: "u-admin",
    created_at: "2026-01-15T10:00:00Z",
    review_status: "draft",
    pages: [
      { page_number: 1, text: "Página uno sintética.", image_url: null },
      { page_number: 2, text: "Página dos sintética.", image_url: null },
    ],
    chunks: [],
    fields: [{ name: "total", value: "100", page: 1, confidence: 0.9 }],
    receipt: makeReceipt(),
    ...overrides,
  };
}

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{location.pathname}</div>;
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

function renderViewer(initialEntry: string) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route
              path="/documents/:id"
              element={
                <>
                  <DocumentView documentId="doc-1" />
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/import-review"
              element={
                <>
                  <div data-testid="review-placeholder" />
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/library"
              element={
                <>
                  <div data-testid="library-placeholder" />
                  <LocationProbe />
                </>
              }
            />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function renderReview() {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/import-review"]}>
          <Routes>
            <Route path="*" element={<ImportReviewView />} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function storeBatch(
  items: { id: string; name?: string; edited?: boolean }[],
  extra: { skipped?: number } = {},
): void {
  const skipped = extra.skipped ?? 0;
  const summary = {
    imported: items.length,
    total_found: items.length + skipped,
    imported_documents: items.map((item) => item.id),
    imported_items: items.map((item, index) => ({
      document_id: item.id,
      name: item.name ?? `comprobante-${index + 1}.pdf`,
      receipt_type: "boleta",
      receipt_number: null,
      validation_warnings: [],
      ...(item.edited ? { is_manually_edited: true } : {}),
    })),
    skipped: Array.from({ length: skipped }, (_value, index) => ({
      name: `omitido-${index + 1}.txt`,
      reason: "UNSUPPORTED_MEDIA_TYPE",
    })),
    failed: [],
  };
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(summary));
}

function readBatch(): AnyRecord {
  return JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "{}") as AnyRecord;
}

function zoomLevel(): HTMLElement {
  return screen.getByTestId("viewer-zoom-level");
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.clear();
  mocks.details = {};
  mocks.request.mockReset();
  mocks.requestBlob.mockReset();
  mocks.requestBlob.mockResolvedValue({
    blob: new Blob(["preview-sintetica"], { type: "image/png" }),
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: () => "blob:doclenz-imp10-preview",
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: () => undefined,
  });
  mocks.updateFields.mockResolvedValue(undefined);
  mocks.updateReceipt.mockResolvedValue(undefined);
  mocks.reextract.mockResolvedValue(makeDetail());
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockResolvedValue(makeDetail());
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["doc-1"] });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP10-T02 · CA-01 — zoom del visor de imagen", () => {
  it("1. arranca en 100 %, escala en pasos de 25 y respeta los límites 50/300", async () => {
    const user = userEvent.setup();
    mocks.details["doc-1"] = makeDetail();
    renderViewer(DOC_PATH);
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    const zoomOut = screen.getByTestId("viewer-zoom-out");
    const zoomIn = screen.getByTestId("viewer-zoom-in");
    const reset = screen.getByTestId("viewer-zoom-reset");
    expect(zoomLevel()).toHaveTextContent("100 %");
    expect(zoomOut).not.toBeDisabled();
    expect(reset).toBeDisabled();

    await user.click(zoomIn);
    expect(zoomLevel()).toHaveTextContent("125 %");
    expect(reset).not.toBeDisabled();
    const image = screen.getByRole("img", { name: PREVIEW_ALT_ES });
    expect(image).toHaveStyle({ width: "125%", maxWidth: "none" });
    expect(image).not.toHaveStyle({ maxWidth: "100%" });

    for (let step = 0; step < 7; step += 1) {
      await user.click(zoomIn);
    }
    expect(zoomLevel()).toHaveTextContent("300 %");
    expect(zoomIn).toBeDisabled();

    for (let step = 0; step < 10; step += 1) {
      await user.click(zoomOut);
    }
    expect(zoomLevel()).toHaveTextContent("50 %");
    expect(zoomOut).toBeDisabled();
    expect(screen.getByRole("img", { name: PREVIEW_ALT_ES })).toHaveStyle({
      width: "50%",
      maxWidth: "100%",
    });

    await user.click(reset);
    expect(zoomLevel()).toHaveTextContent("100 %");
    expect(reset).toBeDisabled();
    expect(screen.getByRole("img", { name: PREVIEW_ALT_ES })).toHaveStyle({
      width: "100%",
      maxWidth: "100%",
    });
  });

  it("2. vuelve a 100 % al cambiar de página (PDF multipágina)", async () => {
    const user = userEvent.setup();
    mocks.details["doc-1"] = makeDetail();
    renderViewer(DOC_PATH);
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });

    await user.click(screen.getByTestId("viewer-zoom-in"));
    await user.click(screen.getByTestId("viewer-zoom-in"));
    expect(zoomLevel()).toHaveTextContent("150 %");

    await user.click(
      within(screen.getByRole("group", { name: "Páginas" })).getByRole("button", {
        name: "Página 2",
      }),
    );
    await waitFor(() => expect(zoomLevel()).toHaveTextContent("100 %"));
  });

  it("3. vuelve a 100 % al cambiar de documento", async () => {
    const user = userEvent.setup();
    mocks.details["doc-1"] = makeDetail({ id: "doc-1" });
    mocks.details["doc-2"] = makeDetail({ id: "doc-2", title: "Boleta sintética 2" });
    const view = render(
      <QueryProvider retry={0}>
        <I18nProvider>
          <MemoryRouter initialEntries={[DOC_PATH]}>
            <Routes>
              <Route path="/documents/:id" element={<DocumentView documentId="doc-1" />} />
            </Routes>
          </MemoryRouter>
        </I18nProvider>
      </QueryProvider>,
    );
    await screen.findByRole("img", { name: PREVIEW_ALT_ES });
    await user.click(screen.getByTestId("viewer-zoom-in"));
    expect(zoomLevel()).toHaveTextContent("125 %");

    view.rerender(
      <QueryProvider retry={0}>
        <I18nProvider>
          <MemoryRouter initialEntries={[DOC_PATH]}>
            <Routes>
              <Route path="/documents/:id" element={<DocumentView documentId="doc-2" />} />
            </Routes>
          </MemoryRouter>
        </I18nProvider>
      </QueryProvider>,
    );
    await screen.findByRole("heading", { name: "Boleta sintética 2" });
    await waitFor(() => expect(zoomLevel()).toHaveTextContent("100 %"));
  });

  it("4. barras accesibles ES/EN con aria-live y scroll interno sin overflow global", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    mocks.details["doc-1"] = makeDetail();
    renderViewer(DOC_PATH);
    await screen.findByRole("img", { name: "Receipt preview" });

    expect(screen.getByRole("group", { name: "Image zoom" })).toBeInTheDocument();
    expect(screen.getByTestId("viewer-zoom-out")).toHaveAttribute("aria-label", "Zoom out");
    expect(screen.getByTestId("viewer-zoom-in")).toHaveAttribute("aria-label", "Zoom in");
    expect(screen.getByTestId("viewer-zoom-reset")).toHaveAttribute(
      "aria-label",
      "Reset zoom to 100%",
    );
    expect(zoomLevel()).toHaveAttribute("aria-live", "polite");
    expect(zoomLevel()).toHaveTextContent("100 %");

    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).toMatch(/\.image-container\s*\{[^}]*overflow:\s*auto/);
    expect(css).toMatch(/\.viewer-zoom\s*\{[^}]*flex-wrap:\s*wrap/);
    expect(css).toMatch(/\.viewer-zoom-level\s*\{[^}]*min-width/);
    expect(css).toMatch(/\.viewer-pages\s*\{[^}]*min-width:\s*0/);
  });
});

describe("IMP10-T02 · CA-02 — «Editado» y acciones del lote", () => {
  it("5. /import-review hidrata el badge «Editado» y el contador del resumen", async () => {
    storeBatch([
      { id: "doc-1", edited: true },
      { id: "doc-2", edited: false },
    ]);
    // La hidratación pinta el badge desde `sessionStorage` antes de conciliar.
    mocks.request.mockReturnValue(new Promise(() => undefined));

    renderReview();

    expect(await screen.findByTestId("import-edited-badge")).toHaveTextContent("Editado");
    expect(screen.getAllByTestId("import-edited-badge")).toHaveLength(1);
    expect(screen.getByTestId("import-edited-count")).toHaveTextContent("Editados: 1");
  });

  it("6. /import-review toma el badge de is_manually_edited al reconciliar con la BD", async () => {
    storeBatch([{ id: "doc-1" }]);
    mocks.request.mockResolvedValue(
      makeDetail({ receipt: makeReceipt({ is_manually_edited: true }) }),
    );

    renderReview();

    expect(await screen.findByTestId("import-edited-badge")).toHaveTextContent("Editado");
    expect(screen.getByTestId("import-edited-count")).toHaveTextContent("Editados: 1");
  });

  it("7. desde el lote ofrece «Guardar en el lote» y «Guardar y confirmar»", async () => {
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    expect(await screen.findByRole("button", { name: "Guardar en el lote" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Guardar y confirmar" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Guardar" })).not.toBeInTheDocument();
  });

  it("8. «Guardar en el lote» envía keep_draft=true, marca la fila y vuelve al lote", async () => {
    const user = userEvent.setup();
    storeBatch([
      { id: "doc-1" },
      { id: "doc-9" },
    ]);
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    await user.click(await screen.findByRole("button", { name: "Guardar en el lote" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(payload.keep_draft).toBe(true);
    expect(payload).not.toHaveProperty("review_status");
    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/import-review"));

    const batch = readBatch();
    expect(batch.imported_documents).toEqual(["doc-1", "doc-9"]);
    const items = batch.imported_items as AnyRecord[];
    expect(items.find((item) => item.document_id === "doc-1")).toMatchObject({
      is_manually_edited: true,
    });
  });

  it("9. «Guardar y confirmar» envía keep_draft=false, retira el documento del lote y vuelve a /import-review", async () => {
    const user = userEvent.setup();
    storeBatch([
      { id: "doc-1" },
      { id: "doc-9" },
    ]);
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    await user.click(await screen.findByRole("button", { name: "Guardar y confirmar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    const payload = mocks.updateReceipt.mock.calls[0][0] as AnyRecord;
    expect(payload.keep_draft).toBe(false);
    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/import-review"));

    const batch = readBatch();
    expect(batch.imported).toBe(1);
    expect(batch.total_found).toBe(1);
    expect(batch.imported_documents).toEqual(["doc-9"]);
    expect((batch.imported_items as AnyRecord[]).map((item) => item.document_id)).toEqual([
      "doc-9",
    ]);
  });

  it("10. si era el último pendiente, «Guardar y confirmar» navega a /library", async () => {
    const user = userEvent.setup();
    storeBatch([{ id: "doc-1" }], { skipped: 1 });
    mocks.details["doc-1"] = makeDetail();
    renderViewer(`${DOC_PATH}?from=import-review`);

    await user.click(await screen.findByRole("button", { name: "Guardar y confirmar" }));

    await waitFor(() => expect(screen.getByTestId("location")).toHaveTextContent("/library"));
    const batch = readBatch();
    expect(batch.imported).toBe(0);
    expect(batch.total_found).toBe(1);
    expect(batch.imported_documents).toEqual([]);
    expect(batch.imported_items).toEqual([]);
  });

  it("11. fuera del lote conserva «Guardar» sin keep_draft", async () => {
    const user = userEvent.setup();
    mocks.details["doc-1"] = makeDetail({
      review_status: "confirmed",
      receipt: makeReceipt(),
    });
    renderViewer(DOC_PATH);

    await user.click(await screen.findByRole("button", { name: "Editar" }));
    expect(screen.queryByRole("button", { name: "Guardar en el lote" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect(mocks.updateReceipt.mock.calls[0][0]).not.toHaveProperty("keep_draft");
    expect(screen.getByTestId("location")).toHaveTextContent(DOC_PATH);
  });
});

describe("IMP10-T02 · CA-03 — progreso vivo de «Re-extraer datos»", () => {
  let rafCallbacks: FrameRequestCallback[] = [];

  beforeEach(() => {
    rafCallbacks = [];
    vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => {
      rafCallbacks.push(callback);
      return rafCallbacks.length;
    });
  });

  it("12. avanza 10→92 con un único texto vivo y el botón deshabilitado", async () => {
    const user = userEvent.setup();
    let release: (value: AnyRecord) => void = () => undefined;
    mocks.reextract.mockImplementation(
      () =>
        new Promise<AnyRecord>((resolve) => {
          release = resolve;
        }),
    );
    mocks.details["doc-1"] = makeDetail();
    renderViewer(DOC_PATH);

    await screen.findByRole("img", { name: PREVIEW_ALT_ES });
    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));

    const progress = await screen.findByTestId("receipt-reextract-progress");
    expect(progress.tagName).toBe("PROGRESS");
    expect(progress).toHaveAttribute("value", "10");
    expect(progress).toHaveAttribute("max", "100");
    expect(progress).toHaveAttribute("aria-valuenow", "10");
    expect(progress).toHaveAttribute("aria-valuemin", "0");
    expect(progress).toHaveAttribute("aria-valuemax", "100");

    const status = screen.getByTestId("receipt-reextract-status");
    expect(status).toHaveAttribute("role", "status");
    expect(status).toHaveAttribute("aria-live", "polite");
    expect(status).toHaveTextContent("Re-extrayendo datos del comprobante… (10 %)");
    expect(screen.getAllByRole("status")).toHaveLength(1);

    const button = screen.getByRole("button", { name: "Re-extraer datos" });
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");

    await waitFor(
      () => {
        const current = Number(progress.getAttribute("value"));
        expect(current).toBeGreaterThan(10);
        expect(current).toBeLessThanOrEqual(92);
      },
      { timeout: 2000 },
    );

    await act(async () => {
      release(makeDetail());
      await new Promise((resolve) => setTimeout(resolve, 0));
    });

    // El 100 % se pinta antes de limpiar la barra (patrón flushSync + frame).
    expect(progress).toHaveAttribute("value", "100");
    expect(progress).toHaveAttribute("aria-valuenow", "100");
    expect(screen.getByTestId("receipt-reextract-status")).toHaveTextContent(
      "Re-extrayendo datos del comprobante… (100 %)",
    );

    act(() => {
      const pending = rafCallbacks;
      rafCallbacks = [];
      pending.forEach((callback) => callback(0));
    });

    await waitFor(() =>
      expect(screen.queryByTestId("receipt-reextract-progress")).not.toBeInTheDocument(),
    );
    expect(await screen.findByText("Datos re-extraídos.")).toBeInTheDocument();
    expect(screen.getAllByRole("status")).toHaveLength(1);
    expect(screen.getByRole("button", { name: "Re-extraer datos" })).toBeEnabled();
  });

  it("13. un fallo limpia la barra, muestra un único error y rehabilita el botón", async () => {
    const user = userEvent.setup();
    mocks.reextract.mockRejectedValue(new Error("network"));
    mocks.details["doc-1"] = makeDetail();
    renderViewer(DOC_PATH);

    await screen.findByRole("img", { name: PREVIEW_ALT_ES });
    await user.click(await screen.findByRole("button", { name: "Re-extraer datos" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("No se pudo re-extraer los datos");
    expect(screen.queryByTestId("receipt-reextract-progress")).not.toBeInTheDocument();
    expect(screen.getAllByRole("alert")).toHaveLength(1);
    expect(screen.getByRole("button", { name: "Re-extraer datos" })).toBeEnabled();
  });

  it("14. paridad ES/EN de las claves nuevas y mensaje EN sin duplicar", async () => {
    const keys: TranslationKey[] = [
      "viewer.zoom.label",
      "viewer.zoom.out",
      "viewer.zoom.in",
      "viewer.zoom.reset",
      "viewer.zoom.resetAria",
      "viewer.receipt.saveToBatch",
      "viewer.receipt.saveAndConfirm",
      "viewer.receipt.reextractProgress",
      "view.importReview.edited.badge",
      "view.importReview.summary.edited",
    ];
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
    expect(en["viewer.receipt.reextractProgress"]).toBe(
      "Re-extracting receipt data… ({percent}%)",
    );
    expect(es["viewer.receipt.reextractProgress"]).toBe(
      "Re-extrayendo datos del comprobante… ({percent} %)",
    );

    window.localStorage.setItem("doclenz.locale", "en");
    let release: (value: AnyRecord) => void = () => undefined;
    mocks.reextract.mockImplementation(
      () =>
        new Promise<AnyRecord>((resolve) => {
          release = resolve;
        }),
    );
    mocks.details["doc-1"] = makeDetail();
    const user = userEvent.setup();
    renderViewer(DOC_PATH);
    await user.click(await screen.findByRole("button", { name: "Re-extract data" }));
    expect(await screen.findByTestId("receipt-reextract-status")).toHaveTextContent(
      "Re-extracting receipt data… (10%)",
    );

    await act(async () => {
      release(makeDetail());
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
    act(() => {
      const pending = rafCallbacks;
      rafCallbacks = [];
      pending.forEach((callback) => callback(0));
    });
    await waitFor(() =>
      expect(screen.getByTestId("receipt-reextract-done")).toBeInTheDocument(),
    );
  });
});
