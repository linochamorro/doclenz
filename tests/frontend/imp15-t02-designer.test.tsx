/**
 * IMP15-T02 · Designer — `CA-01` (duplicados sin botones redundantes) y
 * `CA-02` (fechas ISO sin icono de calendario) bajo TDD RED → GREEN.
 *
 * Datos 100 % sintéticos. No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";

const requestMock = vi.hoisted(() => vi.fn());
const requestBlobMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: requestMock,
    requestBlob: requestBlobMock,
  };
});

const mocks = vi.hoisted(() => ({
  checkDuplicates: vi.fn(),
  confirmBatch: vi.fn(),
  deleteDocument: vi.fn(),
  uploadDocument: vi.fn(),
  updateReceipt: vi.fn(),
  reextractReceipt: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  keys: {
    me: ["auth", "me"],
    documents: ["documents"],
    document: (id: string) => ["documents", "detail", id],
    profiles: ["profiles"],
    receiptsSummary: ["receipts", "summary"],
    systemSettings: ["settings", "system"],
    quota: ["settings", "quota"],
    searchAll: ["search"],
  },
  useDocument: () => ({ data: null, isPending: false, isError: true }),
  useUpdateDocumentFields: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
  useReextractReceipt: () => ({ mutateAsync: mocks.reextractReceipt, isPending: false }),
  useDeleteDocument: () => ({ mutateAsync: mocks.deleteDocument, isPending: false }),
  useUploadDocument: () => ({ mutateAsync: mocks.uploadDocument, isPending: false }),
  useDocuments: () => ({
    data: { items: [], total: 0, page: 1, page_size: 10 },
    isPending: false,
    isError: false,
  }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
  useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useCheckDuplicates: () => ({ mutateAsync: mocks.checkDuplicates, isPending: false }),
  useConfirmBatch: () => ({ mutateAsync: mocks.confirmBatch, isPending: false }),
  useExportReceiptsXlsx: () => ({ mutateAsync: vi.fn(), isPending: false, isError: false }),
}));

import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";
import { ReceiptEditor } from "../../frontend/src/features/viewer/ReceiptEditor";

const STORAGE_KEY = "doclenz.importReviewBatch";

function withProviders(node: ReactNode) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <MemoryRouter initialEntries={["/import-review"]}>
          <Routes>
            <Route path="*" element={node} />
          </Routes>
        </MemoryRouter>
      </I18nProvider>
    </QueryProvider>,
  );
}

function storeBatch(documentIds: string[]) {
  sessionStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      imported: documentIds.length,
      total_found: documentIds.length,
      imported_documents: documentIds,
      imported_items: documentIds.map((documentId) => ({
        document_id: documentId,
        name: documentId === "draft-1" ? "factura.pdf" : "factura-copia.pdf",
        receipt_type: "factura",
        receipt_number: "F001-00000123",
        validation_warnings: [],
      })),
      skipped: [],
      failed: [],
    }),
  );
}

function duplicateItem(
  documentId: string,
  options: {
    matches?: Array<Record<string, unknown>>;
    batchDuplicateIds?: string[];
  } = {},
) {
  return {
    document_id: documentId,
    receipt_type: "factura" as const,
    series: "F001",
    correlative: "00000123",
    matches: options.matches ?? [],
    batch_duplicate_ids: options.batchDuplicateIds ?? [],
  };
}

function confirmedMatch(canReplace = true) {
  return {
    document_id: "confirmed-9",
    receipt_number: "F001-00000123",
    issuer_name: "Nexo S.A.C.",
    issue_date: "2026-12-01",
    total_amount: "118.00",
    can_replace: canReplace,
  };
}

function rowOf(name: string): HTMLElement {
  const article = screen.getByText(name).closest("article");
  expect(article).not.toBeNull();
  return article as HTMLElement;
}

function makeReceipt(overrides: Record<string, unknown> = {}) {
  return {
    receipt_type: "factura",
    series: "F001",
    correlative: "00000123",
    receipt_number: "F001-00000123",
    issue_date: "2026-05-22",
    issue_time: "10:35",
    due_date: "2026-06-30",
    currency: "PEN",
    payment_method: "Contado",
    issuer_ruc: "20123456789",
    issuer_name: "Nexo Sintético S.A.C.",
    issuer_address: "Av. Sintética 123",
    customer_doc_type: "RUC",
    customer_doc_number: "20987654321",
    customer_name: "Cliente Sintético",
    customer_address: "Jr. Sintético 456",
    subtotal: "100.00",
    tax_igv: "18.00",
    discount_amount: "0.00",
    other_charges: "0.00",
    total_amount: "118.00",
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

function renderEditor(overrides: Record<string, unknown> = {}) {
  return render(
    <I18nProvider>
      <ReceiptEditor
        documentId="doc-1"
        source={{ receipt: makeReceipt(overrides) }}
      />
    </I18nProvider>,
  );
}

function issueDateInput(): HTMLInputElement {
  return screen.getByLabelText("Fecha de emisión") as HTMLInputElement;
}

function dueDateInput(): HTMLInputElement {
  return screen.getByLabelText("Vencimiento") as HTMLInputElement;
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.removeItem(STORAGE_KEY);

  mocks.checkDuplicates.mockReset();
  mocks.checkDuplicates.mockResolvedValue({ items: [] });
  mocks.confirmBatch.mockReset();
  mocks.confirmBatch.mockResolvedValue({ confirmed: 1, document_ids: ["draft-1"] });
  mocks.deleteDocument.mockReset();
  mocks.deleteDocument.mockResolvedValue(undefined);
  mocks.uploadDocument.mockReset();
  mocks.updateReceipt.mockReset();
  mocks.updateReceipt.mockResolvedValue(makeReceipt());
  mocks.reextractReceipt.mockReset();

  requestMock.mockReset();
  requestMock.mockImplementation((method: string, path: string) => {
    const match = /^\/documents\/([^/?]+)$/.exec(path);
    if (method === "GET" && match) {
      return Promise.resolve({
        id: match[1],
        title: `${match[1]}.pdf`,
        original_filename: `${match[1]}.pdf`,
        mime_type: "application/pdf",
        detected_format: "pdf",
        size_bytes: 128,
        ocr_status: "done",
        profile_id: "factura",
        uploaded_by: "u1",
        can_delete: true,
        chunks: [],
        pages: [],
        fields: [],
        receipt: makeReceipt(),
      });
    }
    return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
  });
  requestBlobMock.mockReset();
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(() => "blob:imp15-t02"),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
});

describe("IMP15-T02 · CA-01 · alerta de duplicado sin acciones redundantes", () => {
  it("1. deja solo «Conservar ambos» y «Reemplazar anterior» dentro de la alerta", async () => {
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [
        duplicateItem("draft-1", {
          matches: [confirmedMatch()],
          batchDuplicateIds: ["draft-2"],
        }),
      ],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    // `IMP19-T02` (`CA-03`): la revisión de lote muestra `DD-MM-AAAA`.
    await waitFor(() => expect(screen.getAllByText("22-05-2026").length).toBeGreaterThan(0));
    expect(screen.getByText(/01-12-2026/)).toBeInTheDocument();
    expect(screen.queryByText("2026-05-22")).not.toBeInTheDocument();

    const row = rowOf("factura.pdf");
    const actions = within(row).getByTestId("import-duplicate-actions");
    const buttons = within(actions).getAllByRole("button");

    expect(buttons).toHaveLength(2);
    expect(
      within(actions).getByRole("button", { name: "Conservar ambos" }),
    ).toBeInTheDocument();
    expect(
      within(actions).getByRole("button", { name: "Reemplazar anterior" }),
    ).toBeInTheDocument();
    expect(within(row).queryByRole("button", { name: /Cargar nuevamente/ })).toBeNull();
    expect(within(row).queryByRole("button", { name: /Eliminar del lote/ })).toBeNull();
    expect(screen.queryByText("Cargar nuevamente")).toBeNull();
    expect(screen.queryByText("Eliminar del lote")).toBeNull();
  });

  it("2. la fila conserva «Volver a cargar» y «Eliminar» para su propio borrador", async () => {
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch()] })],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    const row = rowOf("factura.pdf");
    expect(
      within(row).getByRole("button", { name: /Volver a cargar factura\.pdf/ }),
    ).toBeInTheDocument();
    expect(
      within(row).getByRole("button", { name: /Eliminar factura\.pdf/ }),
    ).toBeInTheDocument();
  });

  it("3. «Reemplazar anterior» se deshabilita con motivo y «Conservar ambos» sigue disponible", async () => {
    storeBatch(["draft-1"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch(false)] })],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    const actions = screen.getByTestId("import-duplicate-actions");
    const replace = within(actions).getByRole("button", {
      name: "Reemplazar anterior",
    }) as HTMLButtonElement;
    const keep = within(actions).getByRole("button", {
      name: "Conservar ambos",
    }) as HTMLButtonElement;

    expect(replace).toBeDisabled();
    expect(replace).toHaveAttribute(
      "aria-describedby",
      "duplicate-replace-reason-draft-1",
    );
    expect(keep).toBeEnabled();
    expect(
      screen.getByText("Sin permiso para reemplazar un comprobante de otro usuario."),
    ).toBeInTheDocument();
  });

  it("4. el lote sigue bloqueado hasta decidir y se desbloquea con «Conservar ambos»", async () => {
    const user = userEvent.setup();
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch()] })],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    expect(screen.getByTestId("import-accept-all-top")).toBeDisabled();
    expect(screen.getByTestId("import-accept-all-bottom")).toBeDisabled();
    expect(screen.getByTestId("import-save-blocked")).toHaveTextContent(
      "Queda 1 duplicado sin resolver",
    );

    await user.click(
      within(screen.getByTestId("import-duplicate-actions")).getByRole("button", {
        name: "Conservar ambos",
      }),
    );

    expect(screen.getByTestId("import-accept-all-top")).toBeEnabled();
    expect(screen.getByTestId("import-accept-all-bottom")).toBeEnabled();
    expect(screen.queryByTestId("import-save-blocked")).toBeNull();
  });

  it("5. el lote también se desbloquea al eliminar la fila duplicada con su «Eliminar»", async () => {
    const user = userEvent.setup();
    storeBatch(["draft-1", "draft-2"]);
    mocks.checkDuplicates.mockResolvedValue({
      items: [duplicateItem("draft-1", { matches: [confirmedMatch()] })],
    });

    withProviders(<ImportReviewView />);
    await waitFor(() => expect(screen.getByTestId("import-duplicate-badge")).toBeInTheDocument());

    await user.click(
      within(rowOf("factura.pdf")).getByRole("button", {
        name: /Eliminar factura\.pdf/,
      }),
    );

    await waitFor(() => expect(mocks.deleteDocument).toHaveBeenCalledWith("draft-1"));
    await waitFor(() =>
      expect(screen.queryByText("factura.pdf")).not.toBeInTheDocument(),
    );
    await waitFor(() => expect(screen.getByTestId("import-accept-all-bottom")).toBeEnabled());
    expect(screen.getByTestId("import-accept-all-top")).toBeEnabled();
    expect(screen.queryByTestId("import-save-blocked")).toBeNull();
    await waitFor(() =>
      expect(mocks.checkDuplicates.mock.calls.at(-1)?.[0]).toEqual({
        document_ids: ["draft-2"],
      }),
    );
  });
});

describe("IMP15-T02 · CA-02 · fechas visibles sin icono nativo de calendario", () => {
  it("6. usa text + inputMode numérico + placeholder y nunca type=date (ES/EN)", () => {
    const spanish = renderEditor();
    for (const input of [issueDateInput(), dueDateInput()]) {
      expect(input).toHaveAttribute("type", "text");
      expect(input).toHaveAttribute("inputmode", "numeric");
      expect(input).toHaveAttribute("placeholder", "DD-MM-AAAA");
    }
    expect(issueDateInput()).toHaveValue("22-05-2026");
    expect(dueDateInput()).toHaveValue("30-06-2026");
    expect(document.querySelector('input[type="date"]')).toBeNull();
    spanish.unmount();

    window.localStorage.setItem("doclenz.locale", "en");
    renderEditor();
    for (const input of [
      screen.getByLabelText("Issue date") as HTMLInputElement,
      screen.getByLabelText("Due date") as HTMLInputElement,
    ]) {
      expect(input).toHaveAttribute("type", "text");
      expect(input).toHaveAttribute("inputmode", "numeric");
      expect(input).toHaveAttribute("placeholder", "DD-MM-YYYY");
    }
    expect(document.querySelector('input[type="date"]')).toBeNull();
  });

  it("7. rechaza 30-02-2026 con error claro, aria-invalid/describedby y sin PATCH", async () => {
    const user = userEvent.setup();
    renderEditor();

    const issue = issueDateInput();
    await user.clear(issue);
    await user.type(issue, "30-02-2026");
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    expect(mocks.updateReceipt).not.toHaveBeenCalled();
    expect(issue).toHaveAttribute("aria-invalid", "true");
    expect(issue).toHaveAttribute("aria-describedby", "receipt-issue_date-error");
    const alert = screen.getByRole("alert");
    expect(alert).toHaveAttribute("id", "receipt-issue_date-error");
    expect(alert).toHaveTextContent("Usa el formato DD-MM-AAAA");
  });

  it("8. rechaza 32-01-2026, ISO y formatos parciales, y acepta la fecha corregida", async () => {
    const user = userEvent.setup();
    renderEditor();

    const issue = issueDateInput();
    for (const invalid of ["32-01-2026", "2026-13-01", "2026-05-22", "22052026", "22/05/2026"]) {
      await user.clear(issue);
      await user.type(issue, invalid);
      await user.click(screen.getByRole("button", { name: "Guardar" }));
      expect(mocks.updateReceipt, `debería rechazar ${invalid}`).not.toHaveBeenCalled();
      expect(issue).toHaveAttribute("aria-invalid", "true");
      expect(screen.getByRole("alert")).toHaveTextContent(/DD-MM-AAAA/);
    }

    await user.clear(issue);
    await user.type(issue, "22-05-2026");
    expect(issue).not.toHaveAttribute("aria-invalid");
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect(mocks.updateReceipt.mock.calls[0][0]).toMatchObject({
      issue_date: "2026-05-22",
      due_date: "2026-06-30",
    });
  });

  it("9. vencimiento vacío viaja como null y una fecha inválida no emite PATCH", async () => {
    const user = userEvent.setup();
    renderEditor();

    const due = dueDateInput();
    await user.clear(due);
    await user.type(due, "30-02-2026");
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    expect(mocks.updateReceipt).not.toHaveBeenCalled();
    expect(due).toHaveAttribute("aria-invalid", "true");
    expect(due).toHaveAttribute("aria-describedby", "receipt-due_date-error");

    await user.clear(due);
    expect(due).not.toHaveAttribute("aria-invalid");
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(mocks.updateReceipt).toHaveBeenCalledTimes(1));
    expect(mocks.updateReceipt.mock.calls[0][0]).toMatchObject({
      issue_date: "2026-05-22",
      due_date: null,
    });
  });

  it("10. i18n ES/EN, ancho suficiente en CSS y fuente sin type=date", () => {
    const keys: TranslationKey[] = [
      "receiptField.datePlaceholder",
      "viewer.receipt.dateInvalid",
    ];
    for (const key of keys) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
    expect(es["receiptField.datePlaceholder"]).toBe("DD-MM-AAAA");
    expect(en["receiptField.datePlaceholder"]).toBe("DD-MM-YYYY");
    expect(es["view.importReview.duplicates.keep"]).toBe("Conservar ambos");
    expect(en["view.importReview.duplicates.keep"]).toBe("Keep both");
    expect("view.importReview.duplicates.remove" in es).toBe(false);
    expect("view.importReview.duplicates.remove" in en).toBe(false);
    expect(Object.keys(es).sort()).toEqual(Object.keys(en).sort());

    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    const rule = /\.receipt-date-input\s*\{([^}]*)\}/.exec(css);
    expect(rule).not.toBeNull();
    expect(rule?.[1]).toMatch(/min-width:\s*(1[0-9]|[2-9][0-9])ch/);
    expect(rule?.[1]).toMatch(/font-variant-numeric:\s*tabular-nums/);

    const source = readFileSync(
      join(process.cwd(), "src", "features", "viewer", "ReceiptEditor.tsx"),
      "utf8",
    );
    expect(source).not.toContain('type="date"');
    expect(source).toContain("inputMode");
    expect(source).toContain("receiptField.datePlaceholder");
  });
});
